// MIT. Use document scroll distance, not finger direction or subframe scrolls.
export class SailFoxToolbarChild extends JSWindowActorChild {
  anchor = 0;

  handleEvent(event) {
    if (!event.isTrusted) return;
    if (event.type === "pagehide") {
      this.sendAsyncMessage("Show");
      return;
    }
    const win = this.contentWindow;
    if (event.target !== win.document) return;
    const y = Math.max(0, win.scrollY);
    const delta = y - this.anchor;
    if (y > 0 && delta < 32 && delta > -12) return;
    this.anchor = y;
    if (y === 0 || delta < 0) {
      this.sendAsyncMessage("Show");
    } else if (win.innerWidth >= 501 && win.innerWidth > win.innerHeight &&
               win.scrollMaxY - y > 45) {
      // Expanding the viewport right at the bottom would clamp scrollY.
      this.sendAsyncMessage("Hide");
    }
  }
}
