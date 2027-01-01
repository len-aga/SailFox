// MIT. Only the selected tab may change the window's navigation controls.
export class SailFoxToolbarParent extends JSWindowActorParent {
  restore = null;

  receiveMessage({ name }) {
    if (name === "Show") {
      this.restore?.();
      return;
    }
    if (name !== "Hide" || this.restore) return;
    const browser = this.browsingContext.embedderElement;
    const win = browser?.ownerDocument.defaultView;
    if (!win || win.gBrowser?.selectedBrowser !== browser ||
        this.browsingContext.currentWindowGlobal !== this.manager) return;
    const doc = win.document;
    const root = doc.documentElement;
    const landscape = win.matchMedia("(min-width: 501px) and (orientation: landscape)");
    if (!landscape.matches || root.hasAttribute("customizing") ||
        win.fullScreen || win.gURLBar.focused || win.gURLBar.view.isOpen ||
        doc.querySelector("#navigator-toolbox :popover-open, toolbarbutton[open]")) return;
    const controller = new win.AbortController();
    const options = { signal: controller.signal, capture: true };
    const restore = this.restore = () => {
      controller.abort();
      root.removeAttribute("sailfox-scrolled");
      this.restore = null;
    };
    win.gBrowser.tabContainer.addEventListener("TabSelect", restore, options);
    landscape.addEventListener("change", restore, options);
    win.addEventListener("fullscreen", restore, options);
    doc.getElementById("navigator-toolbox").addEventListener("focusin", restore, options);
    root.setAttribute("sailfox-scrolled", "true");
  }

  didDestroy() {
    this.restore?.();
  }
}
