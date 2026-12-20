/* Navegação entre telas, temas, arte de fundo, sons e atalhos. */
/* ---------------- navegação ---------------- */
document.querySelectorAll(".nav").forEach(b => b.addEventListener("click", () => show(b.dataset.view)));
// só desenha a tela que está aberta (deixa o programa leve)
let histKey="";
S.histQ="";
async function renderHistory(force){
  const key=String(S.state.stats.event_id)+"|"+JSON.stringify(S.state.lastGame);
  if(!force && key===histKey) return; histKey=key;
  let h; try{ h=await api("get_history"); }catch(e){ return; }
  S.histData=h;
  const pctH=a=>a.games?`${Math.round(a.wins/a.games*100)}%`:"–";
  const st=h.streak||{}, ms=h.milestones||[], done=ms.filter(m=>m.done);
  // três derrotas seguidas: um aviso gentil de pausa (nada de bloquear)
  const tilt = st.kind==="loss" && st.n>=3 ? `<div class="h-alert"><b>${st.n} derrotas seguidas.</b> Uma pausa de 15 minutos costuma valer mais que a próxima fila. Beba água, levante e volte com a cabeça fresca.</div>`
    : st.kind==="win" && st.n>=3 ? `<div class="h-alert good"><b>${st.n} vitórias seguidas.</b> Bom momento para continuar jogando com os mesmos campeões.</div>` : "";
  const nem=(h.nemesis||[]).map(n=>`<div class="h-nem"><div class="face">${pic(n.name,"icon",n.alias)}</div><div><b>${esc(n.name)}</b><small>${n.wins} vitória${n.wins===1?"":"s"} em ${n.games}</small></div></div>`).join("");
  $("histOut").innerHTML = `${tilt}<div class="hsum">
      <div><b class="${h.followed.games&&h.followed.wins*2>=h.followed.games?"good-t":""}">${pctH(h.followed)}</b><span>de vitória seguindo a recomendação (${h.followed.games} partidas)</span></div>
      <div><b>${pctH(h.other)}</b><span>de vitória escolhendo outro campeão (${h.other.games} partidas)</span></div>
      <div><b>${h.bestWinStreak||0}</b><span>vitórias seguidas, o seu recorde</span></div>
    </div>
    ${nem?`<section class="panel h-side"><h2>Quem mais te vence na rota</h2><p class="rp-sub">Adversários com 3 ou mais partidas e menos da metade de vitórias. Abra a página do campeão para ver os counters.</p><div class="h-nems">${nem}</div></section>`:""}
    ${ms.length?`<details class="h-marks"><summary>Marcos: ${done.length} de ${ms.length}</summary><div class="h-mk">${ms.map(m=>`<span class="${m.done?"on":""}">${esc(m.label)}</span>`).join("")}</div></details>`:""}
    ${h.rows.length?`<div class="h-tools"><input class="inp" id="histQ" type="search" placeholder="Procurar campeão ou adversário" aria-label="Procurar no histórico" value="${esc(S.histQ)}">
        <button class="btn" onclick="exportHistory()">Exportar planilha</button><button class="btn" onclick="clearHistory()">Apagar histórico</button></div>
      <div class="hrow head"><span>Quando</span><span>Rota</span><span>Recomendado</span><span>Você jogou</span><span>Adversário</span><span>Resultado</span></div><div id="histRows"></div>`
      :`<p class="cmp-empty">Nenhuma partida registrada ainda. Deixe o programa aberto durante a seleção de campeões e a partida: o resultado aparece aqui quando o jogo termina.</p>`}`;
  renderHistRows();
}
function renderHistRows(){
  const box=$("histRows"), h=S.histData; if(!box||!h) return;
  const face=c=>c?`<div class="who"><div class="face">${pic(c.name,"icon",c.alias)}</div><span>${esc(c.name)}</span></div>`:`<span style="color:var(--muted)">–</span>`;
  const when=t=>t?new Date(t*1000).toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}):"";
  const q=norm(S.histQ), hit=r=>!q||[r.recommended,r.picked,r.lane].some(c=>c&&norm(c.name).includes(q));
  const rows=h.rows.filter(hit);
  box.innerHTML = rows.length ? rows.map(r=>`<div class="hrow"><span>${when(r.ts)}</span><span>${esc(r.posLabel||"")}</span>${face(r.recommended)}${face(r.picked)}${face(r.lane)}
    <span class="res ${r.result||"none"}">${r.result==="win"?"Vitória":r.result==="loss"?"Derrota":r.result==="remake"?"Remake (não conta)":"sem resultado"}</span></div>`).join("")
    : `<p class="cmp-empty">Nenhuma partida com “${esc(S.histQ)}”.</p>`;
}
document.addEventListener("input", e=>{ if(e.target.id==="histQ"){ S.histQ=e.target.value; renderHistRows(); } });
async function exportHistory(){
  const r=await api("export_history_csv"); if(r.cancel) return;
  toast(r.ok?`Planilha salva com ${r.rows} partidas.`:r.msg, !r.ok);
}
async function clearHistory(){ if(!await askConfirm("Apagar o histórico?","Apaga o histórico de seleções e resultados.","Apagar")) return; await api("clear_history"); renderHistory(true); }
function renderView(){
  if(!S.state) return;
  if(S.view==="history") renderHistory();
  if(S.view==="tft" && !S.tft) loadTft();
  if(S.view==="tft" && !S.tftH) loadTftHist();
  if(S.view==="modes" && !S.modes.shown){ S.modes.shown=true; renderModes(); }
  if(S.view==="live") renderLive();
  else if(S.view==="pool") renderPool();
  else if(S.view==="settings"){ renderSource(); renderStatsLive(); }
}
function show(view){
  if(view===S.view) return;
  S.view=view;
  setTimeout(renderView,0);
  if(view==="player") renderPlayer();
  if(view==="items") renderItems();
  if(view==="runes") renderRunes();
  if(view==="champs") renderChamps();
  if(view==="cbuilds") renderCB();
  if(view==="exotic") renderExotic();
  if(view==="settings") renderPrefs();
  if(view==="provids") renderProVideos();
  if(view==="train") renderTrain();
  if(view==="compare"){ if(!S.cmp.a && !S.cmp.b) S.cmp.pos = S.poolPos; renderCompareControls(); if(!$("cmpOut").innerHTML) runCompare(); }
  document.querySelectorAll(".nav").forEach(b => b.dataset.view===view ? b.setAttribute("aria-current","page") : b.removeAttribute("aria-current"));
  document.querySelectorAll(".view").forEach(v => v.classList.toggle("on", v.id==="v-"+view));
}

