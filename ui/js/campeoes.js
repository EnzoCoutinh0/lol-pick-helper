/* Seus campeões, matchups, seletor de campeões, runas e feitiços. */
/* ---------------- seus campeões ---------------- */
let acctKey="";
function agoText(t){ if(!t) return ""; const m=Math.max(1,Math.round((Date.now()/1000-t)/60)); return m<60?`há ${m} min`:`há ${Math.round(m/60)} h`; }
function renderAcct(){
  const a=S.state.account, o=S.state.opgg, bar=$("acctBar");
  const rid=a.riot_id||"";
  const loadingHist = o.loading && !(o.history&&o.history.updated);
  const key=JSON.stringify([rid, a.region, S.state.autoPool, S.state.countNormals, S.state.hiddenCount, o.loading, o.error, o.history, o.profile&&o.profile.champions, S.state.source]);
  if(key===acctKey) return;
  if(bar.contains(document.activeElement) && document.activeElement.tagName==="INPUT" && document.activeElement.type!=="checkbox") return;
  acctKey=key;
  if(!rid || !rid.includes("#")){
    bar.className="acct empty";
    bar.innerHTML=`<div class="who"><b>Monte a lista pelo seu Riot ID</b>
      <p>O programa olha a sua temporada ranqueada e as suas últimas partidas, coloca aqui os campeões que você joga em cada posição e calcula as estrelas pelo seu desempenho.</p></div>
      <div class="inline"><input class="inp" id="poolRiot" placeholder="Nome#BR1" value="${esc(rid)}" aria-label="Seu Riot ID">
        <select class="inp" id="poolRegion" aria-label="Região">${S.state.regions.map(r=>`<option ${r===(a.region||"br1").toUpperCase()?"selected":""}>${r}</option>`).join("")}</select>
        <button class="btn primary" id="poolRiotSave">Montar minha lista</button></div>`;
    $("poolRiotSave").onclick=saveRiotFromPool;
    $("poolRiot").onkeydown=e=>{ if(e.key==="Enter") saveRiotFromPool(); };
    return;
  }
  bar.className="acct";
  const h=o.history||{}, games=h.games||0;
  let line;
  if(S.state.source!=="opgg") line="A lista automática usa o OP.GG. Volte a fonte para OP.GG nas Configurações para atualizar.";
  else if(o.error && !games) line=esc(o.error);
  else if(loadingHist) line=`<span class="spin"></span>Buscando a sua temporada e as suas últimas partidas no OP.GG…`;
  else line=`Lista montada pela sua temporada${o.profile?` (${o.profile.champions} campeões)`:""}, por ${games} partidas recentes do OP.GG e pelas partidas e maestria lidas do cliente do LoL. Atualizada ${agoText(h.updated)||"agora"}.${o.loading?` <span class="spin"></span>atualizando…`:""}`;
  bar.innerHTML=`<div class="who"><b class="pii">${esc(rid)}</b><p class="${o.error&&!games?"err":""}">${line}</p></div>
    <label class="toggle"><input type="checkbox" id="autoPool" ${S.state.autoPool?"checked":""}> Atualizar sozinho</label>
    <label class="toggle" title="Desligado: só partidas ranqueadas contam em Seus campeões e na comparação com amigos"><input type="checkbox" id="countNormals" ${S.state.countNormals?"checked":""}> Contar partidas normais</label>
    <button class="btn" id="syncNow">Atualizar agora</button>
    ${S.state.hiddenCount?`<button class="link" id="restoreHidden">Trazer de volta ${S.state.hiddenCount} removido${S.state.hiddenCount>1?"s":""}</button>`:""}
    <button class="link" id="changeRiot">Trocar Riot ID</button>`;
  $("autoPool").onchange=async e=>{ await api("set_auto_pool", e.target.checked); refreshSoon(); toast(e.target.checked?"A lista vai se atualizar sozinha.":"Atualização automática desligada."); };
  $("countNormals").onchange=async e=>{ await api("set_count_normals", e.target.checked); acctKey=""; refreshSoon(); toast(e.target.checked?"Partidas normais entram na conta.":"Só partidas ranqueadas entram na conta."); };
  $("syncNow").onclick=async ()=>{ await api("sync_account"); acctKey=""; toast("Buscando as suas partidas no OP.GG."); };
  if($("restoreHidden")) $("restoreHidden").onclick=async ()=>{ await api("restore_hidden"); refreshSoon(); toast("Campeões removidos de volta na lista."); };
  $("changeRiot").onclick=()=>{ show("settings"); setTimeout(()=>{ scrollToEl($("riotId"),{block:"center"}); $("riotId").focus({preventScroll:true}); },50); };
}
async function saveRiotFromPool(){
  const rid=$("poolRiot").value.trim();
  if(!rid.includes("#")){ toast("Use o formato Nome#TAG, por exemplo Nome#BR1.", true); return; }
  $("riotId").value=rid; $("region").value=$("poolRegion").value;
  await api("save_account", account()); acctKey=""; toast("Montando a sua lista pelo OP.GG…");
}
function metricHtml(c){
  const m=c.mastery&&c.mastery.level?` · maestria <b>${c.mastery.level}</b>`:"";
  if(c.games){ const wr=Math.round(c.wins/c.games*100); return `<b>${c.games}</b> jogos, <b class="${wr>=55?"good-t":wr<=46?"bad-t":""}">${wr}%</b> de vitória${m}`; }
  if(c.recent){ return `<b>${c.recent}</b> jogos recentes${m}`; }
  if(m) return `maestria <b>${c.mastery.level}</b> (${Number(c.mastery.points||0).toLocaleString("pt-BR")} pontos)`;
  return "";
}
function tagHtml(c){
  if(!(S.state.account.riot_id||"").includes("#")) return c.example?`<span class="tag">Exemplo</span>`:"";
  if(c.adjusted) return `<span class="tag manual" title="Você clicou nas estrelas: elas não mudam nas atualizações">Seu ajuste</span>`;
  if(c.auto) return `<span class="tag auto" title="Veio do seu histórico (OP.GG e cliente do LoL), com estrelas calculadas por ele">Do seu histórico</span>`;
  return c.games ? `<span class="tag auto" title="Você adicionou; as estrelas vêm do seu histórico no OP.GG">Estrelas do OP.GG</span>`
                 : `<span class="tag manual" title="Você adicionou e ainda não tem partidas com ele">Adicionado por você</span>`;
}
function renderPool(){
  renderAcct();
  const pool = S.state.pool, mus = S.state.matchups;
  const key = JSON.stringify([pool, mus, S.poolPos, S.champsRev, S.state.account.riot_id]);
  if(key===S.lastPoolKey) return;
  S.lastPoolKey = key;
  $("posSeg").innerHTML = POS.map(([p,label]) =>
    `<button aria-pressed="${p===S.poolPos}" onclick="S.poolPos='${p}';S.lastPoolKey='';renderPool()">${label}<small>${(pool[p]||[]).length}</small></button>`).join("");
  const list = [...(pool[S.poolPos]||[])].sort((a,b)=>b.comfort-a.comfort || (b.games||0)-(a.games||0));
  $("poolGrid").innerHTML = list.map(c => {
    const n = Object.keys(findMu(c.champ)).length;
    const nm = esc(JSON.stringify(c.champ));
    return `<div class="card">
      <button class="x" title="Remover ${esc(c.champ)}" aria-label="Remover ${esc(c.champ)}" onclick="removePool(${nm})">×</button>
      <button class="pic pic-btn" onclick="openChamp(${nm},S.poolPos)" title="Ver runas e itens de ${esc(c.champ)}">${pic(c.champ,"tiles")}<span class="pic-cta">Ver build</span></button>
      <div class="body"><h3><button class="name-btn" onclick="openChamp(${nm},S.poolPos)">${esc(c.champ)}</button></h3>
        <div class="rate" role="group" aria-label="Domínio">${[1,2,3,4,5].map(i=>`<button class="${i<=c.comfort?"on":""}" aria-label="${i} de 5" onclick="setComfort(${nm},${i})">★</button>`).join("")}</div>
        <div class="metric">${metricHtml(c)}</div>
        <div class="row" style="margin-top:4px">${tagHtml(c)}</div>
        <div class="row card-links"><button class="link" onclick="openChamp(${nm},S.poolPos)">Build</button><button class="link" onclick="openDrawer(${nm})">Matchups${n?` (${n})`:""}</button><button class="link" onclick="openStyles(${nm},S.poolPos)">Formas de jogar</button></div>
      </div></div>`;
  }).join("") + `<button class="add" onclick="openPicker('Adicionar campeão de ${POS.find(p=>p[0]===S.poolPos)[1]}', addPool, (S.state.pool[S.poolPos]||[]).map(c=>c.champ), S.poolPos)"><span><b>+</b>Adicionar campeão</span></button>`;
}
function findMu(champ){ const m=S.state.matchups; const k=Object.keys(m).find(k=>norm(k)===norm(champ)); return k?m[k]:{}; }
async function addCounter(champ, pos){ await api("set_pool", pos, champ, 3); toast(`${champ} adicionado à sua lista.`); refreshSoon(); }
async function addPool(champ){ await api("set_pool", S.poolPos, champ, 3); toast(`${champ} adicionado.`); refreshSoon(); }
async function setComfort(champ, n){ await api("set_pool", S.poolPos, champ, n, true); refreshSoon(); }
async function removePool(champ){ await api("remove_pool", S.poolPos, champ); toast(`${champ} removido.`); refreshSoon(); }
function refreshSoon(){ S.lastPoolKey=""; S.lastLiveKey=""; }

