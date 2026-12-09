/* TFT: comps, explorar, montar e Duplas. */
/* ---------------- TFT ---------------- */
S.tft=null; S.tftTier="all"; S.tftOpen={}; S.tftPhase={};
const TFTIMG = () => `${(S.state&&S.state.imgBase)?S.state.imgBase+"/tftimg":"https://c-tft-api.op.gg/img"}/set/${(S.tft&&S.tft.set)||19}`;
const tftCore = k => String(k).replace(/^DA_\d+_/,"").replace(/^DA_|^TFT\d+_/,"").replace(/\d+/g,"").replace(/^_+|_+$/g,"").replace(/__+/g,"_");
const kebab = x => x.replace(/_/g,"-").replace(/([a-z0-9])([A-Z])/g,"$1-$2").replace(/([A-Z]+)([A-Z][a-z])/g,"$1-$2").toLowerCase();
const human = x => x.replace(/_/g," ").replace(/([a-z])([A-Z])/g,"$1 $2").trim();
function unitName(k){
  const core=tftCore(k), parts=core.split("_"), base=parts[0];
  const hit=S.byNorm[norm(base)];
  if(hit) return hit.name+(parts[1]?` (${human(parts.slice(1).join("_"))})`:"");
  const nb=norm(base); let best=null;
  for(const c of S.champs){ const n=norm(c.name); if(nb.startsWith(n) && (!best || n.length>norm(best.name).length)) best=c; }
  if(best && norm(best.name).length>=3) return `${best.name} (${base.slice(best.name.replace(/[^A-Za-z]/g,"").length)})`;
  return human(core);
}
function unitImg(k, cls){
  const au=S.tset&&S.tset.archived&&S.tset._u&&S.tset._u[k];
  if(au&&au.icon) return `<img src="${esc(au.icon)}" data-main="${esc(au.icon)}" data-ini="${esc(initials(au.name||k))}" alt="" loading="lazy" decoding="async" onerror="imgFail(this)">`;
  const core=tftCore(k), main=`${TFTIMG()}/tft-champion/tiles/${kebab(core)}.jpg`, alt=`${TFTIMG()}/tft-champion/tiles/${core.split("_")[0].toLowerCase()}.jpg`;
  return `<img src="${esc(main)}" data-main="${esc(main)}" data-alt="${esc(alt)}" data-ini="${esc(initials(unitName(k)))}" alt="" loading="lazy" decoding="async" onerror="imgFail(this)">`;
}
function tftItem(id){
  const name=(S.tft&&S.tft.items&&S.tft.items[id])||human(tftCore(id)), main=`${TFTIMG()}/tft-item/${id}.png`;
  return `<img src="${esc(main)}" data-main="${esc(main)}" data-ini="${esc(String(name).slice(0,2))}" title="${esc(name)}" alt="" loading="lazy" decoding="async" onerror="imgFail(this)">`;
}
function traitChip(t){
  const core=tftCore(t.key), tt=tsTrait(t.key), url=S.tset&&S.tset.archived&&tt&&tt.icon?tt.icon:`${TFTIMG()}/tft-trait/${kebab(core)}.svg`;
  const nm=tt&&tt.name&&tt.name!==t.key?tt.name:human(core);
  const nxt=tt&&tt.breaks?tt.breaks.map(b=>b.min).join(" / "):"";
  return `<span class="trait s${t.style||0}" title="${esc(nm)}${nxt?`: ativa com ${nxt}`:""}"><img src="${esc(url)}" alt="" onerror="this.remove()">${t.numUnits} ${esc(nm)}</span>`;
}
const pctT = v => v==null?"–":`${(v*100).toFixed(1).replace(".",",")}%`;
async function loadTft(force){
  if(S.tft && !force){ renderTft(); return; }
  $("tftOut").innerHTML=`<p class="note"><span class="spin"></span>Buscando as comps no OP.GG…</p>`+'<div class="skel" style="min-height:120px"></div>'.repeat(4);
  let r; try{ r=await api("tft_meta"); }catch(e){ r={ok:false,msg:String(e)}; }
  if(!r.ok){ $("tftOut").innerHTML=`<p class="cmp-empty">${esc(r.msg)}</p>`; return; }
  if(!r.set){ const m=/TFTSet(\d+)/.exec((r.decks[0]||{}).teamCode||""); r.set=m?+m[1]:19; }
  S.tft=r; S.tftAt=Date.now(); renderTft();
}
function renderTft(){
  const r=S.tft; if(!r) return;
  if(S.tftMode==="duo"){ renderDoubles(); return; }
  $("tftTier").style.display=""; $("tftSort").style.display="";
  const tiers=["all",...new Set(r.decks.map(d=>(d.stat||{}).opTier).filter(Boolean))];
  $("tftTier").innerHTML=tiers.map(t=>`<button aria-pressed="${t===S.tftTier}" data-t="${t}">${t==="all"?"Todas":t}</button>`).join("");
  const when=r.meta.gameStatDateTime?new Date(r.meta.gameStatDateTime).toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"}):"";
  $("tftSub").textContent=`As composições mais fortes do meta (Set ${r.set}), pelo OP.GG${r.meta.gameStatCounts?`, em ${Number(r.meta.gameStatCounts).toLocaleString("pt-BR")} partidas`:""}${when?`. Atualizado em ${when}`:""}.`;
  const order={OP:0,S:1,A:2,B:3,C:4,D:5}, sort=$("tftSort").value;
  let decks=r.decks.filter(d=>S.tftTier==="all"||(d.stat||{}).opTier===S.tftTier);
  const st=d=>(d.stat||{}).deck||{};
  decks=[...decks].sort((a,b)=> sort==="place"? st(a).avgPlacement-st(b).avgPlacement : sort==="top4"? st(b).top4Rate-st(a).top4Rate : sort==="pick"? st(b).pickRate-st(a).pickRate : (order[(a.stat||{}).opTier]??9)-(order[(b.stat||{}).opTier]??9) || st(a).avgPlacement-st(b).avgPlacement);
  $("tftOut").innerHTML=decks.map(compHtml).join("") || `<p class="cmp-empty">Nenhuma comp nesse tier.</p>`;
}
function compHtml(d){
  const t=(d.stat||{}).opTier||"?", s=(d.stat||{}).deck||{}, name=(d.name&&(d.name.pt_BR||d.name.en_US))||"Comp";
  const badge=Object.fromEntries((d.badge||[]).map(b=>[b.key,b.value]));
  const diff=badge.difficulty!=null?["fácil","média","difícil"][Math.max(0,Math.min(2,badge.difficulty-1))]:null;
  const units=[...(d.units||[])].sort((a,b)=>(b.isCore-a.isCore)||((a.priority||9)-(b.priority||9)));
  const open=S.tftOpen[d.id];
  return `<div class="comp" data-comp="${esc(d.id)}"><div class="comp-top"><div class="tierb ${esc(t)}">${esc(t)}</div>
      <div><h3>${esc(name)}</h3><div class="badges">${diff?`<span class="badge">dificuldade ${diff}</span>`:""}${badge.reroll?`<span class="badge">reroll no nível ${badge.reroll}</span>`:""}${badge.honey?`<span class="badge">comp de mel</span>`:""}</div></div>
      <div class="cstats"><div><b>${s.avgPlacement!=null?String(s.avgPlacement).replace(".",","):"–"}</b><span>colocação média</span></div>
        <div><b>${pctT(s.top4Rate)}</b><span>top 4</span></div><div><b>${pctT(s.winRate)}</b><span>vitória</span></div><div><b>${pctT(s.pickRate)}</b><span>escolha</span></div></div></div>
    <div class="units">${units.map(u=>`<button class="unit${u.isCore?" core":""}" title="${esc(unitName(u.key))}${u.isCore?" (principal)":""}. Clique para ver os melhores itens" onclick="tftUnit('${esc(d.id)}','${esc(u.key)}')">
      <div class="pt">${unitImg(u.key)}${u.tier>1?`<span class="stars">${"★".repeat(u.tier)}</span>`:""}</div>
      <div class="nm">${esc(unitName(u.key))}</div><div class="its">${(u.items||[]).filter(Boolean).map(tftItem).join("")}</div></button>`).join("")}</div>
    <div class="traits">${(d.traits||[]).filter(t=>t.style>0).sort((a,b)=>b.style-a.style||b.numUnits-a.numUnits).map(traitChip).join("")}</div>
    <div class="comp-more"><button class="btn ${S.state&&S.state.tftDeck===d.id?"":"primary"}" onclick="useComp('${esc(d.id)}')">${S.state&&S.state.tftDeck===d.id?"Em uso: abrir janela":"Usar no jogo"}</button>
      <button class="btn" style="margin-left:8px" onclick="copyComp('${esc(d.id)}',this)" title="Copia o código do Planejador de Time para colar no TFT">Passar para o jogo</button>
      <button class="link" style="color:var(--gold);margin-left:12px" onclick="toggleComp('${esc(d.id)}')">${open?"Esconder posicionamento":"Ver posicionamento e itens"}</button></div>
    ${open?boardHtml(d):""}</div>`;
}
function boardHtml(d){
  const ph=S.tftPhase[d.id]||"final";
  const phases=[["early","Início"],["middle","Meio"],["final","Final"]].filter(([k])=>k==="final"||d[k]);
  const src= ph==="final" ? {units:(d.units||[]).map(u=>({characterId:u.key,cell:u.cell})), level:null} : d[ph];
  const cells={}; for(const u of src.units||[]) if(u.cell) cells[`${u.cell.x},${u.cell.y}`]=u.characterId;
  let rows=""; for(let y=4;y>=1;y--){ let row=""; for(let x=1;x<=7;x++){ const k=cells[`${x},${y}`]; row+=`<div class="hexc" title="${k?esc(unitName(k)):""}">${k?unitImg(k):""}</div>`; } rows+=`<div class="brow${y%2===0?" odd":""}">${row}</div>`; }
  return `<div class="seg" style="margin-top:12px">${phases.map(([k,l])=>`<button aria-pressed="${k===ph}" onclick="S.tftPhase['${esc(d.id)}']='${k}';redrawComp('${esc(d.id)}')">${l}${k!=="final"&&d[k]&&d[k].level?` (nível ${esc(d[k].level)})`:""}</button>`).join("")}</div>
    <div class="board-wrap"><div class="board">${rows}</div><div class="ubuilds" id="ub-${esc(d.id)}"><p class="rp-sub">Clique numa unidade para ver os melhores itens dela.</p></div></div>`;
}
// redesenha só o card de uma comp (sem refazer a lista inteira e recarregar todas as imagens)
function redrawComp(id){
  const d=S.tft&&S.tft.decks.find(x=>x.id===id), el=document.querySelector(`#tftOut .comp[data-comp="${CSS.escape(id)}"]`);
  if(!d||!el){ renderTft(); return; }
  const t=document.createElement("template"); t.innerHTML=compHtml(d).trim(); el.replaceWith(t.content.firstChild);
}
async function useComp(id){ await api("tft_select", id); await api("open_tft_overlay"); const old=S.state&&S.state.tftDeck; if(S.state) S.state.tftDeck=id; if(old) redrawComp(old); redrawComp(id); toast("Comp escolhida. A janela de TFT fica por cima do jogo."); }
function toggleComp(id){ S.tftOpen[id]=!S.tftOpen[id]; redrawComp(id); }
async function tftUnit(deckId, key){
  if(!S.tftOpen[deckId]){ S.tftOpen[deckId]=true; redrawComp(deckId); }
  const box=$("ub-"+deckId); if(!box) return;
  box.innerHTML=`<p class="rp-sub"><span class="spin"></span>Buscando itens de ${esc(unitName(key))}…</p>`;
  let r; try{ r=await api("tft_unit_items", key); }catch(e){ r={ok:false,msg:String(e)}; }
  const b2=$("ub-"+deckId); if(!b2) return;
  if(!r.ok||!r.builds.length){ b2.innerHTML=`<p class="rp-sub">${esc(r.msg||"Sem dados de itens para essa unidade.")}</p>`; return; }
  b2.innerHTML=`<h4 style="margin:0 0 8px;font:600 15px var(--display)">Melhores itens para ${esc(unitName(key))}</h4><div class="mini-list">${r.builds.map(b=>`<div class="ml"><div class="units" style="margin:0;gap:2px">${(b.itemNames||[]).map(i=>`<span class="unit" style="width:auto"><span class="its" style="min-height:26px">${tftItem(i).replace('loading="lazy"','style="width:26px;height:26px;border-radius:4px"')}</span></span>`).join("")}</div>
    <span>colocação ${String(b.avgPlacement).replace(".",",")}, top 4 ${pctT(b.top4Rate)}, em ${Number(b.itemCount).toLocaleString("pt-BR")}</span></div>`).join("")}</div>`;
}
$("tftTier").addEventListener("click", e=>{ const b=e.target.closest("button"); if(!b) return; S.tftTier=b.dataset.t; renderTft(); });
$("tftSort").addEventListener("change", renderTft);
$("tftReload").addEventListener("click", ()=>loadTft(true));
$("tftOverlay").addEventListener("click", ()=>api("open_tft_overlay"));



