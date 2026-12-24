# SailFox

SailFox is an experimental browser port based on Firefox for ARM64 devices running Sailfish OS. The patches adapt Gecko to run directly on the Sailfish Wayland compositor and cover touch input, the on-screen keyboard, context menus, and the clipboard.

## Project status

This repository contains the source patches and build configuration. The current Jolla test build depends on additional local runtime packages. A standalone SailFox RPM with its own branding is still in development.

## Prepare the source tree

The patches target [Firefox 162.0.2](https://archive.mozilla.org/pub/firefox/releases/162.0.2/source/firefox-162.0.2.source.tar.xz). The SHA-256 checksum of the source archive is:

```
179f6e2001555ac363f766f7cd1d846799e134b45f27edf870491ad776fd33e9
```

Extract the archive, then apply the patches:

```sh
./apply-patches.sh /path/to/firefox-source
```

The `mozconfig` file contains the ARM64 build options used by the test build. Building also requires the Firefox build tools and an ARM64 cross-compilation environment.

To apply the context-menu copy fix to a packaged build, run:

```sh
python3 patch-browser-resources.py /path/to/browser/omni.ja
```

## Licenses

Gecko source files and modifications retain their respective upstream licenses, primarily the [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/). The integration scripts are under the [MIT License](LICENSE.integration). SailFox is an independent project.
