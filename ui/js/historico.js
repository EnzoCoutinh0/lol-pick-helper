/* Histórico, tela do jogador, itens, exportar PDF, perfil do campeão, análise e notas do patch. */
/* ---------- histórico: abas ---------- */
$("histTabs").addEventListener("click", e=>{ const b=e.target.closest("[data-ht]"); if(!b) return;
  document.querySelectorAll("#histTabs button").forEach(x=>x.setAttribute("aria-pressed", String(x===b)));
  document.querySelectorAll("#v-history [data-tab]").forEach(d=>d.hidden = d.dataset.tab!==b.dataset.ht);
  S.histTab=b.dataset.ht;
  if(b.dataset.ht==="evo") renderEvo();
  if(b.dataset.ht==="patch") loadPatches();
  if(b.dataset.ht==="an") renderAnalysis(); });
S.evo={champ:"",pos:""};
async function renderEvo(){
  const box=$("evoOut"); box.innerHTML='<p class="rp-sub"><span class="spin"></span>Montando o gráfico…</p>';
  let r; try{ r=await api("get_evolution", S.evo.champ||null, S.evo.pos||null); }catch(e){ box.innerHTML=`<p class="rp-sub">${esc(String(e))}</p>`; return; }
  const W=640,H=220,P=34, n=r.weeks.length, maxG=Math.max(1,...r.weeks.map(w=>w.games));
  const x=i=>P+(n<=1?(W-2*P)/2:i*(W-2*P)/(n-1)), yW=v=>H-P-(v-0)*(H-2*P), yG=g=>H-P-g/maxG*(H-2*P)*0.6;
  const line=r.weeks.map((w,i)=>`${i?"L":"M"}${x(i).toFixed(1)} ${yW(w.wins/w.games).toFixed(1)}`).join(" ");
  const chart = n ? `<svg class="evo" viewBox="0 0 ${W} ${H}" role="img" aria-label="Taxa de vitória por semana">
      <line x1="${P}" x2="${W-P}" y1="${yW(.5)}" y2="${yW(.5)}" class="mid"/><text x="${W-P+4}" y="${yW(.5)+4}" class="ax">50%</text>
      ${r.weeks.map((w,i)=>`<rect x="${x(i)-9}" y="${yG(w.games)}" width="18" height="${H-P-yG(w.games)}" rx="3" class="bar"><title>${w.games} partidas</title></rect>`).join("")}
      <path d="${line}" class="ln"/>${r.weeks.map((w,i)=>`<circle cx="${x(i)}" cy="${yW(w.wins/w.games)}" r="4.5" class="pt"><title>Semana de ${w.week}: ${Math.round(w.wins/w.games*100)}% em ${w.games} partidas</title></circle><text x="${x(i)}" y="${H-P+16}" class="ax" text-anchor="middle">${w.week}</text>`).join("")}
    </svg>` : '<p class="rp-sub">Ainda não há partidas suficientes para esse filtro.</p>';
  let m; try{ m=await api("my_evolution", S.evo.champ||null, S.evo.pos||null); }catch(e){ m={games:0}; }
  const champsOpt=[...new Set([...(m.champs||[]),...r.champions])].sort();
  box.innerHTML=`<div class="evo-f"><select class="inp" id="evoChamp"><option value="">Todos os campeões</option>${champsOpt.map(c=>`<option ${c===S.evo.champ?"selected":""}>${esc(c)}</option>`).join("")}</select>
      <select class="inp" id="evoPos"><option value="">Todas as rotas</option>${POS.map(([p,l])=>`<option value="${p}" ${p===S.evo.pos?"selected":""}>${l}</option>`).join("")}</select></div>
    ${myEvoHtml(m)}
    <div class="panel evo-p"${m&&m.games?" hidden":""}>${chart}<p class="rp-sub"><span class="lg op" style="background:var(--gold)"></span>Taxa de vitória por semana <span class="lg me" style="background:#2A4366"></span>partidas na semana. ${r.total} partidas no total (histórico do programa e últimas partidas do OP.GG).</p></div>`;
  $("evoChamp").onchange=e=>{ S.evo.champ=e.target.value; renderEvo(); };
  $("evoPos").onchange=e=>{ S.evo.pos=e.target.value; renderEvo(); };
}
function sparkHtml(rows, key, label, fmt){
  const pts=rows.filter(r=>r[key]!=null); if(pts.length<2) return "";
  const W=300,H=90,P=8, vals=pts.map(r=>r[key]), lo=Math.min(...vals), hi=Math.max(...vals), span=(hi-lo)||1;
  const x=i=>P+i*(W-2*P)/(pts.length-1), y=v=>H-P-(v-lo)/span*(H-2*P-14);
  const d=pts.map((r,i)=>`${i?"L":"M"}${x(i).toFixed(1)} ${y(r[key]).toFixed(1)}`).join(" ");
  const last=pts[pts.length-1][key], first=pts[0][key], up=last>=first;
  return `<div class="spark"><div class="spark-h"><span>${label}</span><b class="${up?"good-t":"bad-t"}">${fmt(last)} ${up?"▲":"▼"}</b></div>
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${label} por semana"><path d="${d}" class="ln"/>${pts.map((r,i)=>`<circle cx="${x(i)}" cy="${y(r[key])}" r="3" class="pt"><title>Semana de ${r.week}: ${fmt(r[key])}</title></circle>`).join("")}</svg>
    <small>${pts[0].week} → ${pts[pts.length-1].week}</small></div>`;
}
function myEvoHtml(m){
  if(!m || !m.games){
    return `<div class="panel me-evo-empty"><h2>Sua análise</h2><p class="rp-sub">${m&&m.syncing?'<span class="spin"></span> Lendo as suas partidas no cliente do LoL…':m&&!m.hasClient?"Abra o cliente do LoL: a análise usa as suas partidas guardadas nele (KDA, farm, adversário de rota).":"Ainda não há partidas de Summoner's Rift suas para analisar."}</p></div>`;
  }
  const num=v=>String(v).replace(".",",");
  const card=(t,b)=>`<div class="panel ev-c"><h3>${t}</h3>${b}</div>`;
  const row=(x,extra)=>`<div class="ev-r"><span class="face">${pic(x.name,"icon",x.alias)}</span><b>${esc(x.name)}</b><span>${extra}</span></div>`;
  return `<div class="ev-head"><h2>Sua análise</h2><span class="rp-sub">${m.games} partidas de Summoner's Rift lidas do cliente do LoL${m.syncing?' · atualizando…':""}</span></div>
  <div class="ev-grid">
    ${card("Seus melhores campeões", m.best.length?m.best.map(x=>row(x,`<b class="${x.wr>=50?"good-t":"bad-t"}">${x.wr}%</b> em ${x.games} · KDA ${num(x.kda)} · ${num(x.csmin)} cs/min`)).join(""):'<p class="rp-sub">Jogue pelo menos 2 partidas com um campeão.</p>')}
    ${card("Piores confrontos", m.worst.length?m.worst.map(x=>row(x,`<b class="bad-t">${x.losses} derrotas</b> em ${x.games} jogos contra`)).join(""):'<p class="rp-sub">Nenhum adversário de rota te venceu na maioria das vezes.</p>')}
    ${card("Vitória por rota", m.roles.map(r=>`<div class="ev-role"><span>${esc(r.label)}</span><i style="--w:${r.wr}%" class="${r.wr>=50?"good":"bad"}"></i><b>${r.wr}%</b><small>${r.games} jogos</small></div>`).join("")||'<p class="rp-sub">Sem rota registrada.</p>')}
    ${card("Para treinar", m.train.length?m.train.map(x=>row(x,`<small class="ev-why">${esc(x.why)}</small>`)).join(""):'<p class="rp-sub">Nada a destacar agora.</p>')}
  </div>
  ${m.trend.length>=2?`<div class="panel ev-trend"><h3>Evolução por semana</h3><div class="sparks">${sparkHtml(m.trend,"kda","KDA",num)}${sparkHtml(m.trend,"csmin","Farm por minuto",num)}${sparkHtml(m.trend,"wr","Vitórias",v=>v+"%")}</div></div>`:""}`;
}
$("friendGo").addEventListener("click", async ()=>{
  const id=$("friendId").value.trim(); const box=$("friendRes"); if(!id) return;
  box.innerHTML='<p class="rp-sub"><span class="spin"></span>Buscando no OP.GG…</p>';
  let r; try{ r=await api("friend_compare", id); }catch(e){ r={ok:false,msg:String(e)}; }
  if(!r.ok){ box.innerHTML=`<p class="rp-sub bad-t">${esc(r.msg)}</p>`; return; }
  const row=c=>`<div class="fr"><span class="face">${pic(c.name,"icon",c.alias)}</span><b>${esc(c.name)}</b>
      <span>${esc(r.friend.split("#")[0])}: <b class="${c.fWr>=50?"good-t":"bad-t"}">${c.fWr}%</b> em ${c.fGames}</span>
      <span>${c.mGames?`você: <b class="${c.mWr>=50?"good-t":"bad-t"}">${c.mWr}%</b> em ${c.mGames}`:'<i class="rp-sub">Você não joga</i>'}</span></div>`;
  box.innerHTML=`${r.note?`<p class="rp-sub" style="margin:0 0 10px">${esc(r.note)}</p>`:""}${r.duo.length?`<div class="panel"><h2>Duplas que combinam</h2><div class="duos">${r.duo.map(d=>`<div class="duo">${pic(d.me.name,"icon",d.me.alias)}<b>${esc(d.me.name)}</b><span>+</span>${pic(d.friend.name,"icon",d.friend.alias)}<b>${esc(d.friend.name)}</b><small>${esc(d.why)}</small></div>`).join("")}</div></div>`:""}
    ${r.both.length?`<div class="panel"><h2>Campeões que vocês dois jogam</h2>${r.both.map(row).join("")}</div>`:""}
    <div class="panel"><h2>Campeões mais jogados de ${esc(r.friend)}</h2>${r.rows.map(row).join("")}</div>`;
});

