#!/usr/bin/env python3
"""Validates the Glimt package registry and builds its index.

  registry.py check                 every listing and publisher file is well formed
  registry.py check --download      also downloads each new zip and checks hash, size and manifest
  registry.py changed BASE          checks only listings added since git ref BASE (pull requests)
  registry.py index OUT             writes the index.json the Glimt Hub reads, and the
                                    landing page and its files beside it

Standard library only, so it runs anywhere Python 3.10+ does. The Glimt client verifies the
Ed25519 signature again on every install; this script checks that the signing key is the one
the publisher registered.
"""

from __future__ import annotations

import datetime
import hashlib
import html
import io
import json
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMAT = 1
MAX_DOWNLOAD_BYTES = 256 * 1024 * 1024
NAME = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(-[0-9A-Za-z.-]+)?$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
KINDS = {"assets", "plugin", "game-code", "template", "shader", "behaviour"}
KIND_LABELS = {
    "assets": "Assets", "plugin": "Plugin", "game-code": "Game code",
    "template": "Template", "shader": "Shader", "behaviour": "Behaviour",
}
SITE = ROOT / "site-src"
FILTER_SCRIPT = """<script>
const q=document.getElementById("q"),rows=[...document.querySelectorAll(".row")],n=document.getElementById("n");
q.addEventListener("input",()=>{const t=q.value.trim().toLowerCase();let c=0;
for(const r of rows){const s=!t||r.dataset.s.includes(t);r.hidden=!s;c+=s}
n.textContent=c+(c===1?" package":" packages")});
</script>"""
LICENCES = {"MIT", "Apache-2.0", "MIT OR Apache-2.0", "CC0-1.0", "CC-BY-4.0"}
LISTING_KEYS = {
    "id", "version", "description", "kind", "capabilities", "licence",
    "download", "sha256", "size_bytes", "tags",
}
PUBLISHER_KEYS = {"id", "name", "url", "keys", "official"}
MANIFEST = "glimt-package.json"


class Problems:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def add(self, where: Path | str, message: str) -> None:
        self.lines.append(f"{where}: {message}")

    def report(self) -> int:
        for line in self.lines:
            print(f"error: {line}")
        print("registry: OK" if not self.lines else f"registry: {len(self.lines)} problem(s)")
        return 1 if self.lines else 0


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def load_json(path: Path, problems: Problems) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        problems.add(rel(path), f"not valid JSON ({e})")
        return None
    if not isinstance(value, dict):
        problems.add(rel(path), "must be a JSON object")
        return None
    return value


def version_key(text: str) -> tuple:
    match = VERSION.match(text)
    if not match:
        return (0, 0, 0, 0, "")
    major, minor, patch, pre = match.groups()
    # A release sorts after its pre-releases.
    return (int(major), int(minor), int(patch), 0 if pre else 1, pre or "")


def load_publishers(problems: Problems) -> dict[str, dict]:
    publishers: dict[str, dict] = {}
    for path in sorted((ROOT / "publishers").glob("*.json")):
        data = load_json(path, problems)
        if data is None:
            continue
        unknown = set(data) - PUBLISHER_KEYS
        if unknown:
            problems.add(rel(path), f"unknown keys {sorted(unknown)}")
        pid = data.get("id")
        if pid != path.stem or not isinstance(pid, str) or not NAME.match(pid):
            problems.add(rel(path), "id must be a package-style name equal to the file name")
            continue
        keys = data.get("keys", [])
        if not isinstance(keys, list) or not all(isinstance(k, str) and HEX64.match(k) for k in keys):
            problems.add(rel(path), "keys must be a list of 64-character lowercase hex public keys")
            continue
        if data.get("official") and pid != "glimt":
            problems.add(rel(path), "only the glimt publisher is official")
        publishers[pid] = data
    return publishers


