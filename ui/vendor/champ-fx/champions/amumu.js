/* Amumu — A Múmia Triste (Shurima | Tanque) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    ["top", "bottom", "left", "right"].forEach((side) => {
      const b = document.createElement("span");
      b.className = `fx-band fx-band--${side}`;
      layer.appendChild(b);
    });
    for (let i = 0; i < 5; i++) {
      const d = document.createElement("span");
      d.className = "fx-drop";
      d.style.left = `${12 + i * (76 / 5)}%`;
      d.style.setProperty("--delay", `${(i * 0.42).toFixed(2)}s`);
      d.style.setProperty("--dur", `${(2.5 + (i % 3) * 0.4).toFixed(2)}s`);
      layer.appendChild(d);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("amumu", mount, {
      name: "Amumu",
      title: "A M\u00famia Triste",
      region: "Shurima",
      role: "Tanque",
      enterMs: 740,
      leaveMs: 360
    });
  }
})();
