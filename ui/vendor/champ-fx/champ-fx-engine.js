/* ============================================================================
   LoL Champions FX Engine - Lifecycle Manager (Entrada -> Loop -> Saída)
   ============================================================================ */
(function (global) {
  const ChampFX = (global.ChampFX = global.ChampFX || {});
  ChampFX.registry = ChampFX.registry || {};

  ChampFX.register = function register(slug, mountFn, meta = {}) {
    ChampFX.registry[slug] = { mount: mountFn, meta };
    ChampFX[slug] = mountFn;
  };

  ChampFX.attach = function attach(cardEl, options = {}) {
    if (!cardEl) return () => {};
    const slug = options.slug || cardEl.dataset.champ;
    const entry = ChampFX.registry[slug];
    if (!entry) {
      console.warn(`[ChampFX] Campeão não registrado: "${slug}"`);
      return () => {};
    }

    const enterMs = options.enterMs || entry.meta.enterMs || 620;
    const leaveMs = options.leaveMs || entry.meta.leaveMs || 380;
    const trigger = options.trigger || "hover"; // "hover" | "click" | "manual"

    cardEl.style.setProperty("--fx-enter-ms", `${enterMs}ms`);
    cardEl.style.setProperty("--fx-leave-ms", `${leaveMs}ms`);

    const unmount = entry.mount(cardEl) || (() => {});
    let enterTimer = null;
    let leaveTimer = null;
    let active = false;

    const activate = () => {
      if (active && cardEl.classList.contains("is-active")) return;
      active = true;
      clearTimeout(leaveTimer);
      clearTimeout(enterTimer);
      cardEl.classList.remove("is-leaving", "is-active");
      void cardEl.offsetWidth; // restart CSS keyframes cleanly
      cardEl.classList.add("is-entering");

      enterTimer = setTimeout(() => {
        if (!active) return;
        cardEl.classList.remove("is-entering");
        cardEl.classList.add("is-active");
      }, enterMs);
    };

    const deactivate = () => {
      if (!active) return;
      active = false;
      clearTimeout(enterTimer);
      clearTimeout(leaveTimer);
      cardEl.classList.remove("is-entering", "is-active");
      cardEl.classList.add("is-leaving");

      leaveTimer = setTimeout(() => {
        cardEl.classList.remove("is-leaving");
      }, leaveMs);
    };

    const toggle = () => (active ? deactivate() : activate());

    if (trigger === "hover") {
      cardEl.addEventListener("pointerenter", activate);
      cardEl.addEventListener("pointerleave", deactivate);
      cardEl.addEventListener("focusin", activate);
      cardEl.addEventListener("focusout", deactivate);
    } else if (trigger === "click") {
      cardEl.addEventListener("click", toggle);
    }

    return {
      activate,
      deactivate,
      toggle,
      destroy() {
        clearTimeout(enterTimer);
        clearTimeout(leaveTimer);
        cardEl.removeEventListener("pointerenter", activate);
        cardEl.removeEventListener("pointerleave", deactivate);
        cardEl.removeEventListener("focusin", activate);
        cardEl.removeEventListener("focusout", deactivate);
        cardEl.removeEventListener("click", toggle);
        cardEl.classList.remove("is-entering", "is-active", "is-leaving");
        unmount();
      }
    };
  };

  ChampFX.mountAll = function mountAll(selector = "[data-champ]", options = {}) {
    const cards = document.querySelectorAll(selector);
    return Array.from(cards).map((el) => ChampFX.attach(el, options));
  };
})(window);
