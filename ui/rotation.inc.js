
// Sailfish's compositor owns rotation for all XDG clients.
document.addEventListener("paneshown", async () => {
  const header = document.querySelector('setting-pane[data-category="paneAppearance"] moz-page-header');
  if (!header || !header.getClientRects().length || document.getElementById("sailfox-rotation")) return;
  const de = Services.locale.appLocaleAsBCP47.startsWith("de");
  const box = document.createElementNS("http://www.w3.org/1999/xhtml", "div");
  box.id = "sailfox-rotation";
  const toggle = document.createElementNS(box.namespaceURI, "moz-toggle");
  toggle.setAttribute("label", de ? "Automatische Drehung" : "Auto-rotate XDG windows");
  toggle.setAttribute("description", de
    ? "Gilt für alle XDG-Apps unter Sailfish OS. Die Systemsperre für die Ausrichtung bleibt wirksam."
    : "Applies to all XDG apps on Sailfish OS. The system orientation lock still applies.");
  const status = document.createElementNS(box.namespaceURI, "div");
  status.setAttribute("role", "status");
  box.append(toggle, status);
  header.after(box);

  const key = "/desktop/lipstick-jolla-home/xdg_window_rotation";
  async function run(args) {
    const { Subprocess } = ChromeUtils.importESModule("resource://gre/modules/Subprocess.sys.mjs");
    const proc = await Subprocess.call({
      command: "/usr/bin/dconf", arguments: args,
      environmentAppend: true,
      environment: { LD_PRELOAD: null, LD_LIBRARY_PATH: null, GSETTINGS_SCHEMA_DIR: null },
    });
    const text = await proc.stdout.readString();
    if ((await proc.wait()).exitCode !== 0) throw new Error("dconf failed");
    return text.trim();
  }
  let current;
  async function sync(write) {
    toggle.disabled = true;
    try {
      if (write) await run(["write", key, String(toggle.pressed)]);
      const value = await run(["read", key]);
      if (!["true", "false", ""].includes(value) || (write && value !== String(toggle.pressed))) {
        throw new Error("Invalid rotation setting");
      }
      current = value === "true";
      status.textContent = "";
    } catch {
      status.textContent = de ? "Dreheinstellung nicht verfügbar." : "Rotation setting unavailable.";
    } finally {
      toggle.pressed = current === true;
      toggle.disabled = current === undefined;
    }
  }
  toggle.addEventListener("toggle", event => {
    if (!toggle.disabled && toggle.pressed !== current) sync(true);
  });
  await sync(false);
});