/* contadores animados nos números grandes */
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
function countUp(el){
  if(reduceMotion || el.dataset.counted===el.textContent) return;
  const m = el.textContent.match(/^(\D*)(\d+(?:[.,]\d+)?)(.*)$/s); if(!m) return;
  const target = parseFloat(m[2].replace(",", ".")), dec = (m[2].split(/[.,]/)[1]||"").length, sep = m[2].includes(",")?",":".";
  const final = el.textContent; el.dataset.counted = final; const t0 = performance.now();
  const step = now => { const k = Math.min(1,(now-t0)/700), e = 1-Math.pow(1-k,3);
    el.textContent = m[1] + (target*e).toFixed(dec).replace(".", sep) + m[3];
    if(k<1) requestAnimationFrame(step); else el.textContent = final; };
  requestAnimationFrame(step);
}
new MutationObserver(muts => { for(const mu of muts) for(const n of mu.addedNodes){ if(n.nodeType!==1) continue;
  (n.matches&&n.matches(".big-nums b, [data-count]") ? [n] : []).concat([...n.querySelectorAll(".big-nums b, [data-count]")]).forEach(countUp); } })
  .observe(document.querySelector("main"), {childList:true, subtree:true});

/* =================== EFEITOS 3.3 =================== */
const FX = { on: !reduceMotion, lite: false };
function setFxLevel(level){ FX.lite = level==="lite"||level==="min"; document.body.classList.toggle("fx-lite", FX.lite); document.body.classList.toggle("fx-min", level==="min"); }

