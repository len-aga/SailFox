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
settings = profile / "user.js"
overrides = '''
user_pref("layout.css.devPixelsPerPx", "3.0");
user_pref("dom.w3c_touch_events.enabled", 1);
user_pref("browser.tabs.loadInBackground", false);
'''
mobile_profile.write_private(settings, mobile_profile.managed(
    mobile_profile.read_private(settings), mobile_profile.PREFS + overrides, prepend=False))

env = launch.environment(root)
keyboard = root / "keyboard"
env["LD_LIBRARY_PATH"] = str(keyboard / "usr/lib/aarch64-linux-gnu") + ":" + env["LD_LIBRARY_PATH"]
env.update({
    "GDK_SCALE": "2",
    "GDK_DPI_SCALE": "1",
    "GTK_IM_MODULE": "Maliit",
    "GTK_IM_MODULE_FILE": str(keyboard / "immodules.cache"),
    "MALIIT_DEBUG": "0",
    "FIREFOX_MALIIT_STATUS": str(profile / "sailfish-keyboard-status.json"),
    "SAILFISH_TOUCH_SELECT_FIRST": "1",
})
command = launch.launch_arguments(root, profile, sys.argv[1] if len(sys.argv) > 1 else "about:blank")
os.execve(command[0], command, env)
