/* Configurações: opções do programa, atualizações, backup e espaço. */
/* ---------- Configurações: opções do programa, atualizações, backup e espaço ---------- */
async function renderPrefs(){
  const P=await api("prefs_get");
  $("pStartWin").checked=P.startWithWindows; $("pStartWin").disabled=!P.startAvailable;
  $("pStartWinNote").textContent=P.startAvailable?"Ele abre minimizado e pisca na barra de tarefas quando a seleção de campeões começa.":"Só funciona na versão instalada do programa.";
  $("pStartMin").checked=P.startMinimized; $("pFocus").checked=P.focusOnSelect; $("pReady").checked=P.notifyReady; $("pStreamer").checked=P.streamer; setStreamer(P.streamer); $("pUpdNotify").checked=P.updateNotify;
  const views=[...document.querySelectorAll(".nav[data-view]")].map(b=>[b.dataset.view,(b.querySelector(".tip")||{}).textContent||b.dataset.view]);
  $("pStartView").innerHTML=views.map(([k,l])=>`<option value="${k}" ${k===P.startView?"selected":""}>${esc(l)}</option>`).join("");
  $("pCache").textContent=P.cacheMB.toLocaleString("pt-BR")+" MB";
  $("pHkOn").checked=P.hotkeyOn; $("pHk").value=P.hotkey; $("pHk").disabled=!P.hotkeyOn;
  if(P.hotkeyError) $("pHkMsg").innerHTML=`<span class="bad-t">${esc(P.hotkeyError)}</span>`;
}
$("pStartWin").addEventListener("change",async e=>{ const r=await api("set_start_with_windows",e.target.checked); if(!r.ok){ e.target.checked=!e.target.checked; toast(r.msg,true); } });
$("pStartMin").addEventListener("change",e=>api("set_pref","start_minimized",e.target.checked));
$("pFocus").addEventListener("change",e=>api("set_pref","focus_on_select",e.target.checked));
$("pReady").addEventListener("change",e=>api("set_pref","notify_ready",e.target.checked));
$("pStreamer").addEventListener("change",e=>{ setStreamer(e.target.checked); api("set_pref","streamer",e.target.checked); });
$("pUpdNotify").addEventListener("change",e=>api("set_pref","update_notify",e.target.checked));
$("pStartView").addEventListener("change",e=>api("set_pref","start_view",e.target.value));
$("pUpdCheck").addEventListener("click",async e=>{ e.target.disabled=true; $("pUpdMsg").innerHTML=`<span class="spin"></span> Procurando…`;
  const r=await api("check_update_now"); e.target.disabled=false;
  $("pUpdMsg").textContent=r.available?`Versão ${r.version} disponível. Use o aviso no topo para atualizar.`:`Você está na versão mais nova (${r.current}).`; });
$("pExport").addEventListener("click",async()=>{ const r=await api("export_backup"); if(r.cancel) return; $("pBackupMsg").textContent=r.ok?`Backup salvo em ${r.path}.`:r.msg; });
$("pImport").addEventListener("click",async()=>{ const r=await api("import_backup"); if(r.cancel) return;
  if(!r.ok){ $("pBackupMsg").textContent=r.msg; return; } toast("Backup restaurado."); setTimeout(()=>location.reload(),600); });
$("pClearCache").addEventListener("click",async()=>{ const r=await api("clear_image_cache"); toast(`${r.freedMB.toLocaleString("pt-BR")} MB liberados.`); renderPrefs(); });
document.querySelector(".set-nav").addEventListener("click",e=>{ const a=e.target.closest("a"); if(!a) return; e.preventDefault(); scrollToEl($(a.getAttribute("href").slice(1)),{smooth:true}); });