/* partículas: brasas douradas e faíscas arcanas subindo (sprites prontos, 30 quadros/s) */
(function particles(){
  const cv = document.getElementById("fx"); if(!cv || reduceMotion) return;
  // com WebGL quem desenha é o js/fundo3d.js (Three.js); isto é só a reserva para PCs sem WebGL
  try{ if(document.createElement("canvas").getContext("webgl2") || document.createElement("canvas").getContext("webgl")) return; }catch(e){}
  const ctx = cv.getContext("2d", {alpha:true}); let W=0, H=0;
  const sprite = rgb => { const c=document.createElement("canvas"); c.width=c.height=32; const g=c.getContext("2d");
    const gr=g.createRadialGradient(16,16,0,16,16,16); gr.addColorStop(0,`rgba(${rgb},1)`); gr.addColorStop(.25,`rgba(${rgb},.55)`); gr.addColorStop(1,`rgba(${rgb},0)`);
    g.fillStyle=gr; g.fillRect(0,0,32,32); return c; };
  const GOLD=sprite("242,210,124"), CYAN=sprite("47,212,192"), SPARK=sprite("255,236,180");
  function size(){ W=cv.clientWidth; H=cv.clientHeight; cv.width=W; cv.height=H; }
  addEventListener("resize", size); size();
  const N = Math.min(42, Math.round(W*H/22000));
  const spawn = (y) => ({ x: Math.random()*W, y: y ?? H + Math.random()*40, s: Math.random()*10+5, vy: -(Math.random()*.6+.25),
    vx: (Math.random()-.5)*.25, a: Math.random()*.5+.25, ph: Math.random()*6.28, img: Math.random()<.22 ? CYAN : GOLD });
  const P = Array.from({length:N}, () => spawn(Math.random()*H)); const bursts = [];
  window.fxBurst = (x, y, n=40) => { if(FX.lite || FX.paused) return; const r=cv.getBoundingClientRect();
    for(let i=0;i<n;i++){ const ang=Math.random()*6.28, sp=Math.random()*5+2;
      bursts.push({x:x-r.left, y:y-r.top, vx:Math.cos(ang)*sp, vy:Math.sin(ang)*sp-1.5, life:1, s:Math.random()*10+6, img:Math.random()<.35?CYAN:SPARK}); } };
  let last = 0, slow = 0, frames = 0, t0 = performance.now();
  function frame(now){
    requestAnimationFrame(frame);
    if(document.hidden || FX.lite || FX.paused){ if(W) ctx.clearRect(0,0,W,H); return; }
    if(now - last < 33) return;              // 30 quadros por segundo bastam para brasas
    const dt = Math.min(3, (now - last) / 33); last = now;
    const t1 = performance.now();
    ctx.clearRect(0,0,W,H);
    ctx.globalCompositeOperation = "lighter";
    for(const p of P){
      p.y += p.vy*dt; p.x += (p.vx + Math.sin(now/1500 + p.ph)*.2)*dt;
      if(p.y < -20) Object.assign(p, spawn());
      ctx.globalAlpha = p.a * (.6 + .4*Math.sin(now/650 + p.ph*3));
      ctx.drawImage(p.img, p.x - p.s/2, p.y - p.s/2, p.s, p.s);
    }
    for(let i=bursts.length-1;i>=0;i--){ const b=bursts[i];
      b.x+=b.vx*dt; b.y+=b.vy*dt; b.vy+=.12*dt; b.vx*=.97; b.life-=.035*dt;
      if(b.life<=0){ bursts.splice(i,1); continue; }
      ctx.globalAlpha=b.life; const s=b.s*(.4+b.life*.6); ctx.drawImage(b.img, b.x-s/2, b.y-s/2, s, s);
    }
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    // se o computador estiver sofrendo, as partículas param sozinhas (o resto continua)
    frames++; if(performance.now() - t1 > 8) slow++;
    if(now - t0 > 4000){ if(frames > 20 && slow / frames > .3){ FX.paused = true; ctx.clearRect(0,0,W,H); } frames = 0; slow = 0; t0 = now; }
  }
  setTimeout(() => requestAnimationFrame(frame), document.getElementById("intro") ? 2400 : 0);  // depois da abertura
})();

/* abertura (uma vez por vez que o programa abre) */
(function intro(){
  const el = document.getElementById("intro"); if(!el) return;
  if(reduceMotion){ el.remove(); return; }
  // a animação em si fica em js/animacoes.js (Motion); clicar pula
  const done = () => { if(window.introOut) window.introOut(el); else el.remove(); };
  el.addEventListener("click", done);
  let started=false;
  const start=()=>{ if(started) return;
    // a abertura é desenhada pelo js/animacoes.js, que carrega depois deste arquivo
    if(document.readyState==="loading"){ document.addEventListener("DOMContentLoaded", start, {once:true}); return; }
    started=true; el.classList.add("go"); if(window.playIntro) window.playIntro(el); else setTimeout(()=>el.remove(), 1600); };
  // cores do tema salvo antes de a abertura começar
  const ask=async()=>{ try{ const l=await window.pywebview.api.intro_look(); if(l) applyThemeOnly(l); }catch(e){} start(); };
  if(window.pywebview && window.pywebview.api) ask(); else window.addEventListener("pywebviewready", ask, {once:true});
  setTimeout(start, 700);
})();
function applyThemeOnly(l){
  const th=(l.theme&&l.theme!=="hextech")?l.theme:"padrao";
  document.body.dataset.theme=th;
  const pal=th==="skin"?l.palette:null;
  if(pal) Object.entries(pal).forEach(([k,v])=>{ if(String(k).startsWith("--")) document.body.style.setProperty(k,v); });
}

