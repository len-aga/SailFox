#!/usr/bin/env python3
"""Apply the Sailfish context-menu copy fix to a packaged browser omnijar."""
import argparse
from pathlib import Path


def fix_context_copy(archive, brand=None):
    import zipfile
    resource = "chrome/browser/content/browser/browser-context.js"
    marker = '    contextMenuPopup.addEventListener("popuphiding",'
    handler = """    let restoreCopyCommand;
    contextMenuPopup.addEventListener("popupshowing", event => {
      if (event.target !== contextMenuPopup) {
        return;
      }
      restoreCopyCommand?.();
      restoreCopyCommand = null;
      const copy = document.getElementById("context-copy");
      if (!copy || !gContextMenu?.isContentSelected || gContextMenu.onEditable ||
          gContextMenu.onTextInput || !gContextMenu.selectionInfo.fullText ||
          gContextMenu.selectionInfo.fullText.length >= 16384) {
        return;
      }
      const text = gContextMenu.selectionInfo.fullText;
      const command = copy.getAttribute("command");
      copy.removeAttribute("command");
      const copySelection = () => {
        Cc["@mozilla.org/widget/clipboardhelper;1"]
          .getService(Ci.nsIClipboardHelper).copyString(text);
      };
      copy.addEventListener("command", copySelection);
      // XUL hides the popup before dispatching its menu command.
      // Keep the command attached until the next context menu opens.
      restoreCopyCommand = () => {
        copy.removeEventListener("command", copySelection);
        if (command) {
          copy.setAttribute("command", command);
        }
      };
    });
"""
    prefs_script = "chrome/browser/content/browser/preferences/preferences.js"
    switcher = "chrome/browser/content/browser/urlbar/SearchModeSwitcher.mjs"
    anchor = b"      panel.appendChild(this.#panelList);"
    start = b'      let panel = document.createXULElement("panel");'
    login_css = {"chrome/browser/content/browser/aboutlogins/components/" + name: name
                 for name in ("login-item.css", "login-message-popup.css", "login-list.css")}
    about_css = "chrome/browser/content/browser/aboutDialog.css"
    root = Path(__file__).resolve().parent
    temporary = archive.with_suffix(".tmp")
    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(temporary, "w") as target:
        for entry in source.infolist():
            data = source.read(entry)
            if brand == "SailFox" and entry.filename == prefs_script:
                data += b"\n" + (root / "ui/rotation.inc.js").read_bytes()
            if brand == "SailFox" and entry.filename == switcher:
                if data.count(anchor) != 1 or data.count(start) != 1:
                    raise ValueError("Unexpected search switcher")
                a = data.index(start)
                b = data.index(anchor, a) + len(anchor)
                data = data[:a] + (root / "ui/sailfox-search-switcher.inc.js").read_bytes() + data[b:]
            if entry.filename == resource:
                text = data.decode()
                if text.count(marker) != 1:
                    raise ValueError("Unsupported Firefox context menu")
                data = text.replace(marker, handler + marker).encode()
            if brand and entry.filename == "localization/en-US/branding/brand.ftl":
                keys = {"-brand-shorter-name", "-brand-short-name", "-brand-shortcut-name",
                        "-brand-full-name", "-brand-product-name", "-vendor-short-name"}
                lines = data.decode().splitlines(keepends=True)
                data = "".join(
                    f"{line.partition(' = ')[0]} = {brand}\n"
                    if line.partition(" = ")[0] in keys else line
                    for line in lines
                ).encode()
            if brand == "SailFox" and entry.filename in login_css:
                data += b"\n" + (root / "ui" / login_css[entry.filename]).read_bytes()
            if brand == "SailFox" and entry.filename == about_css:
                data += b"\n" + (root / "ui/sailfox-about.css").read_bytes()
            target.writestr(entry, data)
        if brand == "SailFox":
            if not {switcher, prefs_script, about_css, *login_css}.issubset(source.namelist()):
                raise ValueError("Missing Firefox browser resources")
            target.write(root / "sailfox-boat-fox-large.png",
                         "chrome/browser/content/browser/sailfox-about-logo.png")
        if resource not in source.namelist():
            raise ValueError("Missing Firefox context menu")
    temporary.replace(archive)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    fix_context_copy(parser.parse_args().archive)


def add_focus_actor(archive):
    import zipfile
    registry = "moz-src/browser/components/DesktopActorRegistry.sys.mjs"
    actor = "actors/SailFoxFocusChild.sys.mjs"
    marker = b"  BrowserTab: {"
    registration = b'''  SailFoxToolbar: {
    parent: { esModuleURI: "resource://gre/actors/SailFoxToolbarParent.sys.mjs" },
    child: {
      esModuleURI: "resource://gre/actors/SailFoxToolbarChild.sys.mjs",
      events: {
        scroll: { capture: true, mozSystemGroup: true },
        pagehide: { capture: true, createActor: false },
      },
    },
    messageManagerGroups: ["browsers"],
    safeForUntrustedWebProcess: true,
  },

  SailFoxFocus: {
    child: {
      esModuleURI: "resource://gre/actors/SailFoxFocusChild.sys.mjs",
      events: {
        focusin: { capture: true, mozSystemGroup: true },
        pointerup: { capture: true, mozSystemGroup: true, createActor: false },
        focusout: { capture: true, mozSystemGroup: true, createActor: false },
        pagehide: { capture: true, createActor: false },
      },
    },
    allFrames: true,
    messageManagerGroups: ["browsers"],
    safeForUntrustedWebProcess: true,
  },

'''
    temporary = archive.with_suffix(".tmp")
    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(temporary, "w") as target:
        if actor in source.namelist() or source.read(registry).count(marker) != 1:
            raise ValueError("Unexpected Firefox desktop actor registry")
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == registry:
                data = data.replace(marker, registration + marker)
            target.writestr(entry, data)
        for name in (actor, "actors/SailFoxToolbarChild.sys.mjs", "actors/SailFoxToolbarParent.sys.mjs"):
            target.write(Path(__file__).parent / "ui" / Path(name).name, name)
    temporary.replace(archive)
