/* Partida do Summoner's Rift em andamento, na janela grande: seu farm e ouro em tempo real, o confronto
   da rota (como jogar contra, build e primeiro item contra ele, bota contra o time inimigo) e os itens
   dos 10 jogadores. Tudo vem da API oficial da partida (porta 2999), que o jogo atualiza sozinho: não
   precisa apertar Tab. Nada aqui reage a picos de poder nem manda fazer jogadas, como pede a Riot. */
const LG = {timer: null, st: null, mu: {}, champ: "", pos: ""};

function liveGameShell(g){
  LG.champ = g.name; LG.pos = g.pos; LG.friends = g.friends || [];
  return `<div class="lgame">
    <div class="lg-head">
      <div class="lg-me"><span class="face">${pic(g.name,"icon",g.alias)}</span>
        <div><h1>${esc(g.name)} <span class="mode-badge">Partida em andamento</span></h1><p class="rp-sub" id="lgSub">Lendo a partida…</p></div></div>
      <div class="btns"><button class="btn" onclick="api('open_assist')">Janelinha por cima do jogo</button>
        <button class="btn primary" onclick="openChamp(${esc(JSON.stringify(g.name))},'${esc(g.pos||"")}')">Runas e itens de ${esc(g.name)}</button></div>
    </div>
    <div id="lgBody"><div class="modes-load"><span class="spin"></span> Esperando os dados da partida…</div></div>
  </div>`;
}

function startLiveGame(){
  if(LG.timer) return;
  const run = LG.timer = {};  // cada leitura espera a anterior terminar (nada se acumula se o jogo demorar)
  const tick = async () => {
    if(LG.timer!==run) return;
    if(!(S.state && S.state.live && S.state.live.ingameSR) || S.view!=="live"){ stopLiveGame(); return; }
    try{ LG.st = await api("assist_state"); }catch(e){ LG.st = {ok:false, msg:String(e)}; }
    if(LG.timer!==run) return;
    drawLiveGame();
    run.t = setTimeout(tick, document.hidden ? 5000 : 2000);
  };
  tick();
}
function stopLiveGame(){ if(LG.timer) clearTimeout(LG.timer.t); LG.timer = null; }

async function loadMatchup(opp){
  const key = LG.champ+"|"+opp+"|"+LG.pos;
  if(LG.mu[key]) return LG.mu[key];
  const m = LG.mu[key] = {loading: true};
  const pos = LG.pos || ({TOP:"top",JUNGLE:"jungle",MIDDLE:"middle",BOTTOM:"bottom",UTILITY:"utility"}[String(LG.st&&LG.st.position||"").toUpperCase()]||"");
  const [b, i] = await Promise.all([api("matchup_build", LG.champ, opp, pos).catch(()=>({ok:false})),
                                    api("matchup_insights", LG.champ, opp, pos).catch(()=>({ok:false}))]);
  Object.assign(m, {loading: false, build: b, ins: i});
  drawLiveGame();
  return m;
}

// página do campeão (runas, habilidades, itens) buscada uma vez por partida
function lgChampPage(champ, pos){
  LG.cp = LG.cp || {};
  const k = champ+"|"+(pos||"");
  if(k in LG.cp) return LG.cp[k];
  LG.cp[k] = null;
  api("champion_page", champ, pos||null).then(r=>{ LG.cp[k] = r && r.ok ? r : null; if(r && r.ok) drawLiveGame(); }).catch(()=>{});
  return null;
}
const lgNum = v => Number(v||0).toLocaleString("pt-BR");
const lgSign = v => (v>0?"+":"")+lgNum(v);
const itemIc = (i, cls="lg-it") => smallIcon("item", i.id, i.name, cls);