/* ---------- tela do jogador ---------- */
async function renderPlayer(){
  const box=$("playerOut"); if(!box) return;
  const r=await api("player_overview"); if(!r||!r.ok){ box.innerHTML='<p class="rp-sub">Não consegui montar o resumo.</p>'; return; }
  const nf=v=>v==null?"–":Number(v).toLocaleString("pt-BR",{maximumFractionDigits:1});
  const F=r.favorite;
  const spark=v=>{ if(!v||v.length<2) return ""; const W=120,H=28,mx=Math.max(...v),mn=Math.min(...v),rg=(mx-mn)||1;
    return `<svg class="gspark" viewBox="0 0 ${W} ${H}" aria-hidden="true"><polyline points="${v.map((x,i)=>`${(i*(W-4)/(v.length-1)+2).toFixed(1)},${(H-2-(x-mn)/rg*(H-4)).toFixed(1)}`).join(" ")}"/></svg>`; };
  box.innerHTML=`<section class="panel pl-cal" id="plCal"><h2>Dias em que você jogou</h2><p class="rp-sub"><span class="spin"></span> Montando o calendário…</p></section><div class="pl-grid">
    <div class="panel pl-id"><h2>${esc(r.riotId||"Seu perfil")}</h2>
      <p class="rp-sub">${r.games?`${r.games} partidas de Summoner's Rift guardadas · ${r.wr}% de vitória`:"Abra o cliente do LoL para o programa ler as suas partidas."}</p>
      ${r.form.length?`<div class="form" aria-label="Últimas partidas">${r.form.map(w=>`<i class="${w?"w":"l"}" title="${w?"Vitória":"Derrota"}"></i>`).join("")}</div><p class="rp-sub">Últimas ${r.form.length}, da mais recente para a mais antiga.</p>`:""}
      ${r.avg&&r.avg.kda!=null?`<div class="pl-avg"><div><b>${nf(r.avg.kda)}</b><small>KDA</small></div><div><b>${nf(r.avg.cs)}</b><small>CS/min</small></div><div><b>${nf(r.avg.kp)}%</b><small>Participação</small></div><div><b>${nf(r.avg.vision)}</b><small>Visão/min</small></div></div>`:""}
      ${r.roles.length?`<h4>Por rota</h4>${r.roles.map(x=>`<div class="pl-row"><span>${esc(x.label)}</span><span>${x.games} jogos</span><b class="${x.wr>=50?"good-t":"bad-t"}">${x.wr}%</b></div>`).join("")}`:""}</div>
    ${F?`<div class="panel pl-fav"><h2>Campeão principal</h2><div class="pl-fh"><span class="face big">${pic(F.name,"icon",F.alias)}</span><div><b>${esc(F.name)}</b><small>${esc(F.positions.join(", "))}${F.mastery&&F.mastery.level?` · maestria ${F.mastery.level}`:""}</small></div></div>
      <div class="pl-avg"><div><b>${F.games||F.local}</b><small>jogos</small></div><div><b class="${(F.wr??F.localWr)>=50?"good-t":"bad-t"}">${F.wr??F.localWr??"–"}%</b><small>Vitória</small></div><div><b>${nf(F.kda)}</b><small>KDA</small></div><div><b>${nf(F.cs)}</b><small>CS/min</small></div></div>
      ${r.favorites.length?`<h4>Seus favoritos</h4><div class="pl-favs">${r.favorites.map(c=>`<button class="pl-c" onclick="openChamp(${esc(JSON.stringify(c.name))})" title="${esc(c.name)}"><span class="face">${pic(c.name,"icon",c.alias)}</span><small>${esc(c.name)}</small><em>${c.wr??c.localWr??"–"}%</em></button>`).join("")}</div><p class="rp-sub">Ordem aprendida pelo que você mais joga, pelos seus resultados e pela maestria.</p>`:""}</div>`:""}
    <div class="panel"><h2>Missões de hoje</h2><p class="rp-sub">Metas um pouco acima da sua média. Contam as partidas de hoje${r.missions.played?` (${r.missions.played})`:""}.</p>
      ${r.missions.list.map(m=>`<div class="ms ${m.done?"done":""}"><i aria-hidden="true">${m.done?"✓":""}</i><span>${esc(m.text)}</span></div>`).join("")}</div>
    <div class="panel"><h2>Objetivos</h2><p class="rp-sub">Escolha o que quer melhorar. O programa compara as suas últimas 10 partidas com as 10 anteriores.</p>
      <div class="chips-g">${r.goalCatalog.map(g=>`<button class="chip-t${r.goalKeys.includes(g.key)?" on":""}" data-goal="${g.key}">${esc(g.label)}</button>`).join("")}</div>
      ${r.goals.map(g=>`<div class="goal"><div><b>${esc(g.label)}</b><small>${g.recent!=null?`agora ${nf(g.recent)} ${esc(g.unit)}${g.before!=null?` · antes ${nf(g.before)}`:""}`:"sem partidas ainda"}</small></div>${spark(g.spark)}<span class="${g.trend==="good"?"good-t":g.trend==="bad"?"bad-t":""}">${g.trend==="good"?"melhorando":g.trend==="bad"?"piorando":g.trend==="same"?"estável":""}</span>
        <div class="goal-w"><label>Meta da semana <input class="inp" type="number" step="0.1" min="0" data-gtarget="${g.key}" value="${g.target??""}" placeholder="${g.recent!=null?nf(g.recent):""}" aria-label="Meta da semana: ${esc(g.label)}"></label>
          <small>${g.week.games?`Esta semana: ${nf(g.week.avg)} ${esc(g.unit)} em ${g.week.games} partida${g.week.games>1?"s":""}${g.target!=null?` · ${g.week.hits} de ${g.week.games} bateram a meta`:""}`:"Nenhuma partida esta semana ainda."}</small>
          ${g.target!=null&&g.week.games?`<i class="goal-bar"><b style="width:${Math.round(g.week.hits/g.week.games*100)}%"></b></i>`:""}</div></div>`).join("")}</div>
    <div class="panel" id="eloPanel"><h2>Você contra o seu elo</h2><p class="rp-sub"><span class="spin"></span> Comparando…</p></div>
    <div class="panel pl-wide"><h2>Diário de aprendizado</h2><p class="rp-sub">Anote erros, ideias e o que treinar depois de cada partida. Fica só no seu PC.</p>
      <div class="dy-new"><select id="dyGame" aria-label="Partida"><option value="">Sem partida</option>${r.lastGames.map(g=>`<option value="${g.id}">${esc(g.label)}</option>`).join("")}</select>
        <textarea id="dyText" rows="2" placeholder="Ex.: morri duas vezes sem visão no rio; treinar wards aos 3 min"></textarea><button class="btn primary" id="dyAdd">Salvar anotação</button></div>
      ${r.entries.length?r.entries.map(e=>`<div class="dy-e"><small>${new Date(e.ts*1000).toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"})}${e.gid?` · ${esc((r.lastGames.find(g=>String(g.id)===String(e.gid))||{}).label||"partida")}`:""}</small><p>${esc(e.text)}</p><button class="btn" data-dydel="${e.id}" aria-label="Apagar anotação">Apagar</button></div>`).join(""):'<p class="rp-sub">Nenhuma anotação ainda.</p>'}</div>
    <div class="panel"><h2>Com quem você joga</h2><p class="rp-sub">Colegas de time em 2 ou mais partidas suas.</p>
      ${r.duos.length?r.duos.map(d=>`<div class="pl-row"><span>${esc(d.name||"jogador")}</span><span>${d.games} jogos</span><b class="${d.wr>=50?"good-t":"bad-t"}">${d.wr}%</b></div>`).join(""):'<p class="rp-sub">Nenhum colega repetido nas suas partidas guardadas.</p>'}</div>
    <div class="panel pl-wide" id="tierMeta"><h2>Meta por elo</h2><p class="rp-sub">Compare como os campeões de uma rota vão em elos diferentes.</p>
      <div class="seg" style="max-width:520px">${POS.map(([k,l])=>`<button onclick="loadTierMeta('${k}')">${l}</button>`).join("")}</div><div class="tm-out"></div></div>
    <div class="panel"><h2>Mais banidos nas suas partidas</h2><p class="rp-sub">Em ${r.bansGames} partidas com bans guardados.</p>
      ${r.bans.length?`<div class="pl-bans">${r.bans.map(b=>`<div class="pl-b" title="${esc(b.name)}"><span class="face">${pic(b.name,"icon",b.alias)}</span><small>${esc(b.name)}</small><em>${b.pct}%</em></div>`).join("")}</div>`:'<p class="rp-sub">Os bans aparecem a partir das próximas partidas lidas do cliente.</p>'}</div>
  </div>`;
  box.querySelectorAll("[data-goal]").forEach(b=>b.onclick=async()=>{ await api("diary_goal", b.dataset.goal, !b.classList.contains("on")); renderPlayer(); });
  box.querySelectorAll("[data-gtarget]").forEach(i=>i.onchange=async()=>{ const r=await api("diary_target", i.dataset.gtarget, i.value); if(!r.ok){ toast(r.msg,true); return; } renderPlayer(); });
  renderElo();
  box.querySelectorAll("[data-dydel]").forEach(b=>b.onclick=async()=>{ await api("diary_remove", Number(b.dataset.dydel)); renderPlayer(); });
  $("dyAdd").onclick=async()=>{ const t=$("dyText").value.trim(); if(!t) return; const gid=$("dyGame").value||null; await api("diary_add", t, gid); toast("Anotação salva."); renderPlayer(); };
  renderCalendar();
}

/* ---------- biblioteca de itens e comparador de builds ---------- */
S.it={q:"",tag:"",sel:null,A:[],B:[],data:null};
const ISTAT=[["ad","Dano de ataque"],["ap","Poder de habilidade"],["hp","Vida"],["armor","Armadura"],["mr","Resistência mágica"],["as","Velocidade de ataque","%"],["crit","Chance de crítico","%"],["critdmg","Dano crítico","%"],["haste","Aceleração de habilidade"],["lethality","Letalidade"],["armorpen","Penetração de armadura","%"],["magicpen","Penetração mágica"],["mana","Mana"],["ms","Velocidade de movimento"],["lifesteal","Roubo de vida","%"],["omnivamp","Omnivampirismo","%"],["heal","Cura e escudo","%"],["tenacity","Tenacidade","%"]];
const ITAGS=[["ad","Dano de ataque"],["ap","Poder de habilidade"],["hp","Vida"],["armor","Armadura"],["mr","Resist. mágica"],["as","Vel. de ataque"],["crit","Crítico"],["haste","Aceleração"],["lethality","Letalidade/Pen."],["ms","Movimento"]];
const ICLS=[["","Todos"],["atirador","Atirador"],["lutador","Lutador"],["assassino","Assassino"],["mago","Mago"],["tanque","Tanque"],["suporte","Suporte"],["botas","Botas"],["inicial","Iniciais"],["componente","Componentes"],["consumivel","Consumíveis"]];
const ICLS_L=Object.fromEntries(ICLS);
const IMODES=[["sr","Summoner's Rift"],["arena","Só na Arena"],["aram","Só no ARAM e ARAM: Caos"],["tft","Itens do TFT"],["game","Minigame: monte o item"]];
const TFT_CATS=[["component","Componentes"],["core","Combinados"],["radiant","Radiantes"],["artifact","Artefatos (Ornn)"],["emblem","Emblemas"],["support","Suporte"],["synergy","Itens de trait"],["outros","Outros"]];
const shortStats=i=>ISTAT.filter(([k])=>i.stats[k]).slice(0,2).map(([k,l,u])=>`${fmtv(i.stats[k])}${u||""} ${l.replace("Dano de ataque","DdA").replace("Poder de habilidade","PdH").replace("Chance de crítico","crítico").replace("Velocidade de ataque","vel. ataque").replace("Aceleração de habilidade","aceleração").replace("Resistência mágica","RM")}`).join(" · ");
S.it.mode=S.it.mode||"sr"; S.it.cls=S.it.cls||""; S.it.tcat=S.it.tcat||"";
async function renderItems(){
  const box=$("itemsOut"); if(!box) return;
  if(S.it.mode==="tft") return renderTftItems();
  if(!S.it.data){ const r=await api("item_library"); if(!r.ok){ box.innerHTML=`<p class="rp-sub"><span class="spin"></span> ${esc(r.msg||"Carregando…")}</p>`; setTimeout(()=>{ if(S.view==="items") renderItems(); },2000); return; } S.it.data=r; S.it.by=Object.fromEntries(r.items.map(i=>[i.id,i])); }
  if(S.it.mode==="game") return renderForge();
  const D=S.it.data, q=norm(S.it.q), mode=S.it.mode;
  const has=(i,t)=>t==="lethality"?(i.stats.lethality||i.stats.armorpen||i.stats.magicpen):i.stats[t];
  const inMode=D.items.filter(i=>i.mode===mode);
  const list=inMode.filter(i=>(!S.it.cls||i.cls===S.it.cls)&&(!q||norm(i.name).includes(q)||norm(i.text).includes(q))&&(!S.it.tag||has(i,S.it.tag)))
    .sort((a,b)=>a.cost-b.cost||a.name.localeCompare(b.name));
  const counts={}; inMode.forEach(i=>counts[i.cls]=(counts[i.cls]||0)+1);
  const sel=S.it.sel&&S.it.by[S.it.sel];
  const note=mode==="arena"?"Itens que só existem na Arena (os itens normais que também aparecem lá não estão repetidos aqui).":mode==="aram"?"Itens que só existem no ARAM e no ARAM: Caos. Alguns itens normais têm valores diferentes no Caos; esses aparecem no Summoner's Rift.":`Itens que você compra nas partidas normais e ranqueadas do Summoner's Rift, por classe.`;
  box.innerHTML=`${itemsTabs()}<div class="itl">
    <div><div class="it-f"><input class="inp" id="itQ" type="search" placeholder="Buscar item ou efeito (ex.: escudo, lentidão)" value="${esc(S.it.q)}" aria-label="Buscar item"></div>
      <div class="chips-g" aria-label="Classe">${ICLS.filter(([k])=>!k||counts[k]).map(([k,l])=>`<button class="chip-t${S.it.cls===k?" on":""}" data-icls="${k}">${l}${k?` <small>${counts[k]}</small>`:""}</button>`).join("")}</div>
      <div class="chips-g sm" aria-label="Atributo">${ITAGS.map(([k,l])=>`<button class="chip-t${S.it.tag===k?" on":""}" data-itag="${k}">${l}</button>`).join("")}</div>
      <p class="rp-sub">${list.length} itens · ${esc(note)} Patch ${esc(D.version||"")}.</p>
      <div class="it-grid">${list.map(i=>`<button class="it-c${S.it.sel===i.id?" on":""}" data-iid="${i.id}" title="${esc(i.name)}">${itemPic({id:i.id,name:i.name})}<small>${esc(i.name)}</small><span class="it-s">${esc(shortStats(i))}</span><em>${i.cost.toLocaleString("pt-BR")}</em></button>`).join("")||`<p class="cmp-empty">Nenhum item com esse filtro.</p>`}</div></div>
    <div class="it-side">${sel?itemDetail(sel):`<div class="panel"><h2>Escolha um item</h2><p class="rp-sub">Clique num item para ver os atributos, o que ele faz, de que é feito e no que vira.</p></div>`}
      ${mode==="sr"?buildCompare():""}</div></div>`;
  $("itQ").oninput=e=>{ S.it.q=e.target.value; clearTimeout(S.it._t); S.it._t=setTimeout(()=>{ renderItems(); const el=$("itQ"); el.focus(); el.setSelectionRange(el.value.length,el.value.length); },250); };
  bindItemsCommon(box);
  box.querySelectorAll("[data-icls]").forEach(b=>b.onclick=()=>{ S.it.cls=b.dataset.icls; renderItems(); });
  box.querySelectorAll("[data-itag]").forEach(b=>b.onclick=()=>{ S.it.tag=S.it.tag===b.dataset.itag?"":b.dataset.itag; renderItems(); });
  box.querySelectorAll("[data-iid]").forEach(b=>b.onclick=()=>{ S.it.sel=Number(b.dataset.iid); renderItems(); });
  box.querySelectorAll("[data-add]").forEach(b=>b.onclick=()=>{ const L=S.it[b.dataset.add]; if(L.length>=6){ toast("Cada build tem até 6 itens.",true); return; } L.push(Number(b.dataset.id)); renderItems(); });
  box.querySelectorAll("[data-rm]").forEach(b=>b.onclick=()=>{ const [k,i]=b.dataset.rm.split(":"); S.it[k].splice(Number(i),1); renderItems(); });
}
function itemsTabs(){ return `<div class="seg it-modes" role="tablist">${IMODES.map(([k,l])=>`<button role="tab" aria-selected="${S.it.mode===k}" data-imode="${k}">${l}</button>`).join("")}</div>`; }
function bindItemsCommon(box){ box.querySelectorAll("[data-imode]").forEach(b=>b.onclick=()=>{ S.it.mode=b.dataset.imode; S.it.sel=null; S.it.cls=""; S.it.tag=""; S.it.q=""; renderItems(); }); }
/* itens do TFT */
async function renderTftItems(){
  const box=$("itemsOut");
  if(!S.tit){ box.innerHTML=itemsTabs()+`<p class="rp-sub"><span class="spin"></span> Buscando os itens do TFT…</p>`; bindItemsCommon(box);
    const r=await api("tft_item_library"); if(!r.ok){ box.innerHTML=itemsTabs()+`<p class="cmp-empty">${esc(r.msg)}</p>`; bindItemsCommon(box); return; }
    if(!S.tft) S.tft={set:r.set,items:{}}; for(const i of r.items) if(S.tft.items) S.tft.items[i.key]=S.tft.items[i.key]||i.name; S.tit=r; }
  const q=norm(S.it.q), cat=S.it.tcat;
  const catOf=i=>TFT_CATS.some(([k])=>k===i.cat)?i.cat:"outros";
  const counts={}; S.tit.items.forEach(i=>counts[catOf(i)]=(counts[catOf(i)]||0)+1);
  const list=S.tit.items.filter(i=>(!cat||catOf(i)===cat)&&(!q||norm(i.name+" "+i.desc).includes(q)));
  const byName=Object.fromEntries(S.tit.items.filter(i=>i.cat==="component").map(i=>[i.name,i.key]));
  const sel=S.it.tsel&&S.tit.items.find(i=>i.key===S.it.tsel);
  const clean=t=>esc(String(t||"").replace(/<br\s*\/?>/g,"\n").replace(/<[^>]+>/g,"")).replace(/\n/g,"<br>");
  const groups=(cat?[[cat,(TFT_CATS.find(c=>c[0]===cat)||[cat,cat])[1]]]:TFT_CATS).map(([k,l])=>{ const xs=list.filter(i=>catOf(i)===k); return xs.length?`<h3 class="pn-h">${l} <small class="rp-sub">${xs.length}</small></h3><div class="it-grid tft">${xs.map(i=>`<button class="it-c${S.it.tsel===i.key?" on":""}" data-tkey="${esc(i.key)}" title="${esc(i.name)}"><span class="it">${tftItem(i.key)}</span><small>${esc(i.name)}</small>${i.comp.length?`<span class="it-rcp">${i.comp.map(c=>byName[c]?tftItem(byName[c]):"").join("")}</span>`:""}</button>`).join("")}</div>`:""; }).join("");
  box.innerHTML=`${itemsTabs()}<div class="itl"><div>
      <div class="it-f"><input class="inp" id="itQ" type="search" placeholder="Buscar item do TFT ou efeito (ex.: escudo, mana)" value="${esc(S.it.q)}" aria-label="Buscar item do TFT"></div>
      <div class="chips-g">${[["","Todos"],...TFT_CATS].filter(([k])=>!k||counts[k]).map(([k,l])=>`<button class="chip-t${cat===k?" on":""}" data-tcat="${k}">${l}${k?` <small>${counts[k]}</small>`:""}</button>`).join("")}</div>
      <p class="rp-sub">${list.length} itens do Set ${esc(S.tit.set||"")} pelo OP.GG. Componentes se juntam de dois em dois para formar os combinados; artefatos vêm do Ornn, e radiantes são versões mais fortes dos combinados.</p>${groups}</div>
    <div class="it-side">${sel?`<div class="panel it-d"><div class="it-dh"><span class="it">${tftItem(sel.key)}</span><div><b>${esc(sel.name)}</b><small>${esc((TFT_CATS.find(c=>c[0]===catOf(sel))||["",""])[1])}${sel.unique?" · único":""}</small></div></div>
        <p class="it-tx">${clean(sel.desc)||"Sem descrição."}</p>${sel.comp.length?`<div class="it-rc"><small>Receita</small>${sel.comp.map(c=>`<span title="${esc(c)}">${byName[c]?tftItem(byName[c]):esc(c)}</span>`).join(" + ")}</div>`:""}
        ${sel.cat==="component"?`<div class="it-rc"><small>Forma</small>${S.tit.items.filter(i=>i.comp.includes(sel.name)).map(i=>`<button class="it-mini" data-tkey="${esc(i.key)}" title="${esc(i.name)}">${tftItem(i.key)}</button>`).join("")}</div>`:""}</div>`
      :`<div class="panel"><h2>Escolha um item</h2><p class="rp-sub">Clique num item para ver o que ele faz e a receita.</p></div>`}</div></div>`;
  bindItemsCommon(box);
  $("itQ").oninput=e=>{ S.it.q=e.target.value; clearTimeout(S.it._t); S.it._t=setTimeout(()=>{ renderItems(); const el=$("itQ"); el.focus(); el.setSelectionRange(el.value.length,el.value.length); },250); };
  box.querySelectorAll("[data-tcat]").forEach(b=>b.onclick=()=>{ S.it.tcat=b.dataset.tcat; renderItems(); });
  box.querySelectorAll("[data-tkey]").forEach(b=>b.onclick=()=>{ S.it.tsel=b.dataset.tkey; renderItems(); });
}
/* minigame: monte o item */
function forgeTargets(){ const by=S.it.by; return S.it.data.items.filter(i=>i.mode==="sr"&&!i.into.length&&i.from.length>=2&&i.from.every(f=>by[f])&&i.cls!=="botas"&&i.cls!=="inicial"); }
function forgeTree(id, acc=new Set()){ const it=S.it.by[id]; if(!it) return acc; for(const f of it.from){ acc.add(f); forgeTree(f, acc); } return acc; }
function forgeLeaves(id, out=[]){ const it=S.it.by[id]; if(!it) return out; if(!it.from.length) out.push(id); else for(const f of it.from) forgeLeaves(f, out); return out; }
function forgeNew(){
  const T=forgeTargets().filter(t=>t.from.some(f=>S.it.by[f]&&S.it.by[f].from.length));  // com pelo menos um item intermediário
  const pool=T.length?T:forgeTargets(); if(!pool.length) return null;
  const t=pool[Math.floor(Math.random()*pool.length)], leaves=[...new Set(forgeLeaves(t.id))];
  // a loja só vende os itens básicos (sem receita): o resto você monta combinando as peças
  const basics=S.it.data.items.filter(i=>i.mode==="sr"&&!i.from.length&&i.into.length&&i.cost>0&&!leaves.includes(i.id)&&i.cls!=="botas");
  const decoys=[]; while(decoys.length<Math.min(6,basics.length)){ const c=basics[Math.floor(Math.random()*basics.length)]; if(!decoys.includes(c.id)) decoys.push(c.id); }
  const shop=[...leaves, ...decoys].sort((x,y)=>S.it.by[x].cost-S.it.by[y].cost);
  return {target:t.id, shop, inv:[], gold:t.cost, spent:0, wrong:0, t0:Date.now(), done:false};
}
/* combinar: precisa de todas as peças da receita no inventário e do ouro da combinação */
function forgeFee(id){ const by=S.it.by, it=by[id]; return it.cost-it.from.reduce((a,f)=>a+(by[f]?by[f].cost:0),0); }
function forgeCanCombine(F, id){
  const it=S.it.by[id]; if(!it||!it.from.length) return false;
  const pool=[...F.inv]; for(const f of it.from){ const k=pool.indexOf(f); if(k<0) return false; pool.splice(k,1); }
  return F.gold>=forgeFee(id);
}
function forgeCombine(F, id){
  if(!forgeCanCombine(F,id)) return false;
  for(const f of S.it.by[id].from){ F.inv.splice(F.inv.indexOf(f),1); }
  F.inv.push(id); F.gold-=forgeFee(id);
  if(id===F.target){ F.done=true; F.secs=Math.round((Date.now()-F.t0)/1000); }
  return true;
}
function forgePrice(F, id){ return {price:S.it.by[id].cost, used:[]}; }
function forgeBuy(F, id){ F.inv.push(id); F.gold-=S.it.by[id].cost; }
function forgeMissingGold(F){
  const t=S.it.by[F.target], pool=[...F.inv];
  for(const f of t.from){ const k=pool.indexOf(f); if(k<0) return 0; pool.splice(k,1); }
  return Math.max(0, forgeFee(t.id)-F.gold);
}
function forgeFinish(F){}
function renderForge(){
  const box=$("itemsOut"), by=S.it.by;
  if(!S.forge||S.forge.next){ const st=S.forge?S.forge.stats:{rounds:0,ok:0,streak:0,best:0}; S.forge=forgeNew(); if(!S.forge){ box.innerHTML=itemsTabs()+`<p class="cmp-empty">Sem itens para o jogo.</p>`; bindItemsCommon(box); return; } S.forge.stats=st; }
  const F=S.forge, t=by[F.target];
  let best=0; try{ best=+localStorage.getItem("lph_forge_best")||0; }catch(e){}
  const node=(id,depth=0,up=false)=>{ const it=by[id]; if(!it) return ""; const have=up||F.inv.includes(id)||F.done&&id===F.target;
    const can=!have&&!F.done&&forgeCanCombine(F,id), show=F.done||depth===0||have||can;
    return `<div class="fg-n${have?" have":""}${can?" can":""}" style="--d:${depth}">${show?itemPic({id,name:it.name}):`<div class="it fg-q" title="Descubra qual item vai aqui">?</div>`}<span>${show?esc(it.name):"???"}</span><em>${it.cost.toLocaleString("pt-BR")}</em>
      ${it.from.length&&!have&&!F.done?`<small class="fg-fee">${can?"":"Combinar: +"+forgeFee(id).toLocaleString("pt-BR")}</small>`:""}${can?`<button class="btn primary fg-comb" data-fcomb="${id}">Combinar (+${forgeFee(id).toLocaleString("pt-BR")})</button>`:""}
      ${it.from.length?`<div class="fg-kids">${it.from.map(f=>node(f,depth+1,have&&depth>0||up)).join("")}</div>`:""}</div>`; };
  box.innerHTML=`${itemsTabs()}<div class="forge">
    <div class="fg-head"><div><h2>Monte o item</h2><p class="rp-sub">A loja só vende os itens básicos. Compre as peças certas e combine na árvore: dois básicos viram um item intermediário, e os intermediários viram o item final. Cada combinação custa o ouro da receita, e o ouro é exato.</p></div>
      <div class="fg-score"><div><b>${F.stats.ok}/${F.stats.rounds}</b><small>Acertos</small></div><div><b>${F.stats.streak}</b><small>Sequência</small></div><div><b>${best}</b><small>Recorde</small></div></div></div>
    <div class="fg-grid"><div class="panel fg-target"><small>Objetivo</small>${itemPic({id:t.id,name:t.name})}<b>${esc(t.name)}</b><span class="it-s">${esc(shortStats(t))}</span>
        <div class="fg-gold"><span>Ouro</span><b class="${F.gold<0?"bad-t":""}">${F.gold.toLocaleString("pt-BR")}</b></div>
        <div class="fg-tree">${node(t.id)}</div>
        ${!F.done&&forgeMissingGold(F)?`<p class="bad-t">Você tem todas as peças, mas faltam ${forgeMissingGold(F).toLocaleString("pt-BR")} de ouro para combinar: venda o que não faz parte da receita.</p>`:""}${F.done?`<p class="good-t">Montou em ${F.secs}s${F.wrong?` com ${F.wrong} compra(s) errada(s)`:" sem errar"}!</p><button class="btn primary" id="fgNext">Próximo item</button>`:`<button class="link" id="fgSkip">Pular este item</button>`}</div>
      <div><div class="panel"><h3>Loja</h3><div class="fg-shop">${F.shop.map(id=>{ const it=by[id], pr=forgePrice(F,id).price; return `<button class="it-c" data-fbuy="${id}" ${F.done||pr>F.gold||F.inv.length>=6?"disabled":""} title="${esc(it.name)}${pr<it.cost?` (com desconto pelos componentes que você já tem)`:""}">${itemPic({id,name:it.name})}<small>${esc(it.name)}</small><em>${pr<it.cost?`<s>${it.cost.toLocaleString("pt-BR")}</s> `:""}${pr.toLocaleString("pt-BR")}</em></button>`; }).join("")}</div></div>
        <div class="panel"><h3>Seu inventário <small class="rp-sub">clique para vender</small></h3><div class="fg-inv">${[0,1,2,3,4,5].map(k=>{ const id=F.inv[k]; return id?`<button class="fg-slot" data-fsell="${k}" title="Vender ${esc(by[id].name)}">${itemPic({id,name:by[id].name})}</button>`:`<span class="fg-slot"></span>`; }).join("")}</div></div></div></div></div>`;
  bindItemsCommon(box);
  box.querySelectorAll("[data-fbuy]").forEach(b=>b.onclick=()=>{ const id=+b.dataset.fbuy; if(F.inv.length>=6){ toast("Inventário cheio: combine ou venda algo."); return; }
    if(!forgeLeaves(F.target).includes(id)) F.wrong++; if(F.gold<by[id].cost){ toast("Ouro insuficiente."); return; } forgeBuy(F, id);
    if(F.done){ F.stats.rounds++; F.stats.ok++; F.stats.streak++; const pts=F.stats.streak; try{ if(pts>best) localStorage.setItem("lph_forge_best",String(pts)); }catch(e){} }
    renderForge(); });
  box.querySelectorAll("[data-fsell]").forEach(b=>b.onclick=()=>{ const k=+b.dataset.fsell, id=F.inv[k]; F.inv.splice(k,1); F.gold+=by[id].cost; forgeFinish(F);
    if(F.done){ F.stats.rounds++; F.stats.ok++; F.stats.streak++; try{ const best=+localStorage.getItem("lph_forge_best")||0; if(F.stats.streak>best) localStorage.setItem("lph_forge_best",String(F.stats.streak)); }catch(e){} }
    renderForge(); });
  box.querySelectorAll("[data-fcomb]").forEach(b=>b.onclick=()=>{ if(!forgeCombine(F,+b.dataset.fcomb)) return; sfx&&sfx("ping");
    if(F.done){ F.stats.rounds++; F.stats.ok++; F.stats.streak++; try{ const best=+localStorage.getItem("lph_forge_best")||0; if(F.stats.streak>best) localStorage.setItem("lph_forge_best",String(F.stats.streak)); }catch(e){} }
    renderForge(); });
  const nx=$("fgNext"); if(nx) nx.onclick=()=>{ S.forge.next=true; renderForge(); };
  const sk=$("fgSkip"); if(sk) sk.onclick=()=>{ F.stats.rounds++; F.stats.streak=0; S.forge.next=true; renderForge(); };
}
function itemDetail(i){
  const by=S.it.by, pics=ids=>ids.filter(x=>by[x]).map(x=>`<button class="it-mini" data-iid="${x}" title="${esc(by[x].name)}">${itemPic({id:x,name:by[x].name})}</button>`).join("");
  return `<div class="panel it-d"><div class="it-dh">${itemPic({id:i.id,name:i.name})}<div><b>${esc(i.name)}</b><small>${i.cost.toLocaleString("pt-BR")} de ouro${ICLS_L[i.cls]&&i.cls?` · ${ICLS_L[i.cls]}`:""}</small></div></div>
    ${Object.keys(i.stats).length?`<ul class="it-st">${ISTAT.filter(([k])=>i.stats[k]).map(([k,l,u])=>`<li><b>${fmtv(i.stats[k])}${u||""}</b> ${l}</li>`).join("")}</ul>`:""}
    ${i.text?`<p class="it-tx">${esc(i.text).replace(/\n/g,"<br>")}</p>`:i.plain?`<p class="it-tx">${esc(i.plain)}</p>`:""}
    ${i.from.length?`<div class="it-rc"><small>Feito de</small>${pics(i.from)}</div>`:""}${i.into.length?`<div class="it-rc"><small>Vira</small>${pics(i.into)}</div>`:""}
    ${i.from.length?`<p class="rp-sub">Taxa de combinação: ${(i.cost-i.from.reduce((a,f)=>a+(by[f]?by[f].cost:0),0)).toLocaleString("pt-BR")} de ouro.</p>`:""}
    ${i.mode==="sr"?`<div class="btns"><button class="btn primary" data-add="A" data-id="${i.id}">+ Build A</button><button class="btn" data-add="B" data-id="${i.id}">+ Build B</button></div>`:""}</div>`;
}
function buildStats(ids){ const t={cost:0}; ids.forEach(id=>{ const it=S.it.by[id]; if(!it) return; t.cost+=it.cost; for(const [k,v] of Object.entries(it.stats)) t[k]=(t[k]||0)+v; }); return t; }
function theory(t){
  // campeão de referência no nível 11 (valores aproximados, só para comparar as builds entre si)
  const base={ad:95,hp:1550,armor:65,mr:45,as:0.68}, tgt={armor:100,mr:70};
  const effArmor=Math.max(0,tgt.armor*(1-(t.armorpen||0)/100)-(t.lethality||0)), effMr=Math.max(0,tgt.mr-(t.magicpen||0));
  const physMul=100/(100+effArmor), magMul=100/(100+effMr);
  const crit=Math.min(1,(t.crit||0)/100), critDmg=1.75+(t.critdmg||0)/100;
  const aa=(base.ad+(t.ad||0))*(1+crit*(critDmg-1))*physMul, aspd=Math.min(2.5,base.as*(1+(t.as||0)/100));
  const spell=(150+0.7*(t.ap||0))*magMul;
  return {aa:Math.round(aa), dps:Math.round(aa*aspd), spell:Math.round(spell),
          ehpP:Math.round((base.hp+(t.hp||0))*(1+(base.armor+(t.armor||0))/100)), ehpM:Math.round((base.hp+(t.hp||0))*(1+(base.mr+(t.mr||0))/100))};
}
function buildCompare(){
  const A=S.it.A,B=S.it.B, sa=buildStats(A), sb=buildStats(B), ta=theory(sa), tb=theory(sb), by=S.it.by;
  const slot=(k,L)=>`<div class="bc-l"><b>Build ${k}</b><div class="bc-items">${L.map((id,i)=>`<button class="it-mini" data-rm="${k}:${i}" title="Tirar ${esc(by[id].name)}">${itemPic({id,name:by[id].name})}</button>`).join("")}${L.length<6?`<span class="bc-empty">${6-L.length} livre${6-L.length>1?"s":""}</span>`:""}</div></div>`;
  if(!A.length&&!B.length) return `<div class="panel"><h2>Comparar builds</h2><p class="rp-sub">Adicione itens à Build A e à Build B para ver as diferenças. Nenhuma build é melhor em tudo: a comparação mostra o que cada uma troca.</p></div>`;
  const row=(l,a,b,u="",hi=true)=>{ const d=a-b; return `<tr><td>${l}</td><td class="${d>0===hi&&d?"good-t":""}">${fmtv(a)}${u}</td><td class="${d<0===hi&&d?"good-t":""}">${fmtv(b)}${u}</td></tr>`; };
  const keys=ISTAT.filter(([k])=>sa[k]||sb[k]);
  return `<div class="panel bc"><h2>Comparar builds</h2>${slot("A",A)}${slot("B",B)}
    <table class="rp-t"><thead><tr><th></th><th>Build A</th><th>Build B</th></tr></thead><tbody>
      ${row("Custo total",sa.cost,sb.cost," ouro",false)}${keys.map(([k,l,u])=>row(l,sa[k]||0,sb[k]||0,u||"")).join("")}</tbody></table>
    <h4>Na prática (exemplo simplificado)</h4>
    <table class="rp-t"><tbody>
      ${row("Ataque básico num alvo com 100 de armadura",ta.aa,tb.aa)}${row("Dano por segundo de ataques",ta.dps,tb.dps)}
      ${row("Habilidade (150 + 70% do PH) num alvo com 70 de RM",ta.spell,tb.spell)}
      ${row("Vida efetiva contra dano físico",ta.ehpP,tb.ehpP)}${row("Vida efetiva contra dano mágico",ta.ehpM,tb.ehpM)}</tbody></table>
    <p class="rp-sub">Conta com um campeão genérico no nível 11 e sem efeitos passivos dos itens. Serve para entender o que cada atributo faz: armadura e resistência mágica multiplicam a vida, letalidade e penetração ignoram parte da resistência do alvo, crítico multiplica o ataque.</p></div>`;
}

