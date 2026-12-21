/* Dados vindos do programa e a tela de seleção de campeões. */
/* ---------------- dados ---------------- */
async function loadChamps(){
  const r = await api("get_champions");
  S.ddVer = r.version; S.champs = r.champions; S.byNorm = {};
  for(const c of S.champs){ S.byNorm[norm(c.name)] = c; S.byNorm[norm(c.alias)] = c; }
}
async function poll(){
  try{
    const st = await api("get_state");
    if(st.champsRev !== S.champsRev){ const patch=S.champsRev!==-1; S.champsRev = st.champsRev; await loadChamps(); S.lastPoolKey=""; S.lastLiveKey="";
      if(patch){ S.tft=null; S.tset=null; S.taug=null; if(S.it) S.it.data=null; } }  // patch novo: esquece o que foi baixado antes
    // comps do TFT com mais de 3 h nesta sessão: busca de novo na próxima vez que abrir a página
    if(S.tft && S.tftAt && Date.now()-S.tftAt>3*3600e3){ S.tftAt=0; if(S.view==="tft") loadTft(true); else S.tft=null; }
    const started = !(S.state && S.state.live) && st.live;
    S.state = st;
    if(st.look && JSON.stringify(st.look)!==S.lookKey){ S.lookKey=JSON.stringify(st.look); applyLook(st.look); }
    if(st.arenaFocus && st.arenaFocus.n!==S.arenaFocusN){ const first=S.arenaFocusN===undefined; S.arenaFocusN=st.arenaFocus.n; if(!first) openModeChamp("arena", st.arenaFocus.champ); }
    const inSel = !!(st.live && !st.live.inGame); if(inSel && !S.wasInSel) sfx("start"); S.wasInSel = inSel;
    if(st.dodge){ if(S.dodgeAt===undefined) S.dodgeAt = st.dodge.at;
      else if(st.dodge.at && st.dodge.at !== S.dodgeAt){ S.dodgeAt = st.dodge.at; if(Date.now()/1000 - st.dodge.at < 15) playDodge(st.dodge.requeue); } }
    if(st.live && st.live.inGame && !S.ingameShown){ S.ingameShown = true; if(!st.live.ingameSR && S.view!=="live") show("live"); }
    if(st.live && st.live.ingameSR){ const k=st.live.ingameSR.name+"|"+st.live.ingameSR.pos;
      if(S.ingameSRShown !== k){ S.ingameSRShown = k; if(S.view!=="live") show("live"); } }  // resumo da partida na janela grande
    if(!(st.live && st.live.inGame)) S.ingameShown = false;
    { const rr=st.reportReady, el=$("repReady");
      if(rr && !el){ const d=document.createElement("div"); d.id="repReady"; d.className="rep-ready";
        d.innerHTML=`<span class="face">${pic(rr.champ.name,"icon",rr.champ.alias)}</span><div><b>Relatório da partida pronto</b><small>${rr.win?"Vitória":"Derrota"} de ${esc(rr.champ.name)}</small></div><button class="btn primary">Ver</button><button class="btn" aria-label="Fechar">×</button>`;
        const [ver,fechar]=d.querySelectorAll("button");
        ver.onclick=()=>{ api("report_seen", rr.id); d.remove(); openPostGame(rr.id); };
        fechar.onclick=()=>{ api("report_seen", rr.id); d.remove(); };
        document.body.appendChild(d); }
      else if(!rr && el) el.remove(); }
    if(st.newPatch && st.newPatch.to!==S.newPatchSeen){ const first=S.newPatchSeen===undefined; S.newPatchSeen=st.newPatch.to;
      if(!first || Date.now()/1000-st.newPatch.t<600){ api("patch_notes_index", true).then(r=>{ const v=r.ok&&r.patches[0]?r.patches[0].v:st.newPatch.to.split(".").slice(0,2).join("."); toast(`Patch novo (${v}): as notas completas estão em Histórico → Notas do patch.`); S.ph.sel=null; S.ph.idx=null; S.ph.notes={}; if(S.histTab==="patch") loadPatches(); }); } }
    if(S.startApplied === undefined){ S.startApplied = true; const v = st.startView;
      if(v && v!=="live" && st.phase!=="ChampSelect" && document.querySelector(`.nav[data-view="${v}"]`)) show(v); }
    if(S.lang === undefined){ S.lang = st.lang||"pt"; document.querySelectorAll("#langSeg button").forEach(b=>b.setAttribute("aria-pressed", String(b.dataset.lang===S.lang)));
      if(S.lang!=="pt") api("i18n_names", S.lang).then(names=>I18N.start(S.lang, names)).catch(()=>I18N.start(S.lang, {})); }  // não segura a tela
    if(st.fx !== S.fx){ S.fx = st.fx; setFxLevel(st.fx); document.querySelectorAll("#fxSeg button").forEach(b=>b.setAttribute("aria-pressed", String(b.dataset.fx===st.fx))); }
    if(started && S.view!=="live") show("live");   // seleção começou: vai para a tela certa
    renderStatus(); fillForms(); renderView();
    const se=st.stats; if(se.event_id!==S.lastEvent){ if(S.lastEvent && se.msg) toast(se.msg, !!se.error); S.lastEvent=se.event_id; }
    if(S.drawerChamp) renderDrawer();
  }catch(e){ console.error(e); }
  setTimeout(poll, document.hidden ? 3000 : 1000);  // minimizado: pergunta menos vezes
}

