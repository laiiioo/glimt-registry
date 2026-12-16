# Hello World plugin

The smallest Glimt editor plugin, and a starting point for your own. It has two commands:
**Say hello** writes a greeting to the Console, and **Show a tip in Problems** adds an info row.

## Build

```sh
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/hello_world.wasm package/
```

`package/` is what gets published: `glimt-package.json`, `glimt-plugin.json` and the module.
[plugin-api.md](https://github.com/laiiioo/glimt/blob/main/docs/plugin-api.md) describes the host
functions and limits.

## Publish your own

Copy this folder, rename the package, change the commands, then follow
[CONTRIBUTING.md](../../CONTRIBUTING.md).