/* ---------- tracker do TFT ---------- */
async function loadTftHist(refresh){
  const box=$("tftHist"); if(!box) return;
  const r=await api("tft_history", !!refresh); S.tftH=r;
  const pc=p=>p<=1?"p1":p<=4?"p4":"p8";
  if(!r.n){ box.innerHTML=`<h2>Suas partidas de TFT</h2><p class="rp-sub">${r.syncing?'<span class="spin"></span> Buscando as suas partidas de TFT (cliente do LoL e OP.GG)…':r.error?esc(r.error):"Nenhuma partida de TFT encontrada."}</p>${r.syncing?"":'<button class="btn" onclick="loadTftHist(true)">Tentar de novo</button>'}`;
    if(r.syncing) setTimeout(()=>{ if(S.view==="tft") loadTftHist(); },2500); return; }
  const W=260,H=54, tr=r.trend, x=i=>4+i*(W-8)/Math.max(1,tr.length-1), y=p=>4+(p-1)*(H-8)/7;
  box.innerHTML=`<div class="tfth-h"><h2>Suas partidas de TFT</h2><button class="btn" onclick="loadTftHist(true)">Atualizar</button></div>
    <div class="pl-avg"><div><b>${fmtv(r.avg)}</b><small>Colocação média</small></div><div><b>${r.top4}%</b><small>Top 4</small></div><div><b>${r.wins}</b><small>Vitórias (1º)</small></div><div><b>${r.n}</b><small>Partidas</small></div></div>
    ${tr.length>1?`<svg class="tf-tr" viewBox="0 0 ${W} ${H}" role="img" aria-label="Colocação nas últimas partidas"><line x1="4" x2="${W-4}" y1="${y(4.5)}" y2="${y(4.5)}" class="mid"/><polyline points="${tr.map((p,i)=>`${x(i).toFixed(1)},${y(p).toFixed(1)}`).join(" ")}"/>${tr.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p)}" r="3" class="${pc(p)}"><title>${p}º</title></circle>`).join("")}</svg>
      <p class="rp-sub">Colocação nas últimas ${tr.length} (acima da linha = top 4).${r.beforeAvg?` Média recente ${fmtv(r.recentAvg)} contra ${fmtv(r.beforeAvg)} antes.`:""}</p>`:""}
    <div class="tfth-g"><div><h4>Suas composições</h4>${r.comps.map(c=>`<div class="pl-row"><span>${esc(c.name)}</span><span>${c.n} jogos · ${c.top4}% top 4</span><b class="${c.avg<=4?"good-t":"bad-t"}">${fmtv(c.avg)}º</b></div>`).join("")}</div>
      <div><h4>Unidades que você mais usa</h4>${r.units.map(u=>`<div class="pl-row"><span>${esc(u.name)}</span><span>${u.n} jogos</span><b>${fmtv(u.avg)}º</b></div>`).join("")}</div></div>
    <p class="rp-sub">O OP.GG entrega as últimas partidas a cada consulta; o programa guarda todas, então o histórico cresce conforme você joga.</p>
    <h4>Últimas partidas</h4><div class="tfth-l">${r.last.map(g=>`<div class="tg"><b class="pl ${pc(g.place)}">${g.place}º</b><div><span>${g.traits.map(t=>`${esc(t.name)} ${t.n}`).join(" · ")}</span><small>${g.units.map(u=>esc(u.name)+(u.stars>1?" "+"★".repeat(u.stars):"")).join(", ")}</small>${g.augments.length?`<small class="tg-aug">Aprimoramentos: ${g.augments.map(esc).join(", ")}</small>`:""}</div></div>`).join("")}</div>`;
  if(r.syncing) setTimeout(()=>{ if(S.view==="tft") loadTftHist(); },2500);
}
/* ---------- meta por elo ---------- */
async function loadTierMeta(pos){
  const box=$("tierMeta"); if(!box) return; box.querySelector(".tm-out").innerHTML='<p class="rp-sub"><span class="spin"></span> Buscando os 10 campeões mais jogados da rota em três elos no OP.GG (leva alguns segundos)…</p>';
  box.querySelectorAll(".seg button").forEach(b=>b.setAttribute("aria-pressed", String(b.getAttribute("onclick").includes("'"+pos+"'"))));
  const r=await api("meta_by_tier", pos); const out=box.querySelector(".tm-out"); if(!out) return;
  if(!r.ok){ out.innerHTML=`<p class="rp-sub">${esc(r.msg)}</p>`; return; }
  const ch=(l)=>l.map(c=>`<div class="pl-row"><span>${esc(c.name)}</span><span>${fmtv(c.low)}% → ${fmtv(c.high)}%</span><b class="${c.diff>0?"good-t":"bad-t"}">${c.diff>0?"+":""}${fmtv(c.diff)}</b></div>`).join("");
  out.innerHTML=`<div class="tfth-g"><div><h4>Melhoram no elo alto (${esc(r.low)} → ${esc(r.high)})</h4>${ch(r.rise)||'<p class="rp-sub">–</p>'}</div><div><h4>Pioram no elo alto</h4>${ch(r.fall)||'<p class="rp-sub">–</p>'}</div></div>
    <div class="tm-tiers">${r.tiers.map(t=>`<div><h4>${esc(t.label)}</h4>${t.top.map(c=>`<div class="pl-row"><span>${esc(c.name)}</span><span></span><b>${fmtv(c.wr)}%</b></div>`).join("")}</div>`).join("")}</div>
    <p class="rp-sub">Taxa de vitória nas partidas ranqueadas de cada faixa de elo, entre os 10 campeões mais jogados da rota (OP.GG).</p>`;
}

