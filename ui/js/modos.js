/* ARAM, ARAM: Caos e Arena. */
/* ---------------- modos: ARAM, ARAM: Caos e Arena ---------------- */
function candRow(r, i, showWr){
  return `<div class="cand${i===0?" best":""}"><div class="face">${pic(r.champ,"icon",r.alias)}</div>
    <div><b>${esc(r.champ)}</b>${r.isCurrent?`<span class="tagx me">Seu campeão</span>`:""}${r.isBench?`<span class="tagx">No banco</span>`:""}
      <small>${esc((r.reasons||[]).slice(0,2).join("; "))}</small></div>
    <span class="rp-sub">${showWr&&r.stats?`${(r.stats.win_rate*100).toFixed(1).replace(".",",")}%${r.stats.tier?`, tier ${r.stats.tier}`:""}`:""}</span>
    <span class="sc ${tone(r.score)}-t">${fmt(r.score)}</span></div>`;
}
function modeHtml(L){
  const res=L.results||[], best=res[0];
  let html=`<div class="view-head"><div><h1>${L.inGame?"Partida em andamento":"Seleção de campeões"}<span class="mode-badge">${esc(L.modeLabel)}</span></h1>
    <p>${L.inGame?"A tela volta ao normal quando a partida acabar.":L.mode==="arena"?"Arena: duplas, sem rotas.":L.mode==="mayhem"?"ARAM: Caos, com aprimoramentos.":"ARAM: um campeão aleatório, com troca pelo banco."}</p></div>
    <div class="status-line">${esc(S.state.status.text)}</div></div>`;
  if(L.ingameChamp){
    const ic=L.ingameChamp, b=ic.build;
    const pctv=v=>v==null?"–":(v*100).toFixed(1).replace(".",",")+"%";
    html+=`<div class="arena-pick ingame">
      <div class="ap-art">${pic(ic.name,"splash",ic.alias)}</div>
      <div class="ap-body"><span class="ap-kicker">Você está jogando com</span><h2>${esc(ic.name)}</h2>
        ${(L.allies||[]).length?`<p class="rp-sub">Time: ${L.allies.map(a=>esc(a.name)).join(", ")}</p>`:""}
        ${b?`<div class="cp-stats" style="margin-top:8px"><div class="cp-stat"><b data-count>${pctv(b.win_rate)}</b><span>vitória no ${esc(L.modeLabel)}</span></div>${b.tier?`<div class="cp-stat"><b>${b.tier}</b><span>Tier</span></div>`:""}<div class="cp-stat"><b>${Number(b.play||0).toLocaleString("pt-BR")}</b><span>Partidas</span></div></div>`
           :`<p class="rp-sub">${ic.missing?"O OP.GG não tem build de ARAM para esse campeão.":'<span class="spin"></span>Buscando a build de ARAM no OP.GG…'}</p>`}
      </div></div>`;
    if(b){
      html+=`<div class="cp-grid">
        <section class="cp-box cp-items"><h3>Itens</h3>
          ${b.starter&&b.starter.length?itemRow({items:b.starter},"Iniciais"):""}
          ${b.boots&&b.boots.length?itemRow({items:b.boots},"Botas"):""}
          ${itemsBlock(b.core, (b.options||{}).last_items, (b.options||{}).fourth_items, (b.options||{}).fifth_items, (b.options||{}).sixth_items)}
        </section>
        <section class="cp-box">
          ${L.mode==="mayhem" ? "" : `<h3>Runas</h3>${runePageHtml(b.rune_page,true)}${b.rune_page?`<p class="rp-sub">${runeNames(b.rune_page)}</p>`:""}`}
          ${b.spells?`<h3 style="margin-top:${L.mode==="mayhem"?0:16}px">Feitiços</h3><div class="cp-spell best">${spellsHtml(b.spells)}<span class="cp-wr">${pct1(b.spells.win,b.spells.play)}</span><small>${(b.spells.play||0).toLocaleString("pt-BR")} jogos</small></div><p class="rp-sub">A dupla de feitiços com melhor resultado para ${esc(ic.name)} no ${esc(L.modeLabel)}.</p>`:""}
          ${b.skills&&b.skills.length?`<h3 style="margin-top:16px">Habilidades</h3>${skillPrio(b.skills, b.abilities)}`:""}
        </section>
      </div>`;
    }
    if(L.mode==="mayhem") html+=`<div class="hero-build" id="augBox" data-champ="${esc(ic.name)}" style="margin-top:16px"><h4>Melhores aprimoramentos para ${esc(ic.name)}</h4><p class="rp-sub"><span class="spin"></span>Buscando no OP.GG…</p></div>`;
    return html;
  }
  if(L.mode==="arena"){
    const am=L.arenaMeta||[], ap=L.arenaPicked;
    if(ap){
      html+=`<div class="arena-pick">
        <div class="ap-art">${pic(ap.name,"splash",ap.alias)}</div>
        <div class="ap-body"><span class="ap-kicker">${L.inGame?"Você está jogando com":"Seu campeão"}</span>
          <h2>${esc(ap.name)}</h2>${ap.duo?`<p class="rp-sub">Dupla com ${esc(ap.duo.name)}</p>`:""}
          <p>Aprimoramentos e itens prismáticos que mais dão certo com ${esc(ap.name)} na Arena, calculados com partidas reais.</p>
          <div class="btns"><button class="btn primary" onclick="openModeChamp('arena','${esc(ap.name)}')">Ver aprimoramentos e itens prismáticos</button></div>
          <label class="tg-line"><input type="checkbox" ${ap.auto?"checked":""} onchange="api('set_arena_auto',this.checked)"> Mostrar sozinho quando eu travar o campeão ou a partida começar</label>
        </div></div>`;
      if(L.inGame) return html;
    }
    if(am.length){
      html+=`<div class="alts-head">Mais fortes na Arena agora${L.arenaPatch?` (patch ${esc(L.arenaPatch)})`:""}</div>
        <div class="arena-top">${am.map(c=>`<div class="at"><div class="pic">${pic(c.name,"tiles",c.alias)}<span class="tierp">${esc(c.tier||"")}</span></div>
          <b>${esc(c.name)}</b><small>${c.win_rate!=null?(c.win_rate*100).toFixed(1).replace(".",",")+"% de 1º":""}${c.pick_rate!=null?`, ${(c.pick_rate*100).toFixed(1).replace(".",",")}% escolha`:""}</small></div>`).join("")}</div>
        <p class="credit">Dados da Arena: <button class="link" style="color:var(--gold)" onclick="api('open_url','${esc(L.arenaUrl||"https://metabot.gg")}')">MetaBot.GG</button></p>`;
    }
    html+=`<div class="alts-head">Sugestão para você${L.duo?`, jogando com ${esc(L.duo.name)}`:""}</div>`;
    html+= res.length?`<div class="cands">${res.map((r,i)=>candRow(r,i,false)).join("")}</div>`:`<p class="cmp-empty">Adicione campeões em Seus campeões para receber sugestões na Arena.</p>`;
    return html;
  }
  if(!best){ return html+`<div class="waiting"><div class="pulse"></div><h2>Aguardando o seu campeão</h2><p>Assim que o ARAM sortear o seu campeão, comparo com os do banco.</p></div>`; }
  $("backdrop").style.backgroundImage = `url("${imgUrl(best.alias,"splash")}"),url("${ddUrl(best.alias,"splash")}")`;
  const action = best.isCurrent ? `Fique com ${esc(best.champ)}` : best.isBench ? `Pegue ${esc(best.champ)} do banco` : `Melhor opção: ${esc(best.champ)}`;
  const PM=[["base","Força no ARAM"],["comp","Composição do time"],["comfort","Seu domínio"]];
  const maxAbs=Math.max(4,...PM.map(([k])=>Math.abs(best.parts[k]||0)));
  const rows=PM.filter(([k])=>best.parts[k]!=null).map(([k,label])=>{ const v=best.parts[k]||0, w=Math.min(50,Math.abs(v)/maxAbs*50);
    return `<div class="k">${label}</div><div class="bar"><i class="${v>=0?"pos":"neg"}" style="width:${w}%"></i></div><div class="v ${v>=0.05?"good-t":v<=-0.05?"bad-t":""}">${fmt(v)}</div>`; }).join("");
  const b=L.build;
  html+=`<div class="hero"><div class="art">${pic(best.champ,"loading",best.alias)}<div class="art-tag">${best.isCurrent?"Seu campeão":"Do banco"}</div></div>
    <div><div class="kicker">${action}</div><h2 class="champ-name">${esc(best.champ)}</h2>
      <div class="verdict"><div class="adv ${tone(best.score)}">${fmt(best.score)}</div><div class="adv-label">Vantagem estimada no ${esc(L.modeLabel)}</div></div>
      <div class="breakdown">${rows}</div>
      ${b&&(b.rune_page||b.spells)?`<div class="hero-build"><h4><span>${L.mode==="mayhem"?"Feitiços e itens":"Runas, feitiços e itens"} de ${esc(L.modeLabel)} para ${esc(best.champ)}</span></h4>
        ${L.mode==="mayhem"?"":runePageHtml(b.rune_page,true)}
        <div class="hb-row">${spellsHtml(b.spells)}${b.core?`<div class="items">${b.core.items.map(itemPic).join("")}<small>${pctS(b.core.win,b.core.play)} em ${b.core.play.toLocaleString("pt-BR")}</small></div>`:""}</div>
        ${applyBtns(L.mode==="mayhem"?null:b.rune_page, b.spells, best.champ)}</div>`:""}
      ${L.mode==="mayhem"?`<div class="hero-build" id="augBox" data-champ="${esc(best.champ)}"><h4>Melhores aprimoramentos para ${esc(best.champ)}</h4><p class="rp-sub"><span class="spin"></span>Buscando no OP.GG…</p></div>`:""}
    </div></div>`;
  html+=`<div class="alts-head">Suas opções${res.length>1?": o seu campeão e os do banco":""}</div><div class="cands">${res.map((r,i)=>candRow(r,i,true)).join("")}</div>`;
  if(L.statsLoading) html+=`<p class="credit"><span class="spin"></span>Baixando estatísticas de ARAM do OP.GG…</p>`;
  return html;
}
S.augs={};
async function afterModeRender(L){
  const box=$("augBox"); if(!box) return;
  const champ=box.dataset.champ;
  let r=S.augs[champ]; if(!r){ try{ r=await api("mayhem_augments", champ); }catch(e){ r={ok:false,msg:String(e)}; } S.augs[champ]=r; }
  const b2=$("augBox"); if(!b2 || b2.dataset.champ!==champ) return;
  S.augTier = S.augTier || "all";
  const tiers=[...new Set((r.augments||[]).map(a=>a.tier).filter(t=>t!=null))].sort((a,b)=>String(a).localeCompare(String(b)));
  const list=(r.augments||[]).filter(a=>S.augTier==="all"||String(a.tier)===String(S.augTier));
  const chips=tiers.length>1?`<div class="aug-tiers" role="tablist">${[["all",`Todos (${r.augments.length})`],...tiers.map(t=>[String(t),`${typeof t==="number"?"Tier "+t:t} (${r.augments.filter(a=>a.tier===t).length})`])].map(([k,l])=>`<button role="tab" aria-selected="${String(S.augTier)===k}" onclick="S.augTier='${k}';afterModeRender(S.state.live)">${l}</button>`).join("")}</div>`:"";
  r={...r, augments:list};
  b2.innerHTML=`<div class="aug-head"><h4>Aprimoramentos para ${esc(champ)}</h4><button class="btn" onclick="openModeChamp('mayhem','${esc(champ)}')">Ver lista completa</button></div>${chips}`+(r.ok&&r.augments.length?`<div class="augs">${r.augments.map((a,i)=>`<div class="aug${a.rank<=3?" top":""}">${a.games?`<span class="perf" title="Partidas com esse campeão e esse aprimoramento">${a.games}</span>`:""}<b><span class="aug-rank">${a.rank}º</span> ${esc(a.name)}${a.tier!=null?` <em class="aug-t t${a.tier}">tier ${a.tier}</em>`:""}</b><p>${esc(a.desc)}</p>${a.popular?`<small>escolhido em ${a.popular}% das vezes</small>`:""}</div>`).join("")}</div><p class="rp-sub" style="margin-top:6px">${r.source==="riot"?`Ordenados pelos mais escolhidos em ${r.matches} partidas de ARAM: Caos (${r.games} com ${esc(champ)}).`:`Na mesma ordem do OP.GG: os mais escolhidos com ${esc(champ)} primeiro.`}${r.hidden?` Escondi ${r.hidden} de ${r.style==="ap"?"dano físico/ataque, que não combinam com um campeão de poder de habilidade":"poder de habilidade, que não combinam com um campeão de dano físico"}.`:""} "[valor]" é um número que o OP.GG não informa.</p>`:`<p class="rp-sub">${esc(r.msg||"Sem aprimoramentos para esse campeão.")}</p>`);
}