function drawLiveGame(){
  const body = $("lgBody"); if(!body) return;
  // com a lista de builds aberta, não redesenha (ela fechava sozinha a cada 2 s e não dava para escolher)
  const a = document.activeElement;
  if(a && a.classList && a.classList.contains("lg-sel") && body.contains(a) && Date.now()-(LG.selAt||0) < 10000) return;
  const st = LG.st;
  if(!st || !st.ok){ body.innerHTML = `<div class="modes-load">${esc((st&&st.msg)||"Esperando os dados da partida…")}</div>`; return; }
  const F = st.farm, L = st.lane, me = st.allies.find(p=>p.me) || {};
  $("lgSub").textContent = `${st.time} de jogo${st.position?" · "+({TOP:"Topo",JUNGLE:"Selva",MIDDLE:"Meio",BOTTOM:"Atirador",UTILITY:"Suporte"}[String(st.position).toUpperCase()]||st.position):""}${L?` · contra ${L.opp}`:""}${st.posGuess?" · rotas estimadas (a partida não informa)":""}`;

  // números grandes
  const tiles = [
    `<div class="lg-tile"><small>Tropas</small><b>${F?F.cs:me.cs||0}</b><span>${F?`${String(F.rate).replace(".",",")}/min · meta ${String(F.target).replace(".",",")}`:"Suporte: sem meta de farm"}</span>
      ${F&&F.expected>0?`<i class="lg-bar ${F.status}"><i style="width:${Math.min(100,Math.round(F.cs/Math.max(1,F.expected)*100))}%"></i></i>`:""}</div>`,
    `<div class="lg-tile"><small>Ouro no bolso</small><b class="gold-t">${lgNum(st.goldNow)}</b><span>Atualiza a cada 2 s</span></div>`,
    `<div class="lg-tile"><small>Abates / mortes / assistências</small><b>${me.k||0} / ${me.d||0} / ${me.a||0}</b><span>Nível ${me.level||1}</span></div>`,
    `<div class="lg-tile"><small>Ouro do time em itens</small><b class="${st.gold.diff>=0?"good-t":"bad-t"}">${lgSign(st.gold.diff)}</b><span>${lgNum(st.gold.mine)} × ${lgNum(st.gold.theirs)}</span></div>`,
  ].join("");

  // confronto da rota
  let lane = "";
  if(L){
    const m = LG.mu[LG.champ+"|"+L.opp+"|"+LG.pos] || null;
    if(!m) loadMatchup(L.opp);
    const hard = L.pred!=null && L.pred < 48.5;
    const cmp = (lab, v, fmt=lgSign) => `<div class="lg-cmp"><span>${lab}</span><b class="${v>0?"good-t":v<0?"bad-t":""}">${fmt(v)}</b></div>`;
    const oppAlias = (st.enemies.find(p=>p.champ===L.opp)||{}).alias;
    lane = `<section class="cp-box lg-lane">
      <h3><span class="face sm">${pic(L.opp,"icon",oppAlias)}</span> Seu confronto: ${esc(LG.champ)} × ${esc(L.opp)}</h3>
      ${L.pred!=null?`<p class="lg-pred ${hard?"hard":"easy"}">${hard?"Confronto difícil":"Confronto a seu favor"}: ${String(L.pred).replace(".",",")}% de vitória em ${lgNum(L.predGames)} partidas (OP.GG).</p>`:""}
      <div class="lg-cmps">${cmp("Tropas", L.cs)}${cmp("Nível", L.level)}${cmp("Ouro em itens", L.gold)}${cmp("Abates − mortes", L.kills - L.deaths)}</div>
      ${matchupHelp(m, L.opp, hard)}
    </section>`;
  }

  // build contra o adversário e bota contra o time
  const B = st.boots;
  const m = L ? LG.mu[LG.champ+"|"+L.opp+"|"+LG.pos] : null;
  const mb = m && m.build && m.build.ok ? m.build : null;
  const first = mb && (mb.core||[])[0];
  // build para este jogo (caminho certo para o time inimigo, ex.: Kayn vermelho contra Illaoi)
  const gbKey = gameBuildKey(LG.champ, LG.pos, st.enemies.map(p=>p.champ), st.allies.filter(p=>!p.me).map(p=>p.champ));
  const gb = S.gb && S.gb[gbKey];
  if(!gb) fetchGameBuild(gbKey).then(r=>{ if(r && r.ok) drawLiveGame(); });
  const gameBuild = gb && gb.ok ? `<section class="cp-box game-build">${gameBuildHtml(gb)}</section>` : "";
  const build = `<section class="cp-box lg-build"><h3>${L?`Build contra ${esc(L.opp)}`:"Build"}</h3>
    ${first?`<div class="lg-first">${itemIc(first,"lg-it lg-big")}<div><small>Primeiro item</small><b>${esc(first.name)}</b><span class="rp-sub">O mais escolhido por quem vence esse confronto.</span></div></div>`:""}
    ${mb?`<div class="lg-row"><small>Início</small>${(mb.starter||[]).map(i=>itemIc(i)).join("")}</div>
      <div class="lg-row"><small>Itens principais</small>${(mb.core||[]).map(i=>itemIc(i)).join("")}</div>`:
      (m&&m.loading?`<p class="rp-sub">Buscando a build desse confronto…</p>`:L?`<p class="rp-sub">Sem build específica para esse confronto.</p>`:"")}
    ${st.mybuild&&st.mybuild.items&&st.mybuild.items.length?`<div class="lg-mine"><div class="lg-mine-h"><small>Sua build nesta partida</small>
        <select class="inp lg-sel" onpointerdown="LG.selAt=Date.now()" onfocus="LG.selAt=Date.now()" onchange="LG.pick=this.value; this.blur(); api('set_game_build',this.value).then(()=>api('assist_state')).then(r=>{ LG.st=r; drawLiveGame(); }).catch(()=>{})"><option value=""${!st.mybuild.selected?" selected":""}>Automática</option>${(st.mybuild.options||[]).map(o=>`<option value="${esc(o.id)}"${st.mybuild.selected===o.id?" selected":""}>${esc(o.title)}</option>`).join("")}<option value="opgg"${st.mybuild.selected==="opgg"?" selected":""}>Build do OP.GG (a mais comum)</option></select></div>
      <b>${esc(st.mybuild.title)}</b>${st.mybuild.auto&&st.mybuild.why?`<span class="rp-sub"> · escolhida sozinha: ${esc(st.mybuild.why)}</span>`:""}
      <div class="lg-row">${st.mybuild.items.map(i=>itemIc(i)).join("")}</div></div>`:""}
    ${B?`<div class="lg-boots">${itemIc({id:B.id,name:B.name},"lg-it")}<div><small>Bota para esta partida</small><b>${esc(B.name)}</b><p>${esc(B.why)}</p></div></div>`:""}
  </section>`;

  // item em construção (da janelinha)
  const P = st.plan;
  const plan = P ? `<section class="cp-box"><h3>${P.guess?"Seus componentes montam":"Você está montando"}</h3>
      <div class="lg-first">${itemIc(P.target,"lg-it lg-big")}<div><b>${esc(P.target.name)}</b><span class="rp-sub">${P.toGo?`Faltam ${lgNum(P.toGo)} de ouro`:"Já dá para completar"}</span>
      <i class="lg-bar"><i style="width:${P.target.total?Math.round((P.target.total-P.remaining)/P.target.total*100):0}%"></i></i></div></div>
      ${P.missing.length?`<div class="lg-row"><small>Falta</small>${P.missing.map(x=>itemIc(x)).join("")}</div>`:""}</section>` : "";

  // os 10 jogadores
  const row = p => `<div class="lg-pl${p.me?" me":""}${p.dead?" dead":""}"><span class="face">${pic(p.champ,"icon",p.alias)}</span>
      <div class="lg-pn"><b>${esc(p.champ)}</b><small>Nível ${p.level} · ${p.k}/${p.d}/${p.a} · ${p.cs} tropas${p.dead?` · volta em ${p.respawn}s`:""}</small></div>
      <div class="lg-pit">${p.items.filter(i=>i.id).map(i=>itemIc(i,"lg-it lg-sm")).join("")}</div><em>${lgNum(p.value)}</em></div>`;
  const teams = `<section class="cp-box lg-teams"><h3>Itens dos dois times <small class="rp-sub">Atualizados sozinhos, sem apertar Tab</small></h3>
    <div class="lg-two"><div><h4>Seu time</h4>${st.allies.map(row).join("")}</div><div><h4>Time inimigo</h4>${st.enemies.map(row).join("")}</div></div></section>`;

  // qual habilidade upar agora, e o seu grupo
  const myCp = lgChampPage(LG.champ, LG.pos);
  const lvl = me.level || 1, ord = (myCp && myCp.skill_order) || [];
  const next = lvl < 18 ? ord[lvl] : null;
  const skills = myCp ? `<section class="cp-box lg-skill"><h3>Qual habilidade upar</h3>
      ${next?`<p class="lg-next">No nível ${lvl+1}: <b class="k-${next}">${next}</b>${myCp.abilities&&myCp.abilities[next]?` · ${esc(myCp.abilities[next].name)}`:""}</p>`:""}
      ${skillLine(myCp.skills, ord, myCp.abilities)}</section>` : "";
  const duo = (LG.friends||[]).length ? `<section class="cp-box lg-duo"><h3>${LG.friends.length>1?"Seu grupo":"Seu duo"}</h3>${LG.friends.map(f=>{
      const p = st.allies.find(a=>norm(a.champ)===norm(f.champ.name)) || {};
      const cp = lgChampPage(f.champ.name, f.pos), fo = (cp&&cp.skill_order)||[], fl = p.level||1, fn = fl<18 ? fo[fl] : null;
      const core = cp && (cp.core_list||[])[0], have = new Set((p.items||[]).map(i=>i.id));
      const todo = core ? core.items.filter(i=>!have.has(i.id??i.item_id)) : [];
      return `<div class="lg-fr"><div class="lg-fr-h"><span class="face">${pic(f.champ.name,"icon",f.champ.alias)}</span>
          <div><b>${esc(f.name)}</b><small>${esc(f.champ.name)} · nível ${fl}${p.k!=null?` · ${p.k}/${p.d}/${p.a}`:""}</small></div></div>
        ${fn?`<p class="lg-next">Próximo ponto (nível ${fl+1}): <b class="k-${fn}">${fn}</b>${cp.abilities&&cp.abilities[fn]?` · ${esc(cp.abilities[fn].name)}`:""}</p>`:""}
        ${cp?skillLine(cp.skills, [], cp.abilities):`<p class="rp-sub">Buscando a build de ${esc(f.champ.name)}…</p>`}
        ${todo.length?`<div class="lg-row"><small>Itens principais que faltam</small>${todo.map(i=>itemIc(i)).join("")}</div>`:""}</div>`; }).join("")}</section>` : "";

  body.innerHTML = `<div class="lg-tiles">${tiles}</div><div class="lg-grid"><div>${lane}${duo}${teams}</div><div>${skills}${gameBuild}${build}${plan}</div></div>`;
}

