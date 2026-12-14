/* Viego — O Rei Destruído (Ilhas das Sombras | Assassino) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    ["l", "r"].forEach((s) => {
      const t = document.createElement("span");
      t.className = `fx-tether fx-tether--${s}`;
      layer.appendChild(t);
    });
    const relic = document.createElement("span");
    relic.className = "fx-relic";
    layer.appendChild(relic);
    for (let i = 0; i < 4; i++) {
      const w = document.createElement("span");
      w.className = "fx-wisp";
      w.style.top = `${44 + i * 11}%`;
      w.style.left = `${22 + i * 15}%`;
      w.style.setProperty("--d", `${(i * 0.65).toFixed(2)}s`);
      layer.appendChild(w);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("viego", mount, {
      name: "Viego",
      title: "O Rei Destru\u00eddo",
      region: "Ilhas das Sombras",
      role: "Assassino",
      enterMs: 642,
      leaveMs: 422
    });
  }
})();
