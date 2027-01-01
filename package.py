#!/usr/bin/env python3
"""Package a local ARM64 Gecko build and prepared Sailfish runtimes."""
import argparse
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
NAME = "harbour-sailfox"
PREFIX = Path("/usr/share") / NAME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("browser_archive", type=Path)
    parser.add_argument("gtk_runtime", type=Path)
    parser.add_argument("keyboard_runtime", type=Path)
    parser.add_argument("--gfxtest", type=Path, help="Override the probe for incremental ARM64 builds")
    parser.add_argument("--browser-bin", type=Path, help="Override the launcher for incremental ARM64 builds")
    args = parser.parse_args()
    toolchain = Path.home() / ".cache/sailupp-plus/rpm-tools"
    rpm = shutil.which("rpmbuild")
    env = os.environ.copy()
    if rpm is None:
        rpm = str(toolchain / "usr/bin/rpmbuild")
        env["RPM_CONFIGDIR"] = str(toolchain / "usr/lib/rpm")
        env["LD_LIBRARY_PATH"] = str(toolchain / "usr/lib/x86_64-linux-gnu")

    with tempfile.TemporaryDirectory(prefix="sailfox-rpm-") as directory:
        top = Path(directory)
        payload = top / "payload"
        base = payload / PREFIX.relative_to("/")
        base.mkdir(parents=True)
        with tarfile.open(args.browser_archive) as source:
            source.extractall(base, filter="data")
        browser = base / "firefox"
        if args.browser_bin:
            # Replace both aliases, even if the archive uses hard links.
            for name in ("firefox", "firefox-bin"):
                (browser / name).unlink(missing_ok=True)
                shutil.copy2(args.browser_bin, browser / name)
        with (browser / "firefox").open("rb") as stream:
            header = stream.read(20)
        if header[:6] != b"\x7fELF\x02\x01" or int.from_bytes(header[18:20], "little") != 183:
            raise ValueError("An ARM64 browser archive is required")
        if args.gfxtest:
            shutil.copy2(args.gfxtest, browser / "gfxtest")
        patch = runpy.run_path(str(ROOT / "patch-browser-resources.py"))
        patch["fix_context_copy"](browser / "browser/omni.ja", brand="SailFox")
        patch["add_focus_actor"](browser / "omni.ja")
        import hashlib
        digest = hashlib.sha256()
        for archive in (browser / "omni.ja", browser / "browser/omni.ja"):
            with archive.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
        (base / "resource-id").write_text(digest.hexdigest())

        shutil.copytree(args.gtk_runtime, base / "runtime", symlinks=True)
        shutil.copytree(args.keyboard_runtime, base / "keyboard", symlinks=True)
        for directory, cache, old_prefix in (
            ("runtime", "loaders.cache", "/usr/share/harbour-firefox-native/runtime"),
            ("keyboard", "immodules.cache", "/usr/share/harbour-firefox-wayland-bridge/keyboard"),
        ):
            cache_path = base / directory / cache
            content = cache_path.read_text()
            if old_prefix not in content:
                raise ValueError(f"Unexpected module paths in {cache_path.name}")
            cache_path.write_text(content.replace(old_prefix, str(PREFIX / directory)))

        for name in ("start.py", "launch.py", "mobile_profile.py", "crash_find.py",
                     "crash_summary.py", "LICENSE.integration", "runtime-lock.json",
                     "keyboard-lock.json", "keyboard-build-lock.json"):
            shutil.copy2(ROOT / name, base)
        shutil.copytree(ROOT / "ui", base / "ui")
        for path in base.rglob("*"):
            if path.is_symlink():
                if not path.resolve(strict=True).is_relative_to(base):
                    raise ValueError(f"Runtime link escapes the package: {path}")
            else:
                executable = path.is_dir() or path.stat().st_mode & 0o111
                path.chmod(0o755 if executable else 0o644)

        subprocess.run(["python3", str(ROOT / "build-text-cover.py"),
                        str(base / "text-cover.so")], check=True)

        (base / "egl").mkdir()
        subprocess.run(["bash", str(ROOT / "build-egl.sh"),
                        str(base / "egl/libEGL.so")], check=True)

        launcher = payload / "usr/bin" / NAME
        launcher.parent.mkdir(parents=True)
        shutil.copy2(ROOT / "sailfox", launcher)
        launcher.chmod(0o755)
        desktop = payload / "usr/share/applications"
        desktop.mkdir()
        (desktop / f"{NAME}.desktop").write_text(f"""[Desktop Entry]
Type=Application
Name=SailFox
Exec=/usr/bin/{NAME} %u
Icon={NAME}-boat-fox
StartupWMClass={NAME}
Terminal=false
Categories=Network;WebBrowser;

[X-Sailjail]
Sandboxing=Disabled
""")
        icons = payload / "usr/share/icons/hicolor/172x172/apps"
        icons.mkdir(parents=True)
        shutil.copy2(ROOT / "sailfox-boat-fox-large.png", icons / f"{NAME}-boat-fox.png")
        spec = top / "sailfox.spec"
        spec.write_text(f"""Name: {NAME}
Version: 0.1.0
Release: 16
Summary: Experimental Sailfish OS browser based on Gecko
License: MPL-2.0 AND MIT AND bundled dependency licenses
ExclusiveArch: aarch64
AutoReqProv: no
Requires: /usr/bin/python3
Requires: /usr/bin/systemd-run
Requires: /usr/bin/dconf
%description
ARM64 browser for Sailfish OS with a private GTK and Maliit runtime.
%install
mkdir -p %{{buildroot}}
cp -a %{{payload}}/. %{{buildroot}}/
%files
/usr/bin/{NAME}
{PREFIX}
/usr/share/applications/{NAME}.desktop
/usr/share/icons/hicolor/172x172/apps/{NAME}-boat-fox.png
""")
        subprocess.run([rpm, "-bb", "--target", "aarch64",
                        "--define", f"_topdir {top}", "--define", f"payload {payload}",
                        "--define", "__os_install_post %{nil}",
                        "--define", "_build_id_links none",
                        "--define", "_binary_payload w3.gzdio", str(spec)],
                       env=env, check=True)
        output = ROOT / "dist"
        output.mkdir(exist_ok=True)
        print(shutil.copy2(next((top / "RPMS").rglob("*.rpm")), output))


if __name__ == "__main__":
    main()
