/* Feedback e builds da comunidade. */
/* ---------- feedback ---------- */
const FB_KINDS=[["creator","Faltou criador de conteúdo"],["data","Dado errado"],["bug","Problema"],["idea","Sugestão"]];
function openFeedback(kind="idea", champ=""){
  $("fbDlg")&&$("fbDlg").remove();
  const dlg=document.createElement("div"); dlg.id="fbDlg"; dlg.className="prof-dlg"; dlg.setAttribute("role","dialog"); dlg.setAttribute("aria-modal","true"); dlg.setAttribute("aria-labelledby","fbTitle");
  const ph={creator:`Nome do criador ou profissional${champ?` que joga muito de ${champ}`:""}, e onde encontrar (Twitch, YouTube…)`, data:"O que está errado e onde aparece no programa", bug:"O que você estava fazendo e o que aconteceu", idea:"O que faria o programa ficar melhor para você"};
  const draw=k=>{ dlg.innerHTML=`<div class="fb-card"><h2 id="fbTitle">Mandar feedback</h2><p class="rp-sub">Lemos tudo o que chega. Não mande senhas nem dados pessoais.</p>
    <div class="fb-kinds">${FB_KINDS.map(([v,l])=>`<button aria-pressed="${v===k}" data-k="${v}">${l}</button>`).join("")}</div>
    <textarea class="inp" id="fbText" maxlength="2000" placeholder="${esc(ph[k]||"")}" aria-label="Mensagem"></textarea>
    ${k==="bug"?`<div class="fb-log"><label><input type="checkbox" id="fbLog" checked> Mandar junto o registro de erros do programa (sem o nome do seu usuário do Windows)</label><button class="link" id="fbCopyLog">Copiar registro</button></div>`:""}
    <div class="fb-row"><span class="rp-sub" id="fbNote"></span><button class="btn" data-close>Cancelar</button><button class="btn primary" id="fbSend">Enviar</button></div></div>`;
    dlg.dataset.k=k; setTimeout(()=>$("fbText").focus(),0); };
  draw(kind);
  dlg.addEventListener("click",async e=>{
    if(e.target===dlg||e.target.closest("[data-close]")){ dlg.remove(); return; }
    const kb=e.target.closest("[data-k]"); if(kb){ const t=$("fbText").value; draw(kb.dataset.k); $("fbText").value=t; return; }
    if(e.target.id==="fbCopyLog"){ const r=await api("copy_log"); toast(r.empty?"O registro de erros está vazio.":r.ok?"Registro de erros copiado.":"Não consegui copiar o registro.", !r.ok&&!r.empty); return; }
    if(e.target.id==="fbSend"){
      const text=$("fbText").value.trim(); if(text.length<3){ $("fbNote").textContent="Escreva um pouco mais."; return; }
      e.target.disabled=true; $("fbNote").innerHTML=`<span class="spin"></span>Enviando…`;
      const r=await api("feedback_send", dlg.dataset.k, text, {champ, view:S.view}, !!($("fbLog")&&$("fbLog").checked));
      if(r.ok){ dlg.remove(); toast(r.github?"Abrimos o formulário do GitHub no navegador, já preenchido. É só enviar por lá.":"Obrigado! Feedback enviado."); }
      else { e.target.disabled=false; $("fbNote").textContent=r.msg||"Não consegui enviar."; }
    }
  });
  dlg.addEventListener("keydown",e=>{ if(e.key==="Escape") dlg.remove(); });
  document.body.appendChild(dlg);
}
$("feedbackBtn").addEventListener("click",()=>openFeedback(S.view==="champs"?"creator":"idea", S.view==="champs"&&S.ch&&S.ch.sel||""));

