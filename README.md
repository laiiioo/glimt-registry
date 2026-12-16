# Glimt Registry

The package index behind the Marketplace in [Glimt](https://github.com/laiiioo/glimt): assets,
plugins, shaders, templates and behaviours anyone can install into a Glimt project.

The Hub reads the index from **https://laiiioo.github.io/glimt-registry/index.json** (Settings >
Package registry can point a studio at its own). The command line reads it too:

```
glimt pkg search official forest
glimt pkg install official northpine/forest-pack
```

## How it works

- This repository holds one small listing file per published version:
  `packages/<publisher>/<name>/<version>.json`. The package itself (a signed zip) is hosted by its
  author, usually as a GitHub release asset, and pinned here by its SHA-256 and size.
- Publishers are registered once in `publishers/<id>.json` with their Ed25519 public key. Every
  version must be signed with a registered key, so nobody can publish under another name.
- Installing copies the package into the project. Games keep building offline, and a package can
  be switched off per project at any time.
- On every pull request a check validates the listing, downloads the zip and compares its hash,
  size, manifest and signing key. A maintainer merges, and the index is rebuilt and published to
  GitHub Pages.
- Published versions never change. A fix is a new version.
- Packages from the `glimt` publisher are made by the Glimt project and shown as Official.

## Publishing a package

See [CONTRIBUTING.md](CONTRIBUTING.md). In short: open the Hub's Marketplace, choose **Publish**,
build the signed zip, upload it, and press **Open pull request on GitHub**.
