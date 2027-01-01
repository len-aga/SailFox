      // Moving focus out of the editor dismisses Maliit. A popup opened
      // before Lipstick finishes resizing is immediately rolled up.
      let pending = 0;
      const cancel = () => {
        window.clearTimeout(pending);
        pending = 0;
        window.removeEventListener("resize", resized);
        window.removeEventListener("blur", cancel);
        document.removeEventListener("pointerdown", cancel, true);
      };
      // Touch generates a click after mousedown. The URL bar can reclaim
      // focus during that click, reopening Maliit before the list appears.
      this.#button.addEventListener("click", event => {
        if (!pending || this.#closebutton.contains(event.target) ||
            this.#panelList.contains(event.target)) return;
        event.preventDefault();
        event.stopImmediatePropagation();
      }, true);
      const show = () => {
        if (document.hasFocus() && this.#input.inputField?.matches(":focus")) {
          this.#input.controller.focusOnUnifiedSearchButton();
        }
        cancel();
        if (this.#button.isConnected && document.hasFocus() &&
            this.#button.matches(":focus-within") && !this.#panelList.open) {
          this.#panelList.show(null, this.#button);
        }
      };
      const resized = () => {
        window.clearTimeout(pending);
        pending = window.setTimeout(show, 350);
      };
      this.#button.addEventListener("mousedown", event => {
        if (event.button !== 0 || !this.#input.inputField?.matches(":focus") ||
            this.#panelList.open || this.#closebutton.contains(event.target)) {
          return;
        }
        event.preventDefault();
        event.stopImmediatePropagation();
        this.#input.controller.focusOnUnifiedSearchButton();
        window.addEventListener("resize", resized);
        window.addEventListener("blur", cancel);
        document.addEventListener("pointerdown", cancel, true);
        pending = window.setTimeout(show, 450);
      }, true);

      // Use the built-in HTML popover in the browser surface. A separate
      // Wayland popup can lose the release event to the page underneath.
      this.#panelList.removeAttribute("click-on-mouseup");
      this.#panelList.addEventListener("contextmenu", event => {
        event.preventDefault();
        event.stopPropagation();
      }, true);