/* ---------- builds da comunidade ---------- */
S.cb={champ:"", sort:"votes", mine:false, rows:null, st:null};
async function cbState(){ S.cb.st=await api("community_state"); return S.cb.st; }
function cbAccountHtml(){
  const st=S.cb.st||{};
  if(!st.enabled) return "";
  if(st.user) return `<span class="rp-sub" style="margin:0 6px 0 0">Você: <b>${esc(st.user.name)}</b></span><button class="btn primary" onclick="openCBEditor()">Criar build</button><button class="btn" onclick="cbLogout()">Sair</button>`;
  return `<button class="btn primary" onclick="cbLogin('discord')">Entrar com Discord</button><button class="btn" onclick="cbLogin('google')">Entrar com Google</button>`;
}
async function cbLogin(p){
  const r=await api("community_login", p); if(!r.ok){ toast(r.msg,true); return; }
  toast("Abrimos o login no navegador. Depois de entrar, volte aqui.");
  for(let i=0;i<90;i++){ await new Promise(r=>setTimeout(r,2000)); const st=await cbState(); if(st.user){ toast(`Você entrou como ${st.user.name}.`); renderCB(true); return; } }
}
async function cbLogout(){ await api("community_logout"); await cbState(); renderCB(true); }
async function renderCB(reload){
  const box=$("cbOut"); if(!box) return;
  if(!S.cb.st||reload) await cbState();
  $("cbAccount").innerHTML=cbAccountHtml();
  if(!$("mbOut")) box.insertAdjacentHTML("beforebegin", `<div id="mbOut"></div>`);
  renderMine();
  if(!S.cb.st.enabled){ box.innerHTML=`<div class="panel"><h2>Comunidade: em breve</h2><p class="rp-sub">As builds da comunidade ainda estão sendo ligadas. Enquanto isso, mande ideias pelo botão <b>Feedback</b> na barra lateral.</p></div>`; return; }
  box.innerHTML=`<div class="cb-bar"><input class="inp" id="cbChamp" list="cbChampList" placeholder="Filtrar por campeão" value="${esc(S.cb.champ)}" aria-label="Campeão">
      <datalist id="cbChampList">${S.champs.map(c=>`<option value="${esc(c.name)}">`).join("")}</datalist>
      <div class="seg" id="cbSort"><button aria-pressed="${S.cb.sort==="votes"}" data-s="votes">Mais votadas</button><button aria-pressed="${S.cb.sort==="new"}" data-s="new">Mais novas</button></div>
      ${S.cb.st.user?`<button class="btn" id="cbMine" aria-pressed="${S.cb.mine}">${S.cb.mine?"Mostrando as suas":"Só as minhas"}</button>`:""}</div>
    <div id="cbList"><p class="rp-sub"><span class="spin"></span> Buscando builds…</p></div>`;
  const ci=$("cbChamp"); ci.addEventListener("change",()=>{ S.cb.champ=ci.value.trim(); loadCB(); });
  $("cbSort").onclick=e=>{ const b=e.target.closest("button"); if(!b) return; S.cb.sort=b.dataset.s; for(const x of $("cbSort").children) x.setAttribute("aria-pressed",String(x===b)); loadCB(); };
  if($("cbMine")) $("cbMine").onclick=()=>{ S.cb.mine=!S.cb.mine; renderCB(); };
  loadCB();
}
async function loadCB(){
  const r=await api("builds_list", S.cb.champ||null, S.cb.sort, S.cb.mine); const box=$("cbList"); if(!box) return;
  if(!r.ok){ box.innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; }
  S.cb.rows=r.data;
  box.innerHTML=r.data.map((b,i)=>cbCard(b,i)).join("")||`<p class="cmp-empty">Nenhuma build ${S.cb.champ?`de ${esc(S.cb.champ)} `:""}ainda.${S.cb.st.user?" Que tal criar a primeira?":" Entre para criar a primeira."}</p>`;
}
function cbItems(ids){ const by=(S.it&&S.it.by)||{}; return ids.map(id=>itemPic({id, name:(by[id]||{}).name||String(id)})); }
function cbCard(b,i){
  const rp=b.runes&&b.runes.keystone?b.runes:null;
  return `<div class="cb-card"><div class="face">${pic(b.champion,"icon",b.alias)}</div>
    <div><h3>${esc(b.title)}</h3><div class="cb-meta">${esc(b.champion)}${b.role?` · ${esc((POS.find(p=>p[0]===b.role)||[0,b.role])[1])}`:""} · por ${esc(b.author)}${b.patch?` · patch ${esc(b.patch)}`:""}</div>
      ${b.starter&&b.starter.length?`<div class="cp-sub">Início</div><div class="items">${cbItems(b.starter).join("")}</div>`:""}
      <div class="items path">${cbItems(b.items).map((h,j)=>(j?'<span class="arrow">›</span>':"")+h).join("")}</div>
      ${rp?`<div class="sb-foot">${smallIcon("rune",rp.keystone.id,rp.keystone.name,"si")}<span>${esc(rp.keystone.name)} + ${esc((rp.secondary||{}).name||"")}</span>${(b.spells||[]).map(id=>{ const sp=(S.cb.st.spells||[]).find(x=>x.id===id)||{name:""}; return smallIcon("spell",id,sp.name,"si"); }).join("")}${b.skill_order?`<span>Habilidades: ${esc(b.skill_order)}</span>`:""}</div>`:""}
      ${b.description?`<p class="cb-desc">${esc(b.description)}</p>`:""}
      <div class="cb-acts">${rp?`<button class="btn" onclick="applyRunes('${reg(rp)}',${esc(JSON.stringify(b.champion))})">Aplicar runas</button>`:""}${(b.spells||[]).length===2?`<button class="btn" onclick="applySpells('${reg({ids:b.spells,names:b.spells.map(id=>((S.cb.st.spells||[]).find(x=>x.id===id)||{}).name||"")})}')">Aplicar feitiços</button>`:""}
        ${b.mine?`<button class="btn" onclick="openCBEditor(${i})">Editar</button><button class="link" onclick="cbDelete(${i})">Apagar</button>`:`<button class="link" onclick="cbReport(${i})">Denunciar</button>`}</div></div>
    <div class="cb-vote"><button aria-pressed="${b.myVote===1}" aria-label="Votar a favor" onclick="cbVote(${i},1)">▲</button><b>${b.votes}</b><button aria-pressed="${b.myVote===-1}" aria-label="Votar contra" onclick="cbVote(${i},-1)">▼</button></div></div>`;
}
async function cbVote(i,v){ const b=S.cb.rows[i]; if(!S.cb.st.user){ toast("Entre para votar."); return; } const nv=b.myVote===v?0:v;
  const r=await api("build_vote", b.id, nv); if(!r.ok){ toast(r.msg,true); return; } b.votes+=nv-(b.myVote||0); b.myVote=nv; $("cbList").children[i].outerHTML=cbCard(b,i); }
