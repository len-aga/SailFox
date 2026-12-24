# SailFox

Experimenteller Browser-Port auf Firefox-Basis für Sailfish OS auf ARM64. Die Patches passen Gecko an die direkte Wayland-Verbindung mit dem Sailfish-Compositor an. Sie umfassen Touch-Eingabe, Tastatur, Kontextmenüs und Zwischenablage.

## Stand

Dieses Repository enthält die Quellcode-Patches und die Build-Konfiguration. Der bisherige Jolla-Testbuild verwendet zusätzliche lokale Laufzeitpakete. Ein eigenständig installierbares SailFox-RPM mit eigenem Branding ist in Vorbereitung.

## Quellcode vorbereiten

Die Patchserie basiert auf [Firefox 162.0.2](https://archive.mozilla.org/pub/firefox/releases/162.0.2/source/firefox-162.0.2.source.tar.xz). SHA-256 des Quellarchivs:

```
179f6e2001555ac363f766f7cd1d846799e134b45f27edf870491ad776fd33e9
```

Entpacke das Archiv und wende die Patches in der angegebenen Reihenfolge an:

```sh
./apply-patches.sh /pfad/zum/firefox-quellcode
```

`mozconfig` enthält die ARM64-Buildoptionen des Testbuilds. Für einen Build sind zusätzlich die Firefox-Buildwerkzeuge und eine passende ARM64-Cross-Compile-Umgebung nötig.
Für den Kopierbefehl im Kontextmenü wendet der Testbuild zusätzlich `python3 patch-browser-resources.py /pfad/zu/browser/omni.ja` an.

## Lizenzen

Für die Gecko-Dateien und Änderungen daran gilt die jeweilige Upstream-Lizenz, überwiegend [MPL 2.0](https://www.mozilla.org/MPL/2.0/). Die Integrationsskripte stehen unter der [MIT-Lizenz](LICENSE.integration). SailFox ist ein unabhängiges Projekt.
