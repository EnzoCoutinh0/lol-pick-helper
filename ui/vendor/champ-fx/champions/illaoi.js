/* Illaoi — A Sacerdotisa Cráquem (Águas de Sentina | Lutador) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    ["1", "2"].forEach((n) => {
      const f = document.createElement("span");
      f.className = `fx-fissure fx-fissure--${n}`;
      layer.appendChild(f);
    });
    for (let i = 0; i < 8; i++) {
      const frag = document.createElement("span");
      frag.className = "fx-fragment";
      frag.style.left = `${12 + i * (76 / 8)}%`;
      frag.style.setProperty("--d", `${(i * 0.48).toFixed(2)}s`);
      layer.appendChild(frag);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("illaoi", mount, {
      name: "Illaoi",
      title: "A Sacerdotisa Cr\u00e1quem",
      region: "\u00c1guas de Sentina",
      role: "Lutador",
      enterMs: 535,
      leaveMs: 415
    });
  }
})();