async function cbDelete(i){ const b=S.cb.rows[i]; if(!await askConfirm("Apagar a build?",b.title,"Apagar")) return; const r=await api("build_delete", b.id); if(!r.ok){ toast(r.msg,true); return; } toast("Build apagada."); loadCB(); }
async function cbReport(i){ const why=prompt("O que há de errado com esta build? (spam, ofensiva, enganosa…)"); if(why==null) return; const r=await api("build_report", S.cb.rows[i].id, why); toast(r.ok?"Obrigado, vamos olhar.":r.msg, !r.ok); }
/* editor */
async function openCBEditor(i, opts={}){
  if(!S.cb.st) await cbState();
  if(!S.it.data){ const r=await api("item_library"); if(r.ok){ S.it.data=r; S.it.by=Object.fromEntries(r.items.map(x=>[x.id,x])); } }
  if(!S.rn.data){ const r=await api("rune_guide"); if(r.ok) S.rn.data=r; }
  const src=opts.local?(opts.src||null):(i!=null?S.cb.rows[i]:null);
  const E=S.cb.ed={local:!!opts.local, vs:src&&src.vs?[...src.vs]:[], tags:src&&src.tags?[...src.tags]:[], vsQ:"", id:src?src.id:null, champion:src?src.champion:(opts.champion||S.cb.champ||""), role:src?src.role:"", title:src?src.title:"", description:src?src.description:"",
    items:src?[...src.items]:[], starter:src?[...(src.starter||[])]:[], spells:src?[...(src.spells||[])]:[4], skill_order:src?src.skill_order:"", q:"", target:"items", runes:src&&src.runes&&src.runes.keystone?JSON.parse(JSON.stringify(src.runes)):null};
  if(!E.runes&&S.rn.data){ const t=S.rn.data.trees; E.runes={primary:{id:t[0].id,name:t[0].name}, secondary:{id:t[1].id,name:t[1].name}, keystone:null, primary_runes:[null,null,null], secondary_runes:[], shards:[5008,5008,5011]}; }
  $("cbDlg")&&$("cbDlg").remove();
  const dlg=document.createElement("div"); dlg.id="cbDlg"; dlg.className="prof-dlg"; dlg.setAttribute("role","dialog"); dlg.setAttribute("aria-modal","true");
  document.body.appendChild(dlg); drawCBEditor();
  dlg.addEventListener("click",cbEdClick); dlg.addEventListener("input",cbEdInput); dlg.addEventListener("keydown",e=>{ if(e.key==="Escape") dlg.remove(); });
}
function cbTree(id){ return S.rn.data&&S.rn.data.trees.find(t=>t.id===id); }
function drawCBEditor(){
  const E=S.cb.ed, dlg=$("cbDlg"); if(!dlg) return;
  const pool=(S.it.data?S.it.data.items:[]).filter(x=>x.mode==="sr"&&(!E.q||norm(x.name).includes(norm(E.q)))).sort((a,b)=>b.cost-a.cost).slice(0,160);
  const R=E.runes, P=R&&cbTree(R.primary.id), Q=R&&cbTree(R.secondary.id), ic=p=>`${DD}/img/${p}`;
  const trees=(sel,role)=>`<div class="cb-rtrees">${(S.rn.data?S.rn.data.trees:[]).filter(t=>role==="s"?t.id!==R.primary.id:true).map(t=>`<button aria-pressed="${t.id===sel}" data-rtree="${role}:${t.id}" title="${esc(t.name)}"><img src="${esc(ic(t.icon))}" alt="">${esc(t.name)}</button>`).join("")}</div>`;
  const prow=(T,i)=>`<div class="cb-rrow${i===0?" key":""}">${T.slots[i].map(x=>{ const on=i===0?(R.keystone&&R.keystone.id===x.id):(R.primary_runes[i-1]&&R.primary_runes[i-1].id===x.id); return `<button aria-pressed="${!!on}" data-prune="${i}:${x.id}" title="${esc(x.name)}"><img src="${esc(ic(x.icon))}" alt=""></button>`; }).join("")}</div>`;
  const srow=(T,i)=>`<div class="cb-rrow">${T.slots[i].map(x=>`<button aria-pressed="${R.secondary_runes.some(r=>r.id===x.id)}" data-srune="${i}:${x.id}" title="${esc(x.name)}"><img src="${esc(ic(x.icon))}" alt=""></button>`).join("")}</div>`;
  dlg.innerHTML=`<div class="cb-ed"><h2>${E.local?(E.id?"Editar sua build":"Nova build no seu PC"):E.id?"Editar build":"Nova build"}</h2>
    <div class="cb-grid"><div><label>Campeão</label><button class="cb-champ" data-pickchamp>${E.champion?`<span class="face">${pic(E.champion,"icon")}</span><b>${esc(E.champion)}</b><small>Trocar</small>`:`<span class="face empty">+</span><b>Escolher campeão</b>`}</button></div>
      <div><label for="cbeRole">Rota</label><select class="inp" id="cbeRole"><option value="">Qualquer</option>${POS.map(([k,l])=>`<option value="${k}" ${E.role===k?"selected":""}>${l}</option>`).join("")}</select></div></div>
    <label for="cbeTitle">Nome da build</label><input class="inp" id="cbeTitle" maxlength="80" placeholder="Ex.: Akali AD letalidade" value="${esc(E.title)}">
    ${E.local?`<label>Quando usar esta build</label>
      <div class="cb-sp">${Object.entries(MB_TAGS).map(([k,l])=>`<button aria-pressed="${E.tags.includes(k)}" data-tag="${k}">${esc(l)}</button>`).join("")}</div>
      <label>Contra estes campeões (até 5; deixe vazio para valer contra qualquer um)</label>
      <div class="cb-vs">${E.vs.map((n,j)=>`<span class="vs-chip"><span class="face">${pic(n,"icon")}</span>${esc(n)}<button data-unvs="${j}" aria-label="Tirar ${esc(n)}">×</button></span>`).join("")}
        ${E.vs.length<5?`<button class="btn" data-addvs>+ Adicionar campeão</button>`:""}</div>`:""}
    <label>Itens (clique para tirar) · ${E.target==="items"?"escolhendo os itens principais":"escolhendo os itens iniciais"}</label>
    <div class="seg" style="margin-bottom:6px"><button aria-pressed="${E.target==="items"}" data-target="items">Principais (até 6)</button><button aria-pressed="${E.target==="starter"}" data-target="starter">Iniciais (até 4)</button></div>
    <div class="cb-picked">${(E.target==="items"?E.items:E.starter).map((id,j)=>`<span data-unpick="${j}">${itemPic({id,name:(S.it.by[id]||{}).name||id})}</span>`).join("")||`<span class="rp-sub">Nenhum item ainda.</span>`}</div>
    <input class="inp" id="cbeQ" placeholder="Procurar item" value="${esc(E.q)}" style="margin-top:6px">
    <div class="cb-pool">${pool.map(x=>`<button data-pick="${x.id}" title="${esc(x.name)}">${itemPic({id:x.id,name:x.name})}</button>`).join("")}</div>
    ${R?runeBuilder(R,P,Q,ic):""}
    <label>Feitiços (2)</label><div class="cb-sp">${(S.cb.st.spells||[]).map(x=>`<button aria-pressed="${E.spells.includes(x.id)}" data-spell="${x.id}" title="${esc(x.name)}">${smallIcon("spell",x.id,x.name,"si")}${esc(x.name)}</button>`).join("")}</div>
    <label for="cbeSkill">Ordem das habilidades (opcional)</label><input class="inp" id="cbeSkill" maxlength="40" placeholder="Ex.: Q > E > W" value="${esc(E.skill_order)}">
    <label for="cbeDesc">Como jogar com esta build (opcional)</label><textarea class="inp" id="cbeDesc" maxlength="2000">${esc(E.description)}</textarea>
    <div class="fb-row" style="margin-top:12px"><span class="rp-sub" id="cbeNote"></span><button class="btn" data-close>Cancelar</button>${R&&R.keystone&&R.primary_runes.every(Boolean)&&R.secondary_runes.length===2?`<button class="btn" data-applyrunes>Aplicar runas no jogo</button>`:""}<button class="btn primary" id="cbeSave">${E.local?"Salvar no PC":E.id?"Salvar":"Publicar"}</button></div></div>`;
}
function cbEdInput(e){ const E=S.cb.ed; const t=e.target;
  if(t.id==="cbeQ"){ E.q=t.value; clearTimeout(t._t); t._t=setTimeout(()=>{ drawCBEditor(); const n=$("cbeQ"); n.focus(); n.setSelectionRange(n.value.length,n.value.length); },200); }
  else if(t.id==="cbeChamp") E.champion=t.value; else if(t.id==="cbeTitle") E.title=t.value; else if(t.id==="cbeDesc") E.description=t.value;
  else if(t.id==="cbeSkill") E.skill_order=t.value; else if(t.id==="cbeRole") E.role=t.value;
  else if(t.id==="cbeVs"){ E.vsQ=t.value; const c=S.champs.find(x=>norm(x.name)===norm(t.value));
    if(c && !E.vs.includes(c.name) && E.vs.length<5){ E.vs.push(c.name); E.vsQ=""; drawCBEditor(); const n=$("cbeVs"); n&&n.focus(); } } }