/* você contra a média do seu elo */
async function renderElo(tier){
  const box=$("eloPanel"); if(!box) return;
  const nf=v=>v==null?"–":Number(v).toLocaleString("pt-BR",{maximumFractionDigits:2});
  const r=await api("elo_compare", tier||S.eloTier||null);
  if(!r.ok){ box.innerHTML=`<h2>Você contra o seu elo</h2><p class="rp-sub">${esc(r.msg)}</p>`; return; }
  const st={good:["good-t","melhor"],bad:["bad-t","pior"],same:["","na média"]};
  box.innerHTML=`<h2>Você contra o seu elo</h2>
    <p class="rp-sub">Suas últimas ${r.games} partidas${r.support?" (como suporte)":""} contra valores de referência aproximados do elo.</p>
    <label class="f" for="eloSel">Comparar com</label><select class="inp" id="eloSel" style="max-width:220px">${r.tiers.map(t=>`<option value="${t.k}" ${t.k===r.tier?"selected":""}>${esc(t.label)}${t.k===r.tier&&r.detected?" (seu elo)":""}</option>`).join("")}</select>
    <div class="elo-row" style="border-top:0;color:var(--muted)"><span></span><span class="n">Você</span><span class="n">${esc(r.tierLabel)}</span><span></span></div>
    ${r.rows.map(x=>`<div class="elo-row"><span>${esc(x.label)} <small class="rp-sub">${esc(x.unit)}</small></span><b>${nf(x.me)}</b><span class="n">${nf(x.ref)}</span><b class="${st[x.state][0]}">${st[x.state][1]}</b></div>`).join("")}`;
  $("eloSel").onchange=e=>{ S.eloTier=e.target.value; renderElo(S.eloTier); };
}

/* resumo pós-partida */
async function openPostGame(gid){
  const ov=document.createElement("div"); ov.className="pg-ov"; ov.innerHTML=`<div class="pg-card" role="dialog" aria-modal="true" aria-label="Resumo da partida"><p><span class="spin"></span> Montando o resumo…</p></div>`;
  const close=()=>ov.remove(); ov.addEventListener("click",e=>{ if(e.target===ov) close(); });
  document.addEventListener("keydown",function k(e){ if(e.key==="Escape"){ close(); document.removeEventListener("keydown",k); } });
  document.body.appendChild(ov);
  const r=await api("post_game_summary", gid), card=ov.firstElementChild;
  if(!r.ok){ card.innerHTML=`<p>${esc(r.msg)}</p><div class="btns"><button class="btn primary">Ver a partida no histórico</button><button class="btn">Fechar</button></div>`;
    const [a,b]=card.querySelectorAll("button"); a.onclick=()=>{ close(); openReport(gid); }; b.onclick=close; return; }
  const mins=Math.round(r.dur/60);
  card.innerHTML=`<div class="pg-top"><span class="face big">${pic(r.champ.name,"icon",r.champ.alias)}</span><div><b class="${r.win?"good-t":"bad-t"}">${r.win?"Vitória":"Derrota"}</b>
      <small style="display:block;color:var(--muted)">${esc(r.champ.name)}${r.posLabel?` · ${esc(r.posLabel)}`:""}${r.opp?` contra ${esc(r.opp.name)}`:""} · ${mins} min · ${r.kda.join("/")} · ${r.cs} de farm</small></div></div>
    ${r.good.length?`<h4>Foi bem</h4><p>${r.good.map(esc).join(" e ")} acima da sua média.</p>`:""}
    ${r.decisive?`<h4>O que mais pesou</h4><p>${r.decisive.time?`<b>${esc(r.decisive.time)}</b> · `:""}${esc(r.decisive.text)}</p>`:""}
    <h4>Para treinar na próxima</h4><p id="pgTrain">${esc(r.train)}</p>
    <div class="btns"><button class="btn primary" id="pgSave">Salvar no diário</button><button class="btn" id="pgFull">Análise completa</button><button class="btn" id="pgClose">Fechar</button></div>`;
  $("pgSave").onclick=async e=>{ const txt=(r.decisive?r.decisive.text+" ":"")+"Treinar: "+r.train; const x=await api("diary_add", txt, gid);
    e.target.disabled=true; e.target.textContent=x.ok?"Salvo no diário":"Não deu para salvar"; };
  $("pgFull").onclick=()=>{ close(); openReport(gid); }; $("pgClose").onclick=close;
}