/* menu: indicador deslizante */
function moveGlider(){
  const g = document.querySelector(".rail .glider"), a = document.querySelector(".nav[aria-current='page']");
  if(!g) return; if(!a){ g.style.opacity=0; return; }
  // posição e tamanho do próprio botão: o destaque fica sempre centrado no ícone
  g.style.opacity=1; g.style.left = a.offsetLeft + "px"; g.style.width = a.offsetWidth + "px"; g.style.height = a.offsetHeight + "px";
  if(window.gliderTo) window.gliderTo(g, a.offsetTop); else g.style.transform = `translateY(${a.offsetTop}px)`;
}
new MutationObserver(moveGlider).observe(document.querySelector(".rail"), {attributes:true, subtree:true, attributeFilter:["aria-current"]});
addEventListener("resize", moveGlider); setTimeout(moveGlider, 50);


/* ícones do menu: a animação toca inteira ao passar o mouse ou clicar */
document.querySelectorAll(".rail .nav").forEach(n => {
  const play = () => { if(n.classList.contains("play")) return; n.classList.add("play"); setTimeout(()=>n.classList.remove("play"), 1450); };
  n.addEventListener("pointerenter", play); n.addEventListener("click", play);
});
/* alguém deu dodge: a tela racha, estilhaços voam */
function playDodge(requeue){
  const d = $("dodge"); if(!d) return;
  $("dodgeSub").textContent = requeue ? "A seleção foi cancelada. Você voltou para a fila." : "A seleção foi cancelada.";
  const sh = d.querySelector(".dg-shards");
  sh.innerHTML = Array.from({length: FX.lite||reduceMotion ? 0 : 26}, () => {
    const a = Math.random()*6.28, r = 180 + Math.random()*420;
    return `<i style="--s:${8+Math.random()*22}px;--x:${(Math.cos(a)*r).toFixed(0)}px;--y:${(Math.sin(a)*r).toFixed(0)}px;--r:${(Math.random()*720-360).toFixed(0)}deg"></i>`; }).join("");
  d.hidden = false; d.querySelectorAll("*").forEach(el => { el.style.animation = "none"; void el.offsetWidth; el.style.animation = ""; });
  const r = d.getBoundingClientRect(); window.fxBurst && fxBurst(r.width/2, r.height/2, 60); sfx("dodge");
  clearTimeout(S.dodgeT); S.dodgeT = setTimeout(() => { d.hidden = true; }, 3100);
}

