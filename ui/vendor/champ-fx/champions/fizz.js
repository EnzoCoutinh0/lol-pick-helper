/* Fizz — O Trapaceiro das Marés (Runeterra | Assassino) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    [16, 48, 78].forEach((pct, i) => {
      const s = document.createElement("span");
      s.className = "fx-sprout";
      s.style.left = `${pct}%`;
      s.style.setProperty("--d", `${(i * 0.1).toFixed(2)}s`);
      layer.appendChild(s);
    });
    for (let i = 0; i < 8; i++) {
      const p = document.createElement("span");
      p.className = "fx-spore";
      p.style.left = `${18 + i * (64 / 8)}%`;
      p.style.setProperty("--dx", i % 2 === 0 ? "-10px" : "10px");
      p.style.setProperty("--d", `${(i * 0.52).toFixed(2)}s`);
      layer.appendChild(p);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("fizz", mount, {
      name: "Fizz",
      title: "O Trapaceiro das Mar\u00e9s",
      region: "Runeterra",
      role: "Assassino",
      enterMs: 559,
      leaveMs: 379
    });
  }
})();