/* ---------- exportar PDF: documento limpo, só com o conteúdo escolhido ---------- */
function printSection(id, title){
  const src=$(id); if(!src){ toast("Nada para exportar ainda.",true); return; }
  const clone=src.cloneNode(true);
  clone.querySelectorAll("input,select,textarea,.btns,.chips-g,.dy-new,script").forEach(e=>e.remove());
  clone.querySelectorAll("button").forEach(b=>{ if(b.classList.contains("btn")||b.classList.contains("ct-add")){ b.remove(); return; }
    const sp=document.createElement("span"); sp.className=b.className; sp.innerHTML=b.innerHTML; b.replaceWith(sp); });
  // o estilo da janela fica em app.css: o documento de impressão carrega o mesmo arquivo e depois aplica o tema claro
  const appCss=$("appCss")?new URL($("appCss").getAttribute("href"), location.href).href:"";
  const styles=[...document.querySelectorAll("style")].map(s=>s.textContent).join("\n");
  const css=`${styles}
    :root,body{--abyss:#fff;--deep:#fff;--deep2:#f4f6f8;--line:#d0d7de;--parch:#1f2328;--muted:#57606a;--gold:#0f766e;--gold-dim:#99d5cc;--good:#1a7f37;--bad:#cf222e;--warn:#9a6700}
    html,body{background:#fff!important;color:#1f2328!important;height:auto!important;overflow:visible!important;display:block!important}
    body{margin:0;padding:18px 22px;font-size:12px}
    body::before,body::after{display:none!important}
    *{animation:none!important;transition:none!important;box-shadow:none!important;text-shadow:none!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
    .reveal,.enter,[class*="fade"]{opacity:1!important;transform:none!important}
    .panel,.an-detail,.rp-f,.pl-avg div{background:#fff!important;border-color:#d0d7de!important}
    .panel{break-inside:avoid;margin-bottom:12px}
    .pl-grid{grid-template-columns:1fr 1fr!important}.pl-wide{grid-column:1/-1}
    .an-grid{display:block!important}
    h1.doc{font-size:20px;margin:0 0 2px}.doc-sub{color:#57606a;margin:0 0 14px}
    img{max-width:100%}
    @page{size:A4;margin:12mm}`;
  const f=document.createElement("iframe"); f.setAttribute("aria-hidden","true");
  f.style.cssText="position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden";
  document.body.appendChild(f);
  const d=f.contentDocument;
  d.open(); d.write(`<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>${esc(title)}</title>${appCss?`<link rel="stylesheet" href="${esc(appCss)}">`:""}<style>${css}</style></head><body>
    <h1 class="doc">${esc(title)}</h1><p class="doc-sub">LoL Pick Helper · ${new Date().toLocaleString("pt-BR")}</p>${clone.innerHTML}</body></html>`); d.close();
  let fired=false;
  const go=()=>{ if(fired) return; fired=true; try{ f.contentWindow.focus(); f.contentWindow.print(); }catch(e){ toast("Não consegui abrir a impressão.",true); } setTimeout(()=>f.remove(),60000); };
  // espera o app.css e as imagens carregarem (no máximo 2,5 s)
  const link=d.querySelector("link[rel=stylesheet]");
  const waits=[...d.images].filter(i=>!i.complete);
  if(link&&!link.sheet) waits.push(link);
  if(!waits.length) setTimeout(go,150); else { let n=waits.length; const done=()=>{ if(--n<=0) setTimeout(go,50); }; waits.forEach(i=>{ i.onload=i.onerror=done; }); setTimeout(go,2500); }
}