let updDismissed=false;
function renderUpdate(){
  const u=S.state.update, bar=$("updBar");
  if(!u || updDismissed){ bar.hidden=true; return; }
  bar.hidden=false;
  const busy=u.state==="downloading"||u.state==="installing";
  const label=u.state==="downloading"?"Baixando…":u.state==="installing"?"Instalando…":"Atualizar agora";
  const html=`<span>Versão <b>${esc(u.version)}</b> disponível.</span><button class="btn primary" id="updGo" ${busy?"disabled":""}>${label}</button>${busy?"":`<button class="link" id="updLater">Depois</button>`}`;
  if(bar.dataset.html!==html){ bar.innerHTML=html; bar.dataset.html=html;
    $("updGo").onclick=async()=>{ const r=await api("install_update"); toast(r.msg,!r.ok); };
    if($("updLater")) $("updLater").onclick=()=>{ updDismissed=true; bar.hidden=true; }; }
}
function renderStatus(){
  renderUpdate();
  const st=S.state.status, c=$("conn");
  c.className="conn "+(st.level||"warn"); c.title=st.text;
}

/* ---------------- seleção ---------------- */
function renderLive(){
  const L = S.state.live;
  const key = JSON.stringify([L, S.focus, S.state.status.text, S.state.pool, S.state.lastGame, L?null:S.state.me, L?null:S.state.patchMine]);
  if(key===S.lastLiveKey) return;
  // dados do OP.GG chegando aos poucos: redesenha no máximo a cada 2 s; picks e bans aparecem na hora
  const sessKey = JSON.stringify(L && [L.enemies, L.allies, L.teamPicks, L.banned, L.phase, L.myAction, L.mode, L.position, L.lane, L.inGame, L.teamBanHover,
    L.arenaPicked && L.arenaPicked.name, (L.results||[]).slice(0,1).map(r=>r.champ), S.focus]);
  const now = performance.now();
  if(sessKey === S.lastSessKey && now - (S.lastLiveAt||0) < 2000) return;
  S.lastSessKey = sessKey; S.lastLiveAt = now;
  S.lastLiveKey = key;
  const box = $("live");
  if(!L){ S.focus=null; S.lastBest=null; $("backdrop").style.backgroundImage=""; box.innerHTML = waitingHtml(); return; }

  if(L.ingameSR){
    // partida do Rift em andamento: resumo ao vivo na janela grande (farm, ouro, confronto e itens dos times)
    const k = L.ingameSR.name+"|"+L.ingameSR.pos;
    if(S.ingameOpened !== k || !$("lgBody")){ S.ingameOpened = k; box.innerHTML = liveGameShell(L.ingameSR); }
    startLiveGame();
    return;
  }
  stopLiveGame();
  if(L.mode && L.mode!=="sr"){ box.innerHTML = modeHtml(L); afterModeRender(L);
    const mb=(L.results&&L.results[0]&&L.results[0].champ)||(L.arenaPicked&&L.arenaPicked.name)||"";
    if(mb && mb!==S.lastModeBest){ S.lastModeBest=mb; revealHero();
      const ap=box.querySelector(".arena-pick .ap-art"); if(ap&&window.fxBurst){ const r=ap.getBoundingClientRect(); setTimeout(()=>fxBurst(r.left+r.width/2,r.top+r.height/2,60),200); } }
    return; }
  const results = L.results;
  if(S.focus && !results.find(r=>r.champ===S.focus)) S.focus=null;
  const best = results[0];
  const shown = (S.focus && results.find(r=>r.champ===S.focus)) || best;

  let html = `<div class="view-head"><div><h1>Seleção de campeões</h1>
      <p>Você joga de ${esc(L.posLabel)}.${L.posHasPool?"":" Sem lista para essa posição, então entram todos os seus campeões."}</p></div>
      <div class="status-line">${esc(S.state.status.text)}</div></div>`;

  // banidos em destaque, e o que saiu da sua lista com campeões parecidos
  if(L.banned.length) html += `<div class="banbar" aria-label="Campeões banidos"><span class="bb-l">Banidos</span>${L.banned.map(c=>`<span class="bb" title="${esc(c.name)} banido">${pic(c.name,"icon",c.alias)}<i aria-hidden="true"></i><small>${esc(c.name)}</small></span>`).join("")}</div>`;
  if((L.lost||[]).length) html += `<div class="lostbar">${L.lost.map(l=>`<div class="lb"><span class="face">${pic(l.name,"icon",l.alias)}</span><span><b>${esc(l.name)}</b> saiu (${esc(l.why)}). Parecidos ainda livres:</span>${l.similar.map(x=>`<button class="lb-s" onclick="openChamp(${esc(JSON.stringify(x.name))},'${L.position}')" title="Ver ${esc(x.name)}">${pic(x.name,"icon",x.alias)}${esc(x.name)}${x.inPool?' <small>na sua lista</small>':""}</button>`).join("")}</div>`).join("")}</div>`;

  // inimigos
  const shownName = shown ? shown.champ : "";
  const slots = [];
  for(let i=0;i<5;i++){
    const e = L.enemies[i];
    if(!e){ slots.push(`<div class="hex empty"><div class="shape"></div><div class="nm">${i===0&&!L.enemies.length?"Aguardando":""}</div></div>`); continue; }
    const lane = L.lane && norm(L.lane)===norm(e.name);
    slots.push(`<div class="hex${lane?" lane":""}" title="Comparar ${esc(shownName)} com ${esc(e.name)}${lane?" (provável adversário de rota)":""}" role="button" tabindex="0" onclick="openCompare(${esc(JSON.stringify(shownName))},${esc(JSON.stringify(e.name))},'${L.position}')">
      <div class="shape">${pic(e.name,"icon",e.alias)}</div><div class="nm">${lane?"rota: ":""}${esc(e.name)}</div></div>`);
  }
  html += `<div class="enemy-row"><div class="lbl">Time inimigo</div><div class="hexes">${slots.join("")}</div></div>`;
  const myBan = L.myAction==="ban";
  if((L.bans||[]).length && (myBan || !L.enemies.length)){
    html += `<div class="bans${myBan?" turn":""}"><div class="bl"><span>${myBan?"<b>Sua vez de banir.</b> ":""}${(L.bansFor||[]).length?`Sugestões de ban contra os picks marcados: ${L.bansFor.map(b=>`<b>${esc(b.name)}</b>${b.me?" (você)":""} no ${esc(b.posLabel)}`).join(", ")}`:`Sugestões de ban: quem mais atrapalha a sua lista no ${esc(L.posLabel)}, pelo meta e pelo seu histórico`}</span><span>OP.GG</span></div>
      ${(L.teamBanHover||[]).length?`<p class="ban-team">Seu time já está marcando para banir: ${L.teamBanHover.map(c=>`<b>${esc(c.name)}</b>`).join(", ")}. Ficou fora das sugestões.</p>`:""}
      ${L.bans.map(b=>`<div class="ban" title="Clique para ver o confronto" onclick="openCompare(${esc(JSON.stringify(shownName||""))},${esc(JSON.stringify(b.name))},'${L.position}')">
        <div class="face">${pic(b.name,"icon",b.alias)}</div><div><b>${esc(b.name)}</b><small>${b.personal?`<span class="bad-t">${esc(b.personal)}</span>${b.reason?"; ":""}`:""}${b.reason?`difícil para ${esc(b.reason)}`:b.personal?"":"forte contra a sua lista"}</small></div></div>`).join("")}</div>`;
  }
  html += teamCompHtml(L.comp, L.position, !!L.compPick);
  html += compPickHtml(L);
  html += friendsHtml(L);

  if(!shown){
    html += `<div class="waiting"><h2>Nenhum campeão seu disponível</h2>
      <p>Todos os campeões da sua lista para essa posição foram banidos, escolhidos ou você não tem. Adicione mais em Seus campeões.</p>
      <button class="btn primary" onclick="show('pool')">Abrir seus campeões</button></div>`;
    html += laneCountersHtml(L);
  } else {
    const isBest = shown===best;
    const swap = S.lastBest !== shown.champ;
    S.lastBest = shown.champ; S.pendingReveal = swap;
    $("backdrop").style.backgroundImage = `url("${imgUrl(shown.alias,"splash")}"),url("${ddUrl(shown.alias,"splash")}")`;
    const maxAbs = Math.max(4, ...PARTS.map(([k])=>Math.abs(shown.parts[k]||0)));
    const rows = PARTS.filter(([k])=>Math.abs(shown.parts[k]||0)>=0.05 || k==="base" || k==="comfort").map(([k,label])=>{
      const v = shown.parts[k]||0, w = Math.min(50, Math.abs(v)/maxAbs*50);
      return `<div class="k">${label}</div><div class="bar"><i class="${v>=0?"pos":"neg"}" style="width:${w}%"></i></div><div class="v ${v>=0.05?"good-t":v<=-0.05?"bad-t":""}">${fmt(v)}</div>`;
    }).join("");
    html += `<div class="hero">
      <div class="art${swap?" swap":""}" role="button" tabindex="0" title="Ver runas e itens de ${esc(shown.champ)}" onclick="openChamp(${esc(JSON.stringify(shown.champ))},'${L.position}')">${pic(shown.champ,"loading",shown.alias)}<div class="art-tag">${isBest?"Melhor escolha":"Alternativa"}</div><span class="pic-cta">Ver build completa</span></div>
      <div>
        <div class="kicker">${isBest?"Melhor escolha para você agora":`Comparando com ${esc(best.champ)} <button onclick="focusOn(null)">Voltar para a melhor</button>`}</div>
        <h2 class="champ-name">${esc(shown.champ)} <button class="prof-btn" onclick="openProfile(${esc(JSON.stringify(shown.champ))})" title="História, relações e vídeos">Perfil do campeão</button></h2>
        ${pickWarnings(L, shown)}
        <div class="verdict"><div class="adv ${tone(shown.score)}">${fmt(shown.score)}</div>
          <div class="adv-label">Vantagem estimada, em pontos de chance de vitória</div>${stars(shown.comfort)}</div>
        <div class="breakdown" aria-label="De onde vem a nota">${rows}</div>
        ${L.lane && L.lane!==shown.champ ? `<button class="duel-link" onclick="openCompare(${esc(JSON.stringify(shown.champ))},${esc(JSON.stringify(L.lane))},'${L.position}')">Ver o confronto ${esc(shown.champ)} x ${esc(L.lane)} em detalhe</button>`
          : `<button class="duel-link" onclick="openStyles(${esc(JSON.stringify(shown.champ))},'${L.position}')">Formas de jogar ${esc(shown.champ)}</button>`}
        ${L.source==="opgg" && L.position && L.enemies.length ? `<div class="game-rune" id="gameRune" data-key="${esc([shown.champ,L.position,L.lane||"",L.enemies.map(e=>e.name).join(","),L.allies.map(a=>a.name).join(",")].join("|"))}"></div>`:""}
        ${L.position && L.enemies.length && !(L.myChampion && L.myChampion.name===shown.champ) ? gameBuildBox(shown.champ, L.position, L.enemies.map(e=>e.name), L.allies.map(a=>a.name)) : ""}
        ${L.lane && L.lane!==shown.champ && L.source==="opgg" ? `<div class="hero-build" id="heroBuild" data-key="${esc([shown.champ,L.lane,L.position].join("|"))}"></div><div class="insights" id="insights" data-key="${esc([shown.champ,L.lane,L.position].join("|"))}"></div>`:""}
        ${L.hasStats ? `<ul class="reasons">${shown.reasons.map(r=>`<li>${esc(r)}</li>`).join("")}</ul>${L.source==="opgg"?`<p class="credit">Estatísticas: OP.GG${L.statsLoading?" (baixando…)":ago(S.state.opgg&&S.state.opgg.updated)}</p>`:""}`
          : `<p class="no-stats">Ainda sem estatísticas: a nota usa só o seu domínio e os seus ajustes. <button onclick="show('stats')">Baixar partidas</button> para comparar matchups de verdade.</p>`}
      </div></div>`;
    html += laneCountersHtml(L);
    if(results.length>1){
      html += `<div class="alts-head">Outras opções da sua lista. Clique para comparar.</div><div class="alts">` +
        results.slice(0,7).map(r => r===best && !S.focus ? "" : `<button class="alt" aria-pressed="${r.champ===shown.champ}" onclick="focusOn(${esc(JSON.stringify(r.champ))})">
          <div class="pic">${pic(r.champ,"tiles",r.alias)}</div>
          <div class="meta"><b>${esc(r.champ)}</b><span class="${tone(r.score)}-t">${fmt(r.score)}</span></div></button>`).join("") + `</div>`;
    }
  }
  if(L.duo && L.duo.partner) html += `<section class="duo-live" id="duoLive" data-key="${esc([L.duo.partner.name,L.duo.pos,L.position].join("|"))}"><h4>Combina com ${esc(L.duo.partner.name)}</h4><div class="modes-load"><span class="spin"></span> Buscando as duplas…</div></section>`;
  html += teamsHtml(L.comp && L.comp.teams);
  const out = [...L.allies.map(c=>[c,"aliado"]), ...L.notOwned.map(c=>[c,"você não tem"])];
  if(out.length) html += `<div class="out">Fora da conta:${out.map(([c,why])=>`<span class="chip" title="${why}">${pic(c.name,"icon",c.alias)}${esc(c.name)}</span>`).join("")}</div>`;
  if(L.myChampion && L.myChampion.name){
    const mc=L.myChampion, k=[mc.name,L.lane||"",L.position].join("|");
    html = `<section class="mypick" id="myPick" data-key="${esc(k)}"><div class="mp-face">${pic(mc.name,"icon",mc.alias)}</div>
      <div class="mp-body"><span class="mp-k">${mc.locked?"Você travou":"Você está escolhendo"}</span><h3>${esc(mc.name)}</h3>
      ${L.enemies.length ? gameBuildBox(mc.name, L.position, L.enemies.map(e=>e.name), L.allies.map(a=>a.name)) : ""}
      <div id="myBuild"><p class="rp-sub"><span class="spin"></span>Buscando runas e feitiços…</p></div></div>
      <button class="btn" onclick="openChamp(${esc(JSON.stringify(mc.name))},'${L.position}')">Build completa</button></section>` + html;
  }
  box.innerHTML = html;
  if(L.myChampion && L.myChampion.name) loadMyBuild(L.myChampion.name, L.lane, L.position);
  if(S.pendingReveal){ S.pendingReveal=false; revealHero(); }
  markNewEnemies();
  const dl=$("duoLive"); if(dl) loadDuoLive(dl);
  const gr=$("gameRune"); if(gr) loadGameRune(gr.dataset.key);
  loadGameBuilds();
  document.querySelectorAll(".fr-build").forEach(b=>{ const c=b.dataset.champ, p=b.dataset.pos;
    pickBuild(()=>b.isConnected&&b.dataset.champ===c?b.querySelector(".fr-bb"):null, c, "", p, true); });
  const hb=$("heroBuild"); if(hb){ const [c,o,p]=hb.dataset.key.split("|"); loadHeroBuild(c,o,p); loadMatchupInsights(c,o,p); }
}
function laneCountersHtml(L){
  let html='';
  const LC = L.laneCounters;
  if(LC && LC.vs && LC.vs.name){
    const pct = v => v.toFixed(1).replace(".",",")+"%";
    html += `<section class="counters" aria-label="Counters contra ${esc(LC.vs.name)}">
      <div class="ct-head"><div class="ct-vs">${pic(LC.vs.name,"icon",LC.vs.alias)}</div>
        <div><span class="ct-kicker">Provável oponente na sua rota</span><h3>Melhores counters contra ${esc(LC.vs.name)}</h3>
        <p>Quem mais vence ${esc(LC.vs.name)} em ${esc(L.posLabel)}, pelas partidas do OP.GG. Clique para comparar.</p></div></div>
      ${LC.loading ? `<div class="ct-grid">${'<div class="skel ct-skel"></div>'.repeat(6)}</div>`
        : LC.list.length ? `<div class="ct-grid">${LC.list.map((c,i)=>`<div class="ct${i===0?" top":""}${c.owned?"":" locked"}">
          <button class="ct-main" onclick="openCompare(${esc(JSON.stringify(c.name))},${esc(JSON.stringify(LC.vs.name))},'${L.position}')" title="Comparar ${esc(c.name)} x ${esc(LC.vs.name)}">
            <div class="ct-pic">${pic(c.name,"tiles",c.alias)}<span class="ct-rank">${i+1}</span></div>
            <b>${esc(c.name)}</b>
            <span class="ct-wr">${pct(c.wr)}</span><small>de vitória em ${c.games.toLocaleString("pt-BR")} jogos</small>
            <div class="ct-bar"><i style="width:${Math.max(4,Math.min(100,(c.wr-40)*5))}%"></i></div>
          </button>
          <button class="ct-build" onclick="openChamp(${esc(JSON.stringify(c.name))},'${L.position}')">Ver build</button>
          ${c.inPool ? `<span class="tagx me">Na sua lista</span>` : c.owned ? `<button class="ct-add" onclick="addCounter(${esc(JSON.stringify(c.name))},'${L.position}')">+ Adicionar à lista</button>` : `<span class="tagx">você não tem</span>`}
        </div>`).join("")}</div>`
        : `<p class="no-stats">O OP.GG ainda não tem jogos suficientes de ${esc(LC.vs.name)} nessa rota para listar counters.</p>`}
    </section>`;
  }
  return html;
}

