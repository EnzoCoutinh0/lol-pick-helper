/* Treino de skillshots: minigame em canvas com dois modos.
 *  Acertar: mire com o mouse e acerte bonecos que andam e desviam (Q linha, W área no chão).
 *  Desviar: ande com o botão direito e fuja dos ataques avisados no chão; D ou F faz um salto curto.
 * Visual e regras próprios do programa, sem arte nem sons do jogo. */
S.sk = S.sk || {mode:"hit", diff:"medio"};
const SK_W=960, SK_H=540, SK_TIME=60, SK_PR=16;
const SK_DIFF={
  facil:  {spd:110, juke:[1.3,2.4], dodge:0,   eSpd:480, tele:.95, every:[1.5,2.1], lead:0},
  medio:  {spd:180, juke:[.6,1.4],  dodge:.25, eSpd:650, tele:.7,  every:[1.0,1.5], lead:.5},
  dificil:{spd:250, juke:[.3,.9],   dodge:.5,  eSpd:850, tele:.5,  every:[.7,1.1],  lead:1}
};
const SK_LABEL={facil:"Fácil",medio:"Médio",dificil:"Difícil"};
const SK_MODES=[["hit","Acertar"],["dodge","Desviar"]];
const SK_CD={q:.55, w:1.3, f:9};
const skRand=(a,b)=>a+Math.random()*(b-a);
const skDist=(ax,ay,bx,by)=>Math.hypot(ax-bx,ay-by);
// distância de um ponto (px,py) ao segmento a->b
function skSegDist(px,py,ax,ay,bx,by){ const dx=bx-ax, dy=by-ay, l=dx*dx+dy*dy; let t=l?((px-ax)*dx+(py-ay)*dy)/l:0; t=Math.max(0,Math.min(1,t)); return Math.hypot(px-(ax+dx*t),py-(ay+dy*t)); }
function skBestKey(){ return `lph_sk_best_${S.sk.mode}_${S.sk.diff}`; }
function skBest(){ try{ return +localStorage.getItem(skBestKey())||0; }catch(e){ return 0; } }

function renderTrain(){
  const box=$("trainOut"); if(!box) return;
  if(!box.dataset.ready){
    box.dataset.ready="1";
    box.innerHTML=`<div class="sk-tools"><div class="seg" id="skMode" role="group" aria-label="Modo">${SK_MODES.map(([k,l])=>`<button data-skm="${k}" aria-pressed="${S.sk.mode===k}">${l}</button>`).join("")}</div>
      <div class="seg" id="skDiff" role="group" aria-label="Dificuldade">${Object.keys(SK_DIFF).map(k=>`<button data-skd="${k}" aria-pressed="${S.sk.diff===k}">${SK_LABEL[k]}</button>`).join("")}</div></div>
      <div class="sk-stage"><canvas id="skCv" width="${SK_W}" height="${SK_H}" aria-label="Arena do treino de skillshots"></canvas><div class="sk-over" id="skOver"></div></div>
      <div class="sk-keys" id="skKeys"></div>`;
    box.querySelectorAll("[data-skm]").forEach(b=>b.onclick=()=>{ if(SK.g&&SK.g.run) return; S.sk.mode=b.dataset.skm; skSyncTools(); skIdle(); });
    box.querySelectorAll("[data-skd]").forEach(b=>b.onclick=()=>{ if(SK.g&&SK.g.run) return; S.sk.diff=b.dataset.skd; skSyncTools(); skIdle(); });
    skBind($("skCv"));
  }
  skSyncTools();
  if(!SK.g) skIdle();
  else if(SK.g.run && !SK.g.paused) skPause(true);
}
function skSyncTools(){
  const run=SK.g&&SK.g.run&&!SK.g.over;
  document.querySelectorAll("[data-skm]").forEach(b=>{ b.setAttribute("aria-pressed",String(S.sk.mode===b.dataset.skm)); b.disabled=!!run; });
  document.querySelectorAll("[data-skd]").forEach(b=>{ b.setAttribute("aria-pressed",String(S.sk.diff===b.dataset.skd)); b.disabled=!!run; });
  const k=$("skKeys"); if(!k) return;
  k.innerHTML=S.sk.mode==="hit"
    ?`<span><kbd>Q</kbd> ou <kbd>clique</kbd> Lança em linha, rápida e fina</span><span><kbd>W</kbd> Impacto no chão onde está o mouse, cai depois de meio segundo</span><span><kbd>botão direito</kbd> andar</span><span><kbd>D</kbd>/<kbd>F</kbd> salto curto</span><span><kbd>Esc</kbd> pausar</span>`
    :`<span><kbd>botão direito</kbd> andar (segure para seguir o mouse)</span><span><kbd>S</kbd> parar</span><span><kbd>D</kbd>/<kbd>F</kbd> salto curto na direção do mouse</span><span><kbd>Esc</kbd> pausar</span>`;
}