/* ícones das habilidades e combos com imagem */
const AA_ICON=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 3.5l6 6-9 9H5.5v-6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 6l6 6M4 20l3-3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`;
function skillIcon(r, key, small){
  const cls=`sk-ic${small?" sm":""} k-${key}`;
  if(key==="AA"||key==="A") return `<span class="${cls} aa" title="Ataque básico">${AA_ICON}<b>AA</b></span>`;
  const sp=key==="P"?r.passive:(r.spells||[]).find(x=>x.key===key);
  const img=sp&&sp.img&&!/\/$/.test(sp.img)&&S.ddVer?`${DD}/${S.ddVer}/img/${sp.img}`:"";
  return `<span class="${cls}" title="${esc((sp&&sp.name)||key)}">${img?`<img src="${esc(img)}" alt="" loading="lazy" onerror="this.remove()">`:""}<b>${esc(key)}</b></span>`;
}
function comboSeq(seq, r){
  // "E + Q + R", "Q > AA > E" ou "EREQAQWAQ"
  let parts=String(seq).includes(">")?seq.split(/\s*>\s*/):String(seq).includes("+")?seq.split(/\s*\+\s*/):/^[QWERA]+$/i.test(seq)?(seq.toUpperCase().match(/AA|A|Q|W|E|R/g)||[]):[seq];
  const out=parts.map(k=>{ const t=k.trim(), u=t.toUpperCase();
    if(["Q","W","E","R","P"].includes(u)) return skillIcon(r,u,true);
    if(u==="AA"||u==="A") return skillIcon(r,"AA",true);
    if(/flash/i.test(t)) return `<span class="sk-ic sm sum" title="Flash"><img src="${esc(S.ddVer?`${DD}/${S.ddVer}/img/spell/SummonerFlash.png`:"")}" alt="" onerror="this.remove()"><b>F</b></span>`;
    return `<span class="ck">${esc(t)}</span>`; });
  return `<span class="cseq" title="${esc(seq)}">${out.join('<i aria-hidden="true">›</i>')}</span>`;
}
/* criadores de conteúdo */
function vidCard(v, champ){
  return `<button class="vc" onclick="openVideo(${esc(JSON.stringify(v.url))},${esc(JSON.stringify(v.name+": "+v.title))})" title="${esc(v.title)}">
    <span class="vc-th"><img src="https://i.ytimg.com/vi/${esc(v.id)}/mqdefault.jpg" alt="" loading="lazy" onerror="this.style.visibility='hidden'"><i aria-hidden="true">▶</i></span>
    <span class="vc-t"><b>${esc(v.name)}</b><small>${esc(v.note)}</small>${v.bio&&v.bio!==v.note?`<span class="vc-bio">${esc(v.bio)}</span>`:""}<em>${esc(v.title)}</em></span></button>`;
}
function creatorsHtml(c, name){
  if(!c) return "";
  const link=(u,l,sub="",q="")=>`<a href="#" class="cr-l" onclick="${q?`playQuery(${esc(JSON.stringify(q))},${esc(JSON.stringify(l))},${esc(JSON.stringify(u))})`:`api('open_url',${esc(JSON.stringify(u))})`};return false"><span aria-hidden="true">▶</span><span><b>${esc(l)}</b>${sub?`<small>${esc(sub)}</small>`:""}</span></a>`;
  const ppl=list=>list.map(p=>`<div class="cr-person"><b>${esc(p.name)}</b><small>${esc(p.note)} · ${esc(p.where)}</small><span>${link(p.url,"Vídeo mais visto",`${p.name} jogando de ${name}`,p.q)}${link(p.live,"Ao vivo","Twitch")}</span></div>`).join("");
  const cur=(title,list)=>{ const ok=(list||[]).filter(v=>v.id); const missing=(list||[]).filter(v=>!v.id);
    return ok.length||missing.length?`<div class="cr-cur"><h4>${title}</h4><div class="vc-g">${ok.map(v=>vidCard(v,name)).join("")}</div>${missing.map(v=>`<p class="rp-sub">${esc(v.name)} (${esc(v.note)}): ${link("https://www.youtube.com/results?search_query="+encodeURIComponent(v.name+" "+name),"Ver vídeos no YouTube","","")}</p>`).join("")}</div>`:""; };
  const curated=cur("Monos brasileiros (vídeos em português)",c.monosBr)+cur("Profissionais do Brasil",c.prosBr)+cur("Profissionais de fora",c.prosIntl);
  const A=c.auto||{}, AL=[["guia_pt","Guia em português"],["mono_br","Mono brasileiro jogando"],["guide_en","Guia em inglês"],["otp","One trick de alto elo"]];
  const autoCards=AL.filter(([k])=>A[k]).map(([k,l])=>vidCard({...A[k], name:l, note:A[k].channel+(A[k].views?` · ${Number(A[k].views).toLocaleString("pt-BR")} visualizações`:"")}, name)).join("");
  const missing=AL.filter(([k])=>!A[k]).map(([,l])=>l);
  const guides=`<div class="cr-cur"><h4>Guias e gameplays</h4>${autoCards?`<div class="vc-g">${autoCards}</div>`:""}${missing.length?`<p class="rp-sub">${autoCards?"Ainda sendo escolhidos":"Os vídeos de guia deste campeão ainda estão sendo escolhidos"}: ${missing.join(", ").toLowerCase()}. A lista é completada todo dia.</p>`:""}</div>`;
  const L=(c.linked||[]), cur2=new Set([...(c.monosBr||[]),...(c.prosBr||[]),...(c.prosIntl||[])].map(v=>v.name));
  const lrow=v=>`<div class="lk">${v.id?vidCard({...v, note:v.bio||""}, name):`<div class="lk-p"><b>${esc(v.name)}</b><small>${esc(v.bio||"")}</small>${link("https://www.youtube.com/results?search_query="+encodeURIComponent(v.name+" "+name),"Vídeos de "+v.name+" com "+name,"")}</div>`}</div>`;
  const lbr=L.filter(v=>v.region==="br"&&!cur2.has(v.name)), lin=L.filter(v=>v.region!=="br"&&!cur2.has(v.name));
  const linked=lbr.length||lin.length?`<div class="cr-cur"><h4>Profissionais e criadores ligados a ${esc(name)}</h4><div class="cr-cols"><div><h4>Brasil</h4>${lbr.map(lrow).join("")||`<p class="rp-sub">Nenhum registrado.</p>`}</div><div><h4>Internacionais</h4>${lin.map(lrow).join("")||`<p class="rp-sub">Nenhum registrado.</p>`}</div></div></div>`:"";
  return `<div class="cr"><h3>Quem joga de ${esc(name)}</h3>${curated}${linked}${guides}
    <p class="rp-sub cr-fb">Faltou alguém que joga muito de ${esc(name)}? <button class="link" style="color:var(--gold)" onclick="openFeedback('creator',${esc(JSON.stringify(name))})">Avise aqui</button>.</p>
    ${(c.br||[]).length||(c.people||[]).length?`<details class="cr-more"><summary>Outros profissionais e streamers da rota de ${esc(name)}</summary><div class="cr-cols">
    <div><h4>Brasileiros</h4>${(c.br||[]).length?`<div class="cr-p">${ppl(c.br)}</div>`:""}</div>
    <div><h4>Gringos</h4>${(c.people||[]).length?`<div class="cr-p">${ppl(c.people)}</div>`:""}</div></div></details>`:""}</div>`;
}
/* aba Vídeos de profissionais */
S.pv={data:null,tab:"br",q:""};
async function renderProVideos(){
  const box=$("proVidOut"); if(!box) return;
  if(!S.pv.data){ const r=await api("pro_videos"); S.pv.data=r.videos||[]; }
  const q=nq(S.pv.q), list=S.pv.data.filter(v=>v.region===S.pv.tab&&(!q||nq(v.champ+" "+v.name).includes(q)));
  const cnt=k=>S.pv.data.filter(v=>v.region===k).length;
  const by={}; list.forEach(v=>(by[v.champ]=by[v.champ]||[]).push(v));
  box.innerHTML=`<div class="pv-bar"><div class="seg">${[["br","Profissionais do Brasil"],["intl","Profissionais de fora"],["mono","Monos brasileiros"]].map(([k,l])=>`<button aria-pressed="${S.pv.tab===k}" data-pvt="${k}">${l} <small>${cnt(k)}</small></button>`).join("")}</div>
      <input class="inp" id="pvQ" type="search" placeholder="Procurar campeão ou jogador" value="${esc(S.pv.q)}" aria-label="Procurar vídeos"></div>
    <div class="pv-list">${Object.keys(by).sort().map(ch=>`<div class="pv-ch"><div class="pv-chh">${pic(ch,"icon",(by[ch][0]||{}).alias)}<b>${esc(ch)}</b><button class="prof-btn" onclick="openProfile(${esc(JSON.stringify(ch))})">Perfil</button></div><div class="vc-g">${by[ch].map(v=>vidCard(v,ch)).join("")}</div></div>`).join("")||`<p class="rp-sub">Nenhum vídeo com esse filtro.</p>`}</div>
    <p class="rp-sub">Vídeos escolhidos um por um. Tocam aqui no app, sem precisar de chave do YouTube.</p>`;
  box.querySelectorAll("[data-pvt]").forEach(b=>b.onclick=()=>{ S.pv.tab=b.dataset.pvt; renderProVideos(); });
  const qi=$("pvQ"); qi.oninput=()=>{ clearTimeout(qi._t); qi._t=setTimeout(()=>{ S.pv.q=qi.value; renderProVideos().then(()=>{ const n=$("pvQ"); n.focus(); n.setSelectionRange(n.value.length,n.value.length); }); },220); };
}
/* página de runas */
S.rn={data:null,tree:null,sel:null};
async function renderRunes(){
  const box=$("runesOut"); if(!box) return;
  if(!S.rn.data){ const r=await api("rune_guide"); if(!r.ok){ box.innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; } S.rn.data=r; S.rn.tree=r.trees[0].id; }
  const D=S.rn.data, T=D.trees.find(t=>t.id===S.rn.tree)||D.trees[0];
  const all=T.slots.flat(), sel=all.find(x=>x.id===S.rn.sel)||T.slots[0][0];
  const icon=p=>`${DD}/img/${p}`;
  box.innerHTML=`<div class="rn-how panel"><h2>Como funciona uma página de runas</h2><ol>${D.how.map(h=>`<li>${esc(h)}</li>`).join("")}</ol>${D.shards.map(x=>`<p class="rp-sub"><b>${esc(x.title)}:</b> ${esc(x.text)}</p>`).join("")}</div>
    <div class="rn-trees" role="tablist">${D.trees.map(t=>`<button role="tab" aria-selected="${t.id===T.id}" data-rtree="${t.id}"><img src="${esc(icon(t.icon))}" alt="">${esc(t.name)}</button>`).join("")}</div>
    <div class="rn-wrap"><div>
      <div class="panel rn-tree"><div class="rn-th"><img src="${esc(icon(T.icon))}" alt=""><div><h2>${esc(T.name)}</h2><p>${esc(T.short)}</p><p class="rp-sub">Combina com: ${esc(T.who)}</p></div></div>
        ${T.examples.length?`<div class="rn-ex"><small>Quem costuma usar</small>${T.examples.map(c=>`<button class="rn-c" onclick="openChamp(${esc(JSON.stringify(c.name))})" title="${esc(c.name)}">${pic(c.name,"icon",c.alias)}</button>`).join("")}</div>`:""}
        ${T.slots.map((row,i)=>`<div class="rn-row"><span class="rn-rl">${i===0?"Runa principal (escolha 1)":`Linha ${i}`}</span><div class="rn-rs">${row.map(x=>`<button class="rn-r${i===0?" key":""}${x.id===sel.id?" on":""}" data-rune="${x.id}" title="${esc(x.name)}"><img src="${esc(icon(x.icon))}" alt=""><span>${esc(x.name)}</span></button>`).join("")}</div></div>`).join("")}</div></div>
      <div class="panel rn-d"><div class="rn-dh"><img src="${esc(icon(sel.icon))}" alt=""><div><h3>${esc(sel.name)}</h3><small>${esc(T.name)}</small></div></div>
        ${sel.guide?`<p class="rn-simple">${esc(sel.guide.simple)}</p><p><b>Quando usar:</b> ${esc(sel.guide.when)}</p>${sel.guide.examples.length?`<p class="rp-sub">Exemplos: ${sel.guide.examples.map(esc).join(", ")}</p>`:""}`:`<p class="rn-simple">${esc(sel.short)}</p>`}
        <details${sel.guide?"":" open"}><summary>Descrição oficial completa</summary><p class="rn-long">${esc(sel.long).replace(/\n/g,"<br>")}</p></details>
        <h4>Canais que ensinam o jogo</h4><div class="cr-s">${D.general.map(g=>`<a href="#" class="cr-l" onclick="api('open_url',${esc(JSON.stringify(g.url))});return false"><span aria-hidden="true">▶</span><span><b>${esc(g.name)}</b><small>${esc(g.note)}</small></span></a>`).join("")}</div>
        <p class="rp-sub">Para um campeão específico, a página dele traz a página de runas recomendada e criadores que jogam com ele.</p></div></div>`;
  box.querySelectorAll("[data-rtree]").forEach(b=>b.onclick=()=>{ S.rn.tree=+b.dataset.rtree; S.rn.sel=null; renderRunes(); });
  box.querySelectorAll("[data-rune]").forEach(b=>b.onclick=()=>{ S.rn.sel=+b.dataset.rune; renderRunes(); });
}
/* ---------- perfil do campeão: história, relações e vídeos ---------- */
/* vídeo do YouTube dentro do app */
function ytId(u){ const m=/(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([\w-]{6,})/.exec(String(u||"")); return m?m[1]:null; }
function openVideo(url, title){
  const id=ytId(url); if(!id){ api("open_url", url); return; }
  let d=$("vidDlg"); if(!d){ d=document.createElement("div"); d.id="vidDlg"; d.className="prof-dlg"; d.setAttribute("role","dialog"); d.setAttribute("aria-modal","true");
    d.addEventListener("click",e=>{ if(e.target===d||e.target.closest("[data-close]")) d.remove(); }); document.body.appendChild(d); }
  d.innerHTML=`<div class="vid-card"><div class="vid-h"><b>${esc(title||"Vídeo")}</b><span><button class="link" onclick="api('open_url',${esc(JSON.stringify(url))})">Abrir no YouTube</button><button class="btn" data-close aria-label="Fechar">×</button></span></div>
    <div class="vid-box"><iframe src="https://www.youtube-nocookie.com/embed/${esc(id)}?autoplay=1&rel=0" title="${esc(title||"Vídeo")}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div></div>`;
}
document.addEventListener("keydown",e=>{ if(e.key==="Escape"){ const v=$("vidDlg"); if(v){ v.remove(); return; } } });
async function playQuery(q, title, fallback){
  let d=$("vidDlg"); if(!d){ d=document.createElement("div"); d.id="vidDlg"; d.className="prof-dlg"; d.setAttribute("role","dialog"); d.setAttribute("aria-modal","true");
    d.addEventListener("click",e=>{ if(e.target===d||e.target.closest("[data-close]")) d.remove(); }); document.body.appendChild(d); }
  d.innerHTML=`<div class="vid-card"><div class="vid-h"><b>${esc(title)}</b><button class="btn" data-close aria-label="Fechar">×</button></div><p class="rp-sub" style="padding:14px"><span class="spin"></span> Procurando o vídeo mais assistido e mais bem avaliado…</p></div>`;
  const r=await api("video_pick", q); if(!$("vidDlg")) return;
  if(r.ok){ openVideo(r.url, `${title} · ${r.title} (${r.channel}, ${Number(r.views).toLocaleString("pt-BR")} visualizações)`); return; }
  if(r.needKey){ d.innerHTML=`<div class="vid-card"><div class="vid-h"><b>${esc(title)}</b><button class="btn" data-close aria-label="Fechar">×</button></div>
      <div class="yt-key"><p>Para achar o vídeo com mais visualizações e melhor taxa de curtidas e tocar aqui dentro, o app usa a API oficial do YouTube com uma chave sua. Ela é grátis e dá para umas 100 buscas por dia; cada busca fica guardada por 7 dias.</p>
        <ol><li>Abra o <a href="#" onclick="api('open_url','https://console.cloud.google.com/apis/library/youtube.googleapis.com');return false">Google Cloud Console</a> e ative a "YouTube Data API v3".</li><li>Em Credenciais, crie uma "Chave de API".</li><li>Cole a chave abaixo.</li></ol>
        <div class="two"><input class="inp" id="ytKey" placeholder="Chave da API do YouTube" autocomplete="off"><button class="btn primary" id="ytSave">Salvar e tocar</button></div>
        <p class="rp-sub"><button class="link" onclick="api('open_url',${esc(JSON.stringify(fallback))})">Abrir a busca no YouTube</button></p></div></div>`;
    $("ytSave").onclick=async()=>{ const k=$("ytKey").value.trim(); if(!k) return; await api("set_youtube_key", k); playQuery(q, title, fallback); };
    return; }
  d.innerHTML=`<div class="vid-card"><div class="vid-h"><b>${esc(title)}</b><button class="btn" data-close aria-label="Fechar">×</button></div><p style="padding:14px">${esc(r.msg||"Não achei um vídeo.")} <button class="link" onclick="api('open_url',${esc(JSON.stringify(fallback))})">Abrir a busca no YouTube</button></p></div>`;
}
/* perfil do campeão: história, região, relações, criadores e vídeos */
const KC_REL={familia:"fam",casal:"love",mentor:"mentor",aliados:"ally",rivais:"rival",inimigos:"enemy",teoria:"theory"};
function profileHtml(r, combos, inPage){
  const linkA=(u,l,q)=>`<a href="#" class="pv" onclick="${ytId(u)?`openVideo(${esc(JSON.stringify(u))},${esc(JSON.stringify(l))})`:q?`playQuery(${esc(JSON.stringify(q))},${esc(JSON.stringify(l))},${esc(JSON.stringify(u))})`:`api('open_url',${esc(JSON.stringify(u))})`};return false"><span aria-hidden="true">▶</span>${esc(l)}</a>`;
  const rel=(r.relations.length||r.npcs.length)?`<div class="prof-tree"><div class="pt-me">${pic(r.name,"icon",r.alias)}<b>${esc(r.name)}</b></div>
      <div class="pt-list">${r.relations.map(x=>`<button class="pt-r ${KC_REL[x.kind]||""}" data-prof="${esc(x.name)}" title="Abrir o perfil de ${esc(x.name)}"><i aria-hidden="true"></i>${pic(x.name,"icon",x.alias)}<span><b>${esc(x.name)}</b><small>${esc(x.kindLabel)}: ${esc(x.text)}</small></span></button>`).join("")}
      ${r.npcs.map(x=>`<a href="#" class="pt-r npc" onclick="api('open_url',${esc(JSON.stringify("https://wiki.leagueoflegends.com/en-us/"+encodeURIComponent(x.name.replace(/ /g,"_"))))});return false" title="Personagem que não é jogável no LoL"><i aria-hidden="true"></i>${x.img?`<img class="npc-img" style="object-position:${esc(x.pos||"50% 20%")}" src="${esc(x.img)}" alt="" loading="lazy" onerror="this.outerHTML='<span class=npc-av>${esc(initials(x.name))}</span>'">`:`<span class="npc-av">${esc(initials(x.name))}</span>`}<span><b>${esc(x.name)}</b><small>${esc(x.relation)} · fora do LoL: ${esc(x.text)}</small></span></a>`).join("")}</div></div>`
    :`<p class="rp-sub">Nenhuma relação famosa registrada para ${esc(r.name)} ainda.</p>`;
  const reg=r.region?`<div class="prof-reg"><span class="reg-b">${esc(r.region.name)}</span><p>${esc(r.region.desc)}</p>
      ${r.sameRegion&&r.sameRegion.length?`<div class="reg-row"><small>Também de ${esc(r.region.name)}</small>${r.sameRegion.map(c=>`<button class="reg-c" data-prof="${esc(c.name)}" title="${esc(c.name)}">${pic(c.name,"icon",c.alias)}</button>`).join("")}</div>`:""}</div>`:"";
  return `<div class="prof-card${inPage?" in-page":""}">
    <div class="prof-hero">${pic(r.name,"splash",r.alias)}<div class="prof-hh"><h2>${esc(r.name)}</h2><p>${[r.title,r.region&&r.region.name].filter(Boolean).map(esc).join(" · ")}</p>
      <button class="btn primary prof-skinbtn" onclick="openSkinGallery(${esc(JSON.stringify(r.name))})">Ver as skins${(r.skins||[]).length?` (${r.skins.length})`:""}</button></div>${inPage?"":`<button class="btn prof-x" data-close aria-label="Fechar">×</button>`}</div>
    <div class="prof-body">
      <div>${r.bio?`<div class="prof-bio"><div><small>O que é</small><b>${esc(r.bio.species)}</b></div><div><small>Idade estimada</small><b>${esc(r.bio.age)}</b></div><p>${esc(r.bio.speciesDesc)}</p></div>`:""}
        <h3>Região</h3>${reg||`<p class="rp-sub">Região não registrada.</p>`}
        <h3>História</h3>${r.lore?`<div class="prof-lore">${esc(r.lore).split(/\n+/).map(p=>`<p>${p}</p>`).join("")}</div>`:`<p class="rp-sub">${r.loading?"Baixando a história do patch…":"Sem história disponível."}</p>`}
        <p class="rp-sub">Texto oficial da Riot. <a href="#" class="prof-link" onclick="api('open_url','${esc(r.universe)}');return false">Ler a biografia completa e os contos no Universo de League of Legends</a></p>
        <h3>Para saber mais sobre a história</h3>${(r.creators&&r.creators.auto&&r.creators.auto.lore_pt)?`<div class="vc-g one">${vidCard({...r.creators.auto.lore_pt, name:"A história de "+r.name, note:r.creators.auto.lore_pt.channel}, r.name)}</div>`:""}
        <div class="prof-vids">${(r.loreLinks||[]).filter(v=>!(v.q&&r.creators&&r.creators.auto&&r.creators.auto.lore_pt&&/história/.test(v.label))).map(v=>linkA(v.url,v.label,v.q)).join("")}</div></div>
      <div><h3>Relações</h3>${rel}<p class="rp-sub">Ligações da história oficial de Runeterra e da série Arcane, incluindo personagens que não são jogáveis (imagens do TFT). As marcadas como "Especulação dos fãs" são teorias e casais da comunidade, não fatos oficiais.</p>
        ${creatorsHtml(r.creators, r.name)}
        <h3>Vídeos</h3>${(r.creators&&r.creators.auto&&r.creators.auto.spotlight)?`<div class="vc-g one">${vidCard({...r.creators.auto.spotlight, name:"Apresentação de "+r.name, note:r.creators.auto.spotlight.channel}, r.name)}</div>`:""}<div class="prof-vids">${[...r.videos.filter(v=>!(r.creators&&r.creators.auto&&r.creators.auto.spotlight&&/Apresentação/.test(v.label))), ...(combos||[]).filter(c=>c.video).slice(0,6).map(c=>({label:`Combo: ${c.name}`,url:c.video}))].map(v=>linkA(v.url,v.label,v.q)).join("")}</div>
        <p class="rp-sub">Os vídeos tocam aqui no app, numa janela que você fecha quando quiser. ${r.hasYtKey?"Cada busca escolhe o vídeo com mais visualizações e melhor taxa de curtidas.":"Para escolher automaticamente o vídeo mais assistido e bem avaliado, o app pede uma chave grátis do YouTube no primeiro clique."}</p></div>
      ${(r.skins||[]).length?`<div class="prof-skins-w"><h3>Skins <small class="rp-sub">${r.skins.length} visuais · clique para ver o vídeo da skin</small></h3><div class="prof-skins">${r.skins.map(k=>{ const nm=k.num===0?`${r.name} (padrão)`:k.name; return `<button class="pskin" onclick="playQuery(${esc(JSON.stringify((k.num===0?r.name+" classic":k.name)+" SkinSpotlights League of Legends PC skin spotlight"))},${esc(JSON.stringify("Skin: "+nm))},${esc(JSON.stringify("https://www.youtube.com/results?search_query="+encodeURIComponent(k.name+" SkinSpotlights skin spotlight -\"wild rift\"")))})" title="${esc(nm)}"><img src="${esc(DD)}/img/champion/loading/${esc(r.alias)}_${esc(k.num)}.jpg" alt="" loading="lazy" onerror="this.style.visibility='hidden'"><span>${esc(nm)}${k.chromas?' <i title="tem cromas">◆</i>':""}</span></button>`; }).join("")}</div></div>`:""}
    </div></div>`;
}
async function loadProfileData(name){
  const r=await api("champion_profile", name); if(!r.ok) return {r};
  let combos=[]; try{ combos=(await api("champion_combos", name, null)).combos||[]; }catch(e){}
  return {r, combos};
}
async function openProfile(name, tries=0){
  let dlg=$("profDlg"); if(!dlg){ dlg=document.createElement("div"); dlg.id="profDlg"; dlg.className="prof-dlg"; dlg.setAttribute("role","dialog"); dlg.setAttribute("aria-modal","true");
    dlg.addEventListener("click",e=>{ const p=e.target.closest("[data-prof]"); if(p){ openProfile(p.dataset.prof); return; } if(e.target===dlg||e.target.closest("[data-close]")) dlg.remove(); });
    document.addEventListener("keydown",function k(e){ if(e.key==="Escape"&&$("profDlg")&&!$("vidDlg")){ $("profDlg").remove(); } }); document.body.appendChild(dlg); }
  if(!tries) dlg.innerHTML=`<div class="prof-card"><p class="rp-sub"><span class="spin"></span> Carregando o perfil…</p></div>`;
  const {r, combos}=await loadProfileData(name); if(!$("profDlg")) return;
  if(!r.ok){ dlg.innerHTML=`<div class="prof-card"><p>${esc(r.msg)}</p><button class="btn" data-close>Fechar</button></div>`; return; }
  dlg.innerHTML=profileHtml(r, combos, false);
  if(!r.lore && tries<6){ setTimeout(()=>{ const d=$("profDlg"); if(d && d.querySelector(".prof-hh h2") && d.querySelector(".prof-hh h2").textContent===r.name) openProfile(name, tries+1); }, 4000); }
}
/* aba Campeões */
S.ch={idx:null,q:"",reg:"",sp:"",role:"",sel:null};
async function renderChamps(){
  const box=$("champsOut"); if(!box) return;
  if(!S.ch.idx){ const r=await api("champion_index"); S.ch.idx=r; }
  const D=S.ch.idx, q=nq(S.ch.q);
  const list=D.champs.filter(c=>(!S.ch.reg||c.region===S.ch.reg)&&(!S.ch.sp||c.species===S.ch.sp)&&(!S.ch.role||(c.tags||[]).includes(S.ch.role))&&(!q||nq(c.name).includes(q)));
  const cnt={}, scnt={}, rcnt={}; D.champs.forEach(c=>{ cnt[c.region]=(cnt[c.region]||0)+1; scnt[c.species]=(scnt[c.species]||0)+1; (c.tags||[]).forEach(t=>rcnt[t]=(rcnt[t]||0)+1); });
  const roleName=Object.fromEntries((D.roles||[]).map(r=>[r.key,r.name]));
  const sel=(id,label,cur,opts,counts)=>`<label class="ch-sel"><small>${label}</small><select class="inp" id="${id}"><option value="">Todas</option>${opts.filter(r=>counts[r.key]).map(r=>`<option value="${esc(r.key)}"${cur===r.key?" selected":""}>${esc(r.name)} (${counts[r.key]})</option>`).join("")}</select></label>`;
  const desc=[S.ch.reg&&(D.regions.find(r=>r.key===S.ch.reg)||{}).desc, S.ch.sp&&((D.species||[]).find(r=>r.key===S.ch.sp)||{}).desc].filter(Boolean);
  box.innerHTML=`<div class="ch-bar2">
      <div class="ch-search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input class="inp" id="chQ" type="search" placeholder="Procurar campeão" value="${esc(S.ch.q)}" aria-label="Procurar campeão"></div>
      <div class="seg ch-roles" role="group" aria-label="Função">${[{key:"",name:"Todos"},...(D.roles||[])].map(r=>`<button aria-pressed="${S.ch.role===r.key}" data-role="${r.key}">${esc(r.name)}</button>`).join("")}</div>
      ${sel("chReg","Região",S.ch.reg,D.regions,cnt)}${sel("chSp","Categoria",S.ch.sp,D.species||[],scnt)}
    </div>
    ${desc.length?`<p class="rp-sub ch-desc">${desc.map(esc).join(" ")}</p>`:""}
    <div class="ch-wrap2${S.ch.sel?" has-sel":""}">
      <div class="ch-list"><div class="ch-count">${list.length} ${list.length===1?"campeão":"campeões"}</div>
        <div class="ch-grid2">${list.map(c=>`<button class="ch-t${S.ch.sel===c.name?" on":""}" data-chsel="${esc(c.name)}" title="${esc(c.name)}"><span class="ch-img">${pic(c.name,"icon",c.alias)}</span><b>${esc(c.name)}</b><small>${esc((c.tags||[]).map(t=>roleName[t]||t).slice(0,2).join(" · "))}</small></button>`).join("")||`<p class="rp-sub">Nenhum campeão com esses filtros.</p>`}</div></div>
      ${S.ch.sel?`<div id="chProf"><p class="rp-sub"><span class="spin"></span> Carregando ${esc(S.ch.sel)}…</p></div>`:`<div id="chProf" hidden></div>`}
    </div>`;
  const rs=$("chReg"), ss=$("chSp"); rs.onchange=()=>{ S.ch.reg=rs.value; renderChamps(); }; ss.onchange=()=>{ S.ch.sp=ss.value; renderChamps(); };
  const qi=$("chQ"); qi.oninput=()=>{ clearTimeout(qi._t); qi._t=setTimeout(()=>{ S.ch.q=qi.value; renderChamps().then(()=>{ const n=$("chQ"); n.focus(); n.setSelectionRange(n.value.length,n.value.length); }); },220); };
  box.querySelectorAll("[data-reg]").forEach(b=>b.onclick=()=>{ S.ch.reg=b.dataset.reg; renderChamps(); });
  box.querySelectorAll("[data-sp]").forEach(b=>b.onclick=()=>{ S.ch.sp=b.dataset.sp; renderChamps(); });
  box.querySelectorAll("[data-role]").forEach(b=>b.onclick=()=>{ S.ch.role=b.dataset.role; renderChamps(); });
  box.querySelectorAll("[data-chsel]").forEach(b=>b.onclick=()=>{ S.ch.sel=b.dataset.chsel; renderChamps(); });
  if(S.ch.sel) chShow(S.ch.sel);
}
async function chShow(name, tries=0){
  const {r, combos}=await loadProfileData(name);
  const box=$("chProf"); if(!box||S.ch.sel!==name) return;
  if(!r.ok){ box.innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; }
  box.innerHTML=profileHtml(r, combos, true);
  if(S.ch.fxShown!==name){ S.ch.fxShown=name; const ce=(S.ch.idx&&S.ch.idx.champs||[]).find(c=>c.name===name)||{};
    playChampFx(box.querySelector(".prof-hero"), name, r.alias||ce.alias, ce.tags); }
  box.querySelectorAll("[data-prof]").forEach(b=>b.onclick=()=>{ S.ch.sel=b.dataset.prof; S.ch.q=""; S.ch.reg=""; S.ch.sp=""; S.ch.role=""; renderChamps(); $("v-champs").scrollTop=0; });
  if(!r.lore && tries<6) setTimeout(()=>{ if(S.ch.sel===name) chShow(name, tries+1); }, 4000);
}
/* ---------- análise das partidas ---------- */
S.an={sel:null,cache:{}};
async function renderAnalysis(){
  const box=$("anOut"); if(!box) return;
  const [L,P,G]=await Promise.all([api("match_list"),api("loss_patterns"),api("game_patterns")]);
  if(!L.games.length){ box.innerHTML=`<div class="panel"><h2>Análise das partidas</h2><p class="rp-sub">${L.syncing?'<span class="spin"></span> Lendo as suas partidas no cliente do LoL…':!L.hasClient?"Abra o cliente do LoL: a análise usa o histórico e a linha do tempo das suas partidas guardadas nele.":"Nenhuma partida de Summoner's Rift sua ainda."}</p></div>`; if(L.syncing) setTimeout(()=>{ if(S.histTab==="an") renderAnalysis(); },3000); return; }
  const pat=P.of?`<div class="panel lp"><h2>Padrões nas suas derrotas</h2><p class="rp-sub">O que mais se repete nas suas últimas ${P.of} derrotas${P.running?` (analisando ${P.done} de ${P.total}…)`:""}.</p>
      ${P.patterns.length?P.patterns.map(x=>`<div class="lp-r"><div class="lp-bar"><i style="--w:${Math.round(x.count/x.of*100)}%"></i></div><b>${x.count} de ${x.of}</b><span>${esc(x.text)}</span></div>`).join(""):'<p class="rp-sub">Nenhum padrão se repetiu.</p>'}</div>`
    : P.running?`<div class="panel lp"><h2>Padrões nas suas derrotas</h2><p class="rp-sub"><span class="spin"></span> Analisando as derrotas (${P.done} de ${P.total})…</p></div>`:"";
  const gp=G&&G.patterns&&G.patterns.length?`<div class="panel lp"><h2>O que muda o seu resultado</h2><p class="rp-sub">Comparado com a sua taxa de vitória geral (${G.base}% em ${G.n} partidas). Precisa de pelo menos 4 partidas em cada caso.</p>
      ${G.patterns.map(x=>`<div class="lp-r gp ${x.kind}"><b class="${x.kind==="bad"?"bad-t":"good-t"}">${x.wr}%</b><span>${esc(x.text)} <small class="rp-sub">(${x.n} partidas)</small></span></div>`).join("")}</div>`
    : G&&G.n<8?`<div class="panel lp"><h2>O que muda o seu resultado</h2><p class="rp-sub">Aparece depois de 8 partidas guardadas (tem ${G.n}).</p></div>`:"";
  const dur=s=>`${Math.floor(s/60)}min`;
  box.innerHTML=`${gp}${pat}<div class="an-grid"><div class="an-list">${L.games.map(g=>`<button class="an-g ${g.win?"w":"l"}${String(S.an.sel)===String(g.id)?" on":""}" data-gid="${g.id}">
      <span class="face">${pic(g.champ.name,"icon",g.champ.alias)}</span><span class="an-m"><b>${esc(g.champ.name)}</b><small>${g.win?"Vitória":"Derrota"} · ${esc(g.posLabel||"")} · ${dur(g.dur)}${g.opp?` · vs ${esc(g.opp.name)}`:""}</small></span>
      <span class="an-kda">${g.k}/${g.d}/${g.a}<small>${g.cs} cs</small></span></button>`).join("")}</div>
    <div class="an-detail" id="anDetail"><p class="rp-sub">Escolha uma partida para ver os momentos importantes dela.</p></div></div>`;
  if(S.an.sel) showMatch(S.an.sel);
  if(P.running) setTimeout(()=>{ if(S.histTab==="an") refreshPatterns(); },2500);
}
async function refreshPatterns(){ const P=await api("loss_patterns"); const el=document.querySelector("#anOut .lp"); if(!el){ return; }
  if(!P.running){ renderAnalysis(); return; } el.querySelector(".rp-sub").innerHTML=`<span class="spin"></span> Analisando as derrotas (${P.done} de ${P.total})…`; setTimeout(()=>{ if(S.histTab==="an") refreshPatterns(); },2500); }
