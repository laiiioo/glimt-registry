# Glimt Registry

[![Publish index](https://github.com/laiiioo/glimt-registry/actions/workflows/publish.yml/badge.svg)](https://github.com/laiiioo/glimt-registry/actions/workflows/publish.yml)

The official package registry for [Glimt](https://github.com/laiiioo/glimt). It lists assets,
plugins, shaders, templates and behaviours that install into any Glimt project.

**Browse:** [laiiioo.github.io/glimt-registry](https://laiiioo.github.io/glimt-registry/) · **Index:** `https://laiiioo.github.io/glimt-registry/index.json`

## Installing packages

Open **Marketplace** in Glimt Hub, or use the command line:

```sh
glimt pkg search official forest
glimt pkg install official northpine/forest-pack
```

Installed packages are copied into the project, so games build offline. Each package can be
switched off per project.

## Publishing a package

Open **Marketplace > Publish** in Glimt Hub, or run `glimt pkg submit`. Both build a signed zip
and open a pull request here with the listing filled in. See [CONTRIBUTING.md](CONTRIBUTING.md).

## How it works

| Path | Contents |
| --- | --- |
| `packages/<publisher>/<name>/<version>.json` | One listing per published version |
| `publishers/<id>.json` | A publisher's name and Ed25519 public keys |
| `tools/registry.py` | Validation, index and landing page build |
| `site-src/` | Landing page template, fonts and icon |

- Packages are hosted by their authors and pinned here by SHA-256 and size.
- Every version must be signed with a key registered for its publisher.
- Each pull request is checked automatically, then reviewed and merged by a maintainer.
- Published versions never change; fixes ship as new versions.
- Packages from the `glimt` publisher are made by the Glimt project and marked Official.

## Reporting a package

Open an [issue](https://github.com/laiiioo/glimt-registry/issues) naming the package and the
problem. Packages that misstate what they do are removed.

## License

The registry's tools and metadata are [MIT](LICENSE). Each package carries its own licence.
