# Contributing a package

You need a GitHub account and Glimt.

## 1. Prepare the package

A package is a folder with a `glimt-package.json` at its root:

```json
{
  "name": "forest-pack",
  "version": "1.0.0",
  "description": "Pines, rocks and ground cover with biome presets.",
  "licence": "MIT",
  "capabilities": ["assets"]
}
```

| Field | Rule |
| --- | --- |
| `name` | Lowercase letters, digits and dashes. Permanent once published. |
| `version` | Semantic version. Each release needs a new one. |
| `licence` | `MIT`, `Apache-2.0`, `MIT OR Apache-2.0`, `CC0-1.0` or `CC-BY-4.0` |
| `capabilities` | Everything the package does: `assets`, `game-code`, `editor-extension`, `network` |

People see the capabilities before installing, and an update that adds one asks again.

## 2. Build and submit

**Glimt Hub:** open **Marketplace > Publish**.

1. Pick the package folder. Create a publisher key the first time, and keep the key file secret
   and backed up.
2. Choose your publisher id and the kind, then select **Build signed zip**.
3. Upload the zip to a release in your own repository and paste its link.
4. Select **Open pull request on GitHub** and commit the prefilled file.

**Command line:**

```sh
glimt pkg keygen ~/.glimt/publisher.key
glimt pkg submit my-package --key ~/.glimt/publisher.key --publisher you --kind assets
# Upload dist/my-package-1.0.0.zip, then:
glimt pkg submit my-package --key ~/.glimt/publisher.key --publisher you --kind assets \
  --download https://github.com/you/my-package/releases/download/v1.0.0/my-package-1.0.0.zip
```

The last command prints the pull request link.

## 3. Register your publisher id

The first submission also adds `publishers/<id>.json` with your public key. Use **Register my
publisher key** in the Hub, or the second link `glimt pkg submit` prints. Ids are first come,
first served, and `glimt` is reserved.

## Review

Automated checks confirm that:

- the listing is valid and its path matches its id and version,
- the zip downloads over HTTPS and matches `sha256` and `size_bytes` (at most 256 MB),
- the zip's manifest matches the listing's name, version, licence and capabilities,
- the zip is signed with a key registered for the publisher,
- no published version file is changed.

A maintainer then checks that the description and capabilities are accurate, and merges. Key
changes are made by editing `publishers/<id>.json` in a pull request and are reviewed by hand.
