/* Shaco — O Bufão Demoníaco (Runeterra | Assassino) */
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
    for (let i = 0; i < 6; i++) {
      const r = document.createElement("span");
      r.className = "fx-riser";
      r.style.left = `${14 + i * (72 / 6)}%`;
      r.style.setProperty("--d", `${(i * 0.45).toFixed(2)}s`);
      layer.appendChild(r);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("shaco", mount, {
      name: "Shaco",
      title: "O Buf\u00e3o Demon\u00edaco",
      region: "Runeterra",
      role: "Assassino",
      enterMs: 665,
      leaveMs: 425
    });
  }
})();