async function saveHotkey(text){
  const r=await api("set_hotkey", text, $("pHkOn").checked);
  $("pHkMsg").innerHTML=r.ok?($("pHkOn").checked?`Atalho salvo: <b>${esc(text)}</b>.`:"Atalho desligado."):`<span class="bad-t">${esc(r.msg)}</span>`;
  $("pHk").disabled=!$("pHkOn").checked;
}
$("pHkOn").addEventListener("change",()=>saveHotkey($("pHk").value));
$("pHk").addEventListener("focus",()=>{ $("pHk").dataset.old=$("pHk").value; $("pHk").value="Aperte as teclas…"; });
$("pHk").addEventListener("blur",()=>{ if($("pHk").value==="Aperte as teclas…") $("pHk").value=$("pHk").dataset.old; });
$("pHk").addEventListener("keydown",e=>{
  e.preventDefault(); if(["Control","Shift","Alt","Meta"].includes(e.key)) return;
  if(e.key==="Escape"){ $("pHk").blur(); return; }
  const k=e.code.startsWith("Key")?e.code.slice(3):e.code.startsWith("Digit")?e.code.slice(5):/^F\d{1,2}$/.test(e.key)?e.key:null;
  if(!k){ $("pHkMsg").innerHTML='<span class="bad-t">Use uma letra, um número ou F1–F12.</span>'; return; }
  const text=[e.ctrlKey&&"Ctrl",e.altKey&&"Alt",e.shiftKey&&"Shift",k].filter(Boolean).join("+");
  $("pHk").value=text; $("pHk").dataset.old=text; $("pHk").blur(); saveHotkey(text);
});

/* diagnóstico com um clique */
$("pDiag").addEventListener("click", async ()=>{
  const out=$("pDiagOut"), b=$("pDiag"); b.disabled=true; out.innerHTML=`<li class="rp-sub"><span class="spin"></span> Conferindo…</li>`;
  let r; try{ r=await api("diagnose"); }catch(e){ r={checks:[{name:"Diagnóstico",ok:false,detail:String(e)}]}; }
  b.disabled=false;
  const wv=(navigator.userAgent.match(/Edg\/([\d.]+)/)||[])[1];
  const rows=[...r.checks, {name:"WebView2", ok:!!wv, detail:wv?`versão ${wv}`:"não identificado"}];
  out.innerHTML=rows.map(c=>`<li class="${c.ok?"ok":"bad"}"><b>${esc(c.name)}</b><span>${esc(c.detail)}</span></li>`).join("")
    + `<li class="rp-sub">LoL Pick Helper ${esc(r.version||"")} · ${esc(r.system||"")}</li>`;
  S.diagText=[`LoL Pick Helper ${r.version||""} (${r.system||""})`, ...rows.map(c=>`${c.ok?"OK ":"ERRO"} ${c.name}: ${c.detail}`)].join("\n");
  $("pDiagCopy").hidden=false;
});
$("pDiagCopy").addEventListener("click", async ()=>{ const ok=await api("copy_text", S.diagText||""); toast(ok?"Resultado copiado.":"Não consegui copiar.", !ok); });

/* busca nas configurações: mostra só os quadros com o texto procurado */
$("setQ").addEventListener("input", e=>{
  const q=norm(e.target.value), v=$("v-settings");
  v.querySelectorAll(".panel").forEach(p=>{ p.hidden = !!q && !norm(p.textContent).includes(q) && ![...p.querySelectorAll("input,select")].some(i=>norm(i.value||"").includes(q)); });
  v.querySelectorAll(".set-h").forEach(h=>{ const part=[h]; let n=h.nextElementSibling;
    while(n && !n.classList.contains("set-h") && !n.classList.contains("hint")){ part.push(n); n=n.nextElementSibling; }
    const any=part.some(el=>el.matches(".panel:not([hidden])") || el.querySelector(".panel:not([hidden])"));
    part.forEach(el=>{ el.hidden = !!q && !any; }); });
  let none=$("setNone"); if(!none){ none=document.createElement("p"); none.id="setNone"; none.className="cmp-empty"; v.querySelector(".set-nav").after(none); }
  none.hidden = !q || !!v.querySelector(".panel:not([hidden])"); none.textContent = `Nenhuma opção com “${e.target.value}”.`;
});


/* modo streamer: borra Riot IDs e nomes de outros jogadores na tela (a captura da live não mostra) */
function setStreamer(on){ document.body.classList.toggle("streamer", !!on); }
/* fila encontrou partida: som e aviso (a barra de tarefas pisca pelo lado do Python) */
window.onReadyCheck = () => { sfx("best"); toast("Partida encontrada! Aceite no cliente do LoL."); };
$("pReset").addEventListener("click", async ()=>{
  if(!await askConfirm("Restaurar o padrão?","Tema, animações, janelinha, pesos da nota, atalho e opções do programa voltam ao normal. Sua lista de campeões, builds, histórico e chaves ficam.","Restaurar")) return;
  const r=await api("prefs_reset");
  if(r&&r.ok){ toast("Configurações restauradas."); setTimeout(()=>location.reload(),600); } else toast("Não consegui restaurar.",true);
});