async function cbEdClick(e){
  const E=S.cb.ed, dlg=$("cbDlg"), R=E.runes;
  if(e.target===dlg||e.target.closest("[data-close]")){ dlg.remove(); return; }
  const el=e.target.closest("[data-pick],[data-unpick],[data-target],[data-rtree],[data-prune],[data-srune],[data-spell],[data-tag],[data-unvs],[data-applyrunes],[data-pickchamp],[data-addvs],[data-shard],#cbeSave"); if(!el) return;
  if(el.hasAttribute("data-pickchamp")){ openPicker("Campeão da build", c=>{ E.champion=c; closePicker(); drawCBEditor(); }, []); return; }
  if(el.hasAttribute("data-addvs")){ openPicker("Contra qual campeão?", c=>{ if(!E.vs.includes(c)&&E.vs.length<5) E.vs.push(c); closePicker(); drawCBEditor(); }, [E.champion,...E.vs]); return; }
  if(el.dataset.shard){ const [row,id]=el.dataset.shard.split(":").map(Number); R.shards=[...(R.shards||[5008,5008,5011])]; R.shards[row]=id; drawCBEditor(); return; }
  if(el.dataset.tag){ const k=el.dataset.tag; E.tags=E.tags.includes(k)?E.tags.filter(x=>x!==k):[...E.tags,k]; drawCBEditor(); return; }
  if(el.dataset.unvs!=null){ E.vs.splice(+el.dataset.unvs,1); drawCBEditor(); return; }
  if(el.hasAttribute("data-applyrunes")){ applyRunes(reg({...R, secondary_runes:R.secondary_runes.map(({id,name})=>({id,name})), name:E.title||"LoL Pick Helper"}), E.champion); return; }
  const list=E.target==="items"?E.items:E.starter, max=E.target==="items"?6:4;
  if(el.dataset.pick){ if(list.length<max) list.push(+el.dataset.pick); else toast(`Máximo de ${max} itens.`); }
  else if(el.dataset.unpick!=null) list.splice(+el.dataset.unpick,1);
  else if(el.dataset.target) E.target=el.dataset.target;
  else if(el.dataset.rtree){ const [role,id]=el.dataset.rtree.split(":"), t=cbTree(+id);
    if(role==="p"){ R.primary={id:t.id,name:t.name}; R.keystone=null; R.primary_runes=[null,null,null]; if(R.secondary.id===t.id){ const o=S.rn.data.trees.find(x=>x.id!==t.id); R.secondary={id:o.id,name:o.name}; R.secondary_runes=[]; } }
    else { R.secondary={id:t.id,name:t.name}; R.secondary_runes=[]; } }
  else if(el.dataset.prune){ const [i,id]=el.dataset.prune.split(":").map(Number), x=cbTree(R.primary.id).slots[i].find(r=>r.id===id), o={id:x.id,name:x.name,icon:x.icon};
    if(i===0) R.keystone=o; else R.primary_runes[i-1]=o; }
  else if(el.dataset.srune){ const [i,id]=el.dataset.srune.split(":").map(Number), x=cbTree(R.secondary.id).slots[i].find(r=>r.id===id);
    R.secondary_runes=R.secondary_runes.filter(r=>r.row!==i); R.secondary_runes.push({id:x.id,name:x.name,row:i}); if(R.secondary_runes.length>2) R.secondary_runes.shift(); }
  else if(el.dataset.spell){ const id=+el.dataset.spell; E.spells=E.spells.includes(id)?E.spells.filter(x=>x!==id):[...E.spells,id].slice(-2); }
  else if(el.id==="cbeSave"){
    const runesOk=R&&R.keystone&&R.primary_runes.every(Boolean)&&R.secondary_runes.length===2;
    if(R&&(R.keystone||R.secondary_runes.length)&&!runesOk){ $("cbeNote").textContent="Complete as runas (1 principal, 3 da árvore principal e 2 da secundária) ou deixe sem runas."; return; }
    el.disabled=true; $("cbeNote").innerHTML=`<span class="spin"></span>${E.local?"Salvando…":"Publicando…"}`;
    const r=await api(E.local?"my_build_save":"build_save", {id:E.id, vs:E.vs, tags:E.tags, champion:E.champion, role:E.role, title:E.title, description:E.description, items:E.items, starter:E.starter,
      spells:E.spells, skill_order:E.skill_order, runes:runesOk?{...R, secondary_runes:R.secondary_runes.map(({id,name})=>({id,name}))}:{}});
    if(!r.ok){ el.disabled=false; $("cbeNote").textContent=r.msg; return; }
    dlg.remove(); toast(E.local?"Build salva no seu PC.":E.id?"Build salva.":"Build publicada!"); if(E.local) renderMine(); else loadCB(); return;
  }
  drawCBEditor();
}