async function copyComp(id, btn){
  const r=await api("tft_team_code", id);
  if(r.ok){ const t=btn.textContent; btn.textContent="Código copiado!"; setTimeout(()=>btn.textContent=t,2500);
    toast("Código copiado. No TFT, abra o Planejador de Time, clique em Importar e cole com Ctrl+V."); }
  else toast(r.msg||"Não consegui copiar o código.");
}
/* ---------- ARAM, ARAM: Caos e Arena ---------- */
S.modes={m:"aram",cls:"all",q:"",data:{},items:null,open:null,builds:{},champ:{},atab:"augs",atier:"all",aq:""};
const MCLS=[["all","Todos"],["Mage","Magos"],["Marksman","Atiradores"],["Fighter","Lutadores"],["Tank","Tanques"],["Assassin","Assassinos"],["Support","Suportes"]];
const mpct=v=>v==null?"–":(v*100).toFixed(1).replace(".",",")+"%";
const MNAME={aram:"ARAM",mayhem:"ARAM: Caos",arena:"Arena"};
const nq=s=>String(s||"").normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase();
const modesKey=d=>[S.modes.m,d.source||"",d.matches||0,(d.rows||d.champs||[]).length,d.stamp||0,S.modes.cls,S.modes.q].join("|");
function openModeChamp(mode, champ){ const M=S.modes; M.m=mode; M.open=champ; M.atab="augs"; M.q=""; M.cls="all"; if($("modesQ")) $("modesQ").value="";
  if(S.view!=="modes") show("modes"); renderModes(); }
