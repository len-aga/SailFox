# SailFox

SailFox is an experimental browser port based on Firefox for ARM64 devices running Sailfish OS. The patches adapt Gecko to run directly on the Sailfish Wayland compositor and cover touch input, the on-screen keyboard, context menus, and the clipboard.

## Install the ARM64 technical preview

Close SailFox before upgrading. Release 16 keeps your existing SailFox profile. Download the RPM and its SHA-256 checksum from [GitHub Releases](https://github.com/len-aga/SailFox/releases). Open the downloaded RPM on your Sailfish OS device. On a device with Developer Mode enabled, you can also install it from the terminal:

```sh
sha256sum -c SHA256SUMS
devel-su rpm -Uvh harbour-sailfox-0.1.0-16.aarch64.rpm
```

Open **SailFox** from the app grid. The RPM includes a private GTK and Maliit runtime and uses its own browser profile. Development builds were tested on the Jolla Phone 2026 and Sony Xperia 10 III. The app runs outside Sailjail. When the password prompt remains open after tapping **Save**, wait a moment and tap **Save** again.

## Mobile controls in release 16

In **Settings → Appearance**, turn on **Auto-rotate XDG windows** to allow rotation. This changes a Sailfish OS setting for all XDG apps in your user account. The system orientation lock still applies. If the window stays upright, turn the phone upright and then sideways again.

In landscape, scroll down a page to hide the toolbar and scroll up to bring it back. In portrait, the address bar and buttons use two compact rows. Settings, extensions and passwords have layouts for smaller screens.

Software rendering remains the default. GPU acceleration is experimental and may cause flicker or crashes. See [EGL testing and opt-in instructions](EGL-TEST.md).

## App switcher and session restore

The Sailfish OS app switcher shows a static SailFox card with the logo. SailFox restores the previous session when opened from the app grid.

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

## Build a local test RPM

Run the packager with a local ARM64 archive from `mach package` and the prepared GTK and Maliit runtime directories from the Sailfish build environment:

```sh
python3 build-keyboard.py
python3 package.py /path/to/firefox.tar.xz /path/to/gtk-runtime \
  ~/.cache/firefox-sailfish/sailfox-keyboard-runtime \
  --browser-bin /path/to/objdir/dist/bin/firefox --gfxtest /path/to/objdir/dist/bin/gfxtest
```

The keyboard build expects the pinned source archive, keyboard-runtime, keyboard-build-tools, keyboard-build-sysroot and host-test-sysroot under ~/.cache/firefox-sailfish/. The packager applies the mobile UI changes to both Firefox resource archives. The package is written to `dist/`. The dependency lock files document the inputs used by the test environment.

## Licenses

Gecko source files and modifications retain their respective upstream licenses, primarily the [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/). The integration scripts are under the [MIT License](LICENSE.integration). SailFox is an independent project.


The [Gecko license notices](LICENSE.gecko) are included here. The exact Debian package versions and corresponding source package names are recorded in [runtime-lock.json](runtime-lock.json) and [keyboard-lock.json](keyboard-lock.json). Debian sources are available through [Debian Sources](https://sources.debian.org/) and [Debian Snapshot](https://snapshot.debian.org/). The RPM includes the Maliit GTK input module source and local patches under `keyboard/usr/share/doc/maliit-inputcontext-gtk3/`.
