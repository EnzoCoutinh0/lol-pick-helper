/* Página do campeão, comparar, estatísticas, modo compacto e início. */
/* ---------------- página do campeão ---------------- */
S.champPages = {}; S.cp = null;
function openChamp(name, pos, queue){
  if(!name) return;
  if(S.view !== "champ") S.prevView = S.view;
  S.cp = {name, pos: pos||"", queue: queue||""}; show("champ"); renderChamp();
}
function champBack(){ show(S.prevView && S.prevView!=="champ" ? S.prevView : "pool"); }
async function renderChamp(){
  const cp = S.cp; if(!cp) return;
  const key = cp.name + "|" + cp.pos, box = $("champPage");
  let d = S.champPages[key];
  if(!d){
    box.innerHTML = champSkeleton(cp.name);
    try{ d = await api("champion_page", cp.name, cp.pos || null); }catch(e){ d = {ok:false, msg:String(e)}; }
    if(d.ok) S.champPages[key] = d;
    if(S.cp !== cp) return;
  }
  if(!d.ok){ box.innerHTML = `${champTop(cp.name)}<p class="cmp-empty">${esc(d.msg)}</p>`; return; }
  box.innerHTML = champHtml(d) + `<section class="cp-box pro-sig" id="proSig"></section><div class="panel cp-ex" id="cpExplain"><h3>Sobre o campeão</h3><p class="rp-sub"><span class="spin"></span> Carregando…</p></div>`;
  revealChamp();
  loadCpDuo();
  loadExplain(cp.name);
  loadProSig(cp.name);
}
S.ex={};
async function loadExplain(name){
  let r=S.ex[name]; if(!r){ try{ r=await api("champion_explain", name); }catch(e){ r={ok:false,msg:String(e)}; } if(r.ok) S.ex[name]=r; }
  if(r.ok && !r.opggCombos){ try{ const c=await api("champion_combos", name, (S.cp&&S.cp.pos)||null); r.opggCombos=c.combos||[]; }catch(e){ r.opggCombos=[]; } }
  const box=$("cpExplain"); if(!box||!S.cp||S.cp.name!==name) return;
  if(!r.ok){ box.innerHTML=`<h3>Sobre o campeão</h3><p class="rp-sub">${esc(r.msg)}</p>`; return; }
  const list=(t,a,cls="")=>a&&a.length?`<div class="ex-b"><h4>${t}</h4><ul class="${cls}">${a.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div>`:"";
  const diff=r.difficulty?`<span class="ex-diff" title="Dificuldade ${r.difficulty} de 10">${"●".repeat(Math.round(r.difficulty/2))}${"○".repeat(5-Math.round(r.difficulty/2))} dificuldade</span>`:"";
  box.innerHTML=`<h3>Sobre ${esc(r.name)}${r.title?` <small class="rp-sub">${esc(r.title)}</small>`:""} <button class="prof-btn" onclick="openProfile(${esc(JSON.stringify(r.name))})">Perfil do campeão</button></h3>
    <p class="ex-role">${esc(r.role)} ${diff}</p>
    <div class="ex-combo"><h4>Combos</h4>${(r.opggCombos||[]).length?`<div class="ex-op">${r.opggCombos.map(c=>`<div class="cb">${comboSeq(c.name, r)}${c.video?`<button class="link cb-v" onclick="openVideo(${esc(JSON.stringify(c.video))},${esc(JSON.stringify(r.name+": "+c.name))})">▶ ver o vídeo aqui</button>`:""}</div>`).join("")}<small class="rp-sub">Combos do OP.GG, com vídeos.</small></div>`:""}${r.combos.map(c=>`<div class="cb">${comboSeq(c.seq, r)}<small>${esc(c.why)}${c.known?"":" (sugestão gerada pelas habilidades)"}</small></div>`).join("")}</div>
    <div class="ex-sp">${r.passive&&r.passive.name?`<div class="sp">${skillIcon(r,"P")}<div><b>${esc(r.passive.name)}</b> <small class="rp-sub">Passiva</small><p>${esc(r.passive.desc)}</p></div></div>`:""}${r.spells.map(sp=>`<div class="sp">${skillIcon(r,sp.key)}<div><b>${esc(sp.name)}</b>${sp.cd?` <small class="rp-sub">recarga ${esc(String(sp.cd).replace(/\//g," / "))} s</small>`:""}${sp.desc?`<p>${esc(sp.desc)}</p>`:""}</div></div>`).join("")}</div>
    <div class="ex-cols">${list("Pontos fortes",r.strong,"good")}${list("Pontos fracos",r.weak,"bad")}${list("Dicas para jogar de "+r.name,r.allyTips)}${list("Como jogar contra",r.enemyTips)}</div>
    <p class="rp-sub">Explicação montada a partir das habilidades e das dicas oficiais do jogo.</p><div id="cpCreators"></div>`;
  api("champion_creators", name).then(c=>{ const b=$("cpCreators"); if(b&&S.cp&&S.cp.name===name) b.innerHTML=creatorsHtml(c, name); });
}
S.duoLive={};
async function loadDuoLive(box){
  const key=box.dataset.key, [partner,ppos,mypos]=key.split("|");
  let r=S.duoLive[key]; if(!r){ try{ r=await api("duo_synergy", partner, ppos, mypos); }catch(e){ r={ok:false}; } S.duoLive[key]=r; }
  const b=$("duoLive"); if(!b||b.dataset.key!==key) return;
  const rows=(r.rows||[]); const mine=rows.filter(x=>x.mine);
  b.querySelector(".modes-load").outerHTML = r.ok&&rows.length ? `<p class="rp-sub">${mine.length?`Da sua lista, quem mais vence junto com ${esc(partner)}:`:`Nenhum campeão da sua lista está entre as melhores duplas com ${esc(partner)}. As melhores em geral:`}</p>
    <div class="duo-list">${(mine.length?mine:rows.slice(0,6)).map(x=>`<button class="dl${x.mine?" mine":""}" onclick="focusOn(${esc(JSON.stringify(x.name))})"><span class="face">${pic(x.name,"icon",x.alias)}</span><b>${esc(x.name)}</b>${x.tier?`<em class="tierp">${esc(x.tier)}</em>`:""}<small>${x.win_rate!=null?(x.win_rate*100).toFixed(1).replace(".",",")+"% juntos":""}</small></button>`).join("")}</div>` : `<p class="rp-sub">Sem dados de dupla agora.</p>`;
}
const DUO_OF={bottom:"utility",utility:"bottom",middle:"jungle",top:"jungle",jungle:"middle"};
async function loadCpDuo(synPos){
  const box=$("cpDuo"); if(!box||!box.dataset.pos) return;
  const champ=box.dataset.champ, pos=box.dataset.pos; synPos=synPos||box.dataset.syn||DUO_OF[pos]; box.dataset.syn=synPos;
  const tabs=POS.filter(([k])=>k!==pos).map(([k,l])=>`<button aria-pressed="${k===synPos}" onclick="loadCpDuo('${k}')">${l}</button>`).join("");
  box.innerHTML=`<h3>Duplas que combinam</h3><p class="rp-sub">Com quem ${esc(champ)} mais vence junto (OP.GG). Escolha a posição do parceiro.</p><div class="seg duo-seg">${tabs}</div><div class="modes-load"><span class="spin"></span> Buscando…</div>`;
  let r; try{ r=await api("duo_synergy", champ, pos, synPos); }catch(e){ r={ok:false,msg:String(e)}; }
  if(!box.isConnected||box.dataset.syn!==synPos) return;
  box.querySelector(".modes-load").outerHTML = r.ok&&r.rows.length ? `<div class="duo-list">${r.rows.map(x=>`<div class="dl${x.mine?" mine":""}"><span class="face">${pic(x.name,"icon",x.alias)}</span><b>${esc(x.name)}</b>${x.tier?`<em class="tierp">${esc(x.tier)}</em>`:""}<small>${x.win_rate!=null?(x.win_rate*100).toFixed(1).replace(".",",")+"% · ":""}${x.play.toLocaleString("pt-BR")} jogos${x.mine?" · na sua lista":""}</small></div>`).join("")}</div>` : `<p class="rp-sub">${esc(r.msg||"Sem dados de dupla para essa posição.")}</p>`;
}
function champTop(name){ return `<div class="cp-top"><button class="btn" onclick="champBack()">‹ Voltar</button></div>`; }
function champSkeleton(name){
  return `${champTop(name)}<div class="cp-hero"><div class="cp-splash">${pic(name,"splash")}</div><div class="cp-hero-body"><span class="cp-kicker">Buscando no OP.GG…</span><h1 class="cp-name">${esc(name)}</h1></div></div>
    <div class="cp-grid">${'<div class="skel" style="min-height:220px"></div>'.repeat(4)}</div>`;
}
const pct1 = (w,p) => p ? (w/p*100).toFixed(1).replace(".",",")+"%" : "–";
function itemRow(set, label){
  if(!set || !set.items || !set.items.length) return "";
  return `<div class="cp-irow">${label?`<span class="cp-ilabel">${label}</span>`:""}<div class="items">${set.items.map((it,i)=>(i?'<span class="arrow">›</span>':"")+itemPic(it)).join("")}</div>
    ${set.play?`<span class="cp-wr">${pct1(set.win,set.play)}</span><small>${set.play.toLocaleString("pt-BR")} jogos</small>`:""}</div>`;
}
function optRow(list, label){
  if(!list || !list.length) return "";
  return `<div class="cp-opt"><span class="cp-ilabel">${label}</span><div class="cp-opts">${list.filter(s=>s.items&&s.items[0]).map((s,i)=>`<div class="cp-o${i===0?" best":""}">${itemPic(s.items[0])}<div><b>${esc(s.items[0].name)}</b><span class="cp-wr">${pct1(s.win,s.play)}</span>${s.play?`<small>${s.play.toLocaleString("pt-BR")} jogos</small>`:""}</div></div>`).join("")}</div></div>`;
}
function itemsBlock(core, alts, o4, o5, o6){
  return `${core?`<div class="cp-sub">Itens principais</div>${itemRow(core,"")}`:""}
    ${alts&&alts.length?optRow(alts,"Outras opções"):""}
    ${(o4&&o4.length)||(o5&&o5.length)||(o6&&o6.length)?`<div class="cp-sub">Depois dos 3 principais</div>${optRow(o4,"4º item")}${optRow(o5,"5º item")}${optRow(o6,"6º item")}`:""}`;
}
function skKey(k, ab){
  const a = ab && ab[k];
  return a ? `<span class="sk-key sk-img k-${k}" title="${esc(k+": "+a.name)}"><img src="${esc(a.img)}" alt="" onerror="this.remove()"><i>${k}</i></span>` : `<span class="sk-key k-${k}">${k}</span>`;
}
function skillGrid(order, ab){
  if(!order || !order.length) return "";
  const keys = ["Q","W","E","R"], n = Math.min(order.length, 18);
  const head = `<span class="skx-corner">Nível</span>${order.slice(0,n).map((_,i)=>`<span class="skx-lv${[5,10,15].includes(i)?" ult":""}">${i+1}</span>`).join("")}`;
  const rows = keys.map(k=>`<span class="skx-key">${skKey(k,ab)}</span>${order.slice(0,n).map((o,i)=>`<span class="skx-cell${o===k?" on k-"+k:""}" style="--d:${i}" ${o===k?`title="Nível ${i+1}: ${k}"`:""}>${o===k?i+1:""}</span>`).join("")}`).join("");
  return `<div class="skx" role="table" aria-label="Ordem de habilidades nível a nível" style="--n:${n}">${head}${rows}</div>`;
}
/* prioridade para maximizar: cartões com ícone, tecla e nome da habilidade */
function skillPrio(skills, ab){
  if(!skills || !skills.length) return "";
  const item = k => { const a = ab && ab[k];
    return `<div class="skp-i k-${k}">${a?`<img src="${esc(a.img)}" alt="" onerror="this.remove()">`:""}<b>${k}</b>${a?`<small>${esc(a.name)}</small>`:""}</div>`; };
  return `<div class="skp" aria-label="Ordem para maximizar">${skills.map((k,i)=>(i?'<span class="skp-arrow" aria-hidden="true"></span>':"")+item(k)).join("")}</div>
    <p class="skp-hint">Ordem para maximizar as habilidades</p>`;
}
function counterList(rows, good){
  if(!rows || !rows.length) return `<p class="rp-sub">Sem dados suficientes.</p>`;
  return `<div class="cp-clist">${rows.map(c=>`<button class="cp-c" onclick="openCompare(${esc(JSON.stringify(S.cp.name))},${esc(JSON.stringify(c.name))},'${esc(S.cpPos||"")}')" title="Comparar">
    <div class="face">${pic(c.name,"icon",c.alias)}</div><b>${esc(c.name)}</b><span class="${good?"good":"bad"}-t">${c.wr.toFixed(1).replace(".",",")}%</span><small>${c.games.toLocaleString("pt-BR")}</small></button>`).join("")}</div>`;
}
function champHtml(d){
  S.cpPos = d.pos;
  const swift = S.cp && S.cp.queue === "swiftplay";
  const st = d.stats || {}, c = d.champ;
  const chip = (v,l) => v==null ? "" : `<div class="cp-stat"><b data-count>${v}</b><span>${l}</span></div>`;
  const pctv = v => v==null ? null : (v*100).toFixed(1).replace(".",",")+"%";
  const pages = d.rune_pages || [], best = d.rune_page;
  S.cpRune = S.cpRune && pages[S.cpRune.i] && S.cpRune.champ===c.name ? S.cpRune : {i: Math.max(0, pages.findIndex(p=>best && p.keystone.id===best.keystone.id && JSON.stringify(p.primary_runes)===JSON.stringify(best.primary_runes))), champ:c.name};
  const sel = pages[S.cpRune.i] || best;
  const spells = d.spells_list || [], sp = d.spells_best || spells[0];
  return `${champTop(c.name)}
  <div class="cp-hero">
    <div class="cp-splash">${pic(c.name,"splash",c.alias)}</div>
    <div class="cp-hero-body">
      <span class="cp-kicker">${esc(d.posLabel)}${st.tier?` · tier ${st.tier}`:""}${d.mine?` · na sua lista`:""}${swift?" · Dinâmico":""}</span>
      <h1 class="cp-name">${esc(c.name)}</h1>
      <div class="cp-pos">${(d.positions||[]).map(x=>`<button aria-pressed="${x.pos===d.pos}" onclick="openChamp(${esc(JSON.stringify(c.name))},'${x.pos}')">${esc(x.label)}<small>${Math.round(x.role_rate*100)}%</small></button>`).join("")}</div>
      <div class="cp-stats">${chip(pctv(st.win_rate),"vitória")}${chip(pctv(st.pick_rate),"escolha")}${chip(pctv(st.ban_rate),"banimento")}${chip(st.kda!=null?st.kda.toFixed(2).replace(".",","):null,"KDA")}${chip(st.play!=null?Number(st.play).toLocaleString("pt-BR"):null,"partidas")}</div>
      <div class="btns"><button class="btn" onclick="openCompare(${esc(JSON.stringify(c.name))},null,'${d.pos}')">Comparar com outro campeão</button><button class="btn" onclick="openStyles(${esc(JSON.stringify(c.name))},'${d.pos}')">Formas de jogar</button></div>
    </div>
  </div>
  <div class="cp-grid">
    ${swift?`<section class="cp-box"><h3>Dinâmico</h3><p class="rp-sub">No Dinâmico você escolhe o campeão e as runas antes da fila, e as partidas são mais curtas. Por isso a página mostra só os itens que costumam dar tempo de fechar.</p></section>`:`<section class="cp-box cp-runes"><h3>Runas</h3>
      <div class="cp-rtabs">${pages.slice(0,4).map((p,i)=>`<button aria-pressed="${i===S.cpRune.i}" onclick="S.cpRune={i:${i},champ:${esc(JSON.stringify(c.name))}};renderChamp()">${smallIcon("rune",p.keystone.id,p.keystone.name,"ks-mini")}<span><b>${pct1(p.win,p.play)}</b><small>${p.play.toLocaleString("pt-BR")} jogos</small></span>${best&&p===best?'<em>Melhor</em>':""}</button>`).join("")}</div>
      ${runePageHtml(sel,true)}
      <p class="rp-sub">${sel?runeNames(sel):""}</p>
      ${applyBtns(sel, null, c.name)}
    </section>`}
    <section class="cp-box"><h3>Feitiços</h3>
      ${spells.map(s=>`<div class="cp-spell${s===sp?" best":""}">${spellsHtml(s)}<span class="cp-wr">${pct1(s.win,s.play)}</span><small>${s.play.toLocaleString("pt-BR")} jogos</small></div>`).join("")||'<p class="rp-sub">Sem dados.</p>'}
      ${sp?applyBtns(null, sp, c.name):""}
      <h3 style="margin-top:18px">Habilidades</h3>
      ${skillPrio(d.skills, d.abilities)}
      ${skillGrid(d.skill_order, d.abilities)}
    </section>
    <section class="cp-box cp-items"><h3>Itens</h3>
      ${(d.starter_list||[]).map((s,i)=>itemRow(s, i?"":"Iniciais")).join("")}
      ${(d.boots_list||[]).slice(0,2).map((s,i)=>itemRow(s, i?"":"Botas")).join("")}
      ${swift ? itemsBlock((d.core_list||[])[0], d.last_list, d.fourth_list, null, null)
              : itemsBlock((d.core_list||[])[0], d.last_list, d.fourth_list, d.fifth_list, d.sixth_list)}
      <div class="btns"><button class="btn" onclick="exportItemSet(${esc(JSON.stringify(d.champ.name))},'${d.pos}')" title="A build aparece na loja durante a partida">Salvar na loja do jogo</button></div>
    </section>
    <section class="cp-box"><h3>Fortes contra</h3><p class="rp-sub">Campeões contra quem ${esc(c.name)} mais vence nessa rota.</p>${counterList(d.strong,true)}
      <h3 style="margin-top:18px">Fracos contra</h3><p class="rp-sub">Os confrontos mais difíceis.</p>${counterList(d.weak,false)}</section>
    <section class="cp-box cp-duo" id="cpDuo" data-champ="${esc(c.name)}" data-pos="${esc(d.pos||"")}"></section>
  </div>
  <p class="credit">Dados: OP.GG, partidas ranqueadas do patch atual.</p>`;
}
function revealChamp(){}  // a animação fica em js/animacoes.js (window.revealChamp)
/* ---------------- comparar ---------------- */
S.cmp = {a:null, b:null, pos:"middle", data:null, loading:false, err:null, seq:0};
const STYLE = {aggressive:"agressivo", defensive:"defensivo", balanced:"equilibrado", passive:"passivo"};
function itemPic(it){
  const base=S.state&&S.state.imgBase, alt=S.ddVer?`${DD}/${S.ddVer}/img/item/${it.id}.png`:"";
  const main= base?`${base}/img/item/${it.id}`:alt;
  return `<div class="it" title="${esc(it.name)}"><img src="${esc(main)}" data-main="${esc(main)}" data-alt="${esc(alt)}" data-ini="${esc(String(it.name).slice(0,6))}" alt="" loading="lazy" onerror="imgFail(this)"></div>`;
}
function slotHtml(name, side){
  if(!name) return `<div class="face"><div class="ini">?</div></div><div><b>Escolher campeão</b><small>${side}</small></div>`;
  return `<div class="face">${pic(name,"icon")}</div><div><b>${esc(name)}</b><small>${side}. Clique para trocar</small></div>`;
}
function renderCompareControls(){
  $("slotA").className="slot"+(S.cmp.a?"":" empty"); $("slotA").innerHTML=slotHtml(S.cmp.a,"Lado 1");
  $("slotB").className="slot"+(S.cmp.b?"":" empty"); $("slotB").innerHTML=slotHtml(S.cmp.b,"Lado 2");
  $("cmpPos").innerHTML=POS.map(([p,l])=>`<button aria-pressed="${p===S.cmp.pos}" data-p="${p}">${l}</button>`).join("");
}
$("cmpPos").addEventListener("click", e=>{ const b=e.target.closest("button"); if(!b) return; S.cmp.pos=b.dataset.p; renderCompareControls(); runCompare(); });
$("slotA").addEventListener("click", ()=>openPicker("Escolher o campeão do lado 1", n=>{ S.cmp.a=n; renderCompareControls(); runCompare(); }, S.cmp.b?[S.cmp.b]:[]));
$("slotB").addEventListener("click", ()=>openPicker("Escolher o campeão do lado 2", n=>{ S.cmp.b=n; renderCompareControls(); runCompare(); }, S.cmp.a?[S.cmp.a]:[]));
$("swapBtn").addEventListener("click", ()=>{ [S.cmp.a,S.cmp.b]=[S.cmp.b,S.cmp.a]; renderCompareControls(); runCompare(); });
function openCompare(a, b, pos){ S.cmp.a=a; S.cmp.b=b; if(pos) S.cmp.pos=pos; show("compare"); renderCompareControls(); runCompare(); }
async function runCompare(){
  const out=$("cmpOut");
  if(!S.cmp.a || !S.cmp.b){ out.innerHTML=`<p class="cmp-empty">Escolha os dois campeões e a rota para ver quem ganha mais esse confronto.</p>`; return; }
  const seq=++S.cmp.seq;
  out.innerHTML=`<div class="cmp-loading"><div><span class="spin"></span>Buscando ${esc(S.cmp.a)} x ${esc(S.cmp.b)} no OP.GG…</div></div>`;
  let r; try{ r=await api("compare", S.cmp.a, S.cmp.b, S.cmp.pos); }catch(e){ r={ok:false,msg:String(e)}; }
  if(seq!==S.cmp.seq) return;
  if(!r.ok){ out.innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; }
  out.innerHTML=compareHtml(r);
}
const pct = (v,d=1) => v==null ? "–" : (v*100).toFixed(d).replace(".",",")+"%";
function sideHtml(c, opp){
  const st=c.stats||{};
  const L=c.game_lengths||[], labels=["< 25","25–30","30–35","35–40","40+"];
  const rates=L.map(g=>g.rate||0), mx=Math.max(...rates,0.5), mn=Math.min(...rates,0.5);
  const bars=L.map((g,i)=>{ const h=20+((g.rate-mn)/Math.max(0.0001,mx-mn))*70; return `<div><b>${pct(g.rate,0)}</b><i class="${g.rate===mx?"hi":""}" style="height:${h}%"></i>${labels[i]||g.min}</div>`; }).join("");
  const r=c.runes;
  return `<div class="sidecol"><h3>${esc(c.name)}</h3>
    <h4>No ${esc(S.cmpPosLabel)}, contra todos</h4>
    <div class="statgrid">
      <div><b>${pct(st.win_rate)}</b><span>Vitória</span></div>
      <div><b>${pct(st.pick_rate)}</b><span>Escolha</span></div>
      <div><b>${pct(st.ban_rate)}</b><span>banimento</span></div>
      <div><b>${st.kda!=null?st.kda.toFixed(2).replace(".",","):"–"}</b><span>KDA</span></div>
      <div><b>${st.tier!=null?"Tier "+st.tier:"–"}</b><span>${st.rank!=null?"#"+st.rank+" na rota":"posição na rota"}</span></div>
      <div><b>${st.play!=null?Number(st.play).toLocaleString("pt-BR"):"–"}</b><span>Partidas</span></div>
    </div>
    ${L.length?`<h4>Vitória por duração da partida (minutos)</h4><div class="lengths">${bars}</div>`:""}
    <h4>Build mais usada contra ${esc(opp)}</h4>
    <div class="kv">
      ${c.starter.length?`<span>Início</span><div class="items">${c.starter.map(itemPic).join("")}</div>`:""}
      ${c.core.length?`<span>Itens</span><div class="items">${c.core.map(itemPic).join("")}${c.core_stats&&c.core_stats.play?`<small>${pct(c.core_stats.win/c.core_stats.play,0)} em ${c.core_stats.play.toLocaleString("pt-BR")}</small>`:""}</div>`:""}
      ${c.boots.length?`<span>Botas</span><div class="items">${c.boots.map(itemPic).join("")}<small>${esc(c.boots.map(b=>b.name).join(", "))}</small></div>`:""}
      ${c.spells_best?`<span>Feitiços</span><div>${spellsHtml(c.spells_best)}<small style="color:var(--muted)">${pctS(c.spells_best.win,c.spells_best.play)} em ${c.spells_best.play.toLocaleString("pt-BR")}</small></div>`:""}
      ${c.skills.length?`<span>Habilidades</span><div>maximizar ${c.skills.join(" › ")}</div>`:""}
    </div>
    ${c.rune_page?`<h4>Runas recomendadas contra ${esc(opp)}</h4>${runePageHtml(c.rune_page,true)}
      <div class="rp-sub" style="margin-top:6px">${pctS(c.rune_page.win,c.rune_page.play)} de vitória em ${c.rune_page.play.toLocaleString("pt-BR")} jogos</div>
      ${applyBtns(c.rune_page, c.spells_best, c.name)}
      ${(c.rune_pages||[]).length>1?`<div class="mini-list">${c.rune_pages.slice(0,4).map(p=>`<div class="ml"><div>${esc(p.keystone.name||"")} com ${esc(p.secondary.name||"")}<br><span>${(p.secondary_runes||[]).map(x=>esc(x.name)).join(", ")}</span></div><span>${pctS(p.win,p.play)} em ${p.play.toLocaleString("pt-BR")}</span></div>`).join("")}</div>`:""}`:""}
    ${(c.spells_list||[]).length>1?`<h4>Feitiços contra ${esc(opp)}</h4><div class="mini-list">${c.spells_list.map(sp=>`<div class="ml">${spellsHtml(sp)}<span>${pctS(sp.win,sp.play)} em ${sp.play.toLocaleString("pt-BR")}</span></div>`).join("")}</div>`:""}
    <button class="duel-link" onclick="openStyles(${esc(JSON.stringify(c.name))},S.cmp.pos)">Formas de jogar ${esc(c.name)} no ${esc(S.cmpPosLabel)}</button>
    ${c.tip?`<div class="tipbox"><small class="rp-sub">Dica do OP.GG (só existe em inglês):</small><br>${esc(c.tip)}</div>`:""}
  </div>`;
}
function compareHtml(r){
  const A=r.a, B=r.b; S.cmpPosLabel=r.posLabel;
  const games = A.vs ? A.vs.play : (B.vs ? B.vs.play : 0);
  const wa = A.vs && A.vs.play ? A.vs.win/A.vs.play : (B.vs && B.vs.play ? 1-B.vs.win/B.vs.play : null);
  const wb = wa==null ? null : 1-wa;
  const styleTxt = [A.style&&`${esc(A.name)} costuma jogar ${STYLE[A.style]||esc(A.style)}`, B.style&&`${esc(B.name)}, ${STYLE[B.style]||esc(B.style)}`].filter(Boolean).join("; ");
  return `<div class="duel">
      <div class="side l" style="background-image:url('${imgUrl(A.alias,"splash")}'),url('${ddUrl(A.alias,"splash")}')"><div class="nm">${esc(A.name)}</div>
        <div class="wr ${wa!=null&&wa>0.5?"lead":""}">${pct(wa)}</div><div class="sub">de vitória contra ${esc(B.name)}</div></div>
      <div class="side r" style="background-image:url('${imgUrl(B.alias,"splash")}'),url('${ddUrl(B.alias,"splash")}')"><div class="nm">${esc(B.name)}</div>
        <div class="wr ${wb!=null&&wb>0.5?"lead":""}">${pct(wb)}</div><div class="sub">de vitória contra ${esc(A.name)}</div></div>
      <div class="vs">VS</div>
    </div>
    <div class="split">${wa!=null?`<i class="a" style="width:${wa*100}%"></i><i class="b" style="width:${wb*100}%"></i>`:""}</div>
    <p class="games">${games?`${games.toLocaleString("pt-BR")} partidas ranqueadas com os dois no ${esc(r.posLabel)}.`:`Sem partidas suficientes dos dois juntos no ${esc(r.posLabel)}.`}${games&&games<500?" Amostra pequena: trate com cautela.":""} Dados: OP.GG.</p>
    <div class="facts">
      ${r.lane_adv?`<div class="fact"><span>Vantagem na rota</span><b>${esc(r.lane_adv)}</b></div>`:""}
      ${r.solo_adv?`<div class="fact"><span>Mais abates solo</span><b>${esc(r.solo_adv)}</b></div>`:""}
      ${styleTxt?`<div class="fact"><span>Estilo recomendado</span><b style="font-size:15px">${styleTxt}</b></div>`:""}
    </div>
    <div class="sides">${sideHtml(A,B.name)}${sideHtml(B,A.name)}</div>`;
}