/* como jogar contra o adversário: dicas do perfil dos dois campeões + dica do OP.GG.
   Em confronto difícil, vem primeiro um plano de sobrevivência para a rota. */
function matchupHelp(m, opp, hard){
  if(!m || m.loading) return `<p class="rp-sub">Montando as dicas do confronto…</p>`;
  const g = m.ins && m.ins.guide;
  const list = (t, a) => a && a.length ? `<div class="lg-tips"><h4>${t}</h4><ul>${a.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div>` : "";
  const safe = hard ? [
    "Farme perto da sua torre e deixe a wave vir até você: assim ele não consegue trocar sem tomar dano da torre.",
    `Não troque de frente nos primeiros níveis: espere ${opp} gastar a habilidade principal antes de chegar perto.`,
    "Avise o caçador do seu time quando a wave estiver do seu lado: é o melhor momento para ele vir.",
    "Se perder a rota, não force: o seu objetivo é sair dela sem dar abates e com o farm que der.",
  ] : [];
  const respect = g && g.respect && g.respect.length ? g.respect.map(r=>`${r.key} (${r.name}): ${r.what}${r.cd?`, ${r.cd}`:""}`) : [];
  return (hard ? list("Plano para um confronto difícil", safe) : "") +
    (m.ins && m.ins.tip ? `<p class="lg-optip">${esc(m.ins.tip)}</p>` : "") +
    list("Habilidades dele para respeitar", respect) +
    (g ? list("Começo da rota", g.early) + list("Quando trocar", g.trade) + list("Evite", g.avoid) + list("Caçador", g.jungle) : "");
}