$("langSeg").addEventListener("click", async e=>{ const b=e.target.closest("button"); if(!b||b.dataset.lang===S.lang) return;
  await api("set_lang", b.dataset.lang); location.reload(); });

/* ---------- suas builds (salvas no PC) ---------- */
const MB_TAGS={ap:"Contra dano mágico", ad:"Contra dano físico", tank:"Contra tanques", snowball:"Para acelerar o jogo"};
async function renderMine(){
  const box=$("mbOut"); if(!box) return;
  const r=await api("my_builds"); S.mb=r.ok?r.data:[];
  box.innerHTML=`<section class="panel mb"><div class="mb-h"><div><h2>Suas builds</h2><p class="rp-sub">Ficam salvas no seu PC. Na partida, o programa escolhe sozinho a que combina com o confronto e mostra na janelinha; dá para trocar por outra a qualquer momento.</p></div>
      <div class="btns" style="margin:0"><button class="btn" onclick="openCBEditor(null,{local:true})">Nova build</button></div></div>
    ${S.mb.length?`<div class="mb-list">${S.mb.map((b,i)=>mbCard(b,i)).join("")}</div>`:`<p class="cmp-empty">Nenhuma build ainda. Monte uma para cada situação: contra um campeão, contra time de dano mágico, para acelerar o jogo…</p>`}</section>`;
}
function mbCard(b,i){
  const rp=b.runes&&b.runes.keystone?b.runes:null;
  const when=[...(b.vs||[]).map(v=>"Contra "+v), ...(b.tags||[]).map(t=>MB_TAGS[t])];
  return `<div class="mb-card"><div class="face">${pic(b.champion,"icon",b.alias)}</div>
    <div><h3>${esc(b.title)}</h3><div class="cb-meta">${esc(b.champion)} · ${when.length?esc(when.join(" · ")):"Build geral"}</div>
      <div class="items path">${cbItems(b.items).map((h,j)=>(j?'<span class="arrow">›</span>':"")+h).join("")}</div></div>
    <div class="mb-acts">${rp?`<button class="btn" onclick="applyRunes('${reg(rp)}',${esc(JSON.stringify(b.champion))})">Aplicar runas</button>`:""}
      <button class="btn" onclick="openCBEditor(null,{local:true,src:S.mb[${i}]})">Editar</button><button class="link" onclick="mbDelete(${i})">Apagar</button></div></div>`;
}
async function mbDelete(i){ const b=S.mb[i]; if(!await askConfirm("Apagar a build do seu PC?",b.title,"Apagar")) return; await api("my_build_delete", b.id); toast("Build apagada."); renderMine(); }