async function showMatch(gid){
  S.an.sel=gid; document.querySelectorAll(".an-g").forEach(b=>b.classList.toggle("on",b.dataset.gid===String(gid)));
  const box=$("anDetail"); box.innerHTML='<p class="rp-sub"><span class="spin"></span> Lendo a linha do tempo da partida…</p>';
  let r=S.an.cache[gid]; if(!r){ r=await api("match_analysis",gid); if(r.ok) S.an.cache[gid]=r; }
  if(String(S.an.sel)!==String(gid)) return;
  if(!r.ok){ box.innerHTML=`<p class="rp-sub bad-t">${esc(r.msg)}</p>`; return; }
  const W=560,H=140,P=20, n=r.gold.length, mx=Math.max(1000,...r.gold.map(Math.abs));
  const x=i=>P+i*(W-2*P)/Math.max(1,n-1), y=v=>H/2-v/mx*(H/2-P);
  const area=`M${x(0)} ${H/2} `+r.gold.map((v,i)=>`L${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ")+` L${x(n-1)} ${H/2} Z`;
  const marks=r.moments.map(m=>{ const i=Math.min(n-1,Math.round(m.t/60000)); return `<circle cx="${x(i)}" cy="${y(r.gold[i])}" r="4.5" class="mk s${m.sev}"><title>${m.time} · ${esc(m.text)}</title></circle>`; }).join("");
  const lane=r.lane&&r.lane["10"]?`<div class="an-lane">${["10","14"].filter(k=>r.lane[k]).map(k=>`<div><small>Aos ${k} min</small><b class="${r.lane[k].cs>=0?"good-t":"bad-t"}">${r.lane[k].cs>=0?"+":""}${r.lane[k].cs} cs</b><b class="${r.lane[k].g>=0?"good-t":"bad-t"}">${r.lane[k].g>=0?"+":""}${r.lane[k].g} ouro</b></div>`).join("")}<span class="rp-sub">contra ${r.opp?esc(r.opp.name):"o adversário"}</span></div>`:"";
  const sev=["ok","leve","médio","grave"], R=r.report||{}, C=R.compare||{rows:[]};
  const nf=v=>v==null?"–":Number(v).toLocaleString("pt-BR",{maximumFractionDigits:2});
  const cmp=C.rows.length?`<h4>Comparado com você mesmo</h4><table class="rp-t"><thead><tr><th></th><th>Esta partida</th><th>Sua média${C.n?` (${C.n})`:""}</th><th>Com ${esc(r.champ.name)}${C.nChamp?` (${C.nChamp})`:""}</th></tr></thead><tbody>
      ${C.rows.map(x=>`<tr><td>${esc(x.label)}</td><td class="${x.trend==="good"?"good-t":x.trend==="bad"?"bad-t":""}"><b>${nf(x.value)}</b>${x.trend==="good"?" ▲":x.trend==="bad"?" ▼":""}</td><td>${nf(x.avg)}</td><td>${nf(x.champ)}</td></tr>`).join("")}</tbody></table>
      ${C.champWr!=null?`<p class="rp-sub">Nas suas últimas ${C.nChamp} partidas de ${esc(r.champ.name)}: ${C.champWr}% de vitória.</p>`:`<p class="rp-sub">Primeira partida de ${esc(r.champ.name)} guardada: a comparação com o campeão aparece nas próximas.</p>`}`:"";
  const ph=(R.phases||[]).length?`<h4>Por fase do jogo</h4><div class="rp-ph">${R.phases.map(f=>`<div class="rp-f ${f.grade==="boa"?"good":f.grade==="ruim"?"bad":""}"><small>${esc(f.label)}</small><b>${f.grade==="boa"?"Boa":f.grade==="ruim"?"Difícil":"Equilibrada"}</b>
      <span>${f.ka} abates/assist. · ${f.deaths} morte${f.deaths===1?"":"s"}</span><span>${f.csMin} cs/min${f.vsOpp?` · ${f.vsOpp.cs>=0?"+":""}${f.vsOpp.cs} cs vs ${r.opp?esc(r.opp.name):"adversário"}`:""}</span>
      <span class="${f.teamGold>=0?"good-t":"bad-t"}">Time: ${f.teamGold>=0?"+":""}${f.teamGold.toLocaleString("pt-BR")} de ouro na fase</span></div>`).join("")}</div>`:"";
  box.innerHTML=`<div class="an-h"><b>${esc(r.champ.name)}</b> <span class="vd ${r.win?"buff":"nerf"}">${r.win?"Vitória":"Derrota"}</span>${R.k!=null?` <span class="rp-sub">${R.k}/${R.d}/${R.a} · ${R.cs} cs · ${Math.round((R.kp||0)*100)}% de participação</span>`:""}
      <button class="btn" style="margin-left:auto" onclick="printSection('anDetail','Relatório da partida')" title="Abre a impressão: escolha Salvar como PDF">Exportar PDF</button></div>${cmp}${ph}${lane}
    <svg class="gold" viewBox="0 0 ${W} ${H}" role="img" aria-label="Diferença de ouro do seu time"><defs><clipPath id="gUp"><rect x="0" y="0" width="${W}" height="${H/2}"/></clipPath><clipPath id="gDn"><rect x="0" y="${H/2}" width="${W}" height="${H/2}"/></clipPath></defs>
      <line x1="${P}" x2="${W-P}" y1="${H/2}" y2="${H/2}" class="mid"/><path d="${area}" class="ar up" clip-path="url(#gUp)"/><path d="${area}" class="ar dn" clip-path="url(#gDn)"/>${marks}
      <text x="${P}" y="12" class="ax">+${mx}</text><text x="${P}" y="${H-4}" class="ax">-${mx}</text><text x="${W-P}" y="${H-4}" class="ax" text-anchor="end">${n-1} min</text></svg>
    <p class="rp-sub">Diferença de ouro do seu time por minuto. Os pontos são os momentos abaixo.</p>
    ${r.notes.length?`<div class="an-notes">${r.notes.map(nt=>`<div class="an-n s${nt.sev}">${esc(nt.text)}</div>`).join("")}</div>`:""}
    <h4>Momentos</h4>${r.moments.length?`<div class="an-tl">${r.moments.map(m=>`<div class="an-mo s${m.sev}"><span class="t">${m.time}</span><span>${esc(m.text)}</span></div>`).join("")}</div>`:'<p class="rp-sub">Nenhum momento crítico encontrado.</p>'}
    <p class="rp-sub" style="margin-top:10px">Análise por regras a partir da linha do tempo da partida: aponta possíveis motivos para você revisar, não é uma certeza.</p>`;
}
document.addEventListener("click",e=>{ const g=e.target.closest(".an-g"); if(g) showMatch(g.dataset.gid); });
function openReport(gid){ show("history"); S.an.sel=gid; const b=document.querySelector('#histTabs [data-ht="an"]'); if(b) b.click(); }

/* ---------- notas oficiais do patch: leitura do HTML ---------- */
const PN_LOWER_BETTER=/recarga|custo|cooldown|tempo de conjura|tempo de canaliza|tempo de reapar|penalidade|redu[cç][aã]o de velocidade do pr[oó]prio|atraso/i;
function pnNums(t){ return (String(t).replace(/\(.*?\)/g," ").match(/\d+(?:[.\d]*\d)?(?:,\d+)?/g)||[]).map(x=>parseFloat(x.replace(/\.(?=\d{3}\b)/g,"").replace(",","."))).filter(x=>!isNaN(x)); }
function pnRatios(t){ return (String(t).match(/\d+(?:,\d+)?%\s*d[oa]s?\s+[A-Za-zÀ-ú]+/g)||[]).map(x=>parseFloat(x.replace(",","."))); }
function pnKind(label, from, to){
  const lower=PN_LOWER_BETTER.test(label);
  const a=pnNums(from), b=pnNums(to), ra=pnRatios(from), rb=pnRatios(to);
  let score=0;
  const n=Math.min(a.length,b.length); for(let i=0;i<n;i++){ if(b[i]>a[i]) score++; else if(b[i]<a[i]) score--; }
  const m=Math.min(ra.length,rb.length); for(let i=0;i<m;i++){ if(rb[i]>ra[i]) score++; else if(rb[i]<ra[i]) score--; }
  if(rb.length>ra.length) score++; else if(rb.length<ra.length) score--;
  if(lower) score=-score;
  return score>0?"buff":score<0?"nerf":"ajuste";
}
function pnText(el){ return (el&&el.textContent||"").replace(/ /g," ").replace(/\s+/g," ").trim(); }
function pnImg(el){ const i=el&&el.querySelector("img"); if(!i) return ""; const s=i.getAttribute("src")||""; const m=/[?&]f=(https?:\/\/[^&]+)/.exec(s); return m?decodeURIComponent(m[1]):s; }
function pnLines(ul){
  return [...ul.querySelectorAll(":scope > li")].map(li=>{
    const raw=pnText(li), isNew=/^\s*NOVO\b/i.test(raw), removed=/^\s*REMOVID[OA]\b/i.test(raw);
    const txt=raw.replace(/^\s*(NOVO|REMOVID[OA]|ATUALIZAD[OA])\s*/i,"");
    const ix=txt.indexOf(":"), label=ix>0&&ix<90?txt.slice(0,ix).trim():"", rest=ix>0&&ix<90?txt.slice(ix+1).trim():txt;
    const arrow=rest.split(/\s*⇒\s*/);
    if(arrow.length===2) return {label, from:arrow[0], to:arrow[1], kind:pnKind(label,arrow[0],arrow[1])};
    return {label, text:rest, kind:isNew?"novo":removed?"removido":"ajuste"};
  });
}
function pnVerdict(lines){
  const k=new Set(lines.map(l=>l.kind==="novo"?"buff":l.kind==="removido"?"nerf":l.kind));
  const b=k.has("buff"), n=k.has("nerf");
  return b&&!n?"buff":n&&!b?"nerf":"ajuste";
}
function pnEntry(block){
  const h3=block.querySelector("h3.change-title");
  const e={name:pnText(h3), img:pnImg(block.querySelector("p")||block), link:(h3.querySelector("a")||{}).href||"", context:pnText(block.querySelector("blockquote.context")), groups:[]};
  let cur={title:"", img:"", lines:[]};
  for(const el of block.querySelectorAll("h4, ul")){
    if(el.tagName==="H4"){ if(cur.lines.length||cur.title) e.groups.push(cur); cur={title:pnText(el), img:pnImg(el), lines:[]}; }
    else if(!el.closest("li")) cur.lines.push(...pnLines(el));
  }
  if(cur.lines.length||cur.title) e.groups.push(cur);
  e.groups=e.groups.filter(g=>g.lines.length||g.title);
  e.verdict=pnVerdict(e.groups.flatMap(g=>g.lines));
  return e;
}
function pnSectionKind(title){
  const t=title.toLowerCase();
  if(/^campe[oõ]es$/.test(t)) return "champions";
  if(/^itens?$/.test(t)||/mudan[cç]as nos itens/.test(t)) return "items";
  if(/^runas?$/.test(t)) return "runes";
  if(/skin|croma|visual/.test(t)) return "skins";
  if(/arena|aram|desordem|caos|classic|urf|modo/.test(t)) return "modes";
  if(/bug|qualidade/.test(t)) return "bugs";
  if(/destaques/.test(t)) return "highlights";
  return "systems";
}
function parsePatchHtml(html){
  const doc=new DOMParser().parseFromString(html,"text/html");
  const c=doc.querySelector("#patch-notes-container")||doc.body;
  const out={intro:"", highlight:null, sections:[]};
  let sec=null;
  const flush=()=>{ if(sec) out.sections.push(sec); };
  for(const node of [...c.children]){
    const h2=node.matches("h2")?node:node.querySelector(":scope > h2");
    if(h2 && node.matches("h2, header")){
      const title=pnText(h2);
      if(!title){ continue; }
      flush(); sec={title, kind:pnSectionKind(title), entries:[], skins:[], blocks:[]}; continue;
    }
    if(!sec){ if(node.matches("blockquote")) out.intro=pnText(node); continue; }
    const blocks=node.matches(".white-stone")?[node]:[...node.querySelectorAll(".white-stone")];
    const skins=[...node.querySelectorAll(".skin-box")];
    if(skins.length){ for(const s of skins) sec.skins.push({name:pnText(s.querySelector(".skin-title")), img:pnImg(s)}); continue; }
    if(!blocks.length){ const t=pnText(node); if(t) sec.blocks.push({context:"", imgs:[], parts:[{title:"", lines:[{text:t, kind:"ajuste"}]}]}); continue; }
    for(const b of blocks){
      if(b.querySelector("h3.change-title")){ sec.entries.push(pnEntry(b)); continue; }
      // bloco sem título de campeão/item: texto, listas e subtítulos (modos, sistemas, bugs)
      const g={context:"", imgs:[...b.querySelectorAll("img")].map(i=>{ const m=/[?&]f=(https?:\/\/[^&]+)/.exec(i.getAttribute("src")||""); return m?decodeURIComponent(m[1]):i.getAttribute("src"); }).filter(Boolean), parts:[]};
      let cur={title:"", img:"", lines:[]};
      for(const el of b.querySelectorAll("h4, ul, p, blockquote")){
        if(el.closest("li")) continue;
        if(el.tagName==="BLOCKQUOTE"){ const t=pnText(el); if(t){ if(!g.parts.length&&!cur.lines.length&&!cur.title) g.context=t; else cur.lines.push({text:t, kind:"contexto"}); } continue; }
        if(el.closest("blockquote")) continue;
        if(el.tagName==="H4"){ if(cur.lines.length||cur.title) g.parts.push(cur); cur={title:pnText(el), img:pnImg(el), lines:[]}; }
        else if(el.tagName==="UL") cur.lines.push(...pnLines(el));
        else { const t=pnText(el); if(t) cur.lines.push({text:t, kind:"ajuste"}); }
      }
      if(cur.lines.length||cur.title) g.parts.push(cur);
      if(!g.parts.length&&!g.context){ const t=pnText(b); if(t) g.parts.push({title:"", img:"", lines:[{text:t, kind:"ajuste"}]}); }
      if(sec.kind==="highlights" && g.imgs.length && !out.highlight){ out.highlight={img:g.imgs[0], text:g.parts.flatMap(p=>p.lines).map(l=>l.text).join(" ")}; continue; }
      sec.blocks.push(g);
    }
  }
  flush();
  out.sections=out.sections.filter(s=>s.entries.length||s.skins.length||s.blocks.length);
  return out;
}

const fmtv=x=>x==null?"":String(x).replace(/\./g,",");
/* ---------- notas do patch (tela) ---------- */
S.ph={sel:null,tab:"resumo",q:"",idx:null,notes:{},open:{}};
const PN_TABS=[["resumo","Resumo"],["champions","Campeões"],["items","Itens"],["runes","Runas"],["modes","Modos de jogo"],["systems","Sistemas"],["skins","Skins"],["bugs","Correções"]];
const PN_V={buff:"Melhorou",nerf:"Piorou",ajuste:"Ajuste"};
async function loadPatches(){
  const box=$("patchRes"); if(!box) return;
  if(!S.ph.idx){ box.innerHTML=`<p class="note"><span class="spin"></span>Buscando as notas de atualização da Riot…</p>`;
    const r=await api("patch_notes_index"); if(!r.ok){ box.innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; } S.ph.idx=r.patches; }
  if(!S.ph.sel) S.ph.sel=S.ph.idx[0].v;
  await pnLoad(S.ph.sel); renderPatches();
}
async function pnLoad(v){
  if(S.ph.notes[v]) return S.ph.notes[v];
  const r=await api("patch_notes", v);
  if(!r.ok){ S.ph.notes[v]={err:r.msg}; return S.ph.notes[v]; }
  let parsed; try{ parsed=parsePatchHtml(r.html); }catch(e){ parsed={sections:[],err:"Não consegui ler o formato dessas notas."}; }
  S.ph.notes[v]={...parsed, v:r.v, url:r.url, date:r.date};
  // a Riot marca nerfs, buffs e ajustes na imagem de resumo: lê a imagem e usa essa classificação
  const n=S.ph.notes[v], champs=(n.sections||[]).filter(x=>x.kind==="champions").flatMap(x=>x.entries);
  if(n.highlight&&champs.length){ api("patch_verdicts", v, n.highlight.img, champs.map(e=>e.name)).then(q=>{
      if(!q||!q.ok) return; let hit=0;
      for(const e of champs){ const k=q.verdicts[e.name]; if(k){ e.verdict=k; e.riot=true; hit++; } }
      n.riotVerdicts=hit; if(S.histTab==="patch"&&S.ph.sel===v) renderPatches(); }).catch(()=>{}); }
  return S.ph.notes[v];
}
function pnMine(){ const pool=(S.state&&S.state.pool)||{}; return new Set(Object.values(pool).flat().map(c=>nq(c.champ))); }
function pnLine(l){
  if(l.from!=null) return `<li class="pl ${l.kind}">${l.label?`<b>${esc(l.label)}</b>`:""}<span class="pl-v"><s>${esc(l.from)}</s> <i aria-hidden="true">→</i> <em>${esc(l.to)}</em></span></li>`;
  if(l.kind==="contexto") return `<li class="pl ctx">${esc(l.text)}</li>`;
  return `<li class="pl ${l.kind}">${l.kind==="novo"?'<span class="tagn">Novo</span>':l.kind==="removido"?'<span class="tagr">Removido</span>':""}${l.label?`<b>${esc(l.label)}</b> `:""}${esc(l.text||"")}</li>`;
}
function pnEntryHtml(e, key, kind){
  const open=S.ph.open[key]!==false;
  const mine=kind==="champions"&&pnMine().has(nq(e.name));
  return `<div class="pn-e ${e.verdict}${mine?" mine":""}" id="pn-${esc(key)}"><div class="pn-eh">${e.img?`<img src="${esc(e.img)}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">`:""}<div><b>${esc(e.name)}</b>${mine?' <span class="ph-mine" title="Está na sua lista">★ seu campeão</span>':""}</div><span class="vd ${e.verdict}">${PN_V[e.verdict]}</span></div>
    ${e.context?`<p class="pn-ctx">${esc(e.context)}</p>`:""}
    ${open?e.groups.map(g=>`${g.title?`<h5>${g.img?`<img src="${esc(g.img)}" alt="" loading="lazy" onerror="this.remove()">`:""}${esc(g.title)}</h5>`:""}<ul>${g.lines.map(pnLine).join("")}</ul>`).join(""):""}</div>`;
}
function pnBlockHtml(b){
  return `<div class="pn-b">${b.context?`<p class="pn-ctx">${esc(b.context)}</p>`:""}${b.parts.map(p=>`${p.title?`<h5>${p.img?`<img src="${esc(p.img)}" alt="" loading="lazy" onerror="this.remove()">`:""}${esc(p.title)}</h5>`:""}${p.lines.length?`<ul>${p.lines.map(pnLine).join("")}</ul>`:""}`).join("")}</div>`;
}
function pnSection(n, kind){
  const secs=n.sections.filter(s=>s.kind===kind);
  if(!secs.length) return "";
  return secs.map(s=>{
    if(s.skins.length) return `<h3 class="pn-h">${esc(s.title)}</h3><div class="pn-skins">${s.skins.map(k=>`<figure><button class="pn-skin" data-zoom="${esc(k.img)}" aria-label="Ampliar ${esc(k.name)}"><img src="${esc(k.img)}" alt="" loading="lazy"></button><figcaption>${esc(k.name)}</figcaption></figure>`).join("")}</div>`;
    const entries=s.entries.map((e,i)=>pnEntryHtml(e, kind+i+nq(e.name), kind)).join("");
    return `<h3 class="pn-h">${esc(s.title)}</h3>${entries?`<div class="pn-grid">${entries}</div>`:""}${s.blocks.map(pnBlockHtml).join("")}`;
  }).join("");
}
function pnIcons(list, kind){ return `<div class="pn-icons">${list.map((e,i)=>`<button class="pn-ic ${e.verdict}" data-jump="${esc(kind)}" title="${esc(e.name)}"><img src="${esc(e.img)}" alt="" loading="lazy" onerror="this.style.visibility='hidden'"><span>${esc(e.name)}</span></button>`).join("")}</div>`; }
function pnResumo(n){
  const champs=n.sections.filter(s=>s.kind==="champions").flatMap(s=>s.entries);
  const items=n.sections.filter(s=>s.kind==="items"||s.kind==="runes").flatMap(s=>s.entries);
  const skins=n.sections.filter(s=>s.kind==="skins").flatMap(s=>s.skins);
  const others=n.sections.filter(s=>!["champions","items","runes","skins"].includes(s.kind));
  const grp=(k,l,cls)=>{ const xs=champs.filter(e=>e.verdict===k); return xs.length?`<div class="pn-col"><h4 class="${cls}">${l} <small>${xs.length}</small></h4>${pnIcons(xs,"champions")}</div>`:""; };
  return `<div class="pn-sum"><div class="pn-sl">${grp("nerf","Pioraram","pn-nerf")}${grp("buff","Melhoraram","pn-buff")}${grp("ajuste","Ajustes","pn-adj")}
      ${champs.length?"":`<p class="rp-sub">Nenhuma mudança de campeão neste patch.</p>`}</div>
    <div class="pn-sr">${items.length?`<div class="pn-col"><h4 class="pn-sys">Itens e runas <small>${items.length}</small></h4>${pnIcons(items,"items")}</div>`:""}
      ${others.length?`<div class="pn-col"><h4 class="pn-sys">Outras mudanças</h4><div class="pn-tags">${others.map(s=>`<button class="pn-tag" data-jump="${esc(s.kind)}">${esc(s.title)}</button>`).join("")}</div></div>`:""}
      ${skins.length?`<div class="pn-col"><h4 class="pn-new">Novidades <small>${skins.length} skins</small></h4><div class="pn-skins sm">${skins.slice(0,6).map(k=>`<figure><button class="pn-skin" data-zoom="${esc(k.img)}" aria-label="Ampliar ${esc(k.name)}"><img src="${esc(k.img)}" alt="" loading="lazy"></button><figcaption>${esc(k.name)}</figcaption></figure>`).join("")}</div>${skins.length>6?`<button class="link" data-jump="skins">Ver as ${skins.length} skins</button>`:""}</div>`:""}</div></div>`;
}
function renderPatches(){
  const P=S.ph, box=$("patchRes"); if(!box||!P.idx) return;
  $("pnSel").innerHTML=P.idx.map(x=>`<button role="tab" aria-selected="${x.v===P.sel}" data-pv="${esc(x.v)}">${esc(x.v)}</button>`).join("");
  const q=nq(P.q.trim());
  if(q){ pnHistory(q); return; }
  const n=P.notes[P.sel];
  if(!n){ box.innerHTML=`<p class="note"><span class="spin"></span>Baixando as notas do patch ${esc(P.sel)}…</p>`; return; }
  if(n.err&&!n.sections.length){ box.innerHTML=`<p class="cmp-empty">${esc(n.err)}</p>`; return; }
  const have=new Set(n.sections.map(s=>s.kind));
  const tabs=PN_TABS.filter(([k])=>k==="resumo"||have.has(k));
  if(!tabs.some(([k])=>k===P.tab)) P.tab="resumo";
  const cnt=k=>k==="skins"?n.sections.filter(s=>s.kind===k).reduce((a,s)=>a+s.skins.length,0):n.sections.filter(s=>s.kind===k).reduce((a,s)=>a+(s.entries.length||s.blocks.length),0);
  const when=n.date?new Date(n.date).toLocaleDateString("pt-BR",{day:"2-digit",month:"long",year:"numeric"}):"";
  box.innerHTML=`<div class="pn-head"><div class="pn-title"><span class="pn-kick">Notas da atualização</span><h2>${esc(n.v)}</h2>${when?`<span class="rp-sub">${esc(when)}</span>`:""}</div>
      <button class="btn" onclick="api('open_url',${esc(JSON.stringify(n.url))})">Abrir no site da Riot</button></div>
    ${n.highlight?`<figure class="pn-hl"><button class="pn-skin" data-zoom="${esc(n.highlight.img)}" aria-label="Ampliar o resumo visual"><img src="${esc(n.highlight.img)}" alt="Resumo visual do patch ${esc(n.v)}"></button>${n.highlight.text?`<figcaption>${esc(n.highlight.text)}</figcaption>`:""}</figure>`:""}
    ${n.intro?`<p class="pn-intro">${esc(n.intro)}</p>`:""}
    <div class="seg pn-tabs" role="tablist">${tabs.map(([k,l])=>`<button role="tab" aria-selected="${k===P.tab}" data-pt="${k}">${l}${k!=="resumo"?` <small>${cnt(k)}</small>`:""}</button>`).join("")}</div>
    <div class="pn-body">${P.tab==="resumo"?pnResumo(n):pnSection(n,P.tab)}</div>`;
  const nt=$("pnNote"); if(nt) nt.textContent=n.riotVerdicts?`Notas oficiais da Riot (leagueoflegends.com). Nerfs, buffs e ajustes dos campeões lidos da imagem de resumo da Riot (${n.riotVerdicts} campeões).`:"Notas oficiais da Riot (leagueoflegends.com). Enquanto a imagem de resumo da Riot não é lida, a classificação dos campeões é calculada pelos números de cada mudança.";
}
async function pnHistory(q){
  const P=S.ph, box=$("patchRes");
  const done=P.idx.filter(x=>P.notes[x.v]).length;
  const hits=[];
  for(const x of P.idx){ const n=P.notes[x.v]; if(!n||!n.sections) continue;
    for(const s of n.sections){ for(const e of s.entries) if(nq(e.name).includes(q)) hits.push({v:x.v, kind:s.kind, e});
      for(const k of s.skins) if(nq(k.name).includes(q)) hits.push({v:x.v, kind:"skins", skin:k}); } }
  const prog=done<P.idx.length?`<p class="note"><span class="spin"></span>Lendo as notas dos últimos patches: ${done} de ${P.idx.length}…</p>`:"";
  box.innerHTML=prog+(hits.length?`<div class="pn-hist">${hits.map(h=>h.skin?`<div class="pn-hi"><div class="pn-hv">${esc(h.v)}</div><div class="pn-skins sm"><figure><button class="pn-skin" data-zoom="${esc(h.skin.img)}"><img src="${esc(h.skin.img)}" alt="" loading="lazy"></button><figcaption>${esc(h.skin.name)}</figcaption></figure></div></div>`
      :`<div class="pn-hi"><div class="pn-hv">${esc(h.v)}</div>${pnEntryHtml(h.e, "h"+h.v+nq(h.e.name), h.kind)}</div>`).join("")}</div>`
    :done>=P.idx.length?`<p class="rp-sub">Nada com esse nome nos últimos ${P.idx.length} patches.</p>`:"");
  if(done<P.idx.length && !P._loadingAll){ P._loadingAll=true;
    for(const x of P.idx){ if(!P.notes[x.v]){ await pnLoad(x.v); if(nq(P.q.trim())) pnHistory(nq(P.q.trim())); } }
    P._loadingAll=false; }
}
document.addEventListener("click",async e=>{
  const pv=e.target.closest("[data-pv]"); if(pv){ S.ph.sel=pv.dataset.pv; S.ph.q=""; $("phQ").value=""; renderPatches(); await pnLoad(S.ph.sel); renderPatches(); return; }
  const pt=e.target.closest("[data-pt]"); if(pt){ S.ph.tab=pt.dataset.pt; renderPatches(); return; }
  const j=e.target.closest("[data-jump]"); if(j&&$("patchRes").contains(j)){ S.ph.tab=j.dataset.jump; renderPatches(); scrollToEl($("patchRes")); return; }
  const z=e.target.closest("[data-zoom]"); if(z){ let d=$("pnZoom"); if(!d){ d=document.createElement("div"); d.id="pnZoom"; d.className="prof-dlg"; d.addEventListener("click",()=>d.remove()); document.body.appendChild(d); } d.innerHTML=`<img src="${esc(z.dataset.zoom)}" alt="" style="max-width:96vw;max-height:92vh;border-radius:12px">`; return; }
});
document.addEventListener("input",e=>{ if(e.target.id==="phQ"){ S.ph.q=e.target.value; clearTimeout(S.ph._q); S.ph._q=setTimeout(renderPatches,250); } });
/* entradas escalonadas logo depois de trocar de tela */
S.enterUntil = performance.now() + 3200;
const ENTER_SEL = ".card,.cand,.comp,.at,.alt,.hrow,.panel,.lastgame,.ready .who,.arena-pick,.metric,.irow,.pick,.ct";
new MutationObserver(muts => {
  if(performance.now() > S.enterUntil || FX.lite || reduceMotion) return;
  const seen = new Map();
  for(const mu of muts) for(const n of mu.addedNodes){ if(n.nodeType!==1) continue;
    const list = (n.matches && n.matches(ENTER_SEL) ? [n] : []).concat([...n.querySelectorAll(ENTER_SEL)]);
    for(const el of list){ if(el.closest("#picker") && !el.closest(".picker.on")) continue;
      const parent = el.parentElement; const i = seen.get(parent) || 0; seen.set(parent, i+1);
      el.style.setProperty("--i", Math.min(i, 14)); el.classList.add("enter");
      el.addEventListener("animationend", () => el.classList.remove("enter"), {once:true}); } }
}).observe(document.querySelector("main"), {childList:true, subtree:true});
new MutationObserver(muts => { for(const mu of muts) for(const n of mu.addedNodes){ if(n.nodeType!==1) continue;
  if(n.matches && n.matches(".pick")) { n.style.setProperty("--i", Math.min([...n.parentElement.children].indexOf(n), 24)); n.classList.add("enter"); } } })
  .observe(document.getElementById("pickerGrid"), {childList:true});
document.addEventListener("click", e => { if(e.target.closest(".nav,.seg button,.role-tabs button")) S.enterUntil = performance.now() + 900; }, true);

/* revelação do campeão recomendado */
function splitName(el){
  if(!el || el.dataset.split) return; el.dataset.split = 1;
  const t = el.textContent; el.setAttribute("aria-label", t);
  el.innerHTML = [...t].map((ch,i)=> ch===" " ? " " : `<span class="ch" aria-hidden="true" style="--c:${i}">${esc(ch)}</span>`).join("");
}
function revealHero(){
  if(FX.lite || reduceMotion) return;
  const hero = document.querySelector("#live .hero"); if(!hero) return;
  const art = hero.querySelector(".art"); if(!art) return;
  if(!art.parentElement.classList.contains("art-wrap")){ const w=document.createElement("div"); w.className="art-wrap"; art.replaceWith(w); w.appendChild(art); }
  hero.classList.add("reveal"); splitName(hero.querySelector(".champ-name")); sfx("best");
  const adv = hero.querySelector(".adv"); if(adv && !adv.hasAttribute("data-count")) { adv.setAttribute("data-count",""); countUp(adv); }
  setTimeout(()=>{ const r = art.getBoundingClientRect(); window.fxBurst && fxBurst(r.left + r.width/2, r.top + r.height*.45, 60); }, 260);
}

/* inimigos que acabaram de aparecer */
S.seenEnemies = new Set();
function markNewEnemies(){
  const L = S.state && S.state.live; if(!L){ S.seenEnemies = new Set(); return; }
  document.querySelectorAll("#live .hex").forEach(h => { const n = h.getAttribute("title") || h.textContent.trim();
    if(n && !S.seenEnemies.has(n) && h.querySelector("img,.ini")){ S.seenEnemies.add(n); h.classList.add("new"); } });
}

/* cards 3D que seguem o mouse (no máximo um cálculo por quadro) */
const TILT_SEL = ".card,.comp,.at,.lastgame,.arena-pick,.ct";
let tiltEl = null, tiltEv = null, tiltRaf = 0;
function untilt(el){ if(!el) return; el.classList.remove("hov"); el.style.setProperty("--rx","0deg"); el.style.setProperty("--ry","0deg"); }
document.addEventListener("pointermove", e => {
  if(FX.lite || reduceMotion) return;
  tiltEv = e; if(tiltRaf) return;
  tiltRaf = requestAnimationFrame(() => { tiltRaf = 0; const ev = tiltEv;
    const el = ev.target.closest && ev.target.closest(TILT_SEL);
    if(el !== tiltEl){ untilt(tiltEl); tiltEl = el; }
    if(!el) return;
    if(!el.classList.contains("tilt")){ el.classList.add("tilt"); const g=document.createElement("i"); g.className="glare"; el.appendChild(g); }
    const r = el.getBoundingClientRect(), x = (ev.clientX - r.left)/r.width, y = (ev.clientY - r.top)/r.height;
    const max = el.matches(".arena-pick,.comp") ? 3 : 8;
    el.classList.add("hov");
    el.style.setProperty("--ry", ((x-.5)*max*2).toFixed(1)+"deg"); el.style.setProperty("--rx", ((.5-y)*max*2).toFixed(1)+"deg");
    el.style.setProperty("--mx", (x*100).toFixed(0)+"%"); el.style.setProperty("--my", (y*100).toFixed(0)+"%");
  });
}, {passive:true});
document.addEventListener("pointerleave", () => { untilt(tiltEl); tiltEl = null; });

/* onda nos botões */
document.addEventListener("pointerdown", e => {
  const b = e.target.closest && e.target.closest(".btn"); if(!b || FX.lite || reduceMotion) return;
  const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height);
  const sp = document.createElement("span"); sp.className = "ripple";
  sp.style.cssText = `width:${s}px;height:${s}px;left:${e.clientX-r.left-s/2}px;top:${e.clientY-r.top-s/2}px`;
  b.appendChild(sp); setTimeout(()=>sp.remove(), 700);
  if(b.classList.contains("primary") && window.fxBurst) fxBurst(e.clientX, e.clientY, 18);
});

$("fxSeg").addEventListener("click", async e => { const b=e.target.closest("[data-fx]"); if(!b) return;
  S.fx=b.dataset.fx; setFxLevel(S.fx); document.querySelectorAll("#fxSeg button").forEach(x=>x.setAttribute("aria-pressed", String(x===b)));
  await api("set_fx", S.fx); toast(S.fx==="lite"?"Efeitos leves ativados.":"Efeitos completos ativados."); });

/* ---------- galeria de skins: arte de cada skin e o vídeo do Skin Spotlights ---------- */
async function openSkinGallery(champ){
  let d=$("skinGal"); if(d) d.remove();
  d=document.createElement("div"); d.id="skinGal"; d.className="prof-dlg"; d.setAttribute("role","dialog"); d.setAttribute("aria-modal","true");
  d.innerHTML=`<div class="sg-card"><div class="vid-h"><b>Skins de ${esc(champ)}</b><button class="btn" data-close aria-label="Fechar">×</button></div><div class="modes-load"><span class="spin"></span> Buscando as skins…</div></div>`;
  d.addEventListener("click",e=>{ if(e.target===d||e.target.closest("[data-close]")) d.remove(); });
  d.addEventListener("keydown",e=>{ if(e.key==="Escape") d.remove(); });
  document.body.appendChild(d);
  const r=await api("champion_skins", champ); if(!$("skinGal")) return;
  const card=d.querySelector(".sg-card");
  if(!r.ok){ card.innerHTML+=`<p class="rp-sub" style="padding:14px">${esc(r.msg)}</p>`; card.querySelector(".modes-load").remove(); return; }
  const base=S.state&&S.state.imgBase;
  const art=(num,kind)=>base?`${base}/img/${kind==="splash"?"skinsplash":"skinload"}/${r.alias}_${num}`:`${DD}/img/champion/${kind}/${r.alias}_${num}.jpg`;
  const show=num=>{ const s=r.skins.find(x=>x.num===num)||r.skins[0]; S.sgCur=s.num;
    d.querySelector(".sg-big").innerHTML=`<img src="${esc(art(s.num,"splash"))}" alt="" onerror="this.style.visibility='hidden'">
      <div class="sg-cap"><h3>${esc(s.num?s.name:`${r.champ} (padrão)`)}</h3><div class="btns" style="margin:0">
        <button class="btn primary" data-vid>Ver o vídeo da skin</button><button class="btn" data-bg>Usar como fundo do programa</button></div></div>`;
    d.querySelectorAll(".sg-t").forEach(b=>b.classList.toggle("on",+b.dataset.num===s.num)); };
  card.innerHTML=`<div class="vid-h"><b>Skins de ${esc(r.champ)} <small class="rp-sub">${r.skins.length} skins</small></b><button class="btn" data-close aria-label="Fechar">×</button></div>
    <div class="sg-big"></div>
    <div class="sg-strip">${r.skins.map(s=>`<button class="sg-t" data-num="${s.num}" title="${esc(s.name)}"><img src="${esc(art(s.num,"loading"))}" alt="" loading="lazy" onerror="this.style.visibility='hidden'"><span>${esc(s.num?s.name:"Padrão")}</span></button>`).join("")}</div>`;
  card.addEventListener("click", async e=>{
    const t=e.target.closest(".sg-t"); if(t){ show(+t.dataset.num); return; }
    const s=r.skins.find(x=>x.num===S.sgCur)||r.skins[0];
    if(e.target.closest("[data-vid]")){ const nm=s.num?s.name:r.champ; playQuery(`${nm} SkinSpotlights League of Legends PC skin spotlight`, nm, `https://www.youtube.com/results?search_query=${encodeURIComponent(nm+" SkinSpotlights skin spotlight -\"wild rift\"")}`); }
    if(e.target.closest("[data-bg]")){ await api("set_look",{bg:r.champ}); await api("set_look",{skin:s.num, skinName:s.name}); Object.assign(S.state.look||{},{bg:r.champ,bgSkin:s.num,bgSkinName:s.num?s.name:""}); applyLook(S.state.look); toast("Fundo trocado."); }
  });
  show(0);
}

