# Publishing to the Glimt Registry

You need a GitHub account and Glimt. No other sign-up, and nothing to install.

## 1. Make the package

A package is a folder with a `glimt-package.json`:

```json
{
  "name": "forest-pack",
  "version": "1.0.0",
  "description": "Pines, rocks and ground cover with biome presets.",
  "licence": "MIT",
  "capabilities": ["assets"]
}
```

- `name`: lowercase letters, digits and dashes. It never changes once published.
- `version`: semantic version. Every release needs a new one.
- `licence`: MIT, Apache-2.0, MIT OR Apache-2.0, CC0-1.0 or CC-BY-4.0.
- `capabilities`: everything the package does: `assets`, `game-code` (Rust built into the game),
  `editor-extension` (editor tools, run sandboxed) and `network`. Installs show these to people,
  and updates that add one ask again, so list them honestly.

## 2. Build, sign and submit

**In the Hub:** Marketplace > Publish. Pick the folder, create a key the first time (keep the key
file secret and backed up), choose your publisher id and the kind, then **Build signed zip**.
Upload the zip to a release in your own GitHub repository, paste its link, and press **Open pull
request on GitHub**. GitHub opens with the listing filled in; commit it and the pull request opens
(GitHub makes a fork for you if needed).

**From a terminal:**

```
glimt pkg keygen ~/.glimt/publisher.key
glimt pkg submit my-package --key ~/.glimt/publisher.key --publisher you --kind assets
# upload dist/my-package-1.0.0.zip, then:
glimt pkg submit my-package --key ~/.glimt/publisher.key --publisher you --kind assets \
  --download https://github.com/you/my-package/releases/download/v1.0.0/my-package-1.0.0.zip
```

The last command prints the pull request link.

## 3. First time: register your publisher id

Your first submission also adds `publishers/<id>.json` with your public key. The Hub's **Register
my publisher key** button, or the second link `glimt pkg submit` prints, fills it in. Ids are first
come, first served. `glimt` is reserved for packages made by the Glimt project.

## What the check looks at

- The listing is well formed and sits at `packages/<publisher>/<name>/<version>.json`.
- The zip downloads over https, matches `sha256` and `size_bytes` (256 MB at most), has
  `glimt-package.json` at its root with the same name, version, licence and capabilities, and is
  signed with a key registered for the publisher.
- No existing version file is changed.

A maintainer then reviews that the description and capabilities are truthful and merges. Key
changes (a lost or rotated key) are done in a pull request that edits `publishers/<id>.json`, and
are reviewed by hand.