/* ---------------- estatísticas e ajustes ---------------- */
function fillForms(){
  if(S.formsFilled) return;
  S.formsFilled=true;
  applyCompact(S.state.compact);
  const a=S.state.account, st=S.state.settings;
  $("region").innerHTML=S.state.regions.map(r=>`<option>${r}</option>`).join("");
  $("sample").innerHTML=S.state.samples.map(r=>`<option>${esc(r)}</option>`).join("");
  if(!$("apiKey").dataset.dirty){ $("apiKey").value=""; $("apiKey").placeholder=a.hasKey?"Chave salva (escondida). Digite para trocar.":"RGAPI-..."; } $("region").value=(a.region||"br1").toUpperCase(); { const ka=$("keyAge"), h=a.keyAgeH; ka.hidden=!(h!=null && h>=20);
    if(!ka.hidden) ka.textContent = h>=24 ? "Esta chave já passou de 24 horas e provavelmente expirou. Gere outra em Pegar chave." : `Esta chave vence em cerca de ${Math.max(1,Math.round(24-h))} h. Chaves de desenvolvimento valem 24 horas.`; } $("riotId").value=a.riot_id||"";
  $("sample").value=a.sample; $("target").value=a.collect_target;
  $("wComfort").value=st.weights.comfort??1; $("wMatchup").value=st.weights.matchup??1;
  $("installDir").value=st.install_dir||""; $("onTop").checked=st.always_on_top; $("assistAuto").checked=st.assist_auto!==false;
  showRange(); $("versionLine").textContent=`LoL Pick Helper ${S.state.version}. Só sugere: quem escolhe e trava o campeão é você.`;
}
function renderSource(){
  const src=S.state.source;
  document.querySelectorAll("#srcSeg button").forEach(b=>b.setAttribute("aria-pressed", b.dataset.src===src));
  document.querySelectorAll(".panel[data-src]").forEach(p=>p.hidden = p.dataset.src!==src);
  const o=S.state.opgg;
  $("oMatchups").textContent=o.matchups;
  $("oMine").textContent=o.profile?o.profile.champions:"–";
  $("oMineLbl").textContent=o.profile?`campeões de ${o.profile.name} na temporada`:"preencha o Riot ID para ver os seus";
  $("oProgress").classList.toggle("busy", o.loading);
  $("oProgress").firstElementChild.style.width=o.loading?"100%":(o.matchups?"100%":"0");
  const ago=o.updated?Math.max(1,Math.round((Date.now()/1000-o.updated)/60)):0;
  const posName = p => (POS.find(x=>x[0]===p)||[p,p])[1];
  const miss = (o.missing||[]).length ? ` Sem dados para ${o.missing.map(m=>`${m.champ} no ${posName(m.pos)}`).join(", ")}: o campeão quase não é jogado nessa posição.` : "";
  $("oMsg").textContent = o.error ? o.error : o.loading ? `Baixando do OP.GG… (${o.pending} na fila)` :
    (o.matchups ? `Atualizado há ${ago<60?ago+" min":Math.round(ago/60)+" h"}.` : "Adicione campeões em Seus campeões para baixar os matchups deles.") + miss;
  $("oMsg").style.color = o.error ? "var(--bad)" : "";
}
document.querySelectorAll("#srcSeg button").forEach(b=>b.addEventListener("click", async ()=>{ await api("set_source", b.dataset.src); refreshSoon(); toast(b.dataset.src==="opgg"?"Usando estatísticas do OP.GG.":"Usando as suas partidas baixadas."); }));
$("oRefresh").addEventListener("click", async ()=>{ await api("refresh_opgg"); toast("Atualizando os dados do OP.GG."); });
$("oSite").addEventListener("click", ()=>api("open_url","https://www.op.gg/lol/champions"));