/* runa principal para esta partida (seleção de campeões), olhando os dois times */
async function loadGameRune(key){
  S.gr = S.gr || {};
  let r = S.gr[key];
  const [champ,pos,opp,en,al] = key.split("|");
  if(!r){ const box=$("gameRune"); if(box) box.innerHTML=`<h4>Runa para este jogo</h4><p class="rp-sub"><span class="spin"></span> Olhando os dois times…</p>`;
    try{ r = await api("game_runes", champ, pos, al?al.split(","):[], en?en.split(","):[], opp||null); }catch(e){ r={ok:false}; }
    S.gr[key] = r; }
  const box=$("gameRune"); if(!box || box.dataset.key!==key) return;
  if(!r.ok){ box.innerHTML=""; return; }
  const p=r.page, k=p.keystone;
  const bar=(lab,v)=>`<span class="gr-m"><small>${lab}</small><i class="gr-dots">${[-2,-1,0,1,2].map(x=>`<b class="${x<=v&&x>0||(v<0&&x>=v&&x<0)?"on "+(v<0?"neg":"pos"):""}"></b>`).join("")}</i></span>`;
  box.innerHTML=`<h4><span>Runa para este jogo${r.enemies<5?` <small class="rp-sub">(${r.enemies} de 5 inimigos)</small>`:""}</span>
      <button class="link" onclick="applyRunes('${reg(p)}',${esc(JSON.stringify(champ))})">Aplicar no jogo</button></h4>
    <div class="gr"><div class="gr-k">${smallIcon("rune",k.id,k.name,"si")}<div><b>${esc(k.name)}</b><small>${esc(p.secondary&&p.secondary.name||"")} · ${String(r.winrate).replace(".",",")}% de vitória</small></div></div>
      <div class="gr-bars">${bar("Rota",r.lane)}${bar("Lutas em equipe",r.team)}</div></div>
    <ul class="gr-why">${r.why.map(w=>`<li>${esc(w)}</li>`).join("")}</ul>${r.trade?`<p class="gr-trade">${esc(r.trade)}</p>`:""}`;
}