/* ---------- builds exóticas ---------- */
async function renderExotic(){
  const box=$("exoOut"); if(!box) return;
  if(!S.exo){ const r=await api("exotic_builds"); S.exo=r; }
  const r=S.exo;
  if(!r.ok){ box.innerHTML=`<p class="cmp-empty">${esc(r.msg||"Não consegui carregar.")}</p>`; return; }
  if(r.pending){ box.innerHTML=`<p class="rp-sub"><span class="spin"></span> Baixando os dados das builds…</p>`; S.exo=null; setTimeout(renderExotic,3000); return; }
  const q=S.exoQ||"", st=S.exoStyle||"";
  const styles=[...new Set(r.rows.map(x=>x.style))];
  const rows=r.rows.filter(x=>(!q||norm(x.champ).includes(norm(q)))&&(!st||x.style===st));
  const pct=v=>(v*100).toFixed(1).replace(".",",")+"%";
  const tab=S.exoTab||"styles";
  const tabs=`<div class="seg exo-tabs"><button aria-pressed="${tab==="styles"}" data-tab="styles">Estilos fora do comum</button><button aria-pressed="${tab==="pros"}" data-tab="pros">Assinaturas dos melhores jogadores</button></div>`;
  if(tab==="pros"){ box.innerHTML=`${tabs}<div class="cb-bar"><input class="inp" id="exoQ" placeholder="Filtrar por campeão" value="${esc(q)}"></div><div id="proOut"><p class="rp-sub"><span class="spin"></span> Carregando…</p></div>`;
    box.querySelector(".exo-tabs").onclick=e=>{ const b=e.target.closest("button"); if(b){ S.exoTab=b.dataset.tab; renderExotic(); } };
    $("exoQ").addEventListener("change",e=>{ S.exoQ=e.target.value.trim(); renderExotic(); });
    renderProSig($("proOut")); return; }
  box.innerHTML=`${tabs}<div class="cb-bar"><input class="inp" id="exoQ" placeholder="Filtrar por campeão" value="${esc(q)}">
      <div class="seg" id="exoSt"><button aria-pressed="${!st}" data-s="">Todas</button>${styles.map(x=>`<button aria-pressed="${st===x}" data-s="${esc(x)}">${esc(x)}</button>`).join("")}</div></div>
    ${rows.length?`<div class="exo-grid">${rows.slice(0,120).map(x=>`<div class="exo-card">
      <div class="exo-h"><span class="face">${pic(x.champ,"icon",x.alias)}</span><div><h3>${esc(x.champ)} <span class="badge">${esc(x.style)}</span></h3><small>${esc(x.posLabel)} · ${esc(x.why)}</small></div></div>
      <div class="exo-st"><div><b class="${x.win>=0.5?"good-t":"bad-t"}">${pct(x.win)}</b><small>Vitória</small></div><div><b>${x.games}</b><small>Partidas</small></div><div><b>${pct(x.share)}</b><small>Das partidas dele</small></div></div>
      <div class="items path">${x.items.map((i,j)=>(j?'<span class="arrow">›</span>':"")+itemPic(i)).join("")}</div>
      <div class="exo-f">${x.rune&&x.rune.id?`${smallIcon("rune",x.rune.id,x.rune.name,"si")}<span>${esc(x.rune.name)}</span>`:""}${x.boots?`${itemPic(x.boots)}`:""}
        <button class="link" onclick="openCBEditor(null,{local:true,src:{champion:${esc(JSON.stringify(x.champ))},title:${esc(JSON.stringify(x.champ+" "+x.style))},items:${esc(JSON.stringify(x.items.map(i=>i.id)))},tags:[]}})">Salvar nas suas builds</button></div>
    </div>`).join("")}</div>`:`<p class="cmp-empty">Nenhuma build exótica com esse filtro.</p>`}
    <p class="credit">Partidas de elo alto coletadas pelo projeto${r.patch?` · patch ${esc(r.patch)}`:""}. Só entram builds com 8 partidas ou mais.</p>`;
  $("exoQ").addEventListener("change",e=>{ S.exoQ=e.target.value.trim(); renderExotic(); });
  $("exoSt").onclick=e=>{ const b=e.target.closest("button"); if(!b) return; S.exoStyle=b.dataset.s; renderExotic(); };
  box.querySelector(".exo-tabs").onclick=e=>{ const b=e.target.closest("button"); if(b){ S.exoTab=b.dataset.tab; renderExotic(); } };
}