function renderStatsLive(){
  const s=S.state.stats;
  $("collect").disabled=s.busy; $("history").disabled=s.busy; $("stopStats").disabled=!s.busy;
  $("progress").classList.toggle("busy", s.busy);
  $("progress").firstElementChild.style.width=(s.busy||s.progress? Math.max(3,s.progress*100):0)+"%";
  $("statsMsg").textContent=s.msg||"";
  $("nTotal").textContent=s.total.toLocaleString("pt-BR"); $("nMine").textContent=s.mine.toLocaleString("pt-BR");
  $("meter").style.width=Math.min(100,s.total/2000*100)+"%";
  $("dbHint").textContent = (s.versions&&s.versions.length?`Usando os patches ${s.versions.join(" e ")}. `:"") +
    (s.total<2000?`Para matchups confiáveis, junte pelo menos 2.000 partidas. Faltam ${(2000-s.total).toLocaleString("pt-BR")}.`:"Amostra boa para comparar matchups.");
}
$("apiKey").addEventListener("input",()=>{ $("apiKey").dataset.dirty="1"; });
function account(){ return {api_key:$("apiKey").dataset.dirty?$("apiKey").value:null, region:$("region").value.toLowerCase(), riot_id:$("riotId").value, sample:$("sample").value, collect_target:$("target").value}; }
function settings(){ return {weights:{comfort:+$("wComfort").value, matchup:+$("wMatchup").value}, install_dir:$("installDir").value, always_on_top:$("onTop").checked}; }
["apiKey","region","riotId","sample","target"].forEach(id=>$(id).addEventListener("change", ()=>api("save_account", account())));
["wComfort","wMatchup"].forEach(id=>{ $(id).addEventListener("input", showRange); $(id).addEventListener("change", saveSettings); });
["installDir","onTop"].forEach(id=>$(id).addEventListener("change", saveSettings));
$("assistAuto").addEventListener("change", e=>api("set_assist_auto", e.target.checked));
$("openAssist").addEventListener("click", ()=>api("open_assist"));
function showRange(){ $("wComfortV").textContent=(+$("wComfort").value).toFixed(2).replace(/\.?0+$/,"")||"0"; $("wMatchupV").textContent=(+$("wMatchup").value).toFixed(2).replace(/\.?0+$/,"")||"0"; }
async function saveSettings(){ await api("save_settings", settings()); refreshSoon(); toast("Ajustes salvos."); }
$("eye").addEventListener("click", ()=>{ const k=$("apiKey"); const show=k.type==="password"; k.type=show?"text":"password"; $("eye").textContent=show?"Ocultar":"Mostrar"; });
$("getKey").addEventListener("click", ()=>api("open_url","https://developer.riotgames.com/"));
$("collect").addEventListener("click", ()=>startStats("collect"));
$("history").addEventListener("click", ()=>startStats("history"));
$("stopStats").addEventListener("click", ()=>api("stop_stats"));
async function startStats(kind){ await api("save_account", account()); const r=await api("start_stats", kind); if(!r.ok) toast(r.msg, true); }
$("clearStats").addEventListener("click", async ()=>{ if(!await askConfirm("Apagar as partidas baixadas?","Isso não pode ser desfeito.","Apagar")) return; const r=await api("clear_stats"); toast(r.ok?"Estatísticas apagadas.":r.msg, !r.ok); refreshSoon(); });
$("browse").addEventListener("click", async ()=>{ const p=await api("browse_folder"); if(p){ $("installDir").value=p; saveSettings(); } });
$("openData").addEventListener("click", ()=>api("open_data_dir"));