async function loadModeData(m, force){
  if(m==="aram") return api("modes_meta","aram");
  const d=await api("mode_board",m);
  if(m==="arena" && !(d.champs||[]).length){ const mb=await api("modes_meta","arena"); d.fallback=mb.ok?mb.rows:[]; }
  return d;
}
async function renderModes(force){
  const M=S.modes, out=$("modesOut"); if(!out) return;
  $("modesCls").innerHTML=MCLS.map(([k,l])=>`<button aria-pressed="${M.cls===k}" data-c="${k}">${l}</button>`).join("");
  document.querySelectorAll("#modesTab button").forEach(b=>b.setAttribute("aria-selected",b.dataset.m===M.m));
  let d=M.data[M.m];
  if(!d||force){ out.innerHTML=`<div class="modes-load"><span class="spin"></span> Carregando ${MNAME[M.m]}…</div>`; d=M.data[M.m]=await loadModeData(M.m); }
  clearTimeout(M._poll);
  if(M.m==="aram" && d.progress&&d.progress.running) M._poll=setTimeout(modesPoll,3000);
  if(M.m!=="aram" && d.collect&&d.collect.busy) M._poll=setTimeout(modesPoll,2000);
  if(M.m==="aram" && (!M.items||force) && !M.itemsLoading){ M.itemsLoading=true; api("aram_strong_items").then(r=>{M.items=r;M.itemsLoading=false; const sd=$("modesSide"); if(sd&&S.modes.m==="aram") sd.innerHTML=modesSide(d);}); }
  if(d.ok===false){ out.innerHTML=`<p class="cmp-empty">${esc(d.msg)}</p>`; return; }
  M.drawn=modesKey(d);
  let rows, metric, head="", sub;
  if(M.m==="aram"){
    rows=d.rows; metric=r=>`${mpct(r.win_rate)} vitória · ${mpct(r.pick_rate)} esc.`;
    const pr=d.progress; if(pr&&pr.running) head=`<div class="mprog"><div class="mprog-t">Montando o ranking completo do ARAM pelo OP.GG: <b id="mprogN">${pr.done} de ${pr.total||"…"}</b> campeões.</div><i style="--p:${pr.total?Math.round(pr.done/pr.total*100):0}%" id="mprogBar"></i></div>`;
    sub=`${d.source==="opgg"?"Todos os campeões do ARAM, pelo OP.GG":"Campeões mais fortes no ARAM"}${d.patch?` (patch ${d.patch})`:""}, por tier. Clique num campeão para ver a build.`;
  } else {
    head=collectHtml(d);
    if((d.champs||[]).length){ rows=d.champs;
      metric=M.m==="arena"?r=>`${mpct(r.first)} em 1º · média ${String((r.avg_place||0).toFixed(1)).replace(".",",")}º · ${r.games} j.`:r=>`${mpct(r.win_rate)} vitória · ${r.games} jogos`;
      sub=`${MNAME[M.m]}: ranking feito com ${d.matches} partidas reais${d.shared&&d.shared.patch?` do patch ${d.shared.patch}`:""}, coletadas pela API oficial da Riot. Clique num campeão para ver todos os aprimoramentos e itens, dos mais escolhidos com ele para os menos.`;
    } else if(M.m==="arena" && (d.fallback||[]).length){ rows=d.fallback; metric=r=>`${mpct(r.win_rate)} em 1º · ${mpct(r.pick_rate)} esc.`;
      sub="Arena: enquanto os dados das partidas não são liberados, o topo do MetaBot.GG.";
    } else { rows=[]; sub=`${MNAME[M.m]}: o ranking com partidas reais aparece quando os dados forem liberados. Os aprimoramentos de cada campeão continuam na tela do ARAM.`; }
  }
  $("modesSub").textContent=sub;
  const list0=(rows||[]).filter(r=>(M.cls==="all"||(r.tags||[]).includes(M.cls))&&(!M.q||nq(r.name).includes(nq(M.q))));
  const tiers=[...new Set(list0.map(r=>r.tier||"?"))];
  const card=(r,i)=>`<button class="mc t-${esc(r.tier||"x")}${M.open===r.name?" open":""}" data-ch="${esc(r.name)}" style="--i:${Math.min(i,20)}">
      <div class="mc-pic">${pic(r.name,"tiles",r.alias)}</div><div class="mc-b"><b>${esc(r.name)}</b><small>${metric(r)}</small></div></button>`;
  const list=tiers.map(t=>{const rs=list0.filter(r=>(r.tier||"?")===t);return `<div class="mt-row"><div class="mt-tier tb-${esc(t)}">${esc(t)}</div><div class="mt-cards">${rs.map(card).join("")}</div></div>`;}).join("")
    ||(rows&&rows.length?`<p class="cmp-empty">Nenhum campeão com esse filtro.</p>`:"");
  out.innerHTML=`${head}<div class="modes-grid"><div>${list}</div><div id="modesSide">${modesSide(d)}</div></div>
    <p class="credit">${M.m==="aram"?`Ranking: ${d.source==="opgg"?"OP.GG":"MetaBot.GG"} · builds: OP.GG`:`Partidas: API oficial da Riot · aprimoramentos e itens: arquivos do jogo (Community Dragon)${d.fallback&&!(d.champs||[]).length?" · ranking provisório: MetaBot.GG":""}`}</p>`;
  if(M.open) openModeCard(M.open);
}
function collectHtml(d){
  const c=d.collect||{}, mine=c.modes&&c.modes.includes(S.modes.m);
  if(d.shared&&d.shared.ok) return `<div class="mcol"><div><b>${d.matches.toLocaleString("pt-BR")} partidas de ${MNAME[S.modes.m]} analisadas</b><p>Coletadas pela API oficial da Riot e atualizadas a cada 6 horas${d.shared.updated?` (última: ${new Date(d.shared.updated*1000).toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"})})`:""}. Você não precisa de chave.</p></div></div>`;
  if(!d.devMode) return `<div class="mcol"><div><b>Dados de partidas reais em breve</b><p>O ranking de ${MNAME[S.modes.m]} com partidas reais chega assim que a Riot liberar a chave do programa. Não precisa fazer nada: ele aparece aqui sozinho.</p></div></div>`;
  if(!d.hasKey) return `<div class="mcol"><div><b>Precisa da chave da API da Riot</b><p>Os dados de ${MNAME[S.modes.m]} vêm de partidas reais baixadas pela API oficial da Riot. Coloque a sua chave (de graça, em developer.riotgames.com) em Configurações → Conta e estatísticas.</p></div>
    <div class="btns"><button class="btn primary" onclick="show('stats')">Colocar a chave</button><button class="btn" onclick="api('open_url','https://developer.riotgames.com/')">Pegar uma chave</button></div></div>`;
  if(c.busy) return `<div class="mcol busy"><div><b>Baixando partidas</b> <span id="mcolMsg">${esc(c.msg||"")}</span><i id="mcolBar" style="--p:${c.target?Math.round(c.done/c.target*100):0}%"></i></div>
    <div class="btns"><button class="btn" onclick="api('stop_mode_collect')">Parar</button></div></div>`;
  return `<div class="mcol"><div><b>${d.matches?`${d.matches} partidas de ${MNAME[S.modes.m]} analisadas`:"Nenhuma partida ainda"}</b><p>${c.error?esc(c.error):c.msg&&mine?esc(c.msg)+" ":""}Quanto mais partidas, mais certo o ranking de cada campeão. Com a chave de desenvolvimento dá para baixar cerca de 40 por minuto.</p></div>
    <div class="btns"><select class="inp" id="mcolN"><option value="500">500 partidas</option><option value="1500" selected>1.500 partidas</option><option value="4000">4.000 partidas</option></select>
    <button class="btn primary" onclick="startCollect()">Baixar partidas</button></div></div>`;
}
async function startCollect(){ const n=+($("mcolN")||{}).value||1500; const r=await api("start_mode_collect",[S.modes.m],n);
  if(!r.ok){ toast(r.msg,true); return; } S.modes.data[S.modes.m]=null; renderModes(); }
async function modesPoll(){
  const M=S.modes; if(S.view!=="modes") return;
  if(M.m==="aram"){ const d=await api("modes_meta","aram"); M.data.aram=d;
    if(modesKey(d)!==M.drawn){ renderModes(); return; }
    const pr=d.progress||{}; if($("mprogN")) $("mprogN").textContent=`${pr.done} de ${pr.total||"…"}`;
    if($("mprogBar")) $("mprogBar").style.setProperty("--p",(pr.total?Math.round(pr.done/pr.total*100):0)+"%");
    if(pr.running) M._poll=setTimeout(modesPoll,3000); else renderModes(); return; }
  const c=await api("mode_collect_state");
  if($("mcolMsg")) $("mcolMsg").textContent=c.msg||""; if($("mcolBar")) $("mcolBar").style.setProperty("--p",(c.target?Math.round(c.done/c.target*100):0)+"%");
  if(!c.busy || (c.done-(M._lastDone||0))>=50){ M._lastDone=c.done; M.data[M.m]=await loadModeData(M.m); M.champ={}; renderModes(); return; }
  M._poll=setTimeout(modesPoll,2000);
}
function modesSide(d){
  const M=S.modes; let side="";
  if(M.m==="aram"){
    const it=M.items;
    side=`<div class="panel mside"><h3>Itens fortes no ARAM</h3><p class="rp-sub">Os que mais aparecem nas builds principais dos ${it&&it.seen?it.seen:10} campeões mais fortes.</p>
      ${!it?`<div class="modes-load"><span class="spin"></span> Juntando as builds…</div>`:!it.ok?`<p class="rp-sub">${esc(it.msg)}</p>`:it.items.map(x=>`<div class="si">${smallIcon("item",x.id,x.name,"si-ic")}<div><b>${esc(x.name)}</b><small>em ${x.n} das builds · ${x.champs.map(c=>esc(c.name)).join(", ")}</small></div></div>`).join("")}</div>`;
  } else {
    if(M.m==="arena" && (d.duos||[]).length) side+=`<div class="panel mside"><h3>Duplas mais fortes</h3>${d.duos.slice(0,10).map(x=>`<div class="duo"><div class="duo-p"><span>${pic(x.a.name,"tiles",x.a.alias)}</span><span>${pic(x.b.name,"tiles",x.b.alias)}</span></div><div><b>${esc(x.a.name)} + ${esc(x.b.name)}</b><small>${x.games} jogos juntos</small></div></div>`).join("")}</div>`;
    if((d.topAugs||[]).length) side+=`<div class="panel mside"${side?' style="margin-top:12px"':""}><h3>Aprimoramentos mais escolhidos</h3><p class="rp-sub">Os mais escolhidos, em qualquer campeão.</p>${d.topAugs.slice(0,8).map(a=>`<div class="si"><div class="si-ic"><img src="${esc(a.icon)}" alt="" loading="lazy" onerror="this.remove()"></div><div><b>${esc(a.name)} <em class="ag-t ${esc(a.tier)}">${esc(a.tier)}</em></b><small>${a.games} jogos</small></div></div>`).join("")}</div>`;
    if(!side) side=`<div class="panel mside"><h3>Como funciona</h3><p class="rp-sub">O programa baixa partidas de ${MNAME[M.m]} pela API da Riot, a partir das suas e dos jogadores delas, e calcula para cada campeão quais aprimoramentos${M.m==="arena"?", itens prismáticos e duplas":" e itens"} mais dão certo. A lista completa de aprimoramentos vem dos arquivos do jogo.</p></div>`;
  }
  return side;
}
async function openModeCard(name){
  const M=S.modes; const el=[...document.querySelectorAll(".mc")].find(b=>b.dataset.ch===name);
  document.querySelectorAll(".mc-x").forEach(x=>x.remove());
  const box=document.createElement("div"); box.className="mc-x"; box.innerHTML=`<div class="modes-load"><span class="spin"></span> ${esc(name)}…</div>`;
  if(el){ el.classList.add("open"); el.closest(".mt-cards").after(box); } else { const g=document.querySelector(".modes-grid>div"); if(!g) return; g.prepend(box); }
  if(M.m==="aram") return aramCard(box,name);
  let r=M.champ[M.m+"|"+name]; if(!r){ r=M.champ[M.m+"|"+name]=await api("mode_champ",M.m,name); }
  if(!box.isConnected) return;
  modeCardFill(box,name,r);
  if(!el) scrollToEl(box,{smooth:true});
}
function modeCardFill(box,name,r){
  const M=S.modes;
  if(!r.ok){ box.innerHTML=`<p class="rp-sub">${esc(r.msg)}</p>`; return; }
  if(M.atab==="pris" && M.m!=="arena") M.atab="augs";
  const tabs=[["augs",`Aprimoramentos (${r.augments.length})`],...(M.m==="arena"?[["pris",`Itens prismáticos (${r.prismatic.length})`]]:[]),["items",`Itens (${r.items.length})`]];
  const tiersA=["Prismático","Ouro","Prata"].filter(t=>r.augments.some(a=>a.tier===t));
  let body="";
  if(M.atab==="augs"){
    const list=r.augments.filter(a=>(M.atier==="all"||a.tier===M.atier)&&(!M.aq||nq(a.name+" "+a.desc).includes(nq(M.aq))));
    body=`<div class="ax-tools"><div class="aug-tiers">${[["all","Todos"],...tiersA.map(t=>[t,t])].map(([k,l])=>`<button aria-selected="${M.atier===k}" data-at="${esc(k)}">${l}</button>`).join("")}</div><input class="inp" id="axQ" placeholder="Procurar aprimoramento" value="${esc(M.aq)}"></div>
      <div class="axl">${list.map(a=>`<div class="ax${a.rank<=3&&a.score!=null?" top":""}${a.score==null?" nodata":""}"><span class="ax-r">${a.rank}º</span><div class="ax-ic"><img src="${esc(a.icon)}" alt="" loading="lazy" onerror="this.remove()"></div>
        <div class="ax-b"><b>${esc(a.name)} <em class="ag-t ${esc(a.tier)}">${esc(a.tier)}</em></b>${a.desc?`<p>${esc(a.desc)}</p>`:""}<small>${a.score==null?"ainda não apareceu nas partidas coletadas":a.games?`escolhido em ${a.pick!=null?a.pick+"% das":a.games} partidas com ${esc(name)} · ${a.all_games} no total`:`sem jogos com ${esc(name)} ainda: posição pela popularidade geral (${a.all_games} jogos)`}</small></div></div>`).join("")||`<p class="rp-sub">Nada com esse filtro.</p>`}</div>`;
  } else {
    const its=M.atab==="pris"?r.prismatic:r.items;
    body=its.length?`<div class="axl">${its.map((x,i)=>`<div class="ax${i<3?" top":""}"><span class="ax-r">${i+1}º</span><div class="ax-ic"><img src="${esc(x.icon)}" alt="" loading="lazy" onerror="this.remove()"></div><div class="ax-b"><b>${esc(x.name)}</b><small>${x.pick!=null?`em ${x.pick}% das`:x.games} partidas com ${esc(name)}</small></div></div>`).join("")}</div>`:`<p class="rp-sub">Ainda sem dados suficientes. Baixe mais partidas.</p>`;
  }
  box.innerHTML=`<div class="mx-h"><b>${esc(name)} ${M.m==="arena"?"na Arena":"no ARAM: Caos"}</b><small class="rp-sub">${r.games?`${r.games} jogos analisados`:"sem jogos com ele ainda: a ordem usa a popularidade geral de cada aprimoramento"}</small><button class="btn" data-close="1">Fechar</button></div>
    <div class="ax-tabs">${tabs.map(([k,l])=>`<button aria-selected="${M.atab===k}" data-atab="${k}">${l}</button>`).join("")}</div>${body}`;
  box._r=r; box._name=name;
}
async function aramCard(box,name){
  const M=S.modes; let b=M.builds[name]; if(!b){ b=M.builds[name]=await api("aram_build",name); }
  box.innerHTML=`<div class="mx-h"><b>${esc(name)} no ARAM</b><button class="btn" data-close="1">Fechar</button></div>`+
    (b.ok?`<div class="mx-row"><span>Itens principais</span><div class="mx-its">${b.core.map(i=>smallIcon("item",i.id,i.name,"mx-ic")).join("")}${b.boots.slice(0,1).map(i=>smallIcon("item",i.id,i.name,"mx-ic")).join("")}</div></div>
      ${b.starter.length?`<div class="mx-row"><span>Inicial</span><div class="mx-its">${b.starter.map(i=>smallIcon("item",i.id,i.name,"mx-ic")).join("")}</div></div>`:""}
      ${b.spells&&b.spells.names?`<div class="mx-row"><span>Feitiços</span><b>${b.spells.names.map(esc).join(" + ")}</b></div>`:""}
      ${b.skills&&b.skills.length?`<div class="mx-row"><span>Habilidades</span><b>${b.skills.map(esc).join(" › ")}</b></div>`:""}`:`<p class="rp-sub">${esc(b.msg)}</p>`)+
    `<div class="btns"><button class="btn primary" onclick="openChamp('${esc(name)}')">Página completa</button><button class="btn" onclick="openModeChamp('mayhem','${esc(name)}')">Aprimoramentos do ARAM: Caos</button></div>`;
}
document.addEventListener("click",e=>{
  const t=e.target.closest("#modesTab button"); if(t){ Object.assign(S.modes,{m:t.dataset.m,open:null,atab:"augs",atier:"all",aq:""}); renderModes(); return; }
  const c=e.target.closest("#modesCls button"); if(c){ S.modes.cls=c.dataset.c; renderModes(); return; }
  const box=e.target.closest(".mc-x");
  if(box){ const M=S.modes;
    if(e.target.closest("[data-close]")){ M.open=null; box.remove(); document.querySelectorAll(".mc.open").forEach(x=>x.classList.remove("open")); return; }
    const at=e.target.closest("[data-atab]"); if(at){ M.atab=at.dataset.atab; modeCardFill(box,box._name,box._r); return; }
    const tr=e.target.closest("[data-at]"); if(tr){ M.atier=tr.dataset.at; modeCardFill(box,box._name,box._r); return; }
    return; }
  const mc=e.target.closest(".mc"); if(mc){ const n=mc.dataset.ch;
    S.modes.open = S.modes.open===n?null:n; document.querySelectorAll(".mc.open").forEach(x=>x.classList.remove("open"));
    if(S.modes.open) openModeCard(n); else document.querySelectorAll(".mc-x").forEach(x=>x.remove()); }
});
document.addEventListener("input",e=>{
  if(e.target.id==="modesQ"){ S.modes.q=e.target.value; clearTimeout(S.modes._t); S.modes._t=setTimeout(()=>renderModes(),150); }
  if(e.target.id==="axQ"){ const box=e.target.closest(".mc-x"); S.modes.aq=e.target.value; clearTimeout(S.modes._t2); S.modes._t2=setTimeout(()=>{ modeCardFill(box,box._name,box._r); const q=$("axQ"); if(q){ q.focus(); q.setSelectionRange(q.value.length,q.value.length);} },200); }
});
document.addEventListener("click",e=>{ if(e.target.id==="modesReload"){ S.modes.items=null; S.modes.builds={}; S.modes.champ={}; renderModes(true); } });

function focusOn(champ){ S.focus = champ; S.lastLiveKey=""; renderLive(); }

function postGameHtml(lg){
  const parts=[];
  if(lg.kda) parts.push(`<span><b>${lg.kda.join("/")}</b> KDA ${((lg.kda[0]+lg.kda[2])/Math.max(1,lg.kda[1])).toFixed(1).replace(".",",")}${lg.champKda?` <small>(média do ${esc(lg.picked.name)}: ${String(lg.champKda.toFixed?lg.champKda.toFixed(1):lg.champKda).replace(".",",")})</small>`:""}</span>`);
  if(lg.cs!=null && lg.length) parts.push(`<span><b>${lg.cs}</b> de farm (${(lg.cs/(lg.length/60)).toFixed(1).replace(".",",")} por min)</span>`);
  if(lg.damage) parts.push(`<span><b>${Number(lg.damage).toLocaleString("pt-BR")}</b> de dano em campeões</span>`);
  if(lg.build) parts.push(`<span>Build: <b class="${lg.build.hit>=2?"good-t":"bad-t"}">${lg.build.hit} de ${lg.build.of}</b> itens principais recomendados</span>`);
  if(lg.champWr) parts.push(`<span>${esc(lg.picked.name)} vence ${(lg.champWr*100).toFixed(1).replace(".",",")}% das partidas na média</span>`);
  return parts.length?`<div class="pg">${parts.join("")}</div>`:"";
}
function patchMineHtml(){
  const P=S.state&&S.state.patchMine; if(!P) return "";
  const lab={buff:["good-t","fortalecido"],nerf:["bad-t","enfraquecido"],novo:["","novo"],ajuste:["","ajustado"]};
  return `<div class="me-card patchc"><span class="me-h">Patch ${esc(P.v)}: mudanças na sua lista</span><div class="me-row">${P.champs.slice(0,8).map(c=>`<button class="me-ch btnlike" onclick="openChamp(${esc(JSON.stringify(c.name))})">${pic(c.name,"icon",c.alias)}<b>${esc(c.name)}</b><small class="${lab[c.verdict][0]}">${lab[c.verdict][1]}</small></button>`).join("")}</div>
    <div class="btns"><button class="btn" onclick="show('history')">Ver as mudanças</button><button class="btn" onclick="api('patch_alert_seen', ${esc(JSON.stringify(P.v))}); S.state.patchMine=null; S.lastLiveKey=''; renderLive();">Entendi</button></div></div>`;
}
function meHtml(){
  const pm=patchMineHtml();
  const m=S.state&&S.state.me; if(!m) return pm?`<div class="me-grid">${pm}</div>`:"";
  let out=pm;
  if(m.streak && m.streak.kind==="loss" && m.streak.n>=3){
    out+=`<div class="me-card care"><b>${m.streak.n} derrotas seguidas.</b> Acontece com todo mundo. Talvez seja hora de uma pausa: uma água, uma volta, e você volta com a cabeça fresca.${m.hot&&m.hot.length?` Hoje você está indo bem de ${m.hot.map(h=>esc(h.name)).join(", ")}.`:""}</div>`;
  } else if(m.streak && m.streak.kind==="win" && m.streak.n>=3){
    out+=`<div class="me-card hotc"><b>${m.streak.n} vitórias seguidas!</b> Você está numa boa fase.</div>`;
  }
  if(m.hot && m.hot.length) out+=`<div class="me-card"><span class="me-h">Ganhando hoje</span><div class="me-row">${m.hot.map(h=>`<span class="me-ch">${pic(h.name,"icon",h.alias)}<b>${esc(h.name)}</b><small>${h.wins}V em ${h.games}</small></span>`).join("")}</div></div>`;
  const c=m.challenge;
  if(c){ const pct=Math.min(100, c.games/c.goal*100), ok=c.games>=c.goal && c.wr>=c.target;
    out+=`<div class="me-card chal"><span class="me-h">Desafio da semana</span><div class="me-row">${pic(c.name,"icon",c.alias)}<div style="flex:1"><b>Jogar ${c.goal} partidas de ${esc(c.name)} com ${c.target}% ou mais de vitória</b>
      <div class="me-bar"><i style="width:${pct}%"></i></div><small>${Math.min(c.games,c.goal)} de ${c.goal} partidas${c.games?`, ${c.wr}% de vitória`:""}${ok?" · desafio cumprido!":""}</small></div></div></div>`; }
  if(m.learn && m.learn.length) out+=`<div class="me-card"><span class="me-h">Campeões para aprender (${esc(m.learn[0].posLabel)}, fortes no patch)</span><div class="me-row">${m.learn.map(l=>`<button class="me-ch btnlike" onclick="openChamp(${esc(JSON.stringify(l.name))},'${l.pos}')">${pic(l.name,"icon",l.alias)}<b>${esc(l.name)}</b><small>tier ${l.tier}${l.wr?`, ${String(l.wr).replace(".",",")}%`:""}${l.similar?", parecido com o seu":""}</small></button>`).join("")}</div></div>`;
  return out?`<div class="me-grid">${out}</div>`:"";
}
function waitingHtml(){
  const pool = S.state ? S.state.pool : {};
  const groups = POS.filter(([p])=>(pool[p]||[]).length).map(([p,label]) =>
    `<div class="ready-lbl">${label}</div><div class="ready">${pool[p].map(c=>`<button class="who" title="Ver a história de ${esc(c.champ)}" onclick="openProfile(${esc(JSON.stringify(c.champ))})">${pic(c.champ,"icon")}</button>`).join("")}</div>`).join("");
  const lg = S.state && S.state.lastGame;
  const last = lg && lg.picked ? `<div class="lastgame"><div class="face">${pic(lg.picked.name,"icon",lg.picked.alias)}</div>
      <div><b class="${lg.result==="win"?"good-t":lg.result==="loss"?"bad-t":""}">${lg.result==="win"?"Vitória":lg.result==="loss"?"Derrota":lg.result==="remake"?"Remake (não conta)":"Partida registrada"} com ${esc(lg.picked.name)}</b>
      <p>${lg.recommended?(lg.followed?"Você seguiu a recomendação.":`A recomendação era ${esc(lg.recommended.name)}.`):""}${lg.lane?` Adversário de rota: ${esc(lg.lane.name)}.`:""} <button class="link" style="color:var(--gold)" onclick="show('history')">Ver histórico</button></p>
      ${postGameHtml(lg)}</div></div>` : "";
  return `<div class="view-head"><div></div><div class="status-line">${esc(S.state?S.state.status.text:"")}</div></div>
    <div class="waiting">${last}<div class="orb" aria-hidden="true">${crestSvg("cw")}</div>${meHtml()}<h2>Esperando a seleção de campeões</h2>
    <p>Deixe esta janela aberta. Quando a seleção começar, ela pisca na barra de tarefas e mostra o melhor campeão da sua lista contra o time inimigo. Enquanto isso, clique num campeão para ver a história, a região, as relações e quem joga com ele.</p>
    <div class="btns"><button class="btn primary" onclick="openDraftSim()">Simular uma seleção</button></div>
    ${groups || `<p>Sua lista está vazia.</p><button class="btn primary" onclick="show('pool')">Adicionar campeões</button>`}</div>`;
}

/* ---------- simulador de draft: monte os dois times e veja a recomendação fora da fila ---------- */
S.sim = {pos:"", allies:[], enemies:[], banned:[]};
function openDraftSim(){
  if(!S.sim.pos) S.sim.pos = S.poolPos || "middle";
  let d=$("simDlg"); if(d) d.remove();
  d=document.createElement("div"); d.id="simDlg"; d.className="prof-dlg"; d.setAttribute("role","dialog"); d.setAttribute("aria-modal","true"); d.setAttribute("aria-label","Simular uma seleção");
  d.innerHTML=`<div class="sim-card"><div class="vid-h"><b>Simular uma seleção</b><button class="btn" data-close aria-label="Fechar">×</button></div><div class="sim-body" id="simBody"></div></div>`;
  d.addEventListener("click", e=>{ if(e.target===d||e.target.closest("[data-close]")) return d.remove(); simClick(e); });
  d.addEventListener("keydown", e=>{ if(e.key==="Escape" && !$("picker").classList.contains("on")) d.remove(); });
  document.body.appendChild(d); renderSim();
}
function simTaken(){ return [...S.sim.allies, ...S.sim.enemies, ...S.sim.banned]; }
function simSlots(kind, max, label){
  const list=S.sim[kind];
  return `<div class="sim-row"><span class="sim-l">${label}</span><div class="sim-slots">${list.map((n,i)=>`<button class="sim-s" data-rm="${kind}:${i}" title="Tirar ${esc(n)}"><span class="face">${pic(n,"icon")}</span><small>${esc(n)}</small></button>`).join("")}
    ${list.length<max?`<button class="sim-s sim-add" data-add="${kind}" aria-label="Adicionar em ${label}"><span class="face">+</span><small>adicionar</small></button>`:""}</div></div>`;
}
function renderSim(){
  const b=$("simBody"); if(!b) return;
  b.innerHTML=`<p class="rp-sub">Escolha a sua rota e monte os times. A nota usa as mesmas regras da seleção de verdade: sua lista, os confrontos, a composição e o seu histórico.</p>
    <div class="seg sim-pos">${POS.map(([k,l])=>`<button aria-pressed="${k===S.sim.pos}" data-pos="${k}">${l}</button>`).join("")}</div>
    ${simSlots("allies",4,"Seu time")}${simSlots("enemies",5,"Time inimigo")}${simSlots("banned",10,"Banidos")}
    <div class="btns"><button class="btn" data-clear>Limpar</button></div>
    <div id="simOut"><p class="rp-sub"><span class="spin"></span> Calculando…</p></div>`;
  runSim();
}
async function runSim(){
  const seq=(S.sim.seq=(S.sim.seq||0)+1);
  let r; try{ r=await api("simulate_draft", S.sim.pos, S.sim.allies, S.sim.enemies, S.sim.banned); }catch(e){ r={ok:false,msg:String(e)}; }
  const out=$("simOut"); if(!out||seq!==S.sim.seq) return;
  if(!r.ok){ out.innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; }
  const res=(r.results||[]).slice(0,6);
  if(!res.length){ out.innerHTML=`<p class="cmp-empty">Nenhum campeão da sua lista de ${esc(r.posLabel||"")} está livre. Adicione mais em Seus campeões.</p>`; return; }
  out.innerHTML=`<div class="cands">${res.map((c,i)=>`<div class="cand${i===0?" best":""}"><div class="face">${pic(c.champ,"icon",c.alias)}</div>
      <div><b>${esc(c.champ)}</b><small class="sim-why">${esc((c.reasons||[]).slice(0,2).join(" · "))}</small></div>
      <span class="${tone(c.score)}-t sim-sc">${fmt(c.score)}</span>
      <button class="link" onclick="document.getElementById('simDlg').remove();openChamp(${esc(JSON.stringify(c.champ))},'${S.sim.pos}')">Ver build</button></div>`).join("")}</div>
    ${r.lane?`<p class="rp-sub">Provável adversário de rota: <b>${esc(r.lane)}</b>.</p>`:""}`;
}
function simClick(e){
  const pb=e.target.closest("[data-pos]"); if(pb){ S.sim.pos=pb.dataset.pos; return renderSim(); }
  const rm=e.target.closest("[data-rm]"); if(rm){ const [k,i]=rm.dataset.rm.split(":"); S.sim[k].splice(+i,1); return renderSim(); }
  if(e.target.closest("[data-clear]")){ S.sim.allies=[]; S.sim.enemies=[]; S.sim.banned=[]; return renderSim(); }
  const add=e.target.closest("[data-add]");
  if(add){ const k=add.dataset.add, title={allies:"Campeão do seu time",enemies:"Campeão inimigo",banned:"Campeão banido"}[k];
    openPicker(title, c=>{ if(!simTaken().some(n=>norm(n)===norm(c))){ S.sim[k].push(c); renderSim(); } }, simTaken()); }
}