/* ---------- o que os melhores jogadores de cada campeão fazem diferente ---------- */
const proPct=v=>Math.round(v*100)+"%";
function proCard(x, withChamp){
  return `<div class="pro-card"><div class="pro-h">${withChamp?`<span class="face">${pic(x.champ,"icon",x.alias)}</span>`:""}
      <div><b>${withChamp?esc(x.champ)+" · ":""}Nº ${x.rank} do ranking ${x.regionLabel?`(${esc(x.regionLabel)})`:""}</b>
      <small>${x.posLabel?esc(x.posLabel)+" · ":""}${x.games} partidas recentes · ${proPct(x.win)} de vitória</small></div></div>
    ${x.signature.length?`<div class="pro-sig-l">${x.signature.map(i=>`<div class="pro-it">${itemPic(i)}<div><b>${esc(i.name)}</b><small>Em ${proPct(i.rate)} das partidas dele${i.all!=null?` · ${proPct(i.all)} entre os outros do topo`:""}</small></div><span class="badge b-app">Fora do comum</span></div>`).join("")}</div>`:""}
    <div class="items">${x.items.map(i=>`<span class="pro-mini" title="${esc(i.name)}: ${proPct(i.rate)}">${itemPic(i)}<i>${proPct(i.rate)}</i></span>`).join("")}</div></div>`;
}
async function loadProSig(name){
  const box=$("proSig"); if(!box) return;
  let r; try{ r=await api("pro_signatures", name); }catch(e){ r={ok:false}; }
  const b=$("proSig"); if(!b||!S.cp||S.cp.name!==name) return;
  if(!r.ok||r.pending||!r.rows.length){ b.remove(); return; }
  const sig=r.rows.filter(x=>x.signature.length);
  b.innerHTML=`<h3>O que os melhores jogadores de ${esc(name)} fazem</h3>
    <p class="rp-sub">${sig.length?`${sig.length} dos melhores jogadores fazem itens fora da build comum.`:"Os melhores jogadores seguem a build comum."} Itens que eles mais fazem, com a porcentagem das partidas.</p>
    <div class="pro-grid">${r.rows.slice(0,8).map(x=>proCard(x,false)).join("")}</div>`;
}
async function renderProSig(box){
  if(!S.proAll){ S.proAll=await api("pro_signatures"); }
  const r=S.proAll;
  if(!r.ok){ box.innerHTML=`<p class="cmp-empty">${esc(r.msg||"Não consegui carregar.")}</p>`; return; }
  if(r.pending||!r.rows.length){ box.innerHTML=`<p class="cmp-empty">Os itens assinatura dos melhores jogadores aparecem depois da próxima coleta de dados (a cada 6 horas).</p>`; return; }
  const q=S.exoQ||"";
  const rows=r.rows.filter(x=>!q||norm(x.champ).includes(norm(q)));
  box.innerHTML=`<div class="pro-grid">${rows.map(x=>proCard(x,true)).join("")||`<p class="cmp-empty">Nada para esse campeão.</p>`}</div>
    <p class="credit">Partidas ranqueadas recentes dos 6 melhores jogadores de cada campeão por região (sem nomes)${r.patch?` · patch ${esc(r.patch)}`:""}.</p>`;
}