/* composição do time e itens contra time cheio de AP ou AD */
function teamsHtml(t){
  if(!t||(!t.mine&&!t.enemy)) return "";
  const col=(x,title,cls)=>!x?"":`<div class="ta ${cls}"><h4>${title}</h4>
    <div class="ta-bar" title="Dano físico ${x.ad}% · dano mágico ${x.ap}%"><i class="ad" style="width:${x.ad}%"></i><i class="ap" style="width:${x.ap}%"></i></div>
    <div class="ta-leg"><span>Físico ${x.ad}%</span><span>Mágico ${x.ap}%</span></div>
    <div class="ta-chips"><span class="${x.engage.length?"ok":"no"}" title="${esc(x.engage.join(", ")||"ninguém")}">Engage ${x.engage.length}</span><span class="${x.frontline.length?"ok":"no"}" title="${esc(x.frontline.join(", ")||"ninguém")}">Linha de frente ${x.frontline.length}</span><span class="${x.cc.length>=2?"ok":"no"}" title="${esc(x.cc.join(", ")||"ninguém")}">Controle ${x.cc.length}</span></div>
    <b class="ta-k">Como vence</b><ul>${x.wins.map(w=>`<li>${esc(w)}</li>`).join("")}</ul>
    ${x.weak.length?`<b class="ta-k">Pontos fracos</b><ul class="weak">${x.weak.map(w=>`<li>${esc(w)}</li>`).join("")}</ul>`:""}</div>`;
  return `<section class="teams"><div class="teams-h">Análise das composições</div><div class="teams-g">${col(t.mine,"Seu time","me")}${col(t.enemy,"Time inimigo","en")}</div></section>`;
}
/* melhor campeão contra a composição inimiga: da sua lista e no geral */
function compPickHtml(L){
  const P=L.compPick; if(!P) return "";
  const TIER=t=>t==null?"":(["OP","S","A","B","C","D"][t]||t);
  const POSL={top:"Topo",jungle:"Selva",middle:"Meio",bottom:"Atirador",utility:"Suporte",TOP:"Topo",JUNGLE:"Selva",MIDDLE:"Meio",BOTTOM:"Atirador",UTILITY:"Suporte"};
  const sub=c=>`${c.fits?`resolve ${c.fits} ponto${c.fits>1?"s":""}`:P.lane?`pelo confronto com ${esc(P.lane)}`:"pelo meta"}${c.duo>=0.5?` · combina com ${esc(P.duo)}`:""}`;
  const feature=(c,kind)=>`<div class="cpf ${kind}">
      <div class="cpf-art">${pic(c.name,"splash",c.alias)}</div>
      <div class="cpf-body"><span class="cpf-k">${kind==="mine"?"Melhor da sua lista":"Melhor fora da sua lista"}</span>
        <h3>${esc(c.name)} ${c.tier!=null?`<span class="ctier t${esc(TIER(c.tier))}">tier ${esc(TIER(c.tier))}</span>`:""}</h3>
        <p class="cpf-sub">${sub(c)}${kind==="mine"&&c.comfort?` · ${"★".repeat(Math.round(c.comfort))}`:""}</p>
        ${kind==="mine"?`<div class="cpf-score ${tone(c.score)}-t">${fmt(c.score)}<small>Pontos de vantagem</small></div>`:""}
        ${(c.why||[]).length?`<ul>${c.why.slice(0,3).map(w=>`<li>${esc(w)}</li>`).join("")}</ul>`:""}
        <div class="cpf-act">${kind==="mine"?`<button class="btn primary" onclick="focusOn(${esc(JSON.stringify(c.name))})">Comparar com a recomendação</button>`:`<button class="btn" onclick="openChamp(${esc(JSON.stringify(c.name))},'${L.position}')">Runas e itens</button>${c.owned?`<button class="ct-add" onclick="addCounter(${esc(JSON.stringify(c.name))},'${L.position}')">+ Adicionar à lista</button>`:`<span class="tagx">você não tem</span>`}`}
          <button class="prof-btn" onclick="openProfile(${esc(JSON.stringify(c.name))})">Perfil</button></div></div></div>`;
  const row=(c,kind)=>`<button class="cpr" onclick="${kind==="mine"?`focusOn(${esc(JSON.stringify(c.name))})`:`openChamp(${esc(JSON.stringify(c.name))},'${L.position}')`}">
      <span class="face">${pic(c.name,"icon",c.alias)}</span><span class="cpr-n"><b>${esc(c.name)}</b><small>${sub(c)}</small></span>
      ${c.tier!=null?`<span class="ctier sm t${esc(TIER(c.tier))}">${esc(TIER(c.tier))}</span>`:""}${kind==="mine"?`<span class="cpk-s ${tone(c.score)}-t">${fmt(c.score)}</span>`:""}</button>`;
  const half=(list,kind)=>`<div class="cph">${list.length?feature(list[0],kind)+`<div class="cpr-list">${list.slice(1).map(c=>row(c,kind)).join("")}</div>`:`<p class="rp-sub">Nenhum campeão disponível.</p>`}</div>`;
  const tp=L.teamPicks||[];
  const team=`<div class="cpt"><span class="cpt-l">Seu time</span>${[0,1,2,3,4].map(i=>{ const t=tp[i]; return t?`<span class="cpt-s${t.me?" me":""}${t.locked?"":" hover"}" title="${esc(t.name)}${t.locked?"":" (ainda escolhendo)"}">${pic(t.name,"icon",t.alias)}<small>${esc(POSL[t.position]||"")}${t.me?" · você":""}</small></span>`:`<span class="cpt-s empty"><i></i><small>…</small></span>`; }).join("")}
      <span class="cpt-l en">Inimigos ${L.enemies.length}/5</span>${L.enemies.map(e=>`<span class="cpt-s en" title="${esc(e.name)}">${pic(e.name,"icon",e.alias)}</span>`).join("")}</div>`;
  return `<section class="cpick v2" aria-label="Melhor campeão contra a composição inimiga">
    <div class="cpk-h"><h3>Contra essa composição${P.duo?` e com ${esc(P.duo)}`:""}</h3>${L.enemies.length<5?`<span class="rp-sub">Atualiza a cada pick</span>`:""}</div>
    ${team}
    ${P.duo?`<p class="rp-sub" style="margin:4px 0 0">Também pesa quem vai bem junto com ${esc(P.duo)} (${esc(P.duoPos)}), pelas partidas do OP.GG.</p>`:""}
    ${P.needs.length?`<ul class="cpk-needs">${P.needs.map(n=>`<li>${esc(n.charAt(0).toUpperCase()+n.slice(1))}</li>`).join("")}</ul>`:`<p class="rp-sub">Nada falta no seu time até agora; a escolha pesa o meta${P.lane?` e o confronto com ${esc(P.lane)}`:""}.</p>`}
    ${(P.plan||[]).length?`<div class="cpk-plan"><h4>Plano de jogo</h4>${P.plan.map(x=>`<div class="pp ${x.kind}"><b>${x.kind==="vantagem"?"Vantagem":x.kind==="cuidado"?"Cuidado":"Plano"}</b><span>${esc(x.text)}</span></div>`).join("")}</div>`:""}
    <div class="cph-g">${half(P.mine,"mine")}<div class="cph-div" aria-hidden="true"></div>${half(P.overall,"all")}</div>
  </section>`;
}
function teamCompHtml(c, pos, hideSuggest){
  if(!c) return "";
  if(hideSuggest) c = {...c, suggest: []};
  if(!c.warnings.length && !c.items) return "";
  const ic={ad:"⚔",ap:"✦",tank:"⛨",cc:"⛓"};
  return `<section class="comp-box">
    ${c.warnings.length?`<div class="cw-list">${c.warnings.map(w=>`<div class="cw"><span class="cw-i">${ic[w.k]||"!"}</span><span>${esc(w.text)}</span></div>`).join("")}</div>`:""}
    ${c.suggest.length?`<div class="cw-sug"><span>Da sua lista, resolve isso:</span>${c.suggest.map(s=>`<button class="cw-c" onclick="focusOn(${esc(JSON.stringify(s.name))})" title="${esc(s.solves.join(", "))}"><span class="face">${pic(s.name,"icon",s.alias)}</span><b>${esc(s.name)}</b><small>${esc(s.solves.join(" e "))}</small></button>`).join("")}</div>`:""}
    ${c.items?`<div class="cw-items"><span>O time inimigo tem ${c.items.count} de ${c.items.of} campeões de dano ${c.items.heavy==="AP"?"mágico":"físico"}. Itens que ajudam:</span><div class="items">${c.items.items.map(itemPic).join("")}</div></div>`:""}
  </section>`;
}
/* dica do confronto e fase da partida em que cada um é mais forte */
S.mInsights = {};
async function loadMatchupInsights(champ, opp, pos){
  const key=[champ,opp,pos].join("|"); let r=S.mInsights[key];
  if(!r){ try{ r=await api("matchup_insights", champ, opp, pos); }catch(e){ r={ok:false}; } S.mInsights[key]=r; }
  const box=$("insights"); if(!box || box.dataset.key!==key || !r.ok) return;
  const lbl=m=>m===0?"até 25 min":m>=40?"40 min ou mais":`${m}–${m+5} min`;
  const rows=(r.mine||[]).map((g,i)=>({m:g.min, a:g.rate, b:((r.theirs||[])[i]||{}).rate})).filter(x=>x.a!=null);
  let verdict="";
  if(rows.length){
    const early=rows[0], late=rows[rows.length-1];
    verdict = early.a>late.a+0.03 ? `${esc(champ)} é mais forte no começo da partida; tente resolver cedo.` :
              late.a>early.a+0.03 ? `${esc(champ)} fica mais forte com o tempo; jogue seguro no início.` : `${esc(champ)} tem força parecida em toda a partida.`;
  }
  const g=r.guide, gl=(t,arr,cls="")=>arr&&arr.length?`<div class="gd-s ${cls}"><b>${t}</b><ul>${arr.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div>`:"";
  const guide=g?`<div class="gd"><h4>Como jogar contra ${esc(opp)}</h4>
      ${g.respect.length?`<div class="gd-s"><b>Habilidades para respeitar</b><div class="gd-r">${g.respect.map(s=>`<span class="gd-k"><i>${esc(s.key)}</i>${esc(s.name)}<small>${esc(s.what)}${s.cd?" · "+esc(s.cd):""}</small></span>`).join("")}</div></div>`:""}
      ${gl("Primeiros níveis",g.early)}${gl("Quando trocar",g.trade,"good")}${gl("Quando evitar",g.avoid,"bad")}${gl("Jungler",g.jungle)}</div>`:"";
  box.innerHTML=guide+`${rows.length||r.tip?`<h4>Tempo de força contra ${esc(opp)}</h4>`:""}
    ${rows.length?`<div class="pw">${rows.map(x=>`<div class="pw-col" title="${lbl(x.m)}"><div class="pw-bars"><i class="me" style="height:${Math.max(6,(x.a-0.35)*300)}%"></i>${x.b!=null?`<i class="op" style="height:${Math.max(6,(x.b-0.35)*300)}%"></i>`:""}</div><small>${lbl(x.m)}</small><b class="${x.a>=0.5?"good-t":"bad-t"}">${(x.a*100).toFixed(0)}%</b></div>`).join("")}</div>
      <p class="rp-sub"><span class="lg me"></span>${esc(champ)} <span class="lg op"></span>${esc(opp)}. ${verdict}</p>`:""}
    ${r.tip?`<h4 style="margin-top:10px">Dica do confronto (OP.GG, em inglês)</h4><p class="tip">${esc(r.tip)}</p>`:""}`;
}

