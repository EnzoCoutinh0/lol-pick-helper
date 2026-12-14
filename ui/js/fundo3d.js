/* Fundo com partículas em Three.js (ui/vendor/three.min.js): brasas douradas e faíscas hextech subindo
   devagar, e as "explosões" de brilho dos momentos raros (campeão recomendado, item montado, dodge).
   30 quadros por segundo, para sozinho com a janela escondida, com "Leves"/"PC fraco", movimento reduzido
   ou se o computador estiver sofrendo.
   O Three.js (750 KB) só é carregado depois que o app abriu, e nunca com "Leves", "PC fraco" ou
   movimento reduzido. Durante a partida o fundo para, para não disputar a placa de vídeo com o jogo. */
let THREE_LOADING = null;
window.loadThree = () => THREE_LOADING || (THREE_LOADING = new Promise((ok, fail) => {
  if(window.THREE) return ok(window.THREE);
  const sc = document.createElement("script"); sc.src = "vendor/three.min.js";
  sc.onload = () => ok(window.THREE); sc.onerror = fail; document.head.appendChild(sc);
}));
const bgOff = () => document.hidden || (window.FX && (FX.lite || FX.paused)) || document.body.classList.contains("fx-min")
  || !!(window.S && S.state && S.state.live && S.state.live.inGame);
(function wait3d(){
  const go = () => { if(reduceMotion || (window.FX && FX.lite) || document.body.classList.contains("fx-min")){ setTimeout(go, 5000); return; }
    loadThree().then(start3d, () => {}); };
  (window.requestIdleCallback || ((f) => setTimeout(f, 1500)))(go, {timeout: 2500});
})();
function start3d(){
  const cv = document.getElementById("fx");
  if(!cv || !window.THREE || reduceMotion) return;
  let renderer;
  try{ renderer = new THREE.WebGLRenderer({canvas: cv, alpha: true, antialias: false, powerPreference: "low-power"}); }
  catch(e){ return; }
  const T = THREE, dpr = Math.min(2, window.devicePixelRatio || 1);
  renderer.setPixelRatio(dpr); renderer.setClearColor(0x000000, 0);
  const scene = new T.Scene();
  let W = 1, H = 1;
  const cam = new T.OrthographicCamera(0, 1, 0, 1, -10, 10);   // coordenadas em pixels, y para baixo
  const size = () => { W = cv.clientWidth || 1; H = cv.clientHeight || 1; renderer.setSize(W, H, false);
    cam.right = W; cam.bottom = H; cam.updateProjectionMatrix(); };
  addEventListener("resize", size); size();

  const MAX = 420, GOLD = new T.Color("#f2d27c"), CYAN = new T.Color("#2fd4c0"), SPARK = new T.Color("#ffecb4");
  const pos = new Float32Array(MAX*3), col = new Float32Array(MAX*3), sz = new Float32Array(MAX), al = new Float32Array(MAX);
  const geo = new T.BufferGeometry();
  geo.setAttribute("position", new T.BufferAttribute(pos, 3).setUsage(T.DynamicDrawUsage));
  geo.setAttribute("color", new T.BufferAttribute(col, 3).setUsage(T.DynamicDrawUsage));
  geo.setAttribute("size", new T.BufferAttribute(sz, 1).setUsage(T.DynamicDrawUsage));
  geo.setAttribute("alpha", new T.BufferAttribute(al, 1).setUsage(T.DynamicDrawUsage));
  const mat = new T.ShaderMaterial({
    uniforms: {dpr: {value: dpr}}, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    vertexShader: `attribute float size; attribute float alpha; attribute vec3 color; varying vec3 vC; varying float vA; uniform float dpr;
      void main(){ vC=color; vA=alpha; gl_PointSize=size*dpr; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader: `varying vec3 vC; varying float vA; void main(){ float d=length(gl_PointCoord-0.5)*2.0; float a=smoothstep(1.0,0.0,d); a*=a; gl_FragColor=vec4(vC*a, a*vA); }`,
  });
  const pts = new T.Points(geo, mat); pts.frustumCulled = false; scene.add(pts);

  const N = Math.min(42, Math.round(W*H/22000));
  const P = [];
  const spawn = (p, y) => Object.assign(p, {x: Math.random()*W, y: y ?? H + Math.random()*40, s: Math.random()*10+6, vy: -(Math.random()*.6+.25),
    vx: (Math.random()-.5)*.25, a: Math.random()*.5+.25, ph: Math.random()*6.28, c: Math.random()<.22 ? CYAN : GOLD, life: -1});
  for(let i=0;i<N;i++) P.push(spawn({}, Math.random()*H));
  const bursts = [];
  window.fxBurst = (x, y, n=40) => {
    if(bgOff()) return;
    const r = cv.getBoundingClientRect();
    for(let i=0;i<n && bursts.length < MAX - N;i++){ const ang = Math.random()*6.28, sp = Math.random()*5+2;
      bursts.push({x: x-r.left, y: y-r.top, vx: Math.cos(ang)*sp, vy: Math.sin(ang)*sp-1.5, life: 1, s: Math.random()*10+7, c: Math.random()<.35 ? CYAN : SPARK}); }
    wake();
  };

  let last = 0, slow = 0, frames = 0, t0 = performance.now(), raf = 0, cleared = false;
  const wake = () => { if(!raf) raf = requestAnimationFrame(frame); };
  function frame(now){
    raf = 0;
    const off = bgOff();
    if(off){ if(!cleared){ renderer.clear(); cleared = true; } setTimeout(wake, 500); return; }
    cleared = false;
    raf = requestAnimationFrame(frame);
    if(now - last < 33) return;
    const dt = Math.min(3, (now - last)/33); last = now;
    const t1 = performance.now();
    let k = 0;
    for(const p of P){
      p.y += p.vy*dt; p.x += (p.vx + Math.sin(now/1500 + p.ph)*.2)*dt;
      if(p.y < -20) spawn(p);
      pos[k*3] = p.x; pos[k*3+1] = p.y; pos[k*3+2] = 0; col.set([p.c.r, p.c.g, p.c.b], k*3);
      sz[k] = p.s; al[k] = p.a*(.6 + .4*Math.sin(now/650 + p.ph*3)); k++;
    }
    for(let i=bursts.length-1;i>=0;i--){ const b = bursts[i];
      b.x += b.vx*dt; b.y += b.vy*dt; b.vy += .12*dt; b.vx *= .97; b.life -= .035*dt;
      if(b.life <= 0){ bursts.splice(i,1); continue; }
      pos[k*3] = b.x; pos[k*3+1] = b.y; pos[k*3+2] = 0; col.set([b.c.r, b.c.g, b.c.b], k*3); sz[k] = b.s*(.4 + b.life*.6); al[k] = b.life; k++;
    }
    geo.setDrawRange(0, k);
    for(const a of ["position","color","size","alpha"]) geo.attributes[a].needsUpdate = true;
    renderer.render(scene, cam);
    frames++; if(performance.now() - t1 > 8) slow++;
    if(now - t0 > 4000){ if(frames > 20 && slow/frames > .3 && window.FX){ FX.paused = true; renderer.clear(); } frames = 0; slow = 0; t0 = now; }
  }
  wake();
}
