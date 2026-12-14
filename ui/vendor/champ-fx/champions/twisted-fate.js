/* Twisted Fate — O Mestre das Cartas (Águas de Sentina | Mago) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    const beam = document.createElement("span");
    beam.className = "fx-beam";
    const emblem = document.createElement("span");
    emblem.className = "fx-emblem";
    layer.append(beam, emblem);
    for (let i = 0; i < 5; i++) {
      const r = document.createElement("span");
      r.className = "fx-riser";
      r.style.left = `${14 + i * (72 / 5)}%`;
      r.style.setProperty("--d", `${(i * 0.45).toFixed(2)}s`);
      layer.appendChild(r);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("twisted-fate", mount, {
      name: "Twisted Fate",
      title: "O Mestre das Cartas",
      region: "\u00c1guas de Sentina",
      role: "Mago",
      enterMs: 772,
      leaveMs: 372
    });
  }
})();