def check_listing(path: Path, data: dict, publishers: dict, problems: Problems) -> None:
    where = rel(path)
    unknown = set(data) - LISTING_KEYS
    if unknown:
        problems.add(where, f"unknown keys {sorted(unknown)}")
    publisher, name, version = path.parts[-3], path.parts[-2], path.stem
    if data.get("id") != f"{publisher}/{name}":
        problems.add(where, f'id must be "{publisher}/{name}" to match its folder')
    if data.get("version") != version:
        problems.add(where, f'version must be "{version}" to match its file name')
    if not VERSION.match(version):
        problems.add(where, "file name must be a semantic version, like 1.2.0.json")
    if not NAME.match(name):
        problems.add(where, "package name: lowercase letters, digits and dashes")
    if publisher not in publishers:
        problems.add(where, f"publisher {publisher} is not registered in publishers/{publisher}.json")
    for key in ("description", "licence", "download"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            problems.add(where, f"{key} is required text")
    if len(data.get("description", "")) > 280:
        problems.add(where, "description: 280 characters at most")
    if data.get("kind", "assets") not in KINDS:
        problems.add(where, f"kind must be one of {sorted(KINDS)}")
    if data.get("licence") not in LICENCES:
        problems.add(where, f"licence must be one of {sorted(LICENCES)}")
    if not str(data.get("download", "")).startswith("https://"):
        problems.add(where, "download must be an https:// URL (a GitHub release asset works well)")
    if not HEX64.match(str(data.get("sha256", ""))):
        problems.add(where, "sha256 is required: 64 lowercase hex characters of the zip")
    size = data.get("size_bytes")
    if not isinstance(size, int) or not 0 < size <= MAX_DOWNLOAD_BYTES:
        problems.add(where, f"size_bytes must be from 1 to {MAX_DOWNLOAD_BYTES}")
    for key in ("capabilities", "tags"):
        items = data.get(key, [])
        if not isinstance(items, list) or not all(isinstance(i, str) for i in items):
            problems.add(where, f"{key} must be a list of text")
    if len(data.get("tags", [])) > 8:
        problems.add(where, "tags: 8 at most")


def check_download(path: Path, data: dict, publishers: dict, problems: Problems) -> None:
    where = rel(path)
    try:
        with urllib.request.urlopen(data["download"], timeout=60) as response:
            payload = response.read(MAX_DOWNLOAD_BYTES + 1)
    except Exception as e:  # noqa: BLE001, any network failure is reported the same way
        problems.add(where, f"could not download {data['download']} ({e})")
        return
    if len(payload) > MAX_DOWNLOAD_BYTES:
        problems.add(where, "download is larger than the registry allows")
        return
    if len(payload) != data.get("size_bytes"):
        problems.add(where, f"size_bytes is {data.get('size_bytes')}, the zip is {len(payload)}")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != data.get("sha256"):
        problems.add(where, f"sha256 does not match the zip (it is {digest})")
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload))
        manifest = json.loads(archive.read(MANIFEST))
    except (zipfile.BadZipFile, KeyError, ValueError) as e:
        problems.add(where, f"the zip has no readable {MANIFEST} at its root ({e})")
        return
    publisher, name = path.parts[-3], path.parts[-2]
    if manifest.get("name") != name:
        problems.add(where, f"the zip's manifest names the package {manifest.get('name')}")
    if manifest.get("version") != data.get("version"):
        problems.add(where, f"the zip's manifest is version {manifest.get('version')}")
    if manifest.get("licence") != data.get("licence"):
        problems.add(where, "licence differs from the zip's manifest")
    if sorted(manifest.get("capabilities", [])) != sorted(data.get("capabilities", [])):
        problems.add(where, "capabilities differ from the zip's manifest")
    keys = publishers.get(publisher, {}).get("keys", [])
    signer = manifest.get("publisher")
    if not signer or not manifest.get("signature"):
        problems.add(where, "the package must be signed: glimt pkg publish <folder> --key <key file>")
    elif signer not in keys:
        problems.add(where, f"signed with key {signer[:16]}, not one registered for {publisher}")


def listing_files() -> list[Path]:
    return sorted((ROOT / "packages").glob("*/*/*.json"))