/* ---------- temas, arte de fundo, sons e atalhos ---------- */
const PAL_KEYS=["--gold","--gold-dim","--good","--bad","--abyss","--deep","--deep2","--line","--parch","--muted"];
function applyLook(l){
  if(!l) return;
  const th=(l.theme&&l.theme!=="hextech")?l.theme:"padrao";
  document.body.dataset.theme = th;
  const pal = th==="skin" ? l.palette : null;
  PAL_KEYS.forEach(k=>{ if(pal&&pal[k]) document.body.style.setProperty(k,pal[k]); else document.body.style.removeProperty(k); });
  document.querySelectorAll("#themeSeg button").forEach(b=>b.setAttribute("aria-pressed", String(b.dataset.theme===th)));
  const tn=$("themeNote"); if(tn) tn.textContent = th==="skin" ? (l.bg ? (pal ? `Cores tiradas da arte de ${l.bg}${l.bgSkinName?" · "+l.bgSkinName:""}.` : "Lendo as cores da skin…") : "Escolha uma arte de fundo para o tema usar as cores dela.") : "";
  const bg=$("bgArt"), sk=l.bgSkin||0;
  $("bgName").textContent = l.bg ? l.bg+(sk&&l.bgSkinName?` · ${l.bgSkinName}`:"") : "nenhuma";
  $("bgSkin").hidden=!l.bg;
  if(l.bg){
    const alias=l.bgAlias || aliasOf(l.bg), key=`${alias}_${sk}`, base=S.state&&S.state.imgBase;
    const hi = base ? `${base}/img/skinsplash/${key}` : `${DD}/img/champion/splash/${key}.jpg`;
    const lo = `${DD}/img/champion/loading/${key}.jpg`;
    if(bg.dataset.key!==key){
      bg.dataset.key=key;
      // primeiro a imagem pequena (já vista na prévia), depois troca pela arte grande quando ela chegar
      bg.style.backgroundImage=`url("${lo}")`; bg.classList.add("lowres");
      const im=new Image(); im.onload=()=>{ if(bg.dataset.key===key){ bg.style.backgroundImage=`url("${hi}")`; bg.classList.remove("lowres"); } };
      im.onerror=()=>{ if(bg.dataset.key===key && base){ const alt=`${DD}/img/champion/splash/${key}.jpg`; const i2=new Image(); i2.onload=()=>{ if(bg.dataset.key===key){ bg.style.backgroundImage=`url("${alt}")`; bg.classList.remove("lowres"); } }; i2.src=alt; } };
      im.src=hi;
    }
    bg.classList.add("on");
  } else { bg.classList.remove("on"); bg.dataset.key=""; }
  if(document.activeElement!==$("vol")){ $("vol").value=l.volume; $("volV").textContent=l.volume+"%"; }
}
$("themeSeg").addEventListener("click", async e=>{ const b=e.target.closest("[data-theme]"); if(!b) return; S.state.look.theme=b.dataset.theme; applyLook(S.state.look); await api("set_look",{theme:b.dataset.theme}); sfx("ping"); });
$("bgPick").addEventListener("click", ()=>openPicker("Arte de fundo", async c=>{ await api("set_look",{bg:c}); Object.assign(S.state.look,{bg:c,bgAlias:"",bgSkin:0,bgSkinName:""}); applyLook(S.state.look); openSkins(c); }, []));
$("bgSkin").addEventListener("click", ()=>S.state.look.bg && openSkins(S.state.look.bg));
async function openSkins(champ){
  const m=$("skinModal"); m.hidden=false; $("skinTitle").textContent=`Versões de ${champ}`;
  $("skinList").innerHTML=`<div class="modes-load"><span class="spin"></span> Buscando as skins…</div>`; $("skinPrev").innerHTML="";
  const r=await api("champion_skins", champ);
  if(!r.ok){ $("skinList").innerHTML=`<p class="rp-sub">${esc(r.msg)}</p>`; return; }
  const cur=r.current??0;
  $("skinList").innerHTML=r.skins.map(s=>`<button class="skl${s.num===cur?" on":""}" data-num="${s.num}" data-name="${esc(s.name)}" role="option" aria-selected="${s.num===cur}">${esc(s.name)}</button>`).join("");
  $("skinCount").textContent=`${r.skins.length} versões`;
  const preview=(num,name)=>{ const url=`${DD}/img/champion/loading/${r.alias}_${num}.jpg`;
    $("skinPrev").innerHTML=`<div class="skp-img"><span class="spin"></span><img src="${esc(url)}" alt="" onload="this.classList.add('in')" onerror="if(!this.dataset.t){this.dataset.t=1;this.src='${DD}/img/champion/splash/${r.alias}_${num}.jpg';this.style.objectPosition='center 20%'}else this.closest('.skp-img').classList.add('fail')"></div><b>${esc(name)}</b>`; };
  preview(cur, (r.skins.find(s=>s.num===cur)||r.skins[0]||{}).name||"");
  let hoverT;
  $("skinList").onmouseover=e=>{ const b=e.target.closest(".skl"); if(!b) return; clearTimeout(hoverT); hoverT=setTimeout(()=>preview(+b.dataset.num,b.dataset.name),120); };
  $("skinList").onmouseleave=()=>{ clearTimeout(hoverT); const on=document.querySelector(".skl.on"); if(on) preview(+on.dataset.num,on.dataset.name); };
  $("skinList").onclick=async e=>{ const b=e.target.closest(".skl"); if(!b) return;
    document.querySelectorAll(".skl.on").forEach(x=>{x.classList.remove("on");x.setAttribute("aria-selected","false");}); b.classList.add("on"); b.setAttribute("aria-selected","true");
    preview(+b.dataset.num,b.dataset.name);
    await api("set_look",{skin:+b.dataset.num, skinName:b.dataset.name}); Object.assign(S.state.look,{bgSkin:+b.dataset.num,bgSkinName:+b.dataset.num?b.dataset.name:""}); applyLook(S.state.look); sfx("ping"); };
}
$("bgClear").addEventListener("click", async ()=>{ await api("set_look",{bg:""}); S.state.look.bg=""; applyLook(S.state.look); });
$("vol").addEventListener("input", e=>{ $("volV").textContent=e.target.value+"%"; });
$("vol").addEventListener("change", async e=>{ S.state.look.volume=+e.target.value; await api("set_look",{volume:+e.target.value}); sfx("ping"); });
let AC=null;
function sfx(kind){
  const vol=(S.state&&S.state.look?S.state.look.volume:40)/100; if(!vol) return;
  try{ AC = AC || new (window.AudioContext||window.webkitAudioContext)(); }catch(e){ return; }
  const t0=AC.currentTime, out=AC.createGain(); out.gain.value=vol*0.35; out.connect(AC.destination);
  const tone=(f,start,dur,type="sine",g=1,slide)=>{ const o=AC.createOscillator(), e=AC.createGain(); o.type=type; o.frequency.setValueAtTime(f,t0+start);
    if(slide) o.frequency.exponentialRampToValueAtTime(slide,t0+start+dur); e.gain.setValueAtTime(0,t0+start); e.gain.linearRampToValueAtTime(g,t0+start+.015);
    e.gain.exponentialRampToValueAtTime(.001,t0+start+dur); o.connect(e); e.connect(out); o.start(t0+start); o.stop(t0+start+dur+.05); };
  if(kind==="start"){ tone(523,0,.35,"triangle",.8); tone(784,.12,.45,"triangle",.7); tone(1047,.24,.6,"sine",.5); }
  else if(kind==="best"){ tone(880,0,.25,"sine",.6); tone(1320,.08,.35,"sine",.4); }
  else if(kind==="dodge"){ tone(220,0,.5,"sawtooth",.5,70); tone(160,.05,.6,"square",.25,60); }
  else { tone(988,0,.18,"sine",.5); }
}
/* atalhos de tela: Ctrl+1 a Ctrl+9 seguem a ordem da barra lateral (a dica de cada ícone mostra o atalho) */
const NAV_VIEWS=()=>[...document.querySelectorAll(".rail .nav[data-view]")].map(n=>n.dataset.view);
document.querySelectorAll(".rail .nav[data-view]").forEach((n,i)=>{ if(i<9) n.setAttribute("aria-keyshortcuts", "Control+"+(i+1));
  const t=n.querySelector(".tip"); if(t && i<9) t.dataset.key=`Ctrl ${i+1}`; });
