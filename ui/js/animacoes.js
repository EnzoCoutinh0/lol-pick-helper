/* Animações da interface: Motion (ui/vendor/motion.min.js) para a interface do dia a dia e
   GSAP (ui/vendor/gsap) onde ele tem ferramenta própria: desenhar o traço do brasão (DrawSVG),
   letras do nome do campeão (SplitText), reorganizar a grade de campeões ao filtrar (Flip).

   Regras (skills de animação: Motion e Emil Kowalski):
   - só transform e opacity; entrada com ease-out forte; interface abaixo de 300 ms;
   - o que se usa dezenas de vezes por dia é rápido e discreto; o raro (abertura, campeão recomendado)
     pode ter mais presença; nada infinito só de enfeite;
   - interrompível: molas e animações que recomeçam do valor atual, nunca do zero;
   - "Leves", "PC fraco" e movimento reduzido: só opacidade, ou nada. */
(function(){
  const M = window.Motion;
  if(!M) return;
  const EASE_OUT = [0.23, 1, 0.32, 1];             // --ease-out
  const EASE_IN_OUT = [0.77, 0, 0.175, 1];         // --ease-in-out
  const SPRING = {type: "spring", visualDuration: 0.35, bounce: 0.15};
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const full = () => !(window.FX && FX.lite) && !reduceMotion;   // movimento completo
  const any = () => !document.body.classList.contains("fx-min");  // ao menos opacidade
  const anim = (el, kf, opt) => { try{ return M.animate(el, kf, opt); }catch(e){ return null; } };

  /* ---------- GSAP: registro dos plugins e a mesma curva de saída do resto do app ---------- */
  const G = window.gsap || null;
  if(G){ try{ G.registerPlugin(...[window.CustomEase, window.DrawSVGPlugin, window.SplitText, window.Flip].filter(Boolean));
    if(window.CustomEase) CustomEase.create("appOut", "0.23,1,0.32,1"); }catch(e){} }
  const gEase = G && window.CustomEase ? "appOut" : "power3.out";

  // nome do campeão: letras sobem de dentro de uma máscara (SplitText); sem GSAP, o bloco inteiro aparece
  function nameIn(el, delay){
    if(!el) return;
    if(G && window.SplitText && !el.querySelector(".ch-l")){
      if(el._split) el._split.revert();
      const sp = el._split = SplitText.create(el, {type:"words,chars", charsClass:"ch-l", mask:"chars"});
      G.from(sp.chars, {yPercent:100, opacity:0, duration:0.4, ease:gEase, delay, stagger:0.025,
        onComplete: () => { sp.revert(); el._split = null; }});
      return;
    }
    anim(el, {opacity:[0,1], y:[10,0]}, {duration:0.3, ease:EASE_OUT, delay});
  }

  /* ---------- 1. destaque da barra lateral: mola até o ícone novo ---------- */
  window.gliderTo = (g, top) => {
    if(!full()){ g.style.transform = `translateY(${top}px)`; return; }
    if(g._y === undefined){ g._y = top; g.style.transform = `translateY(${top}px)`; return; }
    g._y = top; anim(g, {y: top}, SPRING);
  };

  /* ---------- 2. ícones da barra lateral: cada um com o seu gesto, discreto (dezenas de vezes por dia) ---------- */
  const NAV_GESTURE = {live:{rotate:90}, pool:{scale:1.12}, player:{y:-2}, items:{rotate:-14}, cbuilds:{y:-2}, exotic:{rotate:72},
    champs:{rotate:-8}, provids:{scale:1.12}, runes:{rotate:20}, compare:{rotate:12}, tft:{rotate:60}, modes:{y:-3},
    history:{rotate:-60}, settings:{rotate:60}};
  document.querySelectorAll(".rail .nav").forEach(nav => {
    const svg = nav.querySelector("svg"); if(!svg) return;
    const g = NAV_GESTURE[nav.dataset.view] || {scale:1.1};
    if(finePointer) M.hover(nav, () => {
      if(full()) anim(svg, g, {type:"spring", visualDuration:0.3, bounce:0.25});
      return () => anim(svg, {rotate:0, scale:1, y:0}, {type:"spring", visualDuration:0.3, bounce:0});
    });
    M.press(nav, () => { if(full()) anim(nav, {scale:0.92}, {duration:0.1, ease:EASE_OUT});
      return () => anim(nav, {scale:1}, {type:"spring", visualDuration:0.25, bounce:0.3}); });
  });

  /* ---------- 2b. ícone escolhido se redesenha (DrawSVG do GSAP): mostra qual tela abriu ---------- */
  function drawNavIcon(view){
    if(!G || !window.DrawSVGPlugin || !full()) return;
    const svg = document.querySelector(`.rail .nav[data-view="${view}"] svg`); if(!svg) return;
    const parts = [...svg.querySelectorAll("path,circle,line,polyline,polygon,rect,ellipse")].filter(el => getComputedStyle(el).stroke !== "none");
    if(!parts.length) return;
    G.killTweensOf(parts);
    G.fromTo(parts, {drawSVG:"50% 50%"}, {drawSVG:"0% 100%", duration:0.38, ease:gEase, stagger:0.03, clearProps:"strokeDasharray,strokeDashoffset"});
  }

  /* ---------- 3. troca de tela: aparece rápido e os blocos sobem em sequência (só logo depois da troca) ---------- */
  const ENTER = ".panel,.cp-box,.card,.cand,.comp,.at,.alt,.hrow,.lastgame,.arena-pick,.metric,.irow,.pick,.ct,.mc,.ch-t,.exo-card,.pro-card,.mb-card,.cb-card,.lg-tile,.it-c,.sg-t,.pl-cal";
  let enterUntil = 0;
  const stagger = (els, opt={}) => {
    els = els.filter(el => el.offsetParent !== null).slice(0, opt.max || 14);
    if(!els.length) return;
    if(!full()){ if(any()) anim(els, {opacity:[0,1]}, {duration:0.15}); return; }
    anim(els, {opacity:[0,1], y:[opt.y ?? 8, 0]}, {duration:0.24, ease:EASE_OUT, delay:M.stagger(opt.gap || 0.03)});
  };
  window.motionStagger = stagger;
  const _show = window.show;
  window.show = function(view){
    const was = S.view; _show(view);
    if(view === was) return;
    const v = document.querySelector(".view.on"); if(!v) return;
    enterUntil = performance.now() + 900;
    drawNavIcon(view);
    if(full()){
      anim(v, {opacity:[0,1]}, {duration:0.2, ease:EASE_OUT});
      const head = v.querySelector(":scope > h1, :scope > .vh, :scope > header, :scope > .lead");
      const rest = [...v.children].filter(el => el !== head).slice(0, 6);
      if(head) anim(head, {opacity:[0,1], y:[8,0]}, {duration:0.22, ease:EASE_OUT});
      anim(rest, {opacity:[0,1], y:[12,0]}, {duration:0.26, ease:EASE_OUT, delay:M.stagger(0.04, {startDelay:0.04})});
    }
    else if(any()) anim(v, {opacity:[0,1]}, {duration:0.12});
  };
  document.addEventListener("click", e => { if(e.target.closest("#champsOut")) return;   // a grade de campeões usa o Flip
    if(e.target.closest(".seg button,.chip-t,.exo-tabs button,[data-role],[data-tab]")) enterUntil = performance.now() + 700; }, true);
  // conteúdo novo que chega logo depois da troca (as telas desenham depois de buscar os dados)
  new MutationObserver(muts => {
    if(performance.now() > enterUntil) return;
    const els = [];
    for(const mu of muts) for(const n of mu.addedNodes){ if(n.nodeType !== 1) continue;
      if(n.matches(ENTER)) els.push(n); else els.push(...n.querySelectorAll(ENTER)); }
    if(els.length) stagger([...new Set(els)].filter(el => !el.closest(".view") || el.closest(".view.on")));
  }).observe(document.querySelector("main"), {childList:true, subtree:true});

  /* ---------- 4. janelas (perfil, editor, vídeo, skins...): sobem do centro e saem do mesmo jeito ---------- */
  const DLG = ".prof-dlg";
  const openDlg = d => {
    const card = d.firstElementChild;
    if(!any()) return;
    anim(d, {opacity:[0,1]}, {duration:0.2, ease:EASE_OUT});
    if(card && full()) anim(card, {opacity:[0,1], scale:[0.96,1], y:[8,0]}, {duration:0.25, ease:EASE_OUT});
  };
  new MutationObserver(muts => { for(const mu of muts) for(const n of mu.addedNodes){
    if(n.nodeType === 1 && n.matches(DLG)) openDlg(n); } }).observe(document.body, {childList:true});
  const _remove = Element.prototype.remove;
  Element.prototype.remove = function(){
    if(this.nodeType === 1 && this.matches && this.matches(DLG) && this.isConnected && any() && !this._leaving){
      this._leaving = true; this.removeAttribute("id"); this.style.pointerEvents = "none";
      const card = this.firstElementChild, me = this;
      if(card && full()) anim(card, {opacity:0, scale:0.96}, {duration:0.15, ease:EASE_OUT});
      const a = anim(this, {opacity:0}, {duration:0.15, ease:EASE_OUT});
      (a ? a.finished : Promise.resolve()).then(() => _remove.call(me), () => _remove.call(me));
      return;
    }
    return _remove.call(this);
  };
  // escolha de campeão (painel que abre e fecha por classe)
  const picker = document.getElementById("picker");
  if(picker) new MutationObserver(() => {
    const on = picker.classList.contains("on");
    if(on === picker._on) return; picker._on = on;
    if(on && full()) anim(picker, {opacity:[0,1], scale:[0.97,1]}, {duration:0.2, ease:EASE_OUT});
  }).observe(picker, {attributes:true, attributeFilter:["class"]});

  /* ---------- 5. campeão recomendado na seleção (evento ocasional: pode ter presença) ---------- */
  window.revealHero = function(){
    const hero = document.querySelector("#live .hero"); if(!hero) return;
    if(typeof sfx === "function") sfx("best");
    const adv = hero.querySelector(".adv"); if(adv && !adv.hasAttribute("data-count")){ adv.setAttribute("data-count",""); countUp(adv); }
    if(!any()) return;
    const art = hero.querySelector(".art"), parts = [...hero.querySelectorAll(".verdict,.breakdown,.hero-build,.reasons li")];
    if(!full()){ anim([art, ...parts].filter(Boolean), {opacity:[0,1]}, {duration:0.2}); return; }
    if(art) anim(art, {opacity:[0,1], scale:[1.04,1]}, {duration:0.45, ease:EASE_OUT});
    nameIn(hero.querySelector(".champ-name"), 0.08);
    anim(parts, {opacity:[0,1], y:[8,0]}, {duration:0.26, ease:EASE_OUT, delay:M.stagger(0.05, {startDelay:0.15})});
    const bars = [...hero.querySelectorAll(".bar i")];
    bars.forEach(b => b.style.transformOrigin = "left center");
    anim(bars, {scaleX:[0,1]}, {duration:0.45, ease:EASE_OUT, delay:M.stagger(0.05, {startDelay:0.2})});
    if(art && window.fxBurst){ const r = art.getBoundingClientRect(); setTimeout(() => fxBurst(r.left + r.width/2, r.top + r.height*.45, 50), 180); }
  };

  /* ---------- 6. página do campeão ---------- */
  window.revealChamp = function(){
    document.querySelectorAll("#champPage [data-count]").forEach(countUp);
    if(!any()) return;
    const h = document.querySelector("#champPage .cp-hero"); if(!h) return;
    const img = h.querySelector(".cp-splash img"), boxes = [...document.querySelectorAll("#champPage .cp-box")];
    if(!full()){ anim([h, ...boxes], {opacity:[0,1]}, {duration:0.2}); return; }
    if(img) anim(img, {opacity:[0,1], scale:[1.05,1]}, {duration:0.5, ease:EASE_OUT});
    nameIn(h.querySelector(".cp-name"), 0.06);
    stagger(boxes, {max:8, gap:0.04, y:10});
    const cells = [...document.querySelectorAll("#champPage .skx-cell.on")];
    anim(cells, {opacity:[0,1], scale:[0.7,1]}, {type:"spring", visualDuration:0.3, bounce:0.2, delay:M.stagger(0.02, {startDelay:0.25})});
  };

  /* ---------- 7. inimigos chegando na seleção ---------- */
  const _mark = window.markNewEnemies;
  if(_mark) window.markNewEnemies = function(){
    const before = new Set(document.querySelectorAll("#live .hex.new"));
    _mark();
    const fresh = [...document.querySelectorAll("#live .hex.new")].filter(h => !before.has(h) && !h._in);
    fresh.forEach(h => h._in = true);
    if(fresh.length && full()) anim(fresh, {opacity:[0,1], scale:[0.85,1]}, {type:"spring", visualDuration:0.35, bounce:0.25, delay:M.stagger(0.05)});
  };

  /* ---------- 8. avisos (toast): transição de CSS em .toast (pode disparar vários seguidos sem recomeçar) ---------- */

  /* ---------- 9. minigame de itens: a peça combinada "encaixa" ---------- */
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-fcomb]"); if(!b || !full()) return;
    const id = b.dataset.fcomb;
    requestAnimationFrame(() => {
      const slot = [...document.querySelectorAll(".fg-inv .fg-slot img")].find(i => (i.dataset.main||"").endsWith("/" + id));
      const target = slot ? slot.closest(".fg-slot") : null;
      if(target) anim(target, {scale:[0.6,1], opacity:[0,1]}, {type:"spring", visualDuration:0.35, bounce:0.35});
      if(target && window.fxBurst){ const r = target.getBoundingClientRect(); fxBurst(r.left + r.width/2, r.top + r.height/2, 24); }
    });
  });

  /* ---------- 10. galeria de skins: troca da arte com crossfade ---------- */
  document.addEventListener("click", e => {
    if(!e.target.closest(".sg-t") || !any()) return;
    requestAnimationFrame(() => { const img = document.querySelector(".sg-big img"); if(img) anim(img, full() ? {opacity:[0,1], scale:[1.02,1]} : {opacity:[0,1]}, {duration:0.25, ease:EASE_OUT}); });
  });

  /* ---------- 10b. grade de campeões: ao trocar o filtro, os que ficam deslizam até o lugar novo (Flip) ---------- */
  if(G && window.Flip && typeof window.renderChamps === "function"){
    const _rc = window.renderChamps; let flipNext = false;
    document.addEventListener("click", e => { if(e.target.closest("#champsOut [data-reg],#champsOut [data-sp],#champsOut [data-role]")) flipNext = true; }, true);
    window.renderChamps = async function(){
      const use = flipNext && full(); flipNext = false;
      const state = use ? Flip.getState("#champsOut .ch-t") : null;
      const r = await _rc.apply(this, arguments);
      if(state){
        const tiles = document.querySelectorAll("#champsOut .ch-t");
        if(tiles.length <= 200) Flip.from(state, {targets:tiles, duration:0.3, ease:gEase, simple:true, absolute:false,
          onEnter: els => G.fromTo(els, {opacity:0, scale:0.96}, {opacity:1, scale:1, duration:0.2, ease:gEase})});
      }
      return r;
    };
  }

  /* ---------- 11. abertura (uma vez por uso: o lugar do "encanto") ---------- */
  window.playIntro = function(el){
    const out = () => window.introOut(el);
    if(!any()){ out(); return; }
    if(G && window.DrawSVGPlugin && full()){
      const q = s => el.querySelector(s), title = q(".intro-title");
      const h = title && title.querySelector(".intro-name");
      const sp = h && window.SplitText ? SplitText.create(h, {type:"chars", charsClass:"in-c", smartWrap:true}) : null;
      const tl = G.timeline({defaults:{ease:gEase}, onComplete: () => { if(sp) sp.revert(); G.delayedCall(0.35, out); }});
      tl.from([q(".cr-o"), q(".cr-i")], {drawSVG:"50% 50%", duration:0.7, ease:"power2.inOut", stagger:0.1})
        .from(q(".cr-t"), {opacity:0, duration:0.3}, 0.35)
        .from(q(".cr-g"), {opacity:0, scale:0.6, rotation:-45, transformOrigin:"50% 50%", duration:0.6, ease:"back.out(1.6)"}, 0.35)
        .from(q(".cr-d").children, {opacity:0, scale:0.5, transformOrigin:"50% 50%", duration:0.3, stagger:0.05}, 0.6)
        .from(sp ? sp.chars : title, {opacity:0, y:12, duration:0.4, stagger:0.02}, 0.55);
      if(title && sp) tl.from([...title.children].filter(c => c !== h), {opacity:0, duration:0.3}, 0.8);
      el._tl = tl;
      return;
    }
    const q = s => el.querySelector(s);
    const o = q(".cr-o"), i = q(".cr-i"), ticks = q(".cr-t"), dia = q(".cr-d"), gem = q(".cr-g"), title = q(".intro-title");
    [o, i].forEach(c => { if(c){ const L = c.getTotalLength ? c.getTotalLength() : 600; c.style.strokeDasharray = L; c.style.strokeDashoffset = L; c._L = L; } });
    if(gem){ gem.style.transformBox = "fill-box"; gem.style.transformOrigin = "center"; }
    const seq = [];
    if(o) seq.push([o, {strokeDashoffset:[o._L, 0]}, {duration:0.7, ease:EASE_IN_OUT}]);
    if(i) seq.push([i, {strokeDashoffset:[i._L, 0]}, {duration:0.6, ease:EASE_IN_OUT, at:0.1}]);
    if(ticks) seq.push([ticks, {opacity:[0,1]}, {duration:0.3, at:0.35}]);
    if(gem) seq.push([gem, {opacity:[0,1], scale:[0.6,1], rotate:[-45,0]}, {type:"spring", visualDuration:0.5, bounce:0.3, at:0.35}]);
    if(dia) seq.push([dia, {opacity:[0,1], scale:[0.8,1]}, {duration:0.3, ease:EASE_OUT, at:0.6}]);
    if(title) seq.push([title, {opacity:[0,1], y:[12,0]}, {duration:0.4, ease:EASE_OUT, at:0.55}]);
    if(!full()){ anim(el.querySelectorAll(".cr-g,.cr-d,.cr-t,.intro-title"), {opacity:[0,1]}, {duration:0.3}); setTimeout(out, 700); return; }
    const a = anim(seq);
    (a ? a.finished : Promise.resolve()).then(() => setTimeout(out, 350));
  };
  window.introOut = function(el){
    if(!el.isConnected || el._out) return; el._out = true;
    if(el._tl) el._tl.kill();
    const a = any() ? anim(el, {opacity:0}, {duration:0.3, ease:EASE_OUT}) : null;
    (a ? a.finished : Promise.resolve()).then(() => _remove.call(el), () => _remove.call(el));
  };

  /* ---------- 12. números que contam (resultado de uma ação: ocasional) ---------- */
  window.countUp = function(el){
    if(reduceMotion || !full() || el.dataset.counted === el.textContent) return;
    const m = el.textContent.match(/^(\D*)(\d+(?:[.,]\d+)?)(.*)$/s); if(!m) return;
    const target = parseFloat(m[2].replace(",", ".")), dec = (m[2].split(/[.,]/)[1]||"").length, sep = m[2].includes(",") ? "," : ".";
    const final = el.textContent; el.dataset.counted = final;
    anim(0, target, {duration:0.7, ease:EASE_OUT, onUpdate: v => { el.textContent = m[1] + v.toFixed(dec).replace(".", sep) + m[3]; },
      onComplete: () => { el.textContent = final; }});
  };
})();
