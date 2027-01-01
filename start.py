#!/usr/bin/python3
"""Start SailFox with its private runtime and browser profile."""
import os
from pathlib import Path
import sys

import launch
import mobile_profile

root = Path(__file__).resolve().parent
data = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
profile = data / "harbour-sailfox" / "profile"
for directory in (profile.parent, profile):
    if directory.is_symlink():
        raise SystemExit("SailFox profile paths must not be symbolic links.")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)

mobile_profile.prepare(profile)
gpu = (root / "egl/libEGL.so").is_file() and (profile.parent / "enable-gpu").is_file()
settings = profile / "user.js"
overrides = '''
user_pref("layout.css.devPixelsPerPx", "3.0");
user_pref("dom.w3c_touch_events.enabled", 1);
user_pref("browser.tabs.loadInBackground", false);
user_pref("browser.startup.page", 3);
user_pref("browser.sessionstore.resume_from_crash", true);
'''
overrides += ('user_pref("gfx.webrender.all", true);\nuser_pref("gfx.webrender.software", false);\n'
              if gpu else 'user_pref("gfx.webrender.all", false);\nuser_pref("gfx.webrender.software", true);\n')
# Full swaps on libhybris need freshly drawn buffers (Xperia scroll test B).
if gpu:
    overrides += """
user_pref("gfx.webrender.max-partial-present-rects", 0);
user_pref("gfx.webrender.allow-partial-present-buffer-age", false);
"""
mobile_profile.write_private(settings, mobile_profile.managed(
    mobile_profile.read_private(settings), mobile_profile.PREFS + overrides, prepend=False))

env = launch.environment(root)
env["SAILFOX_BROWSER_PID"] = str(os.getpid())
if gpu:
    env["EGL_PLATFORM"] = "wayland"
    env["LD_LIBRARY_PATH"] = str(root / "egl") + ":" + env["LD_LIBRARY_PATH"]
cover = root / "text-cover.so"
if cover.is_file():
    env["LD_PRELOAD"] = " ".join(filter(None, (str(cover), env.get("LD_PRELOAD"))))
keyboard = root / "keyboard"
env["LD_LIBRARY_PATH"] = str(keyboard / "usr/lib/aarch64-linux-gnu") + ":" + env["LD_LIBRARY_PATH"]
env.update({
    # Keep Gecko and GTK window identity aligned with the installed desktop file.
    "MOZ_APP_REMOTINGNAME": "harbour-sailfox",
    "GDK_SCALE": "2",
    "GDK_DPI_SCALE": "1",
    "GTK_IM_MODULE": "Maliit",
    "GTK_IM_MODULE_FILE": str(keyboard / "immodules.cache"),
    "MALIIT_DEBUG": "0",
    "FIREFOX_MALIIT_STATUS": str(profile / "sailfish-keyboard-status.json"),
    "SAILFISH_TOUCH_SELECT_FIRST": "1",
})
command = launch.launch_arguments(root, profile, sys.argv[1] if len(sys.argv) > 1 else None)
# Local RPMs can change both omnijars without changing Gecko's build ID.
mobile_profile.refresh_resources(profile, root, env)
# Lipstick matches running window processes against the desktop Exec command.
# Keep the real executable path for Gecko, with the launcher path as argv[0].
os.execve(command[0], ["/usr/bin/harbour-sailfox", *command[1:]], env)
