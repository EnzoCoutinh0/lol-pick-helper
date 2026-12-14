/* Miss Fortune — A Caçadora de Recompensas (Águas de Sentina | Atirador) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    const proj = document.createElement("span");
    proj.className = "fx-projectile";
    layer.appendChild(proj);
    [
      { top: "10%", left: "12%", d: "0.08s" },
      { top: "18%", right: "10%", d: "0.18s" },
      { bottom: "14%", left: "18%", d: "0.26s" },
      { bottom: "12%", right: "14%", d: "0.34s" }
    ].forEach((b) => {
      const el = document.createElement("span");
      el.className = "fx-burst";
      if (b.top) el.style.top = b.top;
      if (b.bottom) el.style.bottom = b.bottom;
      if (b.left) el.style.left = b.left;
      if (b.right) el.style.right = b.right;
      el.style.setProperty("--d", b.d);
      layer.appendChild(el);
    });
    for (let i = 0; i < 4; i++) {
      const sp = document.createElement("span");
      sp.className = "fx-spark";
      sp.style.top = `${15 + i * 22}%`;
      if (i % 2 === 0) sp.style.left = "-4px"; else sp.style.right = "-4px";
      sp.style.setProperty("--dx", i % 2 === 0 ? "-10px" : "10px");
      sp.style.setProperty("--dy", "-8px");
      sp.style.setProperty("--d", `${(i * 0.45).toFixed(2)}s`);
      layer.appendChild(sp);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("miss-fortune", mount, {
      name: "Miss Fortune",
      title: "A Ca\u00e7adora de Recompensas",
      region: "\u00c1guas de Sentina",
      role: "Atirador",
      enterMs: 556,
      leaveMs: 416
    });
  }
})();