$("skinClose").addEventListener("click",()=>{ $("skinModal").hidden=true; });
$("skinModal").addEventListener("click",e=>{ if(e.target.id==="skinModal") $("skinModal").hidden=true; });
document.addEventListener("keydown",e=>{ if(e.key==="Escape" && !$("skinModal").hidden){ $("skinModal").hidden=true; e.stopPropagation(); } }, true);

/* ---------------- modo compacto ---------------- */
// O WebView2 às vezes guarda o recorte antigo da área que rola depois que a janela muda de tamanho
// (maximizar, voltar de minimizado, vir para a frente na seleção) e a página fica "cortada" no meio.
// Tirar e devolver a tela ativa do layout obriga o navegador a refazer esse recorte; a rolagem é mantida.
window.__repaint=()=>{ const v=document.querySelector(".view.on"); if(!v) return; const top=v.scrollTop;
  v.style.display="none"; void v.offsetHeight; v.style.display=""; v.scrollTop=top; };
window.__relayout=()=>{ S.lastLiveKey=""; renderView(); window.__repaint(); document.body.style.transform="translateZ(0)"; requestAnimationFrame(()=>requestAnimationFrame(()=>{document.body.style.transform="";})); };
window.addEventListener("resize",()=>{ clearTimeout(S._rz); S._rz=setTimeout(()=>window.__relayout(),120); });
document.addEventListener("visibilitychange",()=>{ if(!document.hidden) setTimeout(()=>window.__relayout(),150); });
// modo tela de toque (antigo modo compacto): todas as telas, navegação embaixo e alvos grandes para o dedo
const TOUCH_SHORT={live:"Seleção",pool:"Sua lista",player:"Jogador",items:"Itens",cbuilds:"Builds",exotic:"Exóticas",champs:"Campeões",provids:"Vídeos",runes:"Runas",compare:"Comparar",tft:"TFT",modes:"Modos",history:"Histórico",settings:"Ajustes"};
function applyCompact(on){ document.body.classList.remove("compact"); document.body.classList.toggle("touch", !!on);
  document.querySelectorAll(".rail .nav[data-view]").forEach(n=>{ const t=n.querySelector(".tip"); if(!t) return; if(!t.dataset.full) t.dataset.full=t.textContent;
    t.textContent = on && TOUCH_SHORT[n.dataset.view] ? TOUCH_SHORT[n.dataset.view] : t.dataset.full; });
  const b=$("compactBtn"); if(b){ b.setAttribute("aria-pressed", String(!!on)); b.querySelector(".tip").textContent = on ? "Sair" : "Tela de toque"; } }
async function setCompact(on){
  // animação: a janela "dobra" para o tamanho pequeno ou "abre" de volta
  document.body.classList.remove("cmp-in","cmp-out"); void document.body.offsetWidth;
  document.body.classList.add(on ? "cmp-in" : "cmp-out");
  await new Promise(r => setTimeout(r, FX.lite||reduceMotion ? 0 : 220));
  applyCompact(on); await api("set_compact", on);
  setTimeout(() => document.body.classList.remove("cmp-in","cmp-out"), 600);
}
$("compactBtn").addEventListener("click", () => setCompact(!document.body.classList.contains("touch")));
$("expandBtn").addEventListener("click", () => setCompact(false));

/* ---------------- início ---------------- */
function boot(){ poll(); api("prefs_get").then(P=>setStreamer(P.streamer)).catch(()=>{}); }
if(window.pywebview && window.pywebview.api) boot(); else window.addEventListener("pywebviewready", boot);

async function exportItemSet(champ, pos){
  const r=await api("export_item_set", champ, pos); toast(r.msg, !r.ok);
}