/* ---------- TFT: explorar e montar comps ---------- */
S.tset=null; S.tftTab="meta"; S.tExp={q:"",traits:[],src:"all"}; S.tb={id:null,name:"",units:[],augments:[]}; S.tbSel=null; S.tbPick="units"; S.tbF={q:"",cost:0,trait:""}; S.taug=null; S.tSaved=null;
const tsUnit = k => S.tset && S.tset._u ? S.tset._u[k] : null;
function tsTrait(k){ return S.tset && S.tset._t ? S.tset._t[k] : null; }
const tsName = k => { const u=tsUnit(k); return u&&u.name&&u.name!==k ? u.name : unitName(k); };
function tsTraitName(k){ const t=tsTrait(k); return t&&t.name&&t.name!==k?t.name:human(tftCore(k)); }
const STYLE_W={1:1,2:2.2,3:3.6,4:5};
function emblemTrait(item){
  const nm=String((S.tft&&S.tft.items&&S.tft.items[item])||""); const m=/Emblema d[aeo]s? (.+)/i.exec(nm); if(!m||!S.tset) return null;
  const want=norm(m[1]); const t=S.tset.traits.find(t=>norm(t.name)===want); return t?t.key:null;
}
function activeTraits(keys, itemsByKey){
  const cnt={}, seen=new Set();
  for(const k of keys){ if(seen.has(k)) continue; seen.add(k); const u=tsUnit(k); if(!u) continue;
    const has=new Set(u.traits); for(const t of u.traits) cnt[t]=(cnt[t]||0)+1;
    for(const it of (itemsByKey&&itemsByKey[k])||[]){ const et=emblemTrait(it); if(et&&!has.has(et)){ has.add(et); cnt[et]=(cnt[et]||0)+1; } } }
  return Object.entries(cnt).map(([key,n])=>{ const t=tsTrait(key)||{breaks:[]}; let style=0, next=null;
      for(const b of t.breaks){ if(n>=b.min) style=b.style; else if(next==null) next=b.min; }
      if(t.breaks.length===1&&t.breaks[0].min===1) style=Math.max(style,3);
      return {key,numUnits:n,style,next}; })
    .sort((a,b)=>b.style-a.style||b.numUnits-a.numUnits);
}
function compScore(keys){ return activeTraits(keys).reduce((s,t)=>s+(STYLE_W[t.style]||0)+(t.style===0&&t.next&&t.next-t.numUnits===1?0.3:0),0); }
function growComp(seed, size){
  const team=[...new Set(seed)]; const pool=S.tset.units.filter(u=>u.traits.length);
  while(team.length<size){ let best=null,bs=-1e9; const base=compScore(team);
    for(const u of pool){ if(team.includes(u.key)) continue; const sc=compScore([...team,u.key])-base+u.cost*0.18; if(sc>bs){bs=sc;best=u.key;} }
    if(!best) break; team.push(best); }
  return team;
}
function genComps(){
  if(!S.tset) return [];
  if(S.tset._gen) return S.tset._gen;
  const out=[], sig=new Set();
  const push=(name,keys,origin,extra={})=>{ const k=[...keys].sort().join(","); if(sig.has(k)) return; sig.add(k); out.push({name,keys,origin,...extra}); };
  const arch=S.tset.archived?S.tset.comps||{}:null;
  for(const r of (arch&&arch.ranked_matches&&arch.ranked_matches.rows)||[]){
    const keys=r.units.map(u=>u.key), nm=r.traits.slice(0,2).map(t=>tsTraitName(t.key)).join(" + ")||"Comp";
    push(nm, keys, "opgg", {items:Object.fromEntries(r.units.map(u=>[u.key,u.items||[]])), stat:{avgPlacement:r.avgPlacement, top4Rate:r.topRate, games:r.games}});
  }
  for(const d of arch?((arch.ranked||{}).decks||[]):((S.tft&&S.tft.decks)||[])){
    const nm=(d.name&&(d.name.pt_BR||d.name.en_US))||"Comp", keys=(d.units||[]).map(u=>u.key);
    push(nm,keys,"opgg",{deck:d, items:Object.fromEntries((d.units||[]).map(u=>[u.key,(u.items||[]).filter(Boolean)]))});
    for(const [ph,l] of [["early","início"],["middle","meio"]]) if(d[ph]&&(d[ph].units||[]).length) push(`${nm} (${l} de jogo, nível ${d[ph].level||"?"})`, d[ph].units.map(u=>u.characterId), "fase", {parent:nm});
    if(keys.length<10) push(`${nm} (nível 10)`, growComp(keys,10), "app", {parent:nm});
  }
  for(const t of S.tset.traits){
    const mem=S.tset.units.filter(u=>u.traits.includes(t.key)).sort((a,b)=>b.cost-a.cost);
    const brks=t.breaks.map(b=>b.min).filter(m=>m>=2&&m<=mem.length&&m<=8);
    if(!brks.length) continue;
    const picks=[...new Set([brks[0], brks[brks.length-1], brks.length>2?brks[1]:null].filter(Boolean))];
    for(const k of picks){ for(const lv of k>=6?[9]:[8,9]){
      const seed=mem.slice(0,k).map(u=>u.key), keys=growComp(seed,lv), carry=tsName(seed[0]);
      push(`${tsTraitName(t.key)} ${k} com ${carry} (nível ${lv})`, keys, "app", {main:t.key}); } }
  }
  S.tset._gen=out; return out;
}
async function ensureTset(){
  if(S.tset && !S.tset.loading) return S.tset;
  if(S.tftSetSel){ const a=await api("tft_archive_set", S.tftSetSel); if(!a.ok){ S.tset={err:a.msg}; return S.tset; }
    a._u=Object.fromEntries(a.units.map(u=>[u.key,u])); a._t=Object.fromEntries(a.traits.map(t=>[t.key,t])); S.tset=a; return a; }
  if(!S.tft) { let r; try{ r=await api("tft_meta"); }catch(e){ r={ok:false}; } if(r.ok){ S.tft=r; } }
  const r=await api("tft_set"); if(!r.ok){ S.tset={err:r.msg}; return S.tset; }
  if(r.loading){ S.tset={loading:true}; setTimeout(()=>{ if(S.view==="tft"&&S.tftTab!=="meta"){ S.tset=null; ensureTset().then(renderTftTab); } },2500); return S.tset; }
  r._u=Object.fromEntries(r.units.map(u=>[u.key,u])); r._t=Object.fromEntries(r.traits.map(t=>[t.key,t])); S.tset=r; return r;
}
async function setTftTab(tab){
  S.tftTab=tab;
  for(const b of $("tftTabs").querySelectorAll("button")) b.setAttribute("aria-selected", String(b.dataset.tab===tab));
  $("tftMetaPane").hidden=tab!=="meta"; $("tftExplore").hidden=tab!=="explore"; $("tftBuild").hidden=tab!=="build";
  if(tab==="meta") return;
  const box=tab==="explore"?$("tftExplore"):$("tftBuild");
  if(!S.tset||S.tset.loading) box.innerHTML=`<p class="note"><span class="spin"></span>Carregando unidades e traits do set…</p>`;
  await ensureTset(); renderTftTab();
}
function renderTftTab(){ if(S.tftTab==="explore") renderExplore(); else if(S.tftTab==="build") renderBuilder(); setPicker(); }
// seletor de set (atual ou antigos do arquivo do projeto), em cima de Explorar e Montar comp
async function setPicker(){
  const box=S.tftTab==="explore"?$("tftExplore"):S.tftTab==="build"?$("tftBuild"):null; if(!box) return;
  if(!S.tftSets){ const r=await api("tft_archive_sets"); S.tftSets=r.ok?r:{sets:[]}; }
  if(box.querySelector(".set-pick")) return;
  const opts=S.tftSets.sets.filter(x=>String(x.set)!==String(S.tftSets.current));
  const el=document.createElement("div"); el.className="set-pick";
  el.innerHTML=`<label for="tftSetSel">Set</label><select class="inp" id="tftSetSel"><option value="">Atual${S.tft&&S.tft.set?` (Set ${S.tft.set})`:""}</option>${opts.map(x=>`<option value="${esc(x.set)}" ${String(S.tftSetSel)===String(x.set)?"selected":""}>Set ${esc(x.set)}${x.name?` · ${esc(x.name)}`:""}${x.comps?"":" (só unidades)"}</option>`).join("")}</select>
    ${S.tftSetSel?`<span class="rp-sub">Set antigo: as comps vêm do que o projeto guardou enquanto o set estava no ar, mais as montadas pelo app a partir dos traits.</span>`:opts.length?"":`<span class="rp-sub">Os sets antigos aparecem aqui assim que o arquivo do projeto for publicado.</span>`}`;
  box.prepend(el);
  el.querySelector("select").addEventListener("change",async e=>{ S.tftSetSel=e.target.value||null; S.tset=null; S.tExp.traits=[]; S.tb={id:null,name:"",units:[],augments:[]}; S.tbSel=null;
    box.innerHTML=`<p class="note"><span class="spin"></span>Carregando o set…</p>`; await ensureTset(); renderTftTab(); });
}
/* ---------- TFT: Duplas ---------- */
async function renderDoubles(){
  $("tftTier").style.display="none"; $("tftSort").style.display="none";
  const out=$("tftOut");
  if(!S.tset) await ensureTset();  // nomes dos traits e unidades em português
  if(!S.tduo){ out.innerHTML=`<p class="note"><span class="spin"></span>Carregando as comps de Duplas…</p>`; const r=await api("tft_doubles"); S.tduo=r.ok?r:{rows:[],msg:r.msg}; if(S.tftMode!=="duo") return; }
  const r=S.tduo;
  $("tftSub").textContent=`Comps do modo Duplas${r.set?` (Set ${r.set})`:""}, somadas das partidas das últimas semanas que o projeto acompanha.${r.updated?` Atualizado em ${new Date(r.updated*1000).toLocaleString("pt-BR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"})}.`:""}`;
  if(!r.rows.length){ out.innerHTML=`<p class="cmp-empty">${r.pending?"As comps de Duplas ainda estão sendo coletadas. Elas aparecem aqui assim que o projeto publicar o primeiro resultado (a coleta roda a cada 6 horas).":"Ainda não há partidas de Duplas suficientes neste set."}</p>`; return; }
  out.innerHTML=r.rows.map(c=>{
    const name=c.traits.slice(0,2).map(t=>tsTraitName(t.key)).join(" + ")||"Comp";
    return `<div class="comp"><div class="comp-top"><div class="tierb ${c.avgPlacement<=2?"S":c.avgPlacement<=2.4?"A":"B"}">${c.avgPlacement<=2?"S":c.avgPlacement<=2.4?"A":"B"}</div>
      <div><h3>${esc(name)}</h3><div class="badges"><span class="badge">Duplas</span></div></div>
      <div class="cstats"><div><b>${String(c.avgPlacement).replace(".",",")}</b><span>colocação média da dupla</span></div><div><b>${pctT(c.topRate)}</b><span>top 2</span></div><div><b>${c.games}</b><span>partidas</span></div></div></div>
      <div class="units">${c.units.map(u=>`<div class="unit" title="${esc(tsName(u.key))}"><div class="pt">${unitImg(u.key)}</div><div class="nm">${esc(tsName(u.key))}</div><div class="its">${(u.items||[]).map(tftItem).join("")}</div></div>`).join("")}</div>
      <div class="traits">${c.traits.filter(t=>t.style>0).map(traitChip).join("")}</div>
      <div class="comp-more"><button class="btn" onclick="copyKeys(${esc(JSON.stringify(c.units.map(u=>u.key)))},this)" title="Copia o código do Planejador de Time">Passar para o jogo</button></div></div>`; }).join("");
}
$("tftMode").addEventListener("click",e=>{ const b=e.target.closest("button"); if(!b) return; S.tftMode=b.dataset.m; for(const x of $("tftMode").children) x.setAttribute("aria-pressed",String(x===b)); renderTft(); });
function tsetNote(){
  if(!S.tset) return ""; if(S.tset.err) return `<p class="cmp-empty">${esc(S.tset.err)}</p>`;
  if(S.tset.loading) return `<p class="note"><span class="spin"></span>Carregando unidades e traits do set…</p>`;
  return S.tset.source==="estimado"?`<p class="note-box">Os traits de cada unidade foram deduzidos das comps do OP.GG e podem ter erros. Abra o cliente do LoL e volte aqui para carregar os dados oficiais do set.</p>`:"";
}
function miniComp(c, i){
  const items=c.items||{}, tr=activeTraits(c.keys, items).filter(t=>t.style>0);
  const s=c.deck&&c.deck.stat?(c.deck.stat.deck||{}):(c.stat||null), tier=c.deck&&c.deck.stat?c.deck.stat.opTier:null;
  const badge=c.origin==="opgg"?`<span class="badge b-og">OP.GG${tier?` · tier ${esc(tier)}`:""}</span>`:c.origin==="fase"?`<span class="badge">fase da comp do OP.GG</span>`:`<span class="badge b-app">montada pelo app</span>`;
  const keys=[...c.keys].sort((a,b)=>((tsUnit(a)||{}).cost||0)-((tsUnit(b)||{}).cost||0));
  return `<div class="tcomp"><div class="tc-top"><h3>${esc(c.name)}</h3>${badge}${s&&s.avgPlacement!=null?`<span class="tc-stat">colocação média ${String(s.avgPlacement).replace(".",",")} · top 4 ${pctT(s.top4Rate)}</span>`:""}</div>
    <div class="tc-units">${keys.map(k=>{ const u=tsUnit(k); return `<span class="tu c${(u||{}).cost||0}" title="${esc(tsName(k))}">${unitImg(k)}<small>${esc(tsName(k))}</small>${(items[k]||[]).length?`<span class="tu-it">${items[k].map(tftItem).join("")}</span>`:""}</span>`; }).join("")}</div>
    <div class="traits">${tr.map(traitChip).join("")}</div>
    <div class="tc-act"><button class="btn primary" data-exp-open="${i}">Abrir no montador</button>${S.tset&&S.tset.archived?"":`<button class="btn" data-exp-code="${i}">Passar para o jogo</button>`}</div></div>`;
}
function expFiltered(){
  const all=genComps(), f=S.tExp, q=norm(f.q);
  const list=all.filter(c=>{ if(f.src==="opgg"&&c.origin==="app") return false; if(f.src==="app"&&c.origin!=="app") return false;
    if(f.traits.length){ const act=new Set(activeTraits(c.keys,c.items).filter(t=>t.style>0).map(t=>t.key)); if(!f.traits.every(t=>act.has(t))) return false; }
    if(q){ const hay=c._hay||(c._hay=norm(c.name+" "+c.keys.map(tsName).join(" ")+" "+activeTraits(c.keys).map(t=>tsTraitName(t.key)).join(" "))); if(!q.split(/\s+/).every(w=>hay.includes(w))) return false; }
    return true; });
  return {all,list};
}
// só a lista e a contagem (a barra de busca e os traits ficam como estão)
function renderExpList(){
  const {all,list}=expFiltered(), f=S.tExp; S.tExpList=list;
  $("expCount").textContent=`${list.length} de ${all.length} comps${f.traits.length?` com ${f.traits.map(tsTraitName).join(" + ")} ativo`:""}. As montadas pelo app combinam as unidades para ativar o máximo de traits e não têm estatísticas.`;
  $("expList").innerHTML=list.slice(0,60).map((c,i)=>miniComp(c,i)).join("")||`<p class="cmp-empty">Nenhuma comp com esse filtro. Tente tirar um trait ou monte a sua na aba Montar comp.</p>`;
}
function renderExplore(){
  const box=$("tftExplore"); if(!S.tset||S.tset.loading||S.tset.err){ box.innerHTML=tsetNote(); return; }
  const f=S.tExp;
  const traits=S.tset.traits.filter(t=>t.breaks.some(b=>b.min>=2)).sort((a,b)=>tsTraitName(a.key).localeCompare(tsTraitName(b.key)));
  box.innerHTML=`${tsetNote()}<div class="exp-bar"><input class="inp" id="expQ" type="search" placeholder="Procure por unidade, trait ou nome da comp" value="${esc(f.q)}" aria-label="Procurar comps">
      <div class="seg" id="expSrc">${[["all","Todas"],["opgg","Do OP.GG"],["app","Montadas pelo app"]].map(([k,l])=>`<button aria-pressed="${f.src===k}" data-src="${esc(k)}">${l}</button>`).join("")}</div></div>
    <div class="exp-traits" id="expTraits" aria-label="Filtrar por trait">${traits.map(t=>{ const nm=tsTraitName(t.key), on=f.traits.includes(t.key); return `<button class="xt${on?" on":""}" aria-pressed="${on}" data-tr="${esc(t.key)}" title="${esc(nm)}${t.breaks&&t.breaks.length?": ativa com "+t.breaks.map(b=>b.min).join(" / "):""}"><span class="xt-hex"><img src="${esc(S.tset.archived&&t.icon?t.icon:`${TFTIMG()}/tft-trait/${kebab(tftCore(t.key))}.svg`)}" alt="" onerror="this.parentNode.textContent='${esc(nm.slice(0,1))}'"></span><span class="xt-n">${esc(nm)}</span>${t.breaks&&t.breaks.length?`<span class="xt-b">${t.breaks.map(b=>b.min).join("·")}</span>`:""}</button>`; }).join("")}</div>
    <p class="rp-sub" id="expCount"></p><div id="expList"></div>`;
  renderExpList();
  const qi=$("expQ"); qi.addEventListener("input",()=>{ clearTimeout(qi._t); qi._t=setTimeout(()=>{ S.tExp.q=qi.value; renderExpList(); },200); });
}
$("tftExplore").addEventListener("click", async e=>{
  const b=e.target.closest("button"); if(!b) return;
  if(b.dataset.src){ S.tExp.src=b.dataset.src; for(const x of $("expSrc").children) x.setAttribute("aria-pressed", String(x===b)); renderExpList(); }
  else if(b.dataset.tr){ const t=b.dataset.tr, a=S.tExp.traits, on=!a.includes(t); S.tExp.traits=on?[...a,t]:a.filter(x=>x!==t); b.classList.toggle("on",on); b.setAttribute("aria-pressed",String(on)); renderExpList(); }
  else if(b.dataset.expOpen){ const c=S.tExpList[+b.dataset.expOpen]; S.tb={id:null,name:c.name.slice(0,60),units:c.keys.slice(0,10).map(k=>({key:k,stars:1,items:((c.items||{})[k]||[]).slice(0,3)})),augments:[]}; S.tbSel=null; setTftTab("build"); }
  else if(b.dataset.expCode){ const c=S.tExpList[+b.dataset.expCode]; copyKeys(c.keys,b); }
});
async function copyKeys(keys, btn){
  const r=await api("tft_custom_code", keys);
  if(r.ok){ const t=btn.textContent; btn.textContent="Código copiado!"; setTimeout(()=>btn.textContent=t,2500);
    toast(`Código copiado${r.missing?` (${r.missing} unidade(s) ficaram de fora)`:""}. No TFT, abra o Planejador de Time, clique em Importar e cole com Ctrl+V.`); }
  else toast(r.msg||"Não consegui copiar o código.");
}
/* montador */
function tbCap(){ return 10+(S.tb.bonus||0); }
function tbItems(){ return Object.fromEntries(S.tb.units.map(u=>[u.key,u.items])); }
function renderBuilder(){
  const box=$("tftBuild"); if(!S.tset||S.tset.loading||S.tset.err){ box.innerHTML=tsetNote(); return; }
  if(!S.tSaved){ api("tft_saved").then(r=>{ S.tSaved=r||[]; if(S.tftTab==="build") renderBuilder(); }); S.tSaved=[]; }
  const tb=S.tb, tr=activeTraits(tb.units.map(u=>u.key), tbItems());
  const cost=tb.units.reduce((s,u)=>s+((tsUnit(u.key)||{}).cost||0)*(u.stars===2?3:u.stars===3?9:1),0);
  const cap=tbCap(), nslots=Math.min(cap, Math.max(10, tb.units.length+(tb.units.length<cap?1:0)));
  const slots=[...tb.units, ...Array(Math.max(0,nslots-tb.units.length)).fill(null)].map((u,i)=>{
    if(!u) return `<div class="tb-slot empty" aria-hidden="true"></div>`;
    const x=tsUnit(u.key)||{};
    return `<div class="tb-slot c${x.cost||0}${S.tbSel===i?" sel":""}">
      <button class="tb-u" data-sel="${i}" title="Escolher itens de ${esc(tsName(u.key))}">${unitImg(u.key)}</button>
      <button class="tb-star" data-star="${i}" title="Trocar estrelas">${"★".repeat(u.stars)}</button>
      <button class="tb-rm" data-rm="${i}" aria-label="Tirar ${esc(tsName(u.key))}">×</button>
      <small>${esc(tsName(u.key))}</small>
      <div class="tb-its">${[0,1,2].map(j=>u.items[j]?`<button data-rmit="${i}:${j}" title="Tirar ${esc((S.tft.items||{})[u.items[j]]||"")}">${tftItem(u.items[j])}</button>`:`<button class="ei" data-sel="${i}" aria-label="Adicionar item"></button>`).join("")}</div></div>`; }).join("");
  const augs=(S.taug||[]), augBy=Object.fromEntries(augs.map(a=>[a.key,a]));
  box.innerHTML=`${tsetNote()}<div class="tb-wrap"><div class="tb-left">
      <div class="tb-head"><input class="inp" id="tbName" placeholder="Nome da comp" value="${esc(tb.name)}" maxlength="60" aria-label="Nome da comp"><span class="rp-sub">${tb.units.length}/${cap} unidades · ${cost} de ouro</span></div>
      <div class="tb-bonus"><span>Vagas extras no time</span><div class="seg">${[0,1,2,3,4,5,6,7,8].map(n=>`<button aria-pressed="${(tb.bonus||0)===n}" data-bonus="${n}">${n?"+"+n:"0"}</button>`).join("")}</div>
        <small class="rp-sub">Nível 10 dá 10 vagas. Aprimoramentos que aumentam o time dão +1 ou +2, e cada item do Tático dá +1 (até 3).${tb.units.length>10?" O código do Planejador de Time só leva as 10 primeiras unidades.":""}</small></div>
      <div class="tb-team">${slots}</div>
      <h4>Traits ativos</h4><div class="traits">${tr.map(traitChip).join("")||`<span class="rp-sub">Adicione unidades para ver os traits.</span>`}</div>
      ${tr.filter(t=>t.next).length?`<p class="rp-sub">Perto do próximo nível: ${tr.filter(t=>t.next&&t.next-t.numUnits<=2).map(t=>`${esc(tsTraitName(t.key))} (falta${t.next-t.numUnits>1?"m":""} ${t.next-t.numUnits})`).join(", ")||"nenhum"}.</p>`:""}
      <h4>Aprimoramentos</h4><div class="tb-augs">${[0,1,2].map(j=>{ const a=augBy[tb.augments[j]]; return tb.augments[j]?`<button class="tb-aug" data-rmaug="${j}" title="Tirar">${a&&a.img?`<img src="${esc(a.img)}" alt="">`:""}<span><b>${esc(a?a.name:tb.augments[j])}</b><small>${esc(a?a.desc:"")}</small></span></button>`:`<button class="tb-aug empty" data-pick="augs">Escolher aprimoramento ${j+1}</button>`; }).join("")}</div>
      <div class="tb-act"><button class="btn primary" id="tbSave">Salvar comp</button>${S.tset.archived?"":`<button class="btn" id="tbCode">Passar para o jogo</button><button class="btn" id="tbUse">Usar no jogo</button>`}<button class="btn" id="tbFill" title="Completa as vagas com as unidades que mais ativam traits">Completar automaticamente</button><button class="link" id="tbClear">Limpar</button></div>
      ${S.tSaved.length?`<h4>Comps salvas</h4><div class="tb-saved">${S.tSaved.map(c=>`<div class="tbs"><button class="link" data-load="${esc(c.id)}">${esc(c.name)}</button><span class="tbs-u">${c.units.slice(0,10).map(u=>unitImg(u.key)).join("")}</span><button class="tb-rm" data-del="${esc(c.id)}" aria-label="Apagar ${esc(c.name)}">×</button></div>`).join("")}</div>`:""}
    </div><div class="tb-right"><div class="seg" id="tbPickTabs">${[["units","Unidades"],["items","Itens"],["augs","Aprimoramentos"]].map(([k,l])=>`<button aria-pressed="${S.tbPick===k}" data-pick="${k}">${l}</button>`).join("")}</div><div id="tbPicker">${pickerHtml()}</div></div></div>`;
  const nm=$("tbName"); nm.addEventListener("input",()=>{ S.tb.name=nm.value; });
  const pq=$("tbPq"); if(pq) pq.addEventListener("input",()=>{ clearTimeout(pq._t); pq._t=setTimeout(()=>{ S.tbF.q=pq.value; $("tbPicker").innerHTML=pickerHtml(); bindPq(); },200); });
}
function bindPq(){ const pq=$("tbPq"); if(!pq) return; pq.focus(); pq.setSelectionRange(pq.value.length,pq.value.length); pq.addEventListener("input",()=>{ clearTimeout(pq._t); pq._t=setTimeout(()=>{ S.tbF.q=pq.value; $("tbPicker").innerHTML=pickerHtml(); bindPq(); },200); }); }
function pickerHtml(){
  const f=S.tbF, q=norm(f.q);
  if(S.tbPick==="units"){
    const traits=[...S.tset.traits].sort((a,b)=>tsTraitName(a.key).localeCompare(tsTraitName(b.key)));
    const us=S.tset.units.filter(u=>(!f.cost||u.cost===f.cost)&&(!f.trait||u.traits.includes(f.trait))&&(!q||norm(tsName(u.key)+" "+u.traits.map(tsTraitName).join(" ")).includes(q)))
      .sort((a,b)=>a.cost-b.cost||tsName(a.key).localeCompare(tsName(b.key)));
    const inTeam=new Set(S.tb.units.map(u=>u.key));
    return `<div class="tbp-bar"><input class="inp" id="tbPq" type="search" placeholder="Unidade ou trait" value="${esc(f.q)}" aria-label="Procurar unidade">
      <div class="seg">${[0,1,2,3,4,5].map(c=>`<button aria-pressed="${f.cost===c}" data-cost="${c}">${c?`${c} ouro`:"Todos"}</button>`).join("")}</div>
      <select class="inp" id="tbTrait" aria-label="Filtrar por trait"><option value="">Todos os traits</option>${traits.map(t=>`<option value="${esc(t.key)}"${f.trait===t.key?" selected":""}>${esc(tsTraitName(t.key))}</option>`).join("")}</select></div>
      <div class="tbp-grid">${us.map(u=>`<button class="tbp-u c${u.cost}${inTeam.has(u.key)?" in":""}" data-add="${esc(u.key)}" title="${esc(tsName(u.key))}: ${esc(u.traits.map(tsTraitName).join(", "))}">${unitImg(u.key)}<b>${esc(tsName(u.key))}</b><small>${esc(u.traits.map(tsTraitName).join(" · "))}</small></button>`).join("")||`<p class="rp-sub">Nenhuma unidade com esse filtro.</p>`}</div>`;
  }
  if(S.tbPick==="items"){
    const sel=S.tbSel!=null?S.tb.units[S.tbSel]:null;
    if(!sel) return `<p class="rp-sub">Clique numa unidade do time para escolher os itens dela.</p>`;
    if(!S.tit){ api("tft_item_library").then(r=>{ if(r.ok){ S.tit=r; if(S.tft&&S.tft.items) for(const i of r.items) S.tft.items[i.key]=S.tft.items[i.key]||i.name; } else S.tit={items:[]}; if(S.tbPick==="items"&&$("tbPicker")){ $("tbPicker").innerHTML=pickerHtml(); bindPq(); } });
      return `<p class="rp-sub"><span class="spin"></span>Carregando os itens do TFT…</p>`; }
    const cats=TFT_CATS.filter(([k])=>k!=="component"), catOf=i=>TFT_CATS.some(([k])=>k===i.cat)?i.cat:"outros";
    const fc=f.icat||"core";
    const ids=S.tit.items.filter(i=>i.cat!=="component"&&(fc==="all"||catOf(i)===fc)&&(!q||norm(i.name+" "+i.desc).includes(q))).sort((a,b)=>a.name.localeCompare(b.name));
    const byName=Object.fromEntries(S.tit.items.filter(i=>i.cat==="component").map(i=>[i.name,i.key]));
    const plain=t=>String(t||"").replace(/<br\s*\/?>/g," ").replace(/<[^>]+>/g,"");
    return `<div class="tbp-bar"><b>Itens para ${esc(tsName(sel.key))}</b> <button class="btn" data-suggest="${esc(sel.key)}">Ver os mais usados nela</button><input class="inp" id="tbPq" type="search" placeholder="Procurar item ou efeito" value="${esc(f.q)}" aria-label="Procurar item"></div>
      <div class="seg tbp-cats">${[["all","Todos"],...cats].map(([k,l])=>`<button aria-pressed="${fc===k}" data-icat="${k}">${l}</button>`).join("")}</div>
      <div id="tbSug"></div>
      <div class="tbp-items">${ids.map(i=>`<button class="tbp-i" data-item="${esc(i.key)}" title="${esc(i.name+": "+plain(i.desc))}">${tftItem(i.key)}<span>${esc(i.name)}</span><small>${i.comp.map(c=>byName[c]?tftItem(byName[c]):"").join("")}</small></button>`).join("")||`<p class="rp-sub">Nada encontrado.</p>`}</div>`;
  }
  if(!S.taug){ api("tft_augment_list").then(r=>{ S.taug=r.ok?r.augments:[]; if(S.tbPick==="augs") $("tbPicker").innerHTML=pickerHtml(), bindPq(); }); return `<p class="rp-sub"><span class="spin"></span>Carregando aprimoramentos…</p>`; }
  const tiers=["Prata","Ouro","Prismático"];
  const list=S.taug.filter(a=>(!f.tier||a.tier===f.tier)&&(!q||norm(a.name+" "+a.desc).includes(q)));
  return `<div class="tbp-bar"><input class="inp" id="tbPq" type="search" placeholder="Procurar aprimoramento (nome ou efeito)" value="${esc(f.q)}" aria-label="Procurar aprimoramento">
      <div class="seg">${["",...tiers].map(t=>`<button aria-pressed="${(f.tier||"")===t}" data-atier="${t}">${t||"Todos"}</button>`).join("")}</div></div>
    <p class="rp-sub">Só o que cada aprimoramento faz, sem taxas de vitória.</p>
    <div class="tbp-augs">${list.slice(0,120).map(a=>`<button class="tbp-a${S.tb.augments.includes(a.key)?" in":""}" data-aug="${esc(a.key)}">${a.img?`<img src="${esc(a.img)}" alt="" loading="lazy">`:""}<span><b>${esc(a.name)}</b> <em>${esc(a.tier)}</em><small>${esc(a.desc)}</small></span></button>`).join("")||`<p class="rp-sub">Nada encontrado.</p>`}</div>`;
}
$("tftBuild").addEventListener("change", e=>{ if(e.target.id==="tbTrait"){ S.tbF.trait=e.target.value; $("tbPicker").innerHTML=pickerHtml(); } });
$("tftBuild").addEventListener("click", async e=>{
  const b=e.target.closest("button"); if(!b) return; const d=b.dataset, tb=S.tb;
  if(d.pick){ S.tbPick=d.pick; S.tbF.q=""; renderBuilder(); return; }
  if(d.cost!=null){ S.tbF.cost=+d.cost; $("tbPicker").innerHTML=pickerHtml(); return; }
  if(d.atier!=null){ S.tbF.tier=d.atier; $("tbPicker").innerHTML=pickerHtml(); return; }
  if(d.icat){ S.tbF.icat=d.icat; $("tbPicker").innerHTML=pickerHtml(); return; }
  if(d.add){ const i=tb.units.findIndex(u=>u.key===d.add); if(i>=0) tb.units.splice(i,1); else if(tb.units.length<tbCap()) tb.units.push({key:d.add,stars:1,items:[]}); else { toast(`O time já tem ${tbCap()} unidades. Aumente as vagas extras se tiver aprimoramento ou item do Tático.`); return; } renderBuilder(); return; }
  if(d.bonus!=null){ tb.bonus=+d.bonus; if(tb.units.length>tbCap()) tb.units=tb.units.slice(0,tbCap()); renderBuilder(); return; }
  if(d.rm!=null){ tb.units.splice(+d.rm,1); S.tbSel=null; renderBuilder(); return; }
  if(d.star!=null){ const u=tb.units[+d.star]; u.stars=u.stars%3+1; renderBuilder(); return; }
  if(d.sel!=null){ S.tbSel=+d.sel; S.tbPick="items"; S.tbF.q=""; renderBuilder(); return; }
  if(d.rmit){ const [i,j]=d.rmit.split(":").map(Number); tb.units[i].items.splice(j,1); renderBuilder(); return; }
  if(d.item){ const u=tb.units[S.tbSel]; if(!u) return; if(u.items.length>=3){ toast("Cada unidade leva até 3 itens."); return; } u.items.push(d.item); renderBuilder(); return; }
  if(d.apply){ const u=tb.units[S.tbSel]; if(u){ u.items=JSON.parse(d.apply).slice(0,3); renderBuilder(); } return; }
  if(d.suggest){ const box=$("tbSug"); box.innerHTML=`<p class="rp-sub"><span class="spin"></span>Buscando no OP.GG…</p>`;
    let r; try{ r=await api("tft_unit_items", d.suggest); }catch(err){ r={ok:false}; }
    if(!$("tbSug")) return;
    $("tbSug").innerHTML=r.ok&&r.builds.length?`<div class="tb-sug">${r.builds.map(x=>`<button class="tbp-i" data-apply='${esc(JSON.stringify(x.itemNames||[]))}' title="Usar estes itens">${(x.itemNames||[]).map(tftItem).join("")}<small>colocação ${String(x.avgPlacement).replace(".",",")}</small></button>`).join("")}</div>`:`<p class="rp-sub">${esc(r.msg||"Sem dados para essa unidade.")}</p>`; return; }
  if(d.aug){ const i=tb.augments.indexOf(d.aug); if(i>=0) tb.augments.splice(i,1); else if(tb.augments.length<3) tb.augments.push(d.aug); else { toast("Escolha até 3 aprimoramentos."); return; } renderBuilder(); return; }
  if(d.rmaug!=null){ tb.augments.splice(+d.rmaug,1); renderBuilder(); return; }
  if(d.load){ const c=S.tSaved.find(x=>x.id===d.load); if(c){ S.tb=JSON.parse(JSON.stringify({id:c.id,name:c.name,units:c.units,augments:c.augments||[],bonus:c.bonus||Math.max(0,(c.units||[]).length-10)})); S.tbSel=null; renderBuilder(); } return; }
  if(d.del){ await api("tft_delete_comp", d.del); S.tSaved=S.tSaved.filter(x=>x.id!==d.del); renderBuilder(); return; }
  if(b.id==="tbFill"){ const keys=growComp(tb.units.map(u=>u.key), Math.max(8, tb.units.length)); for(const k of keys) if(!tb.units.some(u=>u.key===k)) tb.units.push({key:k,stars:1,items:[]}); renderBuilder(); return; }
  if(b.id==="tbClear"){ S.tb={id:null,name:"",units:[],augments:[]}; S.tbSel=null; renderBuilder(); return; }
  if(!tb.units.length&&["tbSave","tbCode","tbUse"].includes(b.id)){ toast("Adicione unidades primeiro."); return; }
  if(b.id==="tbSave"){ const r=await api("tft_save_comp", {...tb, name:tb.name||"Minha comp", set:S.tset.set}); if(r){ tb.id=r.id; S.tSaved=[r,...S.tSaved.filter(x=>x.id!==r.id)]; renderBuilder(); toast("Comp salva."); } return; }
  if(b.id==="tbCode"){ copyKeys(tb.units.map(u=>u.key), b); return; }
  if(b.id==="tbUse"){ const ok=await api("tft_use_custom", {...tb, name:tb.name||"Minha comp", traits:activeTraits(tb.units.map(u=>u.key),tbItems())}); if(ok){ await api("open_tft_overlay"); toast("Comp em uso. A janela de TFT mostra as unidades e os itens dela."); } return; }
});
$("tftTabs").addEventListener("click", e=>{ const b=e.target.closest("button[data-tab]"); if(b) setTftTab(b.dataset.tab); });