/* ---------- seu grupo (duo/squad): campeão e runas para os amigos que caíram no seu time ---------- */
function friendsHtml(L){
  const F=L.friends||[]; if(!F.length) return "";
  S.frFocus=S.frFocus||{};
  const card=(f,i)=>{
    const chosen=f.champ&&f.champ.name;
    const focus=S.frFocus[f.name+"|"+f.position];
    const P=f.pick, picks=[...((P&&P.mine)||[]).map(c=>({...c,k:"mine"})),...((P&&P.overall)||[]).slice(0,2).map(c=>({...c,k:"all"}))];
    const runeFor=chosen||focus||(picks[0]&&picks[0].name)||"";
    const sug=picks.length?`<div class="fr-picks">${picks.map(c=>`<button class="fr-p${c.name===runeFor?" on":""}" title="Ver as runas de ${esc(c.name)} para ${esc(f.name)}"
        onclick="S.frFocus[${esc(JSON.stringify(f.name+"|"+f.position))}]=${esc(JSON.stringify(c.name))};S.lastLiveKey=null;S.lastSessKey=null;renderLive()">
        <span class="face">${pic(c.name,"icon",c.alias)}</span><span class="fr-pn"><b>${esc(c.name)}</b><small>${c.k==="mine"?"ele joga bastante":"ideia fora do que ele joga"}${(c.why||[])[0]?` · ${esc(c.why[0])}`:""}</small></span></button>`).join("")}</div>`
      : (f.played||[]).length?`<div class="fr-picks">${f.played.slice(0,3).map(c=>`<span class="fr-p"><span class="face">${pic(c.name,"icon",c.alias)}</span><span class="fr-pn"><b>${esc(c.name)}</b><small>${c.games} jogo${c.games>1?"s":""} recentes, ${Math.round(c.wins/c.games*100)}% de vitória</small></span></span>`).join("")}</div>`
      : `<p class="rp-sub">${f.loading?`<span class="spin"></span> Lendo as últimas partidas de ${esc(f.name)}…`:"Sem partidas recentes nessa rota: a sugestão aparece quando o inimigo começar a escolher."}</p>`;
    return `<div class="fr-card">
      <div class="fr-h"><span class="face">${chosen?pic(f.champ.name,"icon",f.champ.alias):`<i class="fr-q">?</i>`}</span>
        <div><b class="pii">${esc(f.name)}</b><small>${esc(f.posLabel)}${chosen?` · ${f.champ.locked?"travou":"marcou"} ${esc(chosen)}`:" · ainda escolhendo"}</small></div></div>
      ${chosen?"":`<h5>Melhor para ${esc(f.name)}</h5>${sug}`}
      ${runeFor&&f.position?`<div class="fr-build" data-champ="${esc(runeFor)}" data-pos="${esc(f.position)}"><div class="fr-rh"><b>${chosen?"Build":"Build se escolher"} ${esc(runeFor)}</b></div><div class="fr-bb"><p class="rp-sub"><span class="spin"></span> Buscando runas, feitiços e habilidades…</p></div></div>`:""}
    </div>`;
  };
  return `<section class="friends" aria-label="Seu grupo">
    <div class="cpk-h"><h3>${F.length>1?"Seu grupo":"Seu duo"}</h3><span class="rp-sub">Campeão, runas, feitiços, habilidades e itens para ${F.length>1?"seus amigos":esc(F[0].name)}, como os seus</span></div>
    <div class="fr-grid">${F.map(card).join("")}</div></section>`;
}
async function copyFriendRunes(b){
  const t=b.dataset.text;
  try{ await navigator.clipboard.writeText(t); }catch(e){ const a=document.createElement("textarea"); a.value=t; document.body.appendChild(a); a.select(); try{document.execCommand("copy");}catch(_){} a.remove(); }
  toast("Copiado: cole no chat do jogo para o seu amigo.");
}