/* ---------- estado do jogo ---------- */
const SK={g:null, raf:0, last:0, mx:SK_W/2, my:SK_H/2, rdown:false, col:null, bg:null};
function skColors(){
  const cs=getComputedStyle(document.body), v=(n,d)=>(cs.getPropertyValue(n)||"").trim()||d;
  SK.col={acc:v("--gold","#4FD8C4"), bad:v("--bad","#F7768E"), good:v("--good","#9BE15D"), warn:v("--warn","#F2C14E"), ink:v("--parch","#E7EEF4"), mute:v("--muted","#8FA0AF"), deep:v("--abyss","#0B0F14"), line:v("--line","#283542")};
  SK.bg=null;
}
function skNew(){
  const D=SK_DIFF[S.sk.diff], hit=S.sk.mode==="hit";
  const g={mode:S.sk.mode, diff:S.sk.diff, D, run:true, paused:false, over:false, t:0,
    p:{x:hit?170:SK_W/2, y:SK_H/2, tx:null, ty:null, inv:0}, cd:{q:0,w:0,f:0},
    shots:0, hits:0, score:0, combo:0, bestCombo:0, lives:3, dodged:0,
    proj:[], zones:[], dummies:[], foes:[], fx:[], texts:[], next:1.2};
  if(hit) for(let i=0;i<3;i++) g.dummies.push(skDummy(D));
  return g;
}
function skDummy(D){
  const a=Math.random()*Math.PI*2;
  return {x:skRand(480,SK_W-60), y:skRand(70,SK_H-70), vx:Math.cos(a)*D.spd, vy:Math.sin(a)*D.spd, turn:skRand(...D.juke), r:22, flash:0, spawn:.35, evade:0, seen:new WeakSet()};
}
function skIdle(){
  skStop(); SK.g=null; skColors(); skDraw(); const best=skBest();
  skOverlay(`<h2>${S.sk.mode==="hit"?"Acertar skillshots":"Desviar de skillshots"}</h2>
    <p>${S.sk.mode==="hit"
      ?"Você tem 60 segundos. Os bonecos andam, mudam de direção e, no Médio e no Difícil, tentam desviar. Mire onde eles vão estar, não onde estão."
      :"Ataques aparecem marcados no chão antes de sair. Ande com o botão direito e saia da marca a tempo. Você tem 3 vidas, e o ritmo aumenta com o tempo."}</p>
    ${best?`<p class="sk-best">Seu recorde no ${SK_LABEL[S.sk.diff]}: <b>${S.sk.mode==="hit"?best.toLocaleString("pt-BR")+" pontos":best+"s"}</b></p>`:""}
    <button class="btn primary" id="skGo">Começar</button>`);
  $("skGo").onclick=skStart;
}
function skOverlay(html){ const o=$("skOver"); if(!o) return; o.innerHTML=html?`<div class="sk-card">${html}</div>`:""; o.hidden=!html; }
function skStart(){
  skColors(); SK.g=skNew(); skOverlay(""); skSyncTools(); sfx&&sfx("start");
  SK.last=performance.now(); skStop(); SK.raf=requestAnimationFrame(skLoop);
  const cv=$("skCv"); if(cv) cv.focus({preventScroll:true});
}
function skStop(){ if(SK.raf) cancelAnimationFrame(SK.raf); SK.raf=0; }
function skPause(on){
  const g=SK.g; if(!g||!g.run||g.over) return;
  g.paused=on;
  if(on){ skStop(); skOverlay(`<h2>Pausado</h2><p>O tempo parou.</p><div class="btns"><button class="btn primary" id="skRes">Continuar</button><button class="btn" id="skQuit">Encerrar</button></div>`);
    $("skRes").onclick=()=>skPause(false); $("skQuit").onclick=()=>{ g.run=false; skIdle(); skSyncTools(); }; }
  else { skOverlay(""); SK.last=performance.now(); SK.raf=requestAnimationFrame(skLoop); }
}
function skEnd(){
  const g=SK.g; g.over=true; g.run=false; skStop(); skDraw(); skSyncTools();
  const hit=g.mode==="hit", val=hit?g.score:Math.floor(g.t), old=skBest(), rec=val>old;
  if(rec){ try{ localStorage.setItem(skBestKey(),String(val)); }catch(e){} sfx&&sfx("best"); }
  const acc=g.shots?Math.round(g.hits/g.shots*100):0;
  const tip=hit
    ?(acc<35?"Dica: mire um pouco à frente do boneco, na direção em que ele anda. O Impacto (W) é mais fácil logo depois de ele mudar de direção.":acc<60?"Dica: espere o boneco virar e mire no novo caminho. Atirar logo depois de uma virada acerta mais.":"Mira boa! Tente a dificuldade acima.")
    :(g.t<25?"Dica: ande de lado em relação à linha marcada, que é o caminho mais curto para fora dela. Guarde o salto para quando estiver encurralado.":"Bom desvio! Tente a dificuldade acima.");
  skOverlay(`<h2>${rec?"Novo recorde!":"Fim do treino"}</h2>
    <div class="sk-res">${hit
      ?`<div><b>${g.score.toLocaleString("pt-BR")}</b><small>Pontos</small></div><div><b>${acc}%</b><small>Precisão (${g.hits}/${g.shots})</small></div><div><b>${g.bestCombo}</b><small>Maior sequência</small></div>`
      :`<div><b>${Math.floor(g.t)}s</b><small>Sobreviveu</small></div><div><b>${g.dodged}</b><small>Ataques desviados</small></div><div><b>${3-g.lives}</b><small>Acertos sofridos</small></div>`}</div>
    <p class="sk-best">Recorde no ${SK_LABEL[g.diff]}: <b>${hit?Math.max(val,old).toLocaleString("pt-BR")+" pontos":Math.max(val,old)+"s"}</b></p>
    <p>${tip}</p><button class="btn primary" id="skGo">Jogar de novo</button>`);
  $("skGo").onclick=skStart;
}