/* montador de runas no estilo do cliente: árvores com cor própria, pedra fundamental grande, linhas e fragmentos */
const TREE_COLOR={8000:"#C8AA6E",8100:"#D44242",8200:"#9FAAFC",8300:"#49AAB9",8400:"#A1D586"};
const SHARDS=[[[5008,"Força adaptativa"],[5005,"Velocidade de ataque"],[5007,"Aceleração de habilidade"]],
              [[5008,"Força adaptativa"],[5010,"Velocidade de movimento"],[5001,"Vida crescente"]],
              [[5011,"Vida"],[5013,"Tenacidade e resistência a lentidão"],[5001,"Vida crescente"]]];
function runeBuilder(R,P,Q,ic){
  const trees=S.rn.data?S.rn.data.trees:[];
  const tabs=(sel,role)=>`<div class="rb-trees">${trees.filter(t=>role==="s"?t.id!==R.primary.id:true).map(t=>`<button class="rb-tree${t.id===sel?" on":""}" style="--tc:${TREE_COLOR[t.id]||"var(--gold)"}" data-rtree="${role}:${t.id}" title="${esc(t.name)}"><img src="${esc(ic(t.icon))}" alt=""><span>${esc(t.name)}</span></button>`).join("")}</div>`;
  const rune=(x,on,attr,big)=>`<button class="rb-r${big?" key":""}${on?" on":""}" ${attr} title="${esc(x.name)}"><img src="${esc(ic(x.icon))}" alt="">${big?`<span>${esc(x.name)}</span>`:""}</button>`;
  const pcol=TREE_COLOR[R.primary.id]||"var(--gold)", scol=TREE_COLOR[R.secondary.id]||"var(--gold)";
  const sel=[R.keystone,...R.primary_runes].filter(Boolean).length+R.secondary_runes.length;
  const sh=R.shards||[5008,5008,5011];
  return `<div class="rb"><div class="rb-head"><label>Runas</label><span class="rp-sub">${sel}/6 escolhidas${R.keystone?` · ${esc(R.keystone.name)} + ${esc(R.secondary.name)}`:""}</span></div>
    <div class="rb-cols">
      <div class="rb-col" style="--tc:${pcol}"><small>Árvore principal</small>${tabs(R.primary.id,"p")}
        ${P?`<div class="rb-row keys">${P.slots[0].map(x=>rune(x,R.keystone&&R.keystone.id===x.id,`data-prune="0:${x.id}"`,true)).join("")}</div>
        ${[1,2,3].map(i=>`<div class="rb-row">${P.slots[i].map(x=>rune(x,R.primary_runes[i-1]&&R.primary_runes[i-1].id===x.id,`data-prune="${i}:${x.id}"`)).join("")}</div>`).join("")}`:""}</div>
      <div class="rb-col" style="--tc:${scol}"><small>Árvore secundária · 2 runas de linhas diferentes</small>${tabs(R.secondary.id,"s")}
        ${Q?[1,2,3].map(i=>`<div class="rb-row">${Q.slots[i].map(x=>rune(x,R.secondary_runes.some(r=>r.id===x.id),`data-srune="${i}:${x.id}"`)).join("")}</div>`).join(""):""}
        <small style="margin-top:10px">Fragmentos</small>
        ${SHARDS.map((row,i)=>`<div class="rb-shards">${row.map(([id,nm])=>`<button class="rb-sh${sh[i]===id?" on":""}" data-shard="${i}:${id}" title="${esc(nm)}">${esc(nm)}</button>`).join("")}</div>`).join("")}
      </div></div></div>`;
}