/* avisos antes de travar: aliado com o mouse no mesmo campeão e poucas partidas suas numa ranqueada */
function pickWarnings(L, shown){
  const out=[];
  const hov=(L.teamPicks||[]).find(t=>!t.me && !t.locked && norm(t.name)===norm(shown.champ));
  if(hov) out.push(`Um aliado${hov.position?` (${esc(POS.find(p=>p[0]===hov.position)?.[1]||hov.position)})`:""} está com o mouse em ${esc(shown.champ)}, mas ainda não travou. Combine no chat antes de escolher.`);
  if(L.queueKind==="ranked" && (shown.myGames||0)<3 && !(L.myChampion&&L.myChampion.locked))
    out.push(shown.myGames ? `Você tem só ${shown.myGames} partida${shown.myGames===1?"":"s"} de ${esc(shown.champ)}. Numa ranqueada, um campeão que você domina costuma render mais.`
      : `Nenhuma partida sua de ${esc(shown.champ)} encontrada. Numa ranqueada, considere um campeão que você já joga.`);
  return out.map(t=>`<p class="pick-warn">${t}</p>`).join("");
}

/* "atualizado há 3 h": quando os números do OP.GG foram baixados */
function ago(ts){
  if(!ts) return "";
  const m=Math.max(0, Math.round((Date.now()/1000-ts)/60));
  return `, atualizadas ${m<1?"agora":m<60?`há ${m} min`:m<48*60?`há ${Math.round(m/60)} h`:`há ${Math.round(m/1440)} dias`}`;
}