/* ---------- controles ---------- */
function skBind(cv){
  cv.tabIndex=0;
  const pos=e=>{ const r=cv.getBoundingClientRect(); SK.mx=(e.clientX-r.left)*SK_W/r.width; SK.my=(e.clientY-r.top)*SK_H/r.height; };
  cv.addEventListener("contextmenu",e=>e.preventDefault());
  cv.addEventListener("mousemove",e=>{ pos(e); if(SK.rdown) skMoveTo(); });
  cv.addEventListener("mousedown",e=>{ pos(e); const g=SK.g; if(!g||!g.run||g.paused) return; e.preventDefault(); cv.focus({preventScroll:true});
    if(e.button===2){ SK.rdown=true; skMoveTo(true); } else if(e.button===0 && g.mode==="hit") skCast("q"); });
  window.addEventListener("mouseup",e=>{ if(e.button===2) SK.rdown=false; });
  document.addEventListener("keydown",e=>{
    if(S.view!=="train"||e.ctrlKey||e.altKey||e.metaKey) return;
    const t=e.target; if(t&&(t.tagName==="INPUT"||t.tagName==="TEXTAREA"||t.tagName==="SELECT"||t.isContentEditable)) return;
    const g=SK.g, k=e.key.toLowerCase();
    if(k==="escape"){ if(g&&g.run&&!g.over){ e.preventDefault(); e.stopPropagation(); skPause(!g.paused); } return; }
    if(!g||!g.run||g.paused) { if((k===" "||k==="enter")&&$("skGo")&&document.activeElement===cv){ e.preventDefault(); skStart(); } return; }
    if(k==="q"&&g.mode==="hit"){ e.preventDefault(); skCast("q"); }
    else if(k==="w"&&g.mode==="hit"){ e.preventDefault(); skCast("w"); }
    else if(k==="d"||k==="f"){ e.preventDefault(); skCast("f"); }
    else if(k==="s"){ e.preventDefault(); g.p.tx=null; }
  }, true);
}
function skMoveTo(click){
  const g=SK.g; if(!g) return;
  g.p.tx=Math.max(SK_PR,Math.min(SK_W-SK_PR,SK.mx)); g.p.ty=Math.max(SK_PR,Math.min(SK_H-SK_PR,SK.my));
  if(click) g.fx.push({kind:"click", x:g.p.tx, y:g.p.ty, t:0, life:.35});
}
function skCast(k){
  const g=SK.g, p=g.p; if(g.cd[k]>0) return;
  const dx=SK.mx-p.x, dy=SK.my-p.y, l=Math.hypot(dx,dy)||1, ux=dx/l, uy=dy/l;
  if(k==="q"){ g.proj.push({x:p.x, y:p.y, ux, uy, spd:1150, d:0, max:660, r:12}); g.shots++; }
  else if(k==="w"){ const reach=Math.min(l,520); g.zones.push({x:p.x+ux*reach, y:p.y+uy*reach, r:72, t:0, delay:.55}); g.shots++; }
  else if(k==="f"){ const reach=Math.min(l,170); g.fx.push({kind:"blink", x:p.x, y:p.y, t:0, life:.4}); p.x=Math.max(SK_PR,Math.min(SK_W-SK_PR,p.x+ux*reach)); p.y=Math.max(SK_PR,Math.min(SK_H-SK_PR,p.y+uy*reach)); p.tx=null; g.fx.push({kind:"blink", x:p.x, y:p.y, t:0, life:.4}); }
  g.cd[k]=SK_CD[k];
}

