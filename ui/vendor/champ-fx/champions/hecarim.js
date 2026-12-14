/* Hecarim — A Sombra da Guerra (Ilhas das Sombras | Lutador) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    const slash = document.createElement("span");
    slash.className = "fx-slash";
    const a1 = document.createElement("span");
    a1.className = "fx-arc";
    a1.style.top = "24%"; a1.style.left = "10%";
    const a2 = document.createElement("span");
    a2.className = "fx-arc";
    a2.style.bottom = "22%"; a2.style.right = "8%";
    layer.append(slash, a1, a2);
    for (let i = 0; i < 8; i++) {
      const s = document.createElement("span");
      s.className = "fx-shard";
      s.style.top = `${25 + (i * 13) % 55}%`;
      s.style.left = `${15 + (i * 17) % 65}%`;
      s.style.setProperty("--d", `${(i * 0.55).toFixed(2)}s`);
      layer.appendChild(s);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("hecarim", mount, {
      name: "Hecarim",
      title: "A Sombra da Guerra",
      region: "Ilhas das Sombras",
      role: "Lutador",
      enterMs: 559,
      leaveMs: 339
    });
  }
})();