document.addEventListener("keydown", e=>{
  if(e.key==="Escape" && document.body.classList.contains("touch") && !document.querySelector(".prof-dlg,#cbDlg,[role=dialog]:not([hidden])")){ setCompact(false); return; }
  if(!e.ctrlKey || e.altKey) return;
  const k=e.key.toLowerCase();
  if(k==="r"){ e.preventDefault(); const b=[...document.querySelectorAll(".view.on .btn")].find(x=>x.textContent.includes("Aplicar runas")); if(b) b.click(); else toast("Nenhuma página de runas na tela agora.", true); }
  else if(/^[1-9]$/.test(k) && !e.shiftKey){ const n=NAV_VIEWS()[+k-1]; if(n){ e.preventDefault(); show(n); } }
  else if(k===","){ e.preventDefault(); show("settings"); }
  else if(k==="/"){ e.preventDefault(); toast("Atalhos: Ctrl+1 a Ctrl+9 trocam de tela, Ctrl+, abre as configurações, Ctrl+R aplica as runas, Ctrl+T abre o TFT, Ctrl+M liga a tela de toque."); }
  else if(k==="t"){ e.preventDefault(); api("open_tft_overlay"); }
  else if(k==="m"){ e.preventDefault(); setCompact(!document.body.classList.contains("touch")); }
});