/* ---------- regras ---------- */
function skLoop(now){
  const g=SK.g; if(!g||!g.run||g.paused) return;
  if(S.view!=="train"){ skPause(true); return; }
  const dt=Math.min(.05,(now-SK.last)/1000); SK.last=now;
  skStep(g,dt); if(g.over) return; skDraw();
  SK.raf=requestAnimationFrame(skLoop);
}
function skStep(g,dt){
  g.t+=dt; const p=g.p, D=g.D;
  for(const k in g.cd) g.cd[k]=Math.max(0,g.cd[k]-dt);
  if(p.tx!=null){ const dx=p.tx-p.x, dy=p.ty-p.y, l=Math.hypot(dx,dy), step=340*dt;
    if(l<=step){ p.x=p.tx; p.y=p.ty; p.tx=null; p.vx=0; p.vy=0; } else { p.vx=dx/l*340; p.vy=dy/l*340; p.x+=dx/l*step; p.y+=dy/l*step; } }
  else { p.vx=0; p.vy=0; }
  if(g.mode==="hit" && p.x>400){ p.x=400; if(p.tx!=null&&p.tx>400) p.tx=null; }  // no Acertar você fica do seu lado da linha
  p.inv=Math.max(0,p.inv-dt);
  for(const f of g.fx) f.t+=dt; g.fx=g.fx.filter(f=>f.t<f.life);
  for(const t of g.texts){ t.t+=dt; t.y-=40*dt; } g.texts=g.texts.filter(t=>t.t<.9);
  if(g.mode==="hit") skStepHit(g,dt,D); else skStepDodge(g,dt,D);
}
function skPop(g,x,y,txt,col){ g.texts.push({x,y,txt,col,t:0}); }
function skHitDummy(g,d,pts,kind){
  g.combo++; g.bestCombo=Math.max(g.bestCombo,g.combo);
  const total=pts+Math.min(10,g.combo-1)*15; g.score+=total;
  skPop(g,d.x,d.y-30,`+${total}${g.combo>2?` x${g.combo}`:""}`,SK.col.good);
  g.fx.push({kind:"burst", x:d.x, y:d.y, t:0, life:.45, c:kind==="w"?SK.col.warn:SK.col.acc});
  Object.assign(d, skDummy(g.D)); sfx&&sfx("ping");
}
function skMiss(g,x,y){ if(g.combo>2) skPop(g,x,y,"sequência perdida",SK.col.mute); g.combo=0; }
function skStepHit(g,dt,D){
  if(g.t>=SK_TIME){ g.t=SK_TIME; skEnd(); return; }
  for(const d of g.dummies){
    d.spawn=Math.max(0,d.spawn-dt); d.flash=Math.max(0,d.flash-dt);
    d.turn-=dt; d.evade=Math.max(0,d.evade-dt);
    if(d.turn<=0 && !d.evade){ const a=Math.random()*Math.PI*2, s=D.spd*skRand(.7,1.15); d.vx=Math.cos(a)*s; d.vy=Math.sin(a)*s; d.turn=skRand(...D.juke); }
    // no Médio e no Difícil o boneco às vezes vê a lança chegando e dá um passo para o lado
    if(D.dodge) for(const q of g.proj){ if(d.seen.has(q)) continue; const along=(d.x-q.x)*q.ux+(d.y-q.y)*q.uy;
      if(along>0 && along<230 && skSegDist(d.x,d.y,q.x,q.y,q.x+q.ux*400,q.y+q.uy*400)<d.r+q.r+10){ d.seen.add(q);
        if(Math.random()<D.dodge){ const side=((d.x-q.x)*-q.uy+(d.y-q.y)*q.ux)>=0?1:-1; d.vx=-q.uy*side*D.spd*1.7; d.vy=q.ux*side*D.spd*1.7; d.evade=.32; } } }
    d.x+=d.vx*dt; d.y+=d.vy*dt;
    if(d.x<420){ d.x=420; d.vx=Math.abs(d.vx); } if(d.x>SK_W-d.r){ d.x=SK_W-d.r; d.vx=-Math.abs(d.vx); }
    if(d.y<d.r){ d.y=d.r; d.vy=Math.abs(d.vy); } if(d.y>SK_H-d.r){ d.y=SK_H-d.r; d.vy=-Math.abs(d.vy); }
  }
  for(const q of g.proj){
    const ox=q.x, oy=q.y, step=q.spd*dt; q.x+=q.ux*step; q.y+=q.uy*step; q.d+=step;
    for(const d of g.dummies){ if(d.spawn>0) continue; if(skSegDist(d.x,d.y,ox,oy,q.x,q.y)<d.r+q.r){ g.hits++; skHitDummy(g,d,100+Math.round(q.d/6),"q"); q.dead=true; break; } }
    if(!q.dead && (q.d>=q.max||q.x<-20||q.x>SK_W+20||q.y<-20||q.y>SK_H+20)){ q.dead=true; skMiss(g,q.x,q.y); }
  }
  g.proj=g.proj.filter(q=>!q.dead);
  for(const z of g.zones){ z.t+=dt; if(z.t<z.delay) continue; z.dead=true;
    let n=0; for(const d of g.dummies){ if(d.spawn<=0 && skDist(d.x,d.y,z.x,z.y)<z.r+d.r*.4){ n++; skHitDummy(g,d,80,"w"); } }
    g.fx.push({kind:"ring", x:z.x, y:z.y, r:z.r, t:0, life:.3, c:n?SK.col.warn:SK.col.mute});
    if(n) g.hits++; else skMiss(g,z.x,z.y); }
  g.zones=g.zones.filter(z=>!z.dead);
}
function skStepDodge(g,dt,D){
  const p=g.p, ramp=Math.max(.45,1-g.t/100);
  g.next-=dt;
  if(g.next<=0){ g.next=skRand(...D.every)*ramp; skSpawnFoe(g,D); }
  for(const a of g.foes){
    a.t+=dt;
    if(a.kind==="line"){
      if(a.t<a.tele) continue;
      const ox=a.x, oy=a.y, step=a.spd*dt; a.x+=a.ux*step; a.y+=a.uy*step; a.d+=step;
      if(!p.inv && skSegDist(p.x,p.y,ox,oy,a.x,a.y)<a.r+SK_PR){ a.dead=true; skHurt(g); continue; }
      if(a.d>a.len){ a.dead=true; g.dodged++; }
    } else if(a.kind==="circle"){
      if(a.t<a.tele) continue; a.dead=true;
      g.fx.push({kind:"ring", x:a.x, y:a.y, r:a.r, t:0, life:.3, c:SK.col.bad});
      if(!p.inv && skDist(p.x,p.y,a.x,a.y)<a.r+SK_PR*.5) skHurt(g); else g.dodged++;
    }
  }
  g.foes=g.foes.filter(a=>!a.dead);
}
function skSpawnFoe(g,D){
  const p=g.p, roll=Math.random();
  const edge=()=>{ const s=Math.floor(Math.random()*4); return s===0?[skRand(0,SK_W),-10]:s===1?[SK_W+10,skRand(0,SK_H)]:s===2?[skRand(0,SK_W),SK_H+10]:[-10,skRand(0,SK_H)]; };
  // mira onde você vai estar se continuar andando (só no Médio e no Difícil)
  const aimX=p.x+(p.vx||0)*D.tele*.6*D.lead, aimY=p.y+(p.vy||0)*D.tele*.6*D.lead;
  const line=(sx,sy,ang)=>{ const ux=Math.cos(ang), uy=Math.sin(ang); g.foes.push({kind:"line", sx, sy, x:sx, y:sy, ux, uy, spd:D.eSpd, r:20, d:0, len:Math.hypot(SK_W,SK_H)+40, t:0, tele:D.tele}); };
  if(roll<.5){ const [sx,sy]=edge(); line(sx,sy,Math.atan2(aimY-sy,aimX-sx)); }
  else if(roll<.8 || g.t<20){ g.foes.push({kind:"circle", x:aimX+skRand(-25,25), y:aimY+skRand(-25,25), r:skRand(70,95), t:0, tele:D.tele+.3}); }
  else { const [sx,sy]=edge(), base=Math.atan2(aimY-sy,aimX-sx); for(const off of [-.28,0,.28]) line(sx,sy,base+off); }
}
function skHurt(g){
  g.lives--; g.p.inv=1; sfx&&sfx("dodge");
  g.fx.push({kind:"burst", x:g.p.x, y:g.p.y, t:0, life:.5, c:SK.col.bad});
  skPop(g,g.p.x,g.p.y-30,"-1 vida",SK.col.bad);
  if(g.lives<=0) skEnd();
}