def changed_listings(base: str) -> list[Path]:
    out = subprocess.run(
        ["git", "diff", "--name-status", f"{base}...HEAD", "--", "packages", "publishers"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    added: list[Path] = []
    problems = []
    for line in out.splitlines():
        status, *paths = line.split("\t")
        target = paths[-1]
        if target.startswith("packages/") and status.startswith("A"):
            added.append(ROOT / target)
        elif target.startswith("packages/"):
            problems.append(f"{target}: published versions never change; add a new version file")
        elif status.startswith(("M", "D")) and target.startswith("publishers/"):
            problems.append(f"{target}: key changes are reviewed by a maintainer (label: key-change)")
    for p in problems:
        print(f"note: {p}")
    if any("never change" in p for p in problems):
        sys.exit(1)
    return added


def check(paths: list[Path] | None, download: bool) -> int:
    problems = Problems()
    publishers = load_publishers(problems)
    every = listing_files()
    for path in every:
        data = load_json(path, problems)
        if data is not None:
            check_listing(path, data, publishers, problems)
    for path in paths if paths is not None else (every if download else []):
        data = load_json(path, problems)
        if data is not None and not problems.lines:
            check_download(path, data, publishers, problems)
    return problems.report()


def index(out: Path) -> int:
    problems = Problems()
    publishers = load_publishers(problems)
    rows = []
    for path in listing_files():
        data = load_json(path, problems)
        if data is None:
            continue
        check_listing(path, data, publishers, problems)
        publisher = publishers.get(path.parts[-3], {})
        row = {key: data[key] for key in sorted(LISTING_KEYS) if key in data}
        tags = list(row.get("tags", []))
        if publisher.get("official") and "official" not in tags:
            tags.insert(0, "official")
        row["tags"] = tags
        rows.append(row)
    if problems.lines:
        return problems.report()
    rows.sort(key=lambda r: (r["id"], version_key(r["version"])))
    document = {"glimt_registry": FORMAT, "name": "Glimt Registry", "packages": rows}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    write_page(out.parent, rows)
    print(f"wrote {out} with {len(rows)} listing(s), and index.html")
    return 0


def newest_per_package(rows: list[dict]) -> list[dict]:
    newest: dict[str, dict] = {}
    for row in rows:
        kept = newest.get(row["id"])
        if kept is None or version_key(row["version"]) > version_key(kept["version"]):
            newest[row["id"]] = row
    official_first = lambda r: ("official" not in r.get("tags", []), r["id"])
    return sorted(newest.values(), key=official_first)


def package_row(row: dict) -> str:
    e = html.escape
    publisher, name = row["id"].split("/", 1)
    badge = '<span class="badge">Official</span>' if "official" in row.get("tags", []) else ""
    kind = KIND_LABELS.get(row.get("kind", "assets"), "Assets")
    meta = f"{kind} by {publisher}"
    if row.get("description"):
        meta += f". {row['description']}"
    search = " ".join([row["id"], row.get("description", ""), kind, *row.get("tags", [])]).lower()
    return (
        f'<div class="row" data-s="{e(search)}">'
        f'<div class="name">{e(name)}{badge}</div>'
        f'<div class="version">{e(row["version"])}</div>'
        f'<div class="meta" title="{e(meta)}">{e(meta)}</div>'
        f'<div class="id">{e(row["id"])}</div></div>'
    )


def write_page(folder: Path, rows: list[dict]) -> None:
    packages = newest_per_package(rows)
    if packages:
        count = f"{len(packages)} package" + ("" if len(packages) == 1 else "s")
        body = (
            '<div class="bar"><span class="count" id="n">' + count + "</span>"
            '<input id="q" type="search" placeholder="Search packages" aria-label="Search packages"></div>'
            '<div class="list">' + "".join(package_row(r) for r in packages) + "</div>"
        )
        script = FILTER_SCRIPT
    else:
        body = (
            '<div class="bar"><span class="count">0 packages</span></div>'
            '<div class="list"><p class="empty">Nothing published yet. '
            '<a href="https://github.com/laiiioo/glimt-registry/blob/main/CONTRIBUTING.md">'
            "Publish the first package</a>.</p></div>"
        )
        script = ""
    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    page = (SITE / "page.html").read_text(encoding="utf-8")
    page = page.replace("{{BODY}}", body).replace("{{SCRIPT}}", script).replace("{{UPDATED}}", updated)
    (folder / "index.html").write_text(page, encoding="utf-8")
    shutil.copy(SITE / "favicon.svg", folder / "favicon.svg")
    shutil.copytree(SITE / "fonts", folder / "fonts", dirs_exist_ok=True)


def main(argv: list[str]) -> int:
    if len(argv) >= 1 and argv[0] == "check":
        return check(None, "--download" in argv)
    if len(argv) == 2 and argv[0] == "changed":
        return check(changed_listings(argv[1]), True)
    if len(argv) == 2 and argv[0] == "index":
        return index(Path(argv[1]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