/* build para este jogo, para campeões com caminhos diferentes (ex.: Kayn azul ou vermelho), olhando os dois times.
   O mesmo bloco aparece na seleção (campeão sugerido e o seu) e na partida em andamento. */
function gameBuildKey(champ, pos, enemies, allies){ return [champ, pos||"", (enemies||[]).join(","), (allies||[]).join(",")].join("|"); }
function gameBuildBox(champ, pos, enemies, allies){
  return `<div class="game-rune game-build" data-key="${esc(gameBuildKey(champ,pos,enemies,allies))}"></div>`;
}
async function fetchGameBuild(key){
  S.gb = S.gb || {};
  if(S.gb[key]) return S.gb[key];
  const [champ,pos,en,al] = key.split("|");
  const p = api("game_build", champ, pos||null, al?al.split(","):[], en?en.split(","):[]).catch(()=>({ok:false}));
  S.gb[key] = p;
  const r = await p; S.gb[key] = r; return r;
}
function gameBuildHtml(r){
  if(!r || !r.ok) return "";
  const path = (items, boots) => `<div class="items path">${items.map((it,i)=>(i?'<span class="arrow">›</span>':"")+`<span class="gb-it${it.swap?" sw":""}">${itemPic(it)}</span>`).join("")}${boots?`<span class="arrow">+</span>${itemPic(boots)}`:""}</div>`;
  const foot = b => `<div class="sb-foot">${b.rune?smallIcon("rune",b.rune.id,b.rune.name,"si")+`<span>${esc(b.rune.name)}</span>`:""}${b.spells.map(x=>smallIcon("spell",x.id,x.name,"si")).join("")}<span>${esc(b.spells.map(x=>x.name).join(" e "))}</span></div>`;
  const f = r.form, o = f && f.other;
  const swaps = r.swaps||[];
  return `<h4><span>Build para este jogo${r.enemies<5?` <small class="rp-sub">(${r.enemies} de 5 inimigos)</small>`:""}</span></h4>
    ${f?`<div class="gb-name"><b>${esc(f.label)}</b><small>${String(f.win).replace(".",",")}% de vitória em ${Number(f.games).toLocaleString("pt-BR")} partidas dos melhores jogadores${f.changed?" · não é a mais jogada":""}</small></div>`:""}
    ${path(r.path||[], r.boots&&r.boots.id?r.boots:null)}${f?foot(f):""}
    <ul class="gr-why">${f?f.why.map(w=>`<li>${esc(w)}</li>`).join(""):""}${swaps.map(x=>`<li><b>${esc(x.name)}</b>: ${esc(x.why)}</li>`).join("")}${r.boots&&r.boots.id&&r.boots.key!=="build"?`<li>${esc(r.boots.why)}</li>`:""}
      ${!f&&!swaps.length?`<li>Nada no time inimigo pede item diferente: fica o caminho mais comprado.</li>`:""}</ul>
    ${o?`<details class="gb-other"><summary>${o.why?`Por que não ${esc(o.label)}: ${esc(o.why)}`:`A outra opção: ${esc(o.label)}`}</summary>${path(o.items)}${foot(o)}</details>`:""}`;
}
async function loadGameBuilds(){
  for(const box of document.querySelectorAll(".game-build")){
    const key = box.dataset.key;
    if(!(S.gb && S.gb[key] && !S.gb[key].then)) box.innerHTML = `<h4>Build para este jogo</h4><p class="rp-sub"><span class="spin"></span> Olhando os dois times…</p>`;
    const r = await fetchGameBuild(key);
    if(!box.isConnected || box.dataset.key!==key) continue;
    if(!r.ok){ box.remove(); continue; }
    box.innerHTML = gameBuildHtml(r);
  }
}