/* ---------------- gaveta de matchups ---------------- */
async function loadInsights(champ){
  try{ S.insights = await api("champ_insights", champ, S.poolPos); }catch(e){ S.insights=null; }
  if(S.drawerChamp===champ) renderDrawer(true);
}
function openDrawer(champ){ S.drawerChamp=champ; S.insights=null; loadInsights(champ); renderDrawer(true); $("drawer").classList.add("on"); $("drawer").setAttribute("aria-hidden","false"); $("scrim").classList.add("on"); }
function closeDrawer(){ S.drawerChamp=null; $("drawer").classList.remove("on"); $("drawer").setAttribute("aria-hidden","true"); if(!$("picker").classList.contains("on")) $("scrim").classList.remove("on"); }
let drawerKey="";
function renderDrawer(force){
  const champ=S.drawerChamp, table=findMu(champ);
  const key=JSON.stringify([champ,table,S.insights]);
  if(!force && key===drawerKey) return;
  if(document.activeElement && document.activeElement.type==="range" && $("drawer").contains(document.activeElement) && !force) return;
  drawerKey=key;
  const nm=esc(JSON.stringify(champ));
  const rows=Object.entries(table).sort((a,b)=>b[1]-a[1]).map(([e,v])=>{
    const en=esc(JSON.stringify(e));
    return `<div class="mrow"><div class="face">${pic(e,"icon")}</div><div>${esc(e)}</div>
      <input type="range" min="-3" max="3" step="1" value="${v}" aria-label="Ajuste contra ${esc(e)}"
        oninput="this.nextElementSibling.textContent=fmtAdj(+this.value)" onchange="setMu(${nm},${en},+this.value)">
      <output class="${v>0?"good-t":v<0?"bad-t":""}">${fmtAdj(v)}</output>
      <button class="rm" title="Remover" aria-label="Remover ajuste contra ${esc(e)}" onclick="setMu(${nm},${en},0)">×</button></div>`;
  }).join("");
  const I=S.insights, posLabel=POS.find(p=>p[0]===S.poolPos)[1];
  const irow=(c,val,cls)=>`<div class="irow"><div class="face">${pic(c.name,"icon",c.alias)}</div><div>${esc(c.name)}</div><div class="val ${cls}">${val}</div></div>`;
  const pctRow=c=>{ const wr=c.wins/c.games*100; return irow(c,`${wr.toFixed(0)}%`, wr>=51?"good-t":wr<=49?"bad-t":""); };
  let ins = `<div class="ins">`;
  if(!I){ ins += `<p class="note"><span class="spin"></span>Carregando matchups…</p>`; }
  else {
    ins += `<h3>Seus confrontos no ${posLabel}</h3>`;
    ins += I.mine.length ? I.mine.map(c=>irow(c,`${c.wins}V ${c.games-c.wins}D`, c.wins*2>c.games?"good-t":c.wins*2<c.games?"bad-t":"")).join("")
      : `<p class="note">Nenhum confronto registrado ainda. Eles aparecem conforme você joga com o Riot ID preenchido.</p>`;
    if(I.best.length){
      ins += `<div class="cols"><div><h3>Melhores matchups</h3>${I.best.map(pctRow).join("")}</div><div><h3>Piores matchups</h3>${I.worst.map(pctRow).join("")}</div></div>
        <p class="note">Taxa de vitória de ${esc(champ)} contra cada adversário de rota, no OP.GG${I.base?`. Média geral: ${(I.base*100).toFixed(1)}%`:""}.</p>`;
    } else ins += `<p class="note">Os matchups do OP.GG para esse campeão ainda estão sendo baixados.</p>`;
  }
  ins += `<h3>Seus ajustes</h3><p class="note">Somam às estatísticas. −3 perco muito, +3 ganho fácil.</p></div>`;
  $("drawer").innerHTML = `<header><div class="face">${pic(champ,"icon")}</div><div><h2>${esc(champ)}</h2>
      <p>${posLabel}</p></div>
      <button class="btn close" onclick="closeDrawer()">Fechar</button></header>
    <div class="list">${ins}${rows || `<p class="empty-note">Nenhum ajuste ainda. Se os números não batem com a sua experiência contra algum campeão, adicione aqui.</p>`}</div>
    <footer><button class="btn primary" onclick="openPicker(${esc(JSON.stringify("Ajuste de "+champ+" contra"))}, e=>setMu(${nm},e,1), [${nm}].concat(Object.keys(findMu(${nm}))))">Adicionar inimigo</button></footer>`;
}
const fmtAdj = v => v>0?"+"+v:v<0?"−"+Math.abs(v):"0";
async function setMu(me, enemy, v){ await api("set_matchup", me, enemy, v); drawerKey=""; refreshSoon(); setTimeout(()=>renderDrawer(true),150); }