/* ---------- desenho ---------- */
function skArena(){
  if(SK.bg) return SK.bg;
  const c=document.createElement("canvas"); c.width=SK_W; c.height=SK_H; const x=c.getContext("2d"), C=SK.col;
  const gr=x.createRadialGradient(SK_W/2,SK_H/2,60,SK_W/2,SK_H/2,SK_W*.65); gr.addColorStop(0,"#16202A"); gr.addColorStop(1,C.deep);
  x.fillStyle=gr; x.fillRect(0,0,SK_W,SK_H);
  // grade de hexágonos bem fraca, só para dar noção de distância
  x.strokeStyle="rgba(255,255,255,.035)"; x.lineWidth=1; const R=28, h=R*Math.sqrt(3);
  for(let row=-1; row*h*.5<SK_H+h; row++) for(let col=-1; col*R*3<SK_W+R*3; col++){
    const cx=col*R*3+(row%2?R*1.5:0), cy=row*h*.5; x.beginPath();
    for(let i=0;i<6;i++){ const a=Math.PI/3*i; x.lineTo(cx+R*Math.cos(a),cy+R*Math.sin(a)); } x.closePath(); x.stroke(); }
  x.strokeStyle="rgba(255,255,255,.08)"; x.lineWidth=2; x.strokeRect(1,1,SK_W-2,SK_H-2);
  SK.bg=c; return c;
}
function skAlpha(hex,a){ const m=/^#?([0-9a-f]{6})$/i.exec(hex); if(!m) return `rgba(200,200,200,${a})`; const n=parseInt(m[1],16); return `rgba(${n>>16&255},${n>>8&255},${n&255},${a})`; }
function skDraw(){
  const cv=$("skCv"); if(!cv) return; if(!SK.col) skColors();
  const dpr=Math.min(2,window.devicePixelRatio||1), W=Math.round(SK_W*dpr), H=Math.round(SK_H*dpr);
  if(cv.width!==W){ cv.width=W; cv.height=H; }
  const x=cv.getContext("2d"), C=SK.col, g=SK.g; x.setTransform(dpr,0,0,dpr,0,0);
  x.drawImage(skArena(),0,0,SK_W,SK_H);
  if(!g){ return; }
  if(g.mode==="hit"){ x.fillStyle="rgba(255,255,255,.025)"; x.fillRect(0,0,420,SK_H); x.strokeStyle="rgba(255,255,255,.06)"; x.setLineDash([6,8]); x.beginPath(); x.moveTo(420,0); x.lineTo(420,SK_H); x.stroke(); x.setLineDash([]); }
  const p=g.p;
  // mira: alcance e linha até o mouse
  if(g.mode==="hit" && g.run){
    const dx=SK.mx-p.x, dy=SK.my-p.y, l=Math.hypot(dx,dy)||1;
    x.strokeStyle=skAlpha(C.acc,.18); x.lineWidth=24; x.lineCap="round"; x.beginPath(); x.moveTo(p.x,p.y); x.lineTo(p.x+dx/l*660,p.y+dy/l*660); x.stroke(); x.lineCap="butt";
    x.strokeStyle=skAlpha(C.acc,.12); x.lineWidth=1; x.beginPath(); x.arc(p.x,p.y,520,0,Math.PI*2); x.stroke();
  }
  // avisos no chão (Desviar)
  for(const a of g.foes){
    const k=Math.min(1,a.t/a.tele);
    if(a.kind==="line"){
      x.save(); x.translate(a.sx,a.sy); x.rotate(Math.atan2(a.uy,a.ux));
      const from=a.t<a.tele?0:a.d; x.fillStyle=skAlpha(C.bad,a.t<a.tele?.10+.18*k:.10); x.fillRect(from,-a.r,a.len-from,a.r*2);
      if(a.t<a.tele){ x.fillStyle=skAlpha(C.bad,.35); x.fillRect(0,-a.r,a.len*k,2); x.fillRect(0,a.r-2,a.len*k,2); }
      x.restore();
      if(a.t>=a.tele){ x.fillStyle=C.bad; x.shadowColor=C.bad; x.shadowBlur=14; x.beginPath(); x.arc(a.x,a.y,a.r*.8,0,Math.PI*2); x.fill(); x.shadowBlur=0; }
    } else {
      x.fillStyle=skAlpha(C.bad,.10); x.beginPath(); x.arc(a.x,a.y,a.r,0,Math.PI*2); x.fill();
      x.fillStyle=skAlpha(C.bad,.28); x.beginPath(); x.arc(a.x,a.y,a.r*k,0,Math.PI*2); x.fill();
      x.strokeStyle=skAlpha(C.bad,.6); x.lineWidth=2; x.beginPath(); x.arc(a.x,a.y,a.r,0,Math.PI*2); x.stroke();
    }
  }
  // impactos no chão (W)
  for(const z of g.zones){ const k=z.t/z.delay;
    x.strokeStyle=skAlpha(C.warn,.7); x.lineWidth=2; x.beginPath(); x.arc(z.x,z.y,z.r,0,Math.PI*2); x.stroke();
    x.fillStyle=skAlpha(C.warn,.08+.22*k); x.beginPath(); x.arc(z.x,z.y,z.r*k,0,Math.PI*2); x.fill(); }
  // bonecos
  for(const d of g.dummies){ const s=1-d.spawn/.35; x.save(); x.translate(d.x,d.y); x.scale(s,s);
    x.fillStyle="rgba(0,0,0,.35)"; x.beginPath(); x.ellipse(0,d.r*.9,d.r*.9,d.r*.35,0,0,Math.PI*2); x.fill();
    x.rotate(Math.atan2(d.vy,d.vx)); x.fillStyle=skAlpha(C.bad,.9); x.strokeStyle=C.ink; x.lineWidth=2;
    x.beginPath(); x.moveTo(d.r,0); x.lineTo(0,d.r*.8); x.lineTo(-d.r*.8,0); x.lineTo(0,-d.r*.8); x.closePath(); x.fill(); x.stroke();
    x.fillStyle=C.ink; x.beginPath(); x.arc(d.r*.35,0,3.5,0,Math.PI*2); x.fill(); x.restore(); }
  // projéteis (Q)
  for(const q of g.proj){ x.strokeStyle=skAlpha(C.acc,.35); x.lineWidth=q.r*1.4; x.lineCap="round"; x.beginPath(); x.moveTo(q.x-q.ux*40,q.y-q.uy*40); x.lineTo(q.x,q.y); x.stroke(); x.lineCap="butt";
    x.fillStyle=C.ink; x.shadowColor=C.acc; x.shadowBlur=16; x.beginPath(); x.arc(q.x,q.y,q.r*.75,0,Math.PI*2); x.fill(); x.shadowBlur=0; }
  // você
  if(p.tx!=null){ x.strokeStyle=skAlpha(C.good,.35); x.setLineDash([4,6]); x.beginPath(); x.moveTo(p.x,p.y); x.lineTo(p.tx,p.ty); x.stroke(); x.setLineDash([]); }
  const blink=p.inv&&Math.floor(p.inv*10)%2;
  if(!blink){ x.fillStyle="rgba(0,0,0,.35)"; x.beginPath(); x.ellipse(p.x,p.y+SK_PR*.9,SK_PR,SK_PR*.4,0,0,Math.PI*2); x.fill();
    x.fillStyle=C.acc; x.strokeStyle=C.ink; x.lineWidth=2; x.beginPath();
    for(let i=0;i<6;i++){ const a=Math.PI/3*i+Math.PI/6; x.lineTo(p.x+SK_PR*Math.cos(a),p.y+SK_PR*Math.sin(a)); } x.closePath(); x.fill(); x.stroke(); }
  // efeitos
  for(const f of g.fx){ const k=f.t/f.life;
    if(f.kind==="click"){ x.strokeStyle=skAlpha(C.good,1-k); x.lineWidth=2; x.beginPath(); x.arc(f.x,f.y,6+10*k,0,Math.PI*2); x.stroke(); }
    else if(f.kind==="blink"){ x.strokeStyle=skAlpha(C.acc,1-k); x.lineWidth=3; x.beginPath(); x.arc(f.x,f.y,SK_PR+20*k,0,Math.PI*2); x.stroke(); }
    else if(f.kind==="ring"){ x.strokeStyle=skAlpha(f.c,1-k); x.lineWidth=4*(1-k)+1; x.beginPath(); x.arc(f.x,f.y,f.r*(1+.15*k),0,Math.PI*2); x.stroke(); }
    else if(f.kind==="burst"){ x.strokeStyle=skAlpha(f.c,1-k); x.lineWidth=3; for(let i=0;i<8;i++){ const a=Math.PI/4*i, r0=10+30*k, r1=r0+10; x.beginPath(); x.moveTo(f.x+Math.cos(a)*r0,f.y+Math.sin(a)*r0); x.lineTo(f.x+Math.cos(a)*r1,f.y+Math.sin(a)*r1); x.stroke(); } } }
  x.font="600 16px Segoe UI, sans-serif"; x.textAlign="center";
  for(const t of g.texts){ x.fillStyle=skAlpha(t.col,1-t.t/.9); x.fillText(t.txt,t.x,t.y); }
  skHud(x,g);
}
function skHud(x,g){
  const C=SK.col; x.textAlign="left"; x.textBaseline="top";
  x.fillStyle="rgba(8,12,16,.65)"; x.fillRect(12,12,g.mode==="hit"?330:250,38);
  x.font="600 18px Segoe UI, sans-serif"; x.fillStyle=C.ink;
  if(g.mode==="hit"){ const acc=g.shots?Math.round(g.hits/g.shots*100):0;
    x.fillText(`${Math.ceil(SK_TIME-g.t)}s`,24,21); x.fillStyle=C.acc; x.fillText(g.score.toLocaleString("pt-BR"),82,21);
    x.fillStyle=C.mute; x.font="14px Segoe UI, sans-serif"; x.fillText(`${acc}% · sequência ${g.combo}`,180,23); }
  else { x.fillText(`${Math.floor(g.t)}s`,24,21);
    for(let i=0;i<3;i++){ const cx=110+i*24, cy=31; x.fillStyle=i<g.lives?C.bad:"rgba(255,255,255,.12)"; x.beginPath(); x.moveTo(cx,cy-8); x.lineTo(cx+8,cy); x.lineTo(cx,cy+8); x.lineTo(cx-8,cy); x.closePath(); x.fill(); }
    x.fillStyle=C.mute; x.font="14px Segoe UI, sans-serif"; x.fillText(`${g.dodged} desviados`,180,23); }
  // recargas
  const keys=g.mode==="hit"?[["q","Q"],["w","W"],["f","D"]]:[["f","D"]];
  keys.forEach(([k,l],i)=>{ const s=40, bx=SK_W/2-(keys.length*(s+8)-8)/2+i*(s+8), by=SK_H-s-14, cd=g.cd[k]/SK_CD[k];
    x.fillStyle="rgba(8,12,16,.75)"; x.fillRect(bx,by,s,s); x.strokeStyle=cd?C.line:C.acc; x.lineWidth=2; x.strokeRect(bx+1,by+1,s-2,s-2);
    if(cd){ x.fillStyle="rgba(0,0,0,.55)"; x.beginPath(); x.moveTo(bx+s/2,by+s/2); x.arc(bx+s/2,by+s/2,s*.72,-Math.PI/2,-Math.PI/2+Math.PI*2*cd); x.closePath(); x.save(); x.beginPath(); x.rect(bx,by,s,s); x.clip(); x.fill(); x.restore(); }
    x.fillStyle=cd?C.mute:C.ink; x.font="700 16px Segoe UI, sans-serif"; x.textAlign="center"; x.textBaseline="middle";
    x.fillText(cd&&g.cd[k]>1?String(Math.ceil(g.cd[k])):l,bx+s/2,by+s/2+1); x.textAlign="left"; x.textBaseline="top"; });
  x.textBaseline="alphabetic";
}
