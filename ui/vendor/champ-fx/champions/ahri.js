/* Ahri — A Raposa de Nove Caudas (Ionia | Mago) */
(function () {
  function mount(cardEl) {
    const layer = document.createElement("div");
    layer.className = "fx-layer";
    layer.setAttribute("aria-hidden", "true");

    const ring = document.createElement("span");
    ring.className = "fx-aura-ring";
    layer.appendChild(ring);

    const fan = document.createElement("div");
    fan.className = "fx-fan";
    for (let i = 0; i < 9; i++) {
      const ratio = i / (9 - 1) - 0.5;
      const f = document.createElement("span");
      f.className = "fx-feather";
      f.style.setProperty("--ang", `${(ratio * 106).toFixed(1)}deg`);
      f.style.setProperty("--d", `${(i * 0.14).toFixed(2)}s`);
      fan.appendChild(f);
    }
    const track = document.createElement("div");
    track.className = "fx-orbit-track";
    const node = document.createElement("span");
    node.className = "fx-orbit-node";
    track.appendChild(node);
    layer.append(fan, track);
    for (let i = 0; i < 4; i++) {
      const m = document.createElement("span");
      m.className = "fx-mote";
      m.style.top = `${20 + i * 18}%`;
      if (i % 2 === 0) m.style.left = "-7px"; else m.style.right = "-7px";
      m.style.setProperty("--d", `${(i * 0.6).toFixed(2)}s`);
      layer.appendChild(m);
    }

    cardEl.appendChild(layer);
    return () => layer.remove();
  }

  if (window.ChampFX && typeof window.ChampFX.register === "function") {
    window.ChampFX.register("ahri", mount, {
      name: "Ahri",
      title: "A Raposa de Nove Caudas",
      region: "Ionia",
      role: "Mago",
      enterMs: 552,
      leaveMs: 372
    });
  }
})();