/* ---------------- seletor de campeões ---------------- */
let pickCb=null, pickBlocked=[], pickRole="";
const ROLE_ICON={top:'<path d="M4 4h12l-4 4H8v4l-4 4z"/><path d="M20 20H8l4-4h4v-4l4-4z" opacity=".45"/>',
  jungle:'<path d="M12 3c-1 4-4 5-4 9a4 4 0 0 0 8 0c0-4-3-5-4-9z"/><path d="M5 6c2 2 2 5 1 8M19 6c-2 2-2 5-1 8" fill="none" stroke="currentColor" stroke-width="1.6"/>',
  middle:'<path d="M17 4h3v3L7 20H4v-3z"/><path d="M4 4h7L4 11zM20 20h-7l7-7z" opacity=".45"/>',
  bottom:'<path d="M20 20H8l4-4h4v-4l4-4z"/><path d="M4 4h12l-4 4H8v4l-4 4z" opacity=".45"/>',
  utility:'<path d="M9 4h6l-1 4h-4zM5 8h14l-3 4h-3v6l-1 2-1-2v-6H8z"/>'};
function drawRoles(){
  const tabs=[["","Todas"]].concat(POS.map(p=>[p[0],p[1]]));
  $("pickerRoles").innerHTML=tabs.map(([k,l])=>`<button role="tab" aria-selected="${k===pickRole}" data-role="${k}">${k?`<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">${ROLE_ICON[k]||""}</svg>`:""}${esc(l)}</button>`).join("");
}
function openPicker(title, cb, blocked, role){
  pickCb=cb; pickBlocked=(blocked||[]).map(norm); pickRole=role||"";
  drawRoles();
  $("pickerTitle").textContent=title; $("pickerSearch").value="";
  drawPicker(""); $("picker").classList.add("on"); $("scrim").classList.add("on");
  setTimeout(()=>$("pickerSearch").focus(),30);
}
function closePicker(){ $("picker").classList.remove("on"); if(!S.drawerChamp) $("scrim").classList.remove("on"); }
function drawPicker(q){
  const nq=norm(q);
  const list=S.champs.filter(c=>(!nq || norm(c.name).includes(nq) || norm(c.alias).includes(nq)) && (nq || !pickRole || (c.roles||[]).includes(pickRole)));
  $("pickerGrid").innerHTML = list.length ? list.map(c=>{
    const blocked=pickBlocked.includes(norm(c.name));
    return `<button class="pick" ${blocked?"disabled":""} data-name="${esc(c.name)}"><div class="face">${pic(c.name,"icon",c.alias)}</div><span>${esc(c.name)}</span></button>`;
  }).join("") : `<p class="empty-note">${S.champs.length?"Nenhum campeão com esse nome.":"A lista de campeões aparece quando o programa conecta à internet ou ao cliente do LoL."}</p>`;
}
$("pickerSearch").addEventListener("input", e=>drawPicker(e.target.value));
$("pickerRoles").addEventListener("click", e=>{ const b=e.target.closest("[data-role]"); if(!b) return; pickRole=b.dataset.role; drawRoles(); drawPicker($("pickerSearch").value); });
$("pickerSearch").addEventListener("keydown", e=>{ if(e.key==="Enter"){ const b=$("pickerGrid").querySelector(".pick:not([disabled])"); if(b) b.click(); } });
$("pickerGrid").addEventListener("click", e=>{ const b=e.target.closest(".pick"); if(!b||b.disabled) return; const cb=pickCb; closePicker(); cb && cb(b.dataset.name); });
$("scrim").addEventListener("click", ()=>{ if($("picker").classList.contains("on")) closePicker(); else closeDrawer(); });
document.addEventListener("keydown", e=>{ if(e.key==="Escape"){ if($("picker").classList.contains("on")) closePicker(); else if(S.drawerChamp) closeDrawer(); } });

/* ---------------- runas, feitiços e formas de jogar ---------------- */
function smallIcon(kind, id, name, cls){
  const base=S.state&&S.state.imgBase; if(!base||id==null) return `<div class="${cls}" title="${esc(name)}"><div class="ini">${esc(String(name||"?").slice(0,2))}</div></div>`;
  const main=`${base}/img/${kind}/${encodeURIComponent(id)}`;
  return `<div class="${cls}" title="${esc(name)}"><img src="${esc(main)}" data-main="${esc(main)}" data-ini="${esc(String(name||"?").slice(0,2))}" alt="" loading="lazy" onerror="imgFail(this)"></div>`;
}
const pctS = (w,p) => p ? `${Math.round(w/p*100)}%` : "–";
function runePageHtml(p, withTitle){
  if(!p) return `<p class="rp-sub">Sem páginas de runas para esse caso.</p>`;
  const mins = (p.primary_runes||[]).map(r=>smallIcon("rune",r.id,r.name,"ri")).join("");
  const secs = (p.secondary_runes||[]).map(r=>smallIcon("rune",r.id,r.name,"ri")).join("");
  const shs  = (p.shards||[]).map(r=>smallIcon("rune",r.id,r.name,"ri sh")).join("");
  return `${withTitle?`<div class="rp-title">${esc(p.keystone.name||"")} com ${esc(p.secondary.name||"")}</div>`:""}
    <div class="rp">${smallIcon("rune",p.keystone.id,p.keystone.name,"ks")}
      <div class="mins">${mins}<span class="sep"></span>${secs}<span class="sep"></span>${shs}</div></div>`;
}
function runeNames(p){
  return `${esc(p.primary.name||"")}: ${[p.keystone,...(p.primary_runes||[])].map(r=>esc(r.name)).join(", ")}. ${esc(p.secondary.name||"")}: ${(p.secondary_runes||[]).map(r=>esc(r.name)).join(", ")}.`;
}
function spellsHtml(sp){
  if(!sp) return "";
  return `<div class="spl">${(sp.ids||[]).map((id,i)=>smallIcon("spell",id,(sp.names||[])[i]||"","si")).join("")}<span>${esc((sp.names||[]).join(" e "))}</span></div>`;
}
S.builds = {};
// guarda páginas/feitiços mostrados para os botões de aplicar
S.reg = {}; let regN = 0;
function reg(obj){ const k="r"+(++regN); S.reg[k]=obj; return k; }
async function applyRunes(k, champ, replaceId){
  const r = await api("apply_runes", S.reg[k], champ||"", replaceId??null);
  if(r.choose){
    const id = await askChoice("Páginas de runas cheias", "Escolha a página que vai virar a do LoL Pick Helper. Dá para desfazer logo depois.",
      r.pages.map(p=>({label:p.name, value:p.id, note:p.current?"selecionada agora":""})));
    if(id!=null) applyRunes(k, champ, id);
    return;
  }
  toast(r.msg, !r.ok, r.undo ? {label:"Desfazer", run:async()=>{ const u=await api("undo_runes"); toast(u.msg, !u.ok); }} : null);
}
async function applySpells(k){
  const sp=S.reg[k]; const r = await api("apply_spells", sp.ids, sp.names); toast(r.msg, !r.ok);
}
function applyBtns(page, spells, champ){
  const c=esc(JSON.stringify(champ||""));
  return `<div class="btns" style="margin-top:10px">${page?`<button class="btn primary" onclick="applyRunes('${reg(page)}',${c})">Aplicar runas no cliente</button>`:""}${spells?`<button class="btn" onclick="applySpells('${reg(spells)}')">Aplicar feitiços</button>`:""}</div>`;
}
async function loadMyBuild(champ, opp, pos){ return _loadMyBuild(champ, opp, pos); }
async function _loadMyBuild(champ, opp, pos){
  const key=[champ,opp||"",pos].join("|");
  return pickBuild(()=>{ const mp=$("myPick"); return mp&&mp.dataset.key===key?$("myBuild"):null; }, champ, opp, pos, false);
}
/* runas, feitiços, habilidade para upar e caminho de itens do campeão escolhido.
   O mesmo bloco serve para você e para o amigo do seu grupo (forFriend: sem aplicar no cliente, com copiar). */
async function pickBuild(getBox, champ, opp, pos, forFriend){
  const key=[champ,opp||"",pos].join("|"); let r=S.builds["my|"+key];
  if(!r){ try{ r = opp ? await api("matchup_build", champ, opp, pos) : await api("champion_page", champ, pos||null); }catch(e){ r={ok:false,msg:String(e)}; }
    if(r.ok) S.builds["my|"+key]=r; }
  let box=getBox(); if(!box) return;
  if(!r.ok){ box.innerHTML=`<p class="rp-sub">${esc(r.msg||"Sem dados desse campeão nessa rota.")}</p>`; return; }
  const p=r.rune_page||(r.rune_pages||[])[0], sp=r.spells_best||(r.spells_list||[])[0];
  const swift = S.state && S.state.live && S.state.live.queueKind==="swiftplay";
  const nm=x=>x&&x.name||"";
  const runeText = p ? `Runas de ${champ}: ${nm(p.keystone)}, ${(p.primary_runes||[]).map(nm).join(", ")} | ${nm(p.secondary)}: ${(p.secondary_runes||[]).map(nm).join(", ")}${(p.shards||[]).length?` | ${(p.shards||[]).map(nm).join(", ")}`:""}${sp&&(sp.names||[]).length?` | Feitiços: ${sp.names.join(" e ")}`:""}` : "";
  const act = forFriend ? (runeText?`<div class="btns" style="margin-top:10px"><button class="btn" data-text="${esc(runeText)}" onclick="copyFriendRunes(this)">Copiar runas e feitiços para mandar</button></div>`:"")
    : swift?"":applyBtns(p, sp, champ);
  box.innerHTML=`${opp?`<p class="rp-sub">Melhor página contra ${esc(opp)}</p>`:""}${runePageHtml(p,true)}<div class="hb-row">${spellsHtml(sp)}</div>${act}<div class="pb-skill"></div><div class="pb-path"></div>`;
  // habilidade para upar e caminho de itens até o 6º (Normal e Ranqueada)
  let cp=S.champPages[champ+"|"+(pos||"")];
  if(!cp){ try{ cp=await api("champion_page", champ, pos||null); }catch(e){ cp=null; } if(cp&&cp.ok) S.champPages[champ+"|"+(pos||"")]=cp; }
  box=getBox(); if(!box || !cp || !cp.ok) return;
  const sk=box.querySelector(".pb-skill"); if(sk) sk.innerHTML=skillLine(cp.skills, cp.skill_order, cp.abilities);
  const cb=box.querySelector("[data-text]");   // o texto para mandar ao amigo também leva as habilidades
  if(cb && (cp.skills||[]).length && !cb.dataset.text.includes("Upar:")) cb.dataset.text += ` | Upar: ${cp.skills.join(" > ")}${(cp.skill_order||[]).length?` (níveis 1 a 3: ${cp.skill_order.slice(0,3).join(", ")})`:""}`;
  const path=box.querySelector(".pb-path"); if(!path) return;
  // cada etapa usa a opção mais comum que ainda não está no caminho (antes repetia o mesmo item 3 vezes)
  const core=(cp.core_list||[])[0], steps=[...(core?core.items:[])], idOf=it=>it&&(it.id??it.item_id??it.name);
  const pick=l=>{ for(const o of (l||[])) for(const it of (o.items||[])) if(!steps.some(s=>idOf(s)===idOf(it))) return it; return null; };
  for(const l of [cp.fourth_list, ...(swift?[]:[cp.fifth_list, cp.sixth_list])]){ const it=pick(l); if(it) steps.push(it); }
  if(steps.length) path.innerHTML=`<div class="cp-sub">Caminho de itens mais comum${swift?" (Dinâmico: partidas curtas)":" até o 6º"}</div><div class="items path">${steps.map((it,i)=>(i?'<span class="arrow">›</span>':"")+itemPic(it)).join("")}</div>`;
}
/* qual habilidade upar: a ordem para maximizar e os 3 primeiros níveis */
function skillLine(skills, order, ab){
  if(!(skills||[]).length && !(order||[]).length) return "";
  const key=k=>{ const a=ab&&ab[k]; return `<span class="sl-k k-${k}" title="${esc(a?k+": "+a.name:k)}">${a?`<img src="${esc(a.img)}" alt="" onerror="this.remove()">`:""}<b>${k}</b></span>`; };
  const first=(order||[]).slice(0,3);
  return `<div class="sl"><div class="cp-sub">Qual habilidade upar</div>
    ${(skills||[]).length?`<div class="sl-row"><span class="sl-l">Maximizar</span>${skills.map((k,i)=>(i?'<i class="sl-gt">›</i>':"")+key(k)).join("")}${ab&&ab[skills[0]]?`<small>${esc(ab[skills[0]].name)} primeiro</small>`:""}</div>`:""}
    ${first.length?`<div class="sl-row"><span class="sl-l">Níveis 1 a 3</span>${first.map(key).join("")}<small>R nos níveis 6, 11 e 16</small></div>`:""}</div>`;
}
async function loadHeroBuild(champ, opp, pos){
  const key=[champ,opp,pos].join("|"), box=$("heroBuild");
  if(!box) return;
  let r=S.builds[key];
  if(!r){ box.innerHTML=`<h4>Runas e feitiços contra ${esc(opp)}</h4><p class="rp-sub"><span class="spin"></span>Buscando no OP.GG…</p>`;
    try{ r=await api("matchup_build", champ, opp, pos); }catch(e){ r={ok:false,msg:String(e)}; }
    S.builds[key]=r; }
  const box2=$("heroBuild"); if(!box2 || box2.dataset.key!==key) return;
  if(!r.ok){ box2.innerHTML=`<h4>Runas e feitiços contra ${esc(opp)}</h4><p class="rp-sub">${esc(r.msg)}</p>`; return; }
  const p=r.rune_page, sp=r.spells_best, core=(r.core_list||[])[0];
  box2.innerHTML=`<h4><span>Runas e feitiços contra ${esc(opp)}</span><button class="link" onclick="openStyles(${esc(JSON.stringify(champ))},'${pos}')">Outras formas de jogar</button></h4>
    <div class="hb-grid"><div>${runePageHtml(p,true)}</div>
      <div class="rp-sub" style="text-align:right">${p?`${pctS(p.win,p.play)} de vitória em ${p.play.toLocaleString("pt-BR")} jogos<br>${p.most_used?"a página mais usada":`usada em ${Math.round(p.share*100)}% dos jogos`}`:""}</div></div>
    <div class="hb-row">${spellsHtml(sp)}${sp?`<span class="rp-sub">${pctS(sp.win,sp.play)} em ${sp.play.toLocaleString("pt-BR")}</span>`:""}
      ${core?`<div class="items">${core.items.map(itemPic).join("")}<small>${pctS(core.win,core.play)} em ${core.play.toLocaleString("pt-BR")}</small></div>`:""}</div>
    ${applyBtns(p, sp, champ)}`;
}
async function openStyles(champ, pos){
  S.drawerChamp=null; const d=$("drawer"), posLabel=(POS.find(p=>p[0]===pos)||[pos,pos])[1];
  const head=`<header><div class="face">${pic(champ,"icon")}</div><div><h2>${esc(champ)}</h2><p>Formas de jogar no ${posLabel}</p></div>
    <button class="btn close" onclick="closeDrawer()">Fechar</button></header>`;
  d.innerHTML=head+`<div class="list"><p class="note" style="color:var(--muted)"><span class="spin"></span>Juntando os confrontos mais comuns no OP.GG…</p></div>`;
  d.classList.add("on"); d.setAttribute("aria-hidden","false"); $("scrim").classList.add("on");
  let r; try{ r=await api("playstyles", champ, pos); }catch(e){ r={ok:false,msg:String(e)}; }
  if(!d.classList.contains("on")) return;
  if(!r.ok){ d.innerHTML=head+`<div class="list"><p class="empty-note">${esc(r.msg)}</p></div>`; return; }
  const cards=r.styles.map((st,i)=>`<div class="style-card${i===0?" top":""}">
      <div class="sc-head"><div><div class="rp-title">${esc(st.page.keystone.name||"")} com ${esc(st.page.secondary.name||"")}</div>
        <div class="rp-sub">${i===0?"a mais usada, ":""}${Math.round(st.share*100)}% dos jogos</div></div>
        <div class="wr ${st.win/st.play>=0.51?"good-t":st.win/st.play<=0.49?"bad-t":""}">${pctS(st.win,st.play)}</div></div>
      <div class="share"><i style="width:${Math.max(2,st.share*100)}%"></i></div>
      ${runePageHtml(st.page,false)}
      <div class="rn">${runeNames(st.page)}</div>
      <div class="btns" style="margin-top:8px"><button class="btn" onclick="applyRunes('${reg(st.page)}',${esc(JSON.stringify(champ))})">Aplicar esta página</button></div></div>`).join("");
  const spl=r.spells.map(sp=>`<div class="ml">${spellsHtml(sp)}<span>${pctS(sp.win,sp.play)} em ${sp.play.toLocaleString("pt-BR")} <button class="link" style="color:var(--gold);margin-left:8px" onclick="applySpells('${reg(sp)}')">Aplicar</button></span></div>`).join("");
  const cores=r.core.map(c=>`<div class="ml"><div class="items">${c.items.map(itemPic).join("")}</div><span>${pctS(c.win,c.play)} em ${c.play.toLocaleString("pt-BR")}</span></div>`).join("");
  d.innerHTML=head+`<div class="list ins">
    <p class="note">${r.games.toLocaleString("pt-BR")} partidas ranqueadas nos confrontos mais comuns (contra ${esc(r.opponents.join(", "))}), no OP.GG. A taxa de vitória de cada estilo é a do conjunto desses jogos.</p>
    <h3>Runas</h3>${cards}
    <h3>Feitiços</h3><div class="mini-list">${spl}</div>
    <h3>Itens principais</h3><div class="mini-list">${cores}</div>
    <h3>Builds diferentes</h3><div id="styleBuilds"><p class="rp-sub"><span class="spin"></span>Carregando…</p></div></div>`;
  loadStyleBuilds(champ, pos);
}
// builds por estilo (AD, AP, tanque, crítico...) dos melhores jogadores de cada campeão, coletadas pelo projeto
async function loadStyleBuilds(champ, pos){
  let r; try{ r=await api("build_styles", champ, pos); }catch(e){ r={ok:false,msg:String(e)}; }
  const box=$("styleBuilds"); if(!box) return;
  if(!r.ok){ box.innerHTML=`<p class="rp-sub">${esc(r.msg)}</p>`; return; }
  if(!r.rows.length){ box.innerHTML=`<p class="rp-sub">${r.pending?"As builds por estilo ainda estão sendo coletadas: aparecem aqui assim que o projeto publicar o primeiro resultado.":`Ainda não há partidas suficientes de ${esc(champ)} com builds diferentes.`}</p>`; return; }
  box.innerHTML=`<p class="rp-sub">Das partidas ranqueadas recentes dos melhores jogadores de ${esc(champ)}. "Fora do meta" é um estilo diferente do mais jogado na rota.</p>`+r.rows.map(b=>`<div class="sb-card${b.main?"":" off"}">
    <div class="sb-head"><b>${esc(champ)} ${esc(b.style)}</b><span class="badge">${esc(b.posLabel)}</span>${b.main?`<span class="badge">A mais jogada</span>`:`<span class="badge b-app">Fora do meta</span>`}
      <span class="wr ${b.win>=0.52?"good-t":b.win<=0.48?"bad-t":""}">${Math.round(b.win*100)}%</span><small>em ${b.games} partidas</small></div>
    <div class="items path">${b.items.map((it,i)=>(i?'<span class="arrow">›</span>':"")+itemPic(it)).join("")}${b.boots?`<span class="arrow">+</span>${itemPic(b.boots)}`:""}</div>
    <div class="sb-foot">${b.rune?smallIcon("rune",b.rune.id,b.rune.name,"si"):""}<span>${esc(b.rune?b.rune.name:"")}</span>${b.spells.map(x=>smallIcon("spell",x.id,x.name,"si")).join("")}<span>${esc(b.spells.map(x=>x.name).join(" e "))}</span></div></div>`).join("");
}
