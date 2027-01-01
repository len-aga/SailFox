#!/bin/bash
set -eu
cache=$HOME/.cache/firefox-sailfish
tools=$cache/keyboard-build-tools
export LD_LIBRARY_PATH=$tools/usr/lib/x86_64-linux-gnu
cc=("$tools/usr/bin/aarch64-linux-gnu-gcc-14" --sysroot="$cache/keyboard-build-sysroot" -B"$tools/usr/bin/" -shared -nostdlib -fPIC -mno-outline-atomics -O2)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Link-only soname stub. The device provides the real EGL implementation.
echo 'void eglSwapBuffers(void) {}' | "${cc[@]}" -Wl,-soname,libEGL.so.1 -x c - -o "$tmp/libEGL.so.1"
"${cc[@]}" "$(dirname "$0")/native/egl-present.c" "$tmp/libEGL.so.1" -o "$1"
