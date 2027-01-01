// MIT. Keep the active editor visible when Lipstick resizes the XDG window.
export class SailFoxFocusChild extends JSWindowActorChild {
  field = null;
  timer = null;
  settled = null;
  viewport = null;

  stop() {
    const win = this.field?.ownerGlobal;
    win?.removeEventListener("resize", this);
    this.field?.removeEventListener("input", this);
    this.viewport?.removeEventListener("scroll", this);
    this.viewport?.removeEventListener("resize", this);
    if (this.settled !== null) {
      this.contentWindow?.clearTimeout(this.settled);
      this.settled = null;
    }
    this.viewport = null;
    this.field = null;
    if (this.timer !== null) {
      this.contentWindow?.clearTimeout(this.timer);
      this.timer = null;
    }
  }

  didDestroy() {
    this.stop();
  }

  handleEvent(event) {
    if (!event.isTrusted) return;
    if (event.type === "focusout" || event.type === "pagehide") {
      this.stop();
      return;
    }
    const win = this.contentWindow;
    if (event.type === "focusin" || event.type === "pointerup") {
      if (event.type === "pointerup" && !event.target?.matches?.(":focus")) return;
      this.stop();
      const field = event.target?.matches?.("input, textarea") ? event.target : event.composedTarget ?? event.target;
      if (!field?.matches?.("input, textarea") && !field?.isContentEditable) return;
      if (field.readOnly || field.disabled || field.inputMode === "none") return;
      if (field.localName === "input" &&
          !["text", "password", "search", "url", "email", "tel", "number"].includes(field.type)) return;
      this.field = field;
      this.viewport = win.visualViewport;
      win.addEventListener("resize", this);
      this.viewport.addEventListener("resize", this);
      this.viewport.addEventListener("scroll", this);
      field.addEventListener("input", this);
    }
    if (!this.field) return;
    if (event.type === "scroll" && this.settled === null) return;
    if (event.type === "input") {
      this.reveal();
      return;
    }
    if (this.timer !== null) win.clearTimeout(this.timer);
    this.timer = win.setTimeout(() => {
      this.timer = null;
      this.reveal();
    }, 90);
    if (this.settled !== null) win.clearTimeout(this.settled);
    this.settled = win.setTimeout(() => {
      this.settled = null;
      this.reveal();
    }, 950);
  }

  reveal() {
    const field = this.field;
    if (!field?.isConnected || !field.matches(":focus")) return;
    const rect = field.getBoundingClientRect();
    let top = this.viewport.offsetTop;
    let bottom = top + this.viewport.height;
    // Modal forms often scroll inside a clipped container.
    for (let parent = field.parentElement; parent && parent !== field.ownerDocument.body;
         parent = parent.parentElement) {
      if (this.contentWindow.getComputedStyle(parent).overflowY !== "visible") {
        const bounds = parent.getBoundingClientRect();
        top = Math.max(top, bounds.top);
        bottom = Math.min(bottom, bounds.bottom);
      }
    }
    if (!rect.height || !this.viewport.height) return;
    if (this.contentWindow.innerWidth <= 500 && rect.bottom > bottom &&
        rect.height + 16 <= bottom - top) {
      field.scrollIntoView({block: "end", inline: "nearest", behavior: "instant"});
      const remaining = field.getBoundingClientRect().bottom - bottom + 16;
      if (remaining > 0) this.contentWindow.scrollBy({top: remaining, behavior: "instant"});
      return;
    }
    const gap = Math.min(10, Math.max(0, (bottom - top - rect.height) / 2));
    if (rect.height > bottom - top && bottom > top) {
      // Avoid jumping to the start of a long editor while typing.
      if (rect.top < bottom && rect.bottom > top) return;
    } else if (rect.top >= top + gap && rect.bottom <= bottom - gap) {
      return;
    }
    field.scrollIntoView({block: "center", inline: "nearest", behavior: "instant"});
  }
}
