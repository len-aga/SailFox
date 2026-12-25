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
    about_css = "chrome/browser/content/browser/aboutDialog.css"
    root = Path(__file__).resolve().parent
    temporary = archive.with_suffix(".tmp")
    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(temporary, "w") as target:
        for entry in source.infolist():
            data = source.read(entry)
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
            if brand == "SailFox" and entry.filename == about_css:
                data += b"\n" + (root / "ui/sailfox-about.css").read_bytes()
            target.writestr(entry, data)
        if brand == "SailFox":
            if about_css not in source.namelist():
                raise ValueError("Missing Firefox About dialog stylesheet")
            target.write(root / "sailfox-boat-fox-large.png",
                         "chrome/browser/content/browser/sailfox-about-logo.png")
        if resource not in source.namelist():
            raise ValueError("Missing Firefox context menu")
    temporary.replace(archive)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    fix_context_copy(parser.parse_args().archive)