/* ---------- calendário de dias jogados ---------- */
const WD=["segunda","terça","quarta","quinta","sexta","sábado","domingo"];
async function renderCalendar(){
  const box=$("plCal"); if(!box) return;
  let r; try{ r=await api("play_calendar", 182); }catch(e){ r={ok:false}; }
  if(!$("plCal")) return;
  if(!r.ok){ box.innerHTML=`<h2>Dias em que você jogou</h2><p class="rp-sub">Não consegui montar o calendário.</p>`; return; }
  const day=k=>new Date(k+"T12:00:00"), iso=d=>d.toISOString().slice(0,10);
  const start=day(r.start), end=day(r.today);
  const first=new Date(start); first.setDate(first.getDate()-((first.getDay()+6)%7));  // começa na segunda
  const max=Math.max(1,...Object.values(r.days).map(e=>e.g));
  const lvl=g=>!g?0:g<=Math.ceil(max*0.25)?1:g<=Math.ceil(max*0.5)?2:g<=Math.ceil(max*0.75)?3:4;
  const cols=[], months=[];
  for(let w=new Date(first); w<=end; w.setDate(w.getDate()+7)){
    const cells=[];
    for(let i=0;i<7;i++){ const d=new Date(w); d.setDate(d.getDate()+i); const k=iso(d), e=r.days[k];
      if(d<start||d>end){ cells.push(`<i class="cal-c out"></i>`); continue; }
      const label=`${d.toLocaleDateString("pt-BR",{weekday:"long",day:"numeric",month:"long"})}: ${e?`${e.g} ${e.g===1?"partida":"partidas"}, ${e.w} ${e.w===1?"vitória":"vitórias"}${e.m?`, ${Math.round(e.m)} min`:""}`:"não jogou"}`;
      cells.push(`<i class="cal-c l${lvl(e&&e.g)}" title="${esc(label)}"></i>`); }
    const m=new Date(w); if(m.getDate()<=7) months.push([cols.length, m.toLocaleDateString("pt-BR",{month:"short"}).replace(".","")]);
    cols.push(`<div class="cal-w">${cells.join("")}</div>`);
  }
  const stat=(v,l)=>`<div><b>${v}</b><small>${l}</small></div>`;
  box.innerHTML=`<div class="cal-h"><div><h2>Dias em que você jogou</h2><p class="rp-sub">Últimos 6 meses, pelas partidas lidas do cliente do LoL e pelas seleções registradas no programa.</p></div>
      <div class="cal-st">${stat(r.days30,"dias jogados nos últimos 30")}${stat(r.streak,r.streak===1?"dia seguido agora":"dias seguidos agora")}${stat(r.bestStreak,"maior sequência")}${stat(String(r.perDay).replace(".",","),"partidas por dia jogado")}${r.topWeekday!=null?stat(WD[r.topWeekday],"dia em que mais joga"):""}</div></div>
    <div class="cal"><div class="cal-days"><span>seg</span><span></span><span>qua</span><span></span><span>sex</span><span></span><span>dom</span></div>
      <div class="cal-body"><div class="cal-months" style="--n:${cols.length}">${months.map(([i,t])=>`<span style="grid-column:${i+1}">${esc(t)}</span>`).join("")}</div><div class="cal-grid">${cols.join("")}</div></div></div>
    <div class="cal-leg">Menos <i class="cal-c l0"></i><i class="cal-c l1"></i><i class="cal-c l2"></i><i class="cal-c l3"></i><i class="cal-c l4"></i> Mais · ${r.games} partidas em ${r.daysPlayed} dias</div>`;
}
