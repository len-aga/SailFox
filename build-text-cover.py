#!/usr/bin/env python3
"""Build the Sailfish cover with the prepared ARM64 cross toolchain."""
import argparse
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cache = Path.home() / ".cache/firefox-sailfish"
    tools = cache / "keyboard-build-tools"
    sdk = cache / "keyboard-build-sysroot"
    libs = cache / "host-test-sysroot/usr/lib/aarch64-linux-gnu"
    includes = ("gtk-3.0", "glib-2.0", "pango-1.0", "cairo", "gdk-pixbuf-2.0",
                "harfbuzz", "atk-1.0", "aarch64-linux-gnu")
    command = [
        str(tools / "usr/bin/aarch64-linux-gnu-gcc-14"),
        f"--sysroot={sdk}", f"-B{tools / 'usr/bin'}/",
        *(f"-I{sdk / 'usr/include' / name}" for name in includes),
        f"-I{sdk / 'usr/lib/aarch64-linux-gnu/glib-2.0/include'}",
        "-shared", "-nostdlib", "-fPIC", "-O2",
        str(Path(__file__).with_name("native") / "text-cover.c"),
        *(str(libs / name) for name in (
            "libgtk-3.so.0", "libgdk-3.so.0", "libglib-2.0.so.0", "libgobject-2.0.so.0",
            "libcairo.so.2", "libwayland-client.so.0", "libdl.so.2", "libc.so.6")),
        "-o", str(args.output),
    ]
    env = dict(os.environ, LD_LIBRARY_PATH=str(tools / "usr/lib/x86_64-linux-gnu"))
    subprocess.run(command, env=env, check=True)


if __name__ == "__main__":
    main()
