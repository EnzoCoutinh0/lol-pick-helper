/* Animação de abertura de cada campeão na tela Campeões: um efeito desenhado na hora que lembra as
   habilidades dele (ex.: as correntes do W do Aatrox puxando para o centro e depois o corte da espada).
   Tudo em canvas 2D, cerca de 1,8 s, e desligado nos efeitos "Leves", "PC fraco" e em movimento reduzido. */

// campeão: efeitos (em ordem) e cor. Quem não está aqui usa o efeito da função (lutador, mago...).
const CHAMP_FX_TABLE = `
Aatrox:chains+slash:#d4252f|Ahri:orbs+hearts:#ff7ad9|Akali:smoke+kunai:#38e0a0|Akshan:bullets+rope:#e8d27a|Alistar:ground+shock:#c9a36b
Ambessa:slash+shock:#ff9a3c|Amumu:bandages+tears:#6fd88a|Anivia:ice+wind:#8fd8ff|Annie:fire+fire:#ff6a1a|Aphelios:moon+bullets:#9fb6ff
Ashe:arrows+ice:#9fdcff|AurelionSol:stars+fire:#7fa2ff|Aurora:spirit+wind:#a68bff|Azir:sand+spears:#e8c36b|Bard:stars+orbs:#ffd36b
BelVeth:void+slash:#b86bff|Blitzcrank:hook+lightning:#ffd24a|Brand:fire+fire:#ff4d12|Braum:ice+shield:#8fd8ff|Briar:blood+slash:#e0304a
Caitlyn:bullets+net:#ffb0d0|Camille:slash+hook:#cfe3ff|Cassiopeia:poison+orbs:#9cff5a|Chogath:void+ground:#b86bff|Corki:bullets+fire:#ffb44a
Darius:blood+slash:#c4161c|Diana:moon+orbs:#b9c6ff|DrMundo:poison+ground:#b96bff|Draven:blades+blades:#e0402a|Ekko:time+orbs:#3ff0d0
Elise:spider+poison:#d0284a|Evelynn:shadow+hearts:#e05cff|Ezreal:beam+orbs:#ffd36b|Fiddlesticks:spirit+crows:#ff8a3c|Fiora:slash+light:#ff7aa8
Fizz:water+blades:#4fc4ff|Galio:wind+ground:#9fe3ff|Gangplank:bullets+fire:#ff8a3c|Garen:spin+light:#ffd36b|Gnar:ground+blades:#ffb44a
Gragas:poison+ground:#ffb44a|Graves:bullets+smoke:#ffb44a|Gwen:blades+light:#a8d8ff|Hecarim:spirit+spears:#6be0c8|Heimerdinger:lightning+orbs:#ffd24a
Hwei:paint+orbs:#7fa2ff|Illaoi:tentacles+water:#7fff8a|Irelia:blades+slash:#c8a4ff|Ivern:nature+nature:#8fe36b|Janna:wind+wind:#bfe8ff
JarvanIV:spears+ground:#ffd36b|Jax:spin+lightning:#c88bff|Jayce:lightning+beam:#4fc4ff|Jhin:bullets+flowers:#ff6aa0|Jinx:bullets+fire:#ff5ad2
Kaisa:void+orbs:#d06bff|Kalista:spears+spirit:#6be0c8|Karma:light+orbs:#ff9ad0|Karthus:spirit+spirit:#8fe3b0|Kassadin:void+lightning:#b86bff
Katarina:blades+blood:#e0303a|Kayle:light+fire:#ffd36b|Kayn:shadow+slash:#d4252f|Kennen:kunai+lightning:#b8a4ff|Khazix:void+slash:#b86bff
Kindred:arrows+spirit:#cfe3ff|Kled:rope+ground:#ffb44a|KogMaw:poison+void:#b6ff4a|KSante:ground+shield:#8fd8ff|Leblanc:chains+orbs:#d06bff
LeeSin:shock+fire:#ffb44a|Leona:light+light:#ffd36b|Lillia:flowers+stars:#ff9ad0|Lissandra:ice+ice:#9fb6ff|Lucian:bullets+light:#cfe3ff
Lulu:stars+flowers:#c88bff|Lux:light+beam:#ffe27a|Malphite:ground+ground:#c9a36b|Malzahar:void+void:#b86bff|Maokai:nature+ground:#8fe36b
MasterYi:slash+blades:#ffd36b|Mel:light+orbs:#ffd36b|Milio:fire+flowers:#ffb44a|MissFortune:bullets+bullets:#ff5a5a|MonkeyKing:spin+ground:#ffd36b
Mordekaiser:shadow+ground:#3ff08a|Morgana:chains+shadow:#a06bff|Naafiri:blades+shadow:#d4252f|Nami:water+bubbles:#4fd8ff|Nasus:spirit+slash:#b86bff
Nautilus:hook+water:#4fc4ff|Neeko:flowers+nature:#ff9ad0|Nidalee:spears+nature:#8fe36b|Nilah:water+slash:#8fd8ff|Nocturne:shadow+blades:#3f6bff
Nunu:ice+ice:#9fdcff|Olaf:spears+blood:#d4252f|Orianna:orbs+lightning:#4fc4ff|Ornn:fire+ground:#ff8a3c|Pantheon:spears+shield:#ffd36b
Poppy:shield+ground:#ffd36b|Pyke:hook+water:#3fe0c0|Qiyana:ground+water:#ffd36b|Quinn:arrows+crows:#6bb0ff|Rakan:flowers+light:#ffd36b
Rammus:spin+ground:#c9a36b|RekSai:void+ground:#b86bff|Rell:shield+lightning:#c88bff|Renata:poison+bubbles:#b6ff4a|Renekton:blood+slash:#d4252f
Rengar:blades+slash:#ff9a3c|Riven:slash+shock:#7fff8a|Rumble:fire+lightning:#ff8a3c|Ryze:orbs+lightning:#4fa2ff|Samira:bullets+slash:#ff5a5a
Sejuani:ice+ground:#9fdcff|Senna:beam+spirit:#6be0c8|Seraphine:sound+stars:#ff9ad0|Sett:shock+ground:#ff9a3c|Shaco:blades+smoke:#d4252f
Shen:spirit+shield:#4fa2ff|Shyvana:fire+slash:#ff6a1a|Singed:poison+poison:#9cff5a|Sion:ground+spirit:#d4252f|Sivir:blades+shield:#ffd36b
Skarner:ground+lightning:#c88bff|Smolder:fire+fire:#ff8a3c|Sona:sound+sound:#4fd8ff|Soraka:stars+light:#ffd36b|Swain:crows+shadow:#d4252f
Sylas:chains+lightning:#4fa2ff|Syndra:orbs+orbs:#b86bff|TahmKench:water+tongue:#8fe36b|Taliyah:ground+spears:#e8c36b|Talon:blades+blades:#c4c4c4
Taric:light+orbs:#4fd8ff|Teemo:poison+smoke:#9cff5a|Thresh:hook+spirit:#3ff08a|Tristana:bullets+fire:#ffb44a|Trundle:ice+slash:#9fdcff
Tryndamere:slash+blood:#d4252f|TwistedFate:cards+orbs:#ffd36b|Twitch:poison+bullets:#9cff5a|Udyr:spirit+fire:#ff8a3c|Urgot:bullets+chains:#9cff5a
Varus:arrows+void:#d06bff|Vayne:arrows+light:#c4c4ff|Veigar:orbs+stars:#b86bff|Velkoz:beam+void:#b86bff|Vex:shadow+shadow:#6b6bff
Vi:shock+ground:#ff7ad9|Viego:spirit+slash:#3ff0c0|Viktor:beam+lightning:#ffb44a|Vladimir:blood+blood:#d4252f|Volibear:lightning+slash:#8fd8ff
Warwick:blood+slash:#d4252f|Xayah:spears+blades:#ff6aa0|Xerath:lightning+beam:#4fc4ff|XinZhao:spears+spin:#ffd36b|Yasuo:wind+slash:#8fd8ff
Yone:slash+spirit:#d4252f|Yorick:spirit+ground:#6be0c8|Yunara:arrows+spirit:#ff9ad0|Yuumi:stars+flowers:#ffd36b|Zac:poison+ground:#7fff8a
Zed:shadow+kunai:#d4252f|Zeri:lightning+bullets:#9cff5a|Ziggs:fire+bullets:#ffb44a|Zilean:time+orbs:#4fd8ff|Zoe:stars+orbs:#ff9ad0|Zyra:nature+flowers:#ff6aa0`;
const CHAMP_FX = Object.fromEntries(CHAMP_FX_TABLE.trim().split(/[|\n]/).map(x=>x.trim()).filter(Boolean).map(x=>{ const [n,f,c]=x.split(":"); return [n.toLowerCase(), {fx:f.split("+"), col:c}]; }));
const ROLE_FX = {Marksman:["bullets","light"], Mage:["orbs","beam"], Assassin:["shadow","blades"], Tank:["ground","shield"], Fighter:["slash","shock"], Support:["light","stars"]};

function champFxFor(name, alias, tags){
  const k = (alias||name||"").replace(/[^A-Za-z]/g,"").toLowerCase();
  if(CHAMP_FX[k]) return CHAMP_FX[k];
  const r = (tags||[]).find(t=>ROLE_FX[t]);
  return {fx: ROLE_FX[r]||["orbs","light"], col: "#C8AA6E"};
}

/* ---------- desenho ---------- */
const FXM = {
  rng(seed){ let a=seed>>>0; return ()=>{ a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; },
  ease: t=>1-Math.pow(1-t,3),
  glow(c, col, b){ c.shadowColor=col; c.shadowBlur=b; },
};
// cada efeito desenha no tempo t (0..1) da sua parte da animação
const FX_DRAW = {
  chains(c,w,h,t,col,R){ // correntes saindo das bordas e puxando para o centro (W do Aatrox, Q do Thresh)
    const n=4, cx=w*.5, cy=h*.55;
    for(let i=0;i<n;i++){ const a=(i/n)*Math.PI*2+0.6, sx=cx+Math.cos(a)*w*.75, sy=cy+Math.sin(a)*h*.9;
      const reach=Math.min(1,t*2.2), pull=t>0.55?FXM.ease((t-.55)/.45):0;
      const ex=sx+(cx-sx)*reach*(1-pull*0.15), ey=sy+(cy-sy)*reach*(1-pull*0.15);
      const len=Math.hypot(ex-sx,ey-sy), links=Math.max(2,Math.floor(len/14)), ang=Math.atan2(ey-sy,ex-sx);
      c.save(); FXM.glow(c,col,14); c.lineWidth=3; c.strokeStyle=col;
      for(let k=0;k<links;k++){ const f=k/links, x=sx+(ex-sx)*f, y=sy+(ey-sy)*f; c.save(); c.translate(x,y); c.rotate(ang+(k%2?Math.PI/2:0)*0.0);
        c.beginPath(); c.ellipse(0,0,8,k%2?2.5:5,k%2?Math.PI/2:0,0,Math.PI*2); c.stroke(); c.restore(); }
      c.restore(); }
    if(t>0.55){ c.save(); FXM.glow(c,col,30); c.globalAlpha=(1-t)*1.6; c.strokeStyle=col; c.lineWidth=4; c.beginPath(); c.arc(cx,cy,30+(t-.55)*160,0,Math.PI*2); c.stroke(); c.restore(); }
  },
  slash(c,w,h,t,col,R){ // cortes em arco (espadas)
    const cuts=[[-.35,.15],[.25,-.1],[0,.05]];
    cuts.forEach(([ox,oy],i)=>{ const tt=Math.min(1,Math.max(0,(t-i*0.18)/0.5)); if(tt<=0) return;
      const cx=w*(.5+ox*.6), cy=h*(.52+oy), r=Math.min(w,h)*.42, a0=-2.4+i*.9, sweep=2.2*FXM.ease(tt);
      c.save(); c.globalAlpha=1-Math.max(0,tt-.7)/.3; FXM.glow(c,col,24);
      const g=c.createLinearGradient(cx-r,cy-r,cx+r,cy+r); g.addColorStop(0,"#fff"); g.addColorStop(1,col);
      c.strokeStyle=g; c.lineCap="round";
      for(let k=0;k<3;k++){ c.lineWidth=(10-k*3); c.globalAlpha*=0.85; c.beginPath(); c.arc(cx,cy,r-k*6,a0,a0+sweep); c.stroke(); }
      c.restore(); });
  },
  blades(c,w,h,t,col,R,st){ // lâminas e adagas girando
    st.b=st.b||Array.from({length:9},()=>({x:R()*w,y:h+20,vx:(R()-.5)*3,vy:-(4+R()*5),a:R()*6}));
    st.b.forEach(b=>{ b.x+=b.vx*2; b.y+=b.vy*2; b.vy+=0.12; b.a+=0.4;
      c.save(); c.translate(b.x,b.y); c.rotate(b.a); FXM.glow(c,col,12); c.fillStyle="#fff"; c.beginPath(); c.moveTo(0,-16); c.lineTo(4,0); c.lineTo(0,16); c.lineTo(-4,0); c.closePath(); c.fill();
      c.strokeStyle=col; c.lineWidth=2; c.stroke(); c.restore(); });
  },
  fire(c,w,h,t,col,R,st){ st.f=st.f||[]; if(t<.8) for(let i=0;i<3;i++) st.f.push({x:w*(.15+R()*.7),y:h+10,v:2+R()*4,r:5+R()*11,l:1});
    st.f.forEach(p=>{ p.y-=p.v*2; p.x+=Math.sin(p.y*.05)*1.5; p.l-=0.018; });
    st.f=st.f.filter(p=>p.l>0); c.save(); c.globalCompositeOperation="lighter";
    st.f.forEach(p=>{ const g=c.createRadialGradient(p.x,p.y,0,p.x,p.y,p.r*2); g.addColorStop(0,`rgba(255,240,200,${p.l})`); g.addColorStop(.4,col+"cc"); g.addColorStop(1,"transparent"); c.fillStyle=g; c.beginPath(); c.arc(p.x,p.y,p.r*2,0,7); c.fill(); });
    c.restore(); },
  ice(c,w,h,t,col,R,st){ st.i=st.i||Array.from({length:14},()=>({x:R()*w,y:h*(.4+R()*.6),s:10+R()*30,a:(R()-.5)*1.2,d:R()*.4}));
    st.i.forEach(s=>{ const k=Math.max(0,Math.min(1,(t-s.d)/0.35)); if(!k) return; c.save(); c.translate(s.x,s.y); c.rotate(s.a); c.globalAlpha=0.9*(1-Math.max(0,t-.8)/.2);
      FXM.glow(c,col,16); c.fillStyle="#e8fbff"; c.strokeStyle=col; c.lineWidth=2; const L=s.s*FXM.ease(k);
      c.beginPath(); c.moveTo(0,-L); c.lineTo(L*.25,0); c.lineTo(0,L*.3); c.lineTo(-L*.25,0); c.closePath(); c.fill(); c.stroke(); c.restore(); });
  },
  lightning(c,w,h,t,col,R){ if(R()>0.55) return; c.save(); FXM.glow(c,col,22); c.strokeStyle="#fff"; c.lineWidth=2.5;
    for(let k=0;k<2;k++){ let x=w*(.2+R()*.6), y=0; c.beginPath(); c.moveTo(x,y); while(y<h){ x+=(R()-.5)*60; y+=20+R()*30; c.lineTo(x,y); } c.stroke(); }
    c.restore(); },
  orbs(c,w,h,t,col,R,st){ const n=6, cx=w*.5, cy=h*.55, rad=Math.min(w,h)*(.18+.12*Math.sin(t*3));
    for(let i=0;i<n;i++){ const a=t*7+i/n*Math.PI*2, x=cx+Math.cos(a)*rad*1.6, y=cy+Math.sin(a)*rad*.7;
      const g=c.createRadialGradient(x,y,0,x,y,18); g.addColorStop(0,"#fff"); g.addColorStop(.35,col); g.addColorStop(1,"transparent");
      c.save(); c.globalCompositeOperation="lighter"; c.fillStyle=g; c.beginPath(); c.arc(x,y,18,0,7); c.fill(); c.restore(); }
    c.save(); c.globalAlpha=.5*(1-t); c.strokeStyle=col; c.lineWidth=1.5; c.beginPath(); c.ellipse(cx,cy,rad*1.6,rad*.7,0,0,7); c.stroke(); c.restore(); },
  beam(c,w,h,t,col){ const y=h*.55, k=Math.sin(Math.min(1,t)*Math.PI), th=40*k;
    c.save(); c.globalCompositeOperation="lighter"; const g=c.createLinearGradient(0,y-th,0,y+th); g.addColorStop(0,"transparent"); g.addColorStop(.5,col); g.addColorStop(1,"transparent");
    c.fillStyle=g; c.fillRect(0,y-th,w*Math.min(1,t*3),th*2); c.fillStyle=`rgba(255,255,255,${k*.9})`; c.fillRect(0,y-th*.12,w*Math.min(1,t*3),th*.24); c.restore(); },
  nature(c,w,h,t,col,R,st){ st.v=st.v||Array.from({length:5},(_,i)=>({x:w*(.1+i*.2),a:R()*6}));
    c.save(); FXM.glow(c,col,10); c.strokeStyle=col; c.lineWidth=4; c.lineCap="round";
    st.v.forEach(v=>{ c.beginPath(); const L=h*.8*FXM.ease(Math.min(1,t*1.5)); for(let y=0;y<=L;y+=6){ const x=v.x+Math.sin(y*.04+v.a)*24; y?c.lineTo(x,h-y):c.moveTo(x,h-y); } c.stroke();
      for(let y=30;y<L;y+=50){ const x=v.x+Math.sin(y*.04+v.a)*24; c.save(); c.translate(x,h-y); c.rotate(y); c.fillStyle=col; c.beginPath(); c.ellipse(8,0,9,4,0,0,7); c.fill(); c.restore(); } });
    c.restore(); },
  flowers(c,w,h,t,col,R,st){ st.p=st.p||Array.from({length:26},()=>({x:R()*w,y:-20-R()*h*.5,v:1+R()*2,a:R()*6,s:4+R()*5}));
    st.p.forEach(p=>{ p.y+=p.v*2; p.x+=Math.sin(p.y*.03)*1.2; p.a+=.05; c.save(); c.translate(p.x,p.y); c.rotate(p.a); c.fillStyle=col; c.globalAlpha=.9;
      for(let k=0;k<5;k++){ c.rotate(Math.PI*2/5); c.beginPath(); c.ellipse(p.s,0,p.s,p.s*.45,0,0,7); c.fill(); } c.fillStyle="#fff"; c.beginPath(); c.arc(0,0,p.s*.35,0,7); c.fill(); c.restore(); }); },
  water(c,w,h,t,col,R){ c.save(); c.globalAlpha=.75*(1-Math.max(0,t-.7)/.3); FXM.glow(c,col,12);
    for(let k=0;k<3;k++){ c.strokeStyle=k?col:"#e8fbff"; c.lineWidth=5-k; c.beginPath(); const base=h*(1-t*.7)+k*26;
      for(let x=0;x<=w;x+=8){ const y=base+Math.sin(x*.025+t*12+k)*14; x?c.lineTo(x,y):c.moveTo(x,y); } c.stroke(); } c.restore(); },
  bubbles(c,w,h,t,col,R,st){ st.u=st.u||Array.from({length:22},()=>({x:R()*w,y:h+R()*h*.4,r:4+R()*12,v:1+R()*2}));
    st.u.forEach(b=>{ b.y-=b.v*2.4; c.save(); c.strokeStyle=col; c.lineWidth=2; c.globalAlpha=.8; c.beginPath(); c.arc(b.x+Math.sin(b.y*.05)*6,b.y,b.r,0,7); c.stroke(); c.restore(); }); },
  light(c,w,h,t,col){ // coluna de luz descendo do céu e abrindo no chão
    const cx=w*.5, k=Math.sin(Math.min(1,t)*Math.PI), gy=h*.82, bw=w*.09*(.4+k);
    c.save(); c.globalCompositeOperation="lighter";
    const g=c.createLinearGradient(cx-bw*2,0,cx+bw*2,0); g.addColorStop(0,"transparent"); g.addColorStop(.35,col+"55"); g.addColorStop(.5,`rgba(255,250,225,${.85*k})`); g.addColorStop(.65,col+"55"); g.addColorStop(1,"transparent");
    c.globalAlpha=k; c.fillStyle=g; c.fillRect(cx-bw*2,0,bw*4,gy);
    const r=c.createRadialGradient(cx,gy,0,cx,gy,w*.3); r.addColorStop(0,`rgba(255,250,225,${.8*k})`); r.addColorStop(.3,col+"66"); r.addColorStop(1,"transparent");
    c.fillStyle=r; c.beginPath(); c.ellipse(cx,gy,w*.3,h*.1,0,0,7); c.fill();
    c.strokeStyle=col; c.lineWidth=2; c.globalAlpha=k*(1-t); c.beginPath(); c.ellipse(cx,gy,w*.1+t*w*.25,h*.03+t*h*.08,0,0,7); c.stroke();
    c.restore(); },
  void(c,w,h,t,col,R,st){ st.k=st.k||Array.from({length:10},(_,i)=>({x:w*(.08+i*.09+R()*.04),hh:40+R()*120,d:R()*.4}));
    c.save(); FXM.glow(c,col,18); st.k.forEach(k=>{ const e=Math.max(0,Math.min(1,(t-k.d)/.3)); if(!e) return; const H=k.hh*FXM.ease(e)*(t>.75?1-(t-.75)/.25:1);
      c.fillStyle=col; c.beginPath(); c.moveTo(k.x-10,h); c.lineTo(k.x,h-H); c.lineTo(k.x+10,h); c.closePath(); c.fill(); });
    c.globalAlpha=.25*(1-t); c.fillStyle=col; c.beginPath(); c.ellipse(w*.5,h*.55,80*t+20,30*t+8,0,0,7); c.fill(); c.restore(); },
  blood(c,w,h,t,col,R,st){ st.d=st.d||Array.from({length:30},()=>({x:w*.5,y:h*.5,vx:(R()-.5)*16,vy:(R()-.8)*12,r:2+R()*5}));
    if(t<.1) return; st.d.forEach(p=>{ p.x+=p.vx; p.y+=p.vy; p.vy+=.5; c.save(); c.fillStyle=col; c.globalAlpha=.85; c.beginPath(); c.arc(p.x,p.y,p.r,0,7); c.fill(); c.restore(); });
    FX_DRAW.slash(c,w,h,Math.min(1,t*1.4),col,R); },
  bullets(c,w,h,t,col,R,st){ st.t=st.t||[]; if(R()>.45) st.t.push({y:h*(.25+R()*.6),x:-40,v:30+R()*20});
    c.save(); FXM.glow(c,col,10); st.t.forEach(b=>{ b.x+=b.v; const g=c.createLinearGradient(b.x-90,0,b.x,0); g.addColorStop(0,"transparent"); g.addColorStop(1,col); c.strokeStyle=g; c.lineWidth=3; c.beginPath(); c.moveTo(b.x-90,b.y); c.lineTo(b.x,b.y); c.stroke(); c.fillStyle="#fff"; c.beginPath(); c.arc(b.x,b.y,3,0,7); c.fill(); });
    st.t=st.t.filter(b=>b.x<w+100); c.restore(); },
  arrows(c,w,h,t,col,R,st){ st.a=st.a||[]; if(R()>.6) st.a.push({x:-30,y:h*(.2+R()*.6),v:22+R()*10,a:(R()-.5)*.2});
    c.save(); FXM.glow(c,col,10); st.a.forEach(p=>{ p.x+=p.v; p.y+=p.a*p.v; c.save(); c.translate(p.x,p.y); c.rotate(p.a); c.strokeStyle=col; c.lineWidth=2.5; c.beginPath(); c.moveTo(-40,0); c.lineTo(0,0); c.stroke();
      c.fillStyle="#fff"; c.beginPath(); c.moveTo(8,0); c.lineTo(-4,-5); c.lineTo(-4,5); c.closePath(); c.fill(); c.restore(); }); st.a=st.a.filter(p=>p.x<w+50); c.restore(); },
  ground(c,w,h,t,col,R,st){ // chão rachando com brilho por dentro e pedras voando
    const cx=w*.5, y=h*.9;
    st.r=st.r||Array.from({length:16},()=>({x:cx,y,vx:(R()-.5)*14,vy:-4-R()*10,s:5+R()*12,a:R()*6,sh:R()}));
    st.k=st.k||Array.from({length:7},(_,i)=>{ const a=Math.PI+(i+.5)/7*Math.PI; let x=0, yy=0; const pts=[[0,0]];
      for(let s2=0;s2<7;s2++){ x+=Math.cos(a+(R()-.5)*.6)*w*.06; yy+=Math.sin(a)*h*.02+(R()-.5)*4; pts.push([x,yy]); } return pts; });
    const k=Math.min(1,t*2.2), fade=1-Math.max(0,t-.75)/.25;
    c.save(); c.globalAlpha=fade; c.lineJoin="round";
    st.k.forEach(pts=>{ const n=Math.max(1,Math.round(k*(pts.length-1)));
      for(const [lw,cl,b] of [[7,"#2a1d10",0],[3,col,14],[1.2,"#fff6d8",6]]){ c.lineWidth=lw; c.strokeStyle=cl; FXM.glow(c,col,b); c.beginPath();
        for(let i=0;i<=n;i++){ const [px,py]=pts[i]; i?c.lineTo(cx+px,y+py):c.moveTo(cx+px,y+py); } c.stroke(); } });
    c.shadowBlur=0;
    if(t>.12) st.r.forEach(r=>{ r.x+=r.vx; r.y+=r.vy; r.vy+=.6; r.a+=.1; c.save(); c.translate(r.x,r.y); c.rotate(r.a); c.fillStyle=r.sh>.5?"#7a6a52":"#5b4c38";
      c.beginPath(); c.moveTo(-r.s/2,-r.s/3); c.lineTo(r.s/3,-r.s/2); c.lineTo(r.s/2,r.s/4); c.lineTo(-r.s/4,r.s/2); c.closePath(); c.fill(); c.restore(); });
    c.restore(); },
  shock(c,w,h,t,col){ const cx=w*.5, cy=h*.55; c.save(); FXM.glow(c,col,20);
    for(let k=0;k<3;k++){ const tt=t-k*.12; if(tt<=0) continue; c.globalAlpha=Math.max(0,1-tt*1.3); c.strokeStyle=k?col:"#fff"; c.lineWidth=6-k*2; c.beginPath(); c.arc(cx,cy,tt*Math.max(w,h)*.7,0,7); c.stroke(); }
    c.restore(); },
  shield(c,w,h,t,col){ const cx=w*.5, cy=h*.55, r=Math.min(w,h)*.32*FXM.ease(Math.min(1,t*2)); c.save(); FXM.glow(c,col,24); c.globalAlpha=1-Math.max(0,t-.7)/.3;
    c.strokeStyle=col; c.lineWidth=4; c.beginPath(); for(let i=0;i<6;i++){ const a=i/6*Math.PI*2-Math.PI/2; i?c.lineTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r):c.moveTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r); } c.closePath(); c.stroke();
    c.fillStyle=col+"22"; c.fill(); c.restore(); },
  spin(c,w,h,t,col){ const cx=w*.5, cy=h*.6; c.save(); FXM.glow(c,col,18); for(let k=0;k<4;k++){ const a0=t*18+k*Math.PI/2; c.strokeStyle=k%2?col:"#fff"; c.lineWidth=5; c.globalAlpha=.8;
    c.beginPath(); c.ellipse(cx,cy,Math.min(w,h)*.38,Math.min(w,h)*.12,0,a0,a0+1.1); c.stroke(); } c.restore(); },
  wind(c,w,h,t,col){ c.save(); FXM.glow(c,col,10); c.strokeStyle=col; c.lineWidth=3; c.globalAlpha=.8;
    for(let k=0;k<6;k++){ c.beginPath(); const cy=h*(.2+k*.13), off=((t*1.6+k*.17)%1)*w*1.4-w*.2; for(let x=-80;x<=80;x+=8){ const y=cy+Math.sin((x+off)*.04)*10; x>-80?c.lineTo(off+x,y):c.moveTo(off+x,y); } c.stroke();
      c.beginPath(); c.arc(off+90,cy-12,12,Math.PI*.5,Math.PI*2); c.stroke(); } c.restore(); },
  poison(c,w,h,t,col,R,st){ FX_DRAW.bubbles(c,w,h,t,col,R,st); c.save(); c.globalAlpha=.18*(1-t); c.fillStyle=col; c.fillRect(0,h*.55,w,h*.45); c.restore(); },
  spirit(c,w,h,t,col,R,st){ st.g=st.g||Array.from({length:12},()=>({x:R()*w,y:h+R()*80,v:1.5+R()*2,ph:R()*6}));
    c.save(); c.globalCompositeOperation="lighter"; st.g.forEach(g=>{ g.y-=g.v*2.2; const x=g.x+Math.sin(g.y*.03+g.ph)*20; const gr=c.createRadialGradient(x,g.y,0,x,g.y,26); gr.addColorStop(0,"rgba(255,255,255,.8)"); gr.addColorStop(.3,col); gr.addColorStop(1,"transparent");
      c.fillStyle=gr; c.beginPath(); c.ellipse(x,g.y,14,26,0,0,7); c.fill(); }); c.restore(); },
  stars(c,w,h,t,col,R,st){ st.z=st.z||Array.from({length:34},()=>({x:R()*w,y:R()*h,s:2+R()*4,d:R()}));
    c.save(); c.globalCompositeOperation="lighter"; st.z.forEach(z=>{ const a=Math.max(0,Math.sin((t-z.d*.5)*Math.PI*2)); if(!a) return; c.globalAlpha=a; c.fillStyle="#fff"; FXM.glow(c,col,12);
      c.beginPath(); for(let i=0;i<4;i++){ const ang=i*Math.PI/2; c.lineTo(z.x+Math.cos(ang)*z.s*2,z.y+Math.sin(ang)*z.s*2); c.lineTo(z.x+Math.cos(ang+Math.PI/4)*z.s*.5,z.y+Math.sin(ang+Math.PI/4)*z.s*.5); } c.closePath(); c.fill(); }); c.restore(); },
  moon(c,w,h,t,col){ const cx=w*.5, cy=h*.45, r=Math.min(w,h)*.2; c.save(); FXM.glow(c,col,30); c.globalAlpha=Math.sin(Math.min(1,t)*Math.PI); c.fillStyle=col;
    c.beginPath(); c.arc(cx,cy,r,0,7); c.fill(); c.globalCompositeOperation="destination-out"; c.beginPath(); c.arc(cx+r*.45,cy-r*.15,r*.9,0,7); c.fill(); c.restore(); },
  hearts(c,w,h,t,col,R,st){ st.h=st.h||Array.from({length:12},()=>({x:R()*w,y:h+R()*60,v:1.5+R()*2,s:6+R()*8}));
    st.h.forEach(p=>{ p.y-=p.v*2.4; c.save(); c.translate(p.x,p.y); c.scale(p.s/10,p.s/10); c.fillStyle=col; FXM.glow(c,col,10); c.beginPath(); c.moveTo(0,4); c.bezierCurveTo(-10,-4,-6,-12,0,-6); c.bezierCurveTo(6,-12,10,-4,0,4); c.fill(); c.restore(); }); },
  cards(c,w,h,t,col,R,st){ st.c=st.c||Array.from({length:8},(_,i)=>({x:-40-i*60,y:h*(.3+R()*.4),a:R()*6}));
    st.c.forEach(p=>{ p.x+=26; p.a+=.25; c.save(); c.translate(p.x,p.y); c.rotate(p.a); FXM.glow(c,col,14); c.fillStyle="#fff"; c.fillRect(-9,-13,18,26); c.strokeStyle=col; c.lineWidth=2; c.strokeRect(-9,-13,18,26); c.restore(); }); },
  crows(c,w,h,t,col,R,st){ st.w=st.w||Array.from({length:14},()=>({x:w*.5,y:h*.6,vx:(R()-.5)*14,vy:-2-R()*6,f:R()*6}));
    st.w.forEach(b=>{ b.x+=b.vx; b.y+=b.vy; b.f+=.5; c.save(); c.translate(b.x,b.y); c.fillStyle="#111"; c.strokeStyle=col; c.lineWidth=1.5; const fl=Math.sin(b.f)*6;
      c.beginPath(); c.moveTo(-12,fl); c.quadraticCurveTo(-4,-4,0,0); c.quadraticCurveTo(4,-4,12,fl); c.lineTo(0,4); c.closePath(); c.fill(); c.stroke(); c.restore(); }); },
  sound(c,w,h,t,col){ const cx=w*.5, cy=h*.6; c.save(); FXM.glow(c,col,14); c.strokeStyle=col; c.lineWidth=3;
    for(let k=0;k<5;k++){ const r=((t*1.5+k*.2)%1)*Math.max(w,h)*.5; c.globalAlpha=1-r/(Math.max(w,h)*.5); c.beginPath(); c.arc(cx,cy,r,0,7); c.stroke(); }
    c.globalAlpha=1; c.beginPath(); for(let x=0;x<w;x+=6){ const y=cy+Math.sin(x*.05+t*30)*18*Math.sin(t*Math.PI); x?c.lineTo(x,y):c.moveTo(x,y); } c.stroke(); c.restore(); },
  time(c,w,h,t,col){ const cx=w*.5, cy=h*.55, r=Math.min(w,h)*.3; c.save(); FXM.glow(c,col,18); c.strokeStyle=col; c.lineWidth=3; c.globalAlpha=Math.sin(Math.min(1,t)*Math.PI);
    c.beginPath(); c.arc(cx,cy,r,0,7); c.stroke(); for(let i=0;i<12;i++){ const a=i/12*Math.PI*2; c.beginPath(); c.moveTo(cx+Math.cos(a)*r*.85,cy+Math.sin(a)*r*.85); c.lineTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r); c.stroke(); }
    const a=-t*Math.PI*6; c.lineWidth=4; c.beginPath(); c.moveTo(cx,cy); c.lineTo(cx+Math.cos(a)*r*.75,cy+Math.sin(a)*r*.75); c.stroke(); c.restore(); },
  sand(c,w,h,t,col,R,st){ FX_DRAW.wind(c,w,h,t,col); FX_DRAW.ground(c,w,h,t,col,R,st); },
  paint(c,w,h,t,col,R,st){ FX_DRAW.water(c,w,h,t,col,R); FX_DRAW.stars(c,w,h,t,col,R,st); },
  net(c,w,h,t,col){ const cx=w*.5, cy=h*.5, r=Math.min(w,h)*.35*FXM.ease(Math.min(1,t*2)); c.save(); c.strokeStyle=col; c.lineWidth=2; c.globalAlpha=1-Math.max(0,t-.7)/.3;
    for(let i=-4;i<=4;i++){ c.beginPath(); c.moveTo(cx+i*r/4,cy-r); c.lineTo(cx+i*r/4,cy+r); c.stroke(); c.beginPath(); c.moveTo(cx-r,cy+i*r/4); c.lineTo(cx+r,cy+i*r/4); c.stroke(); } c.restore(); },
  shadow(c,w,h,t,col,R,st){ // sombra viva: fiapos escuros subindo como chama, com a borda na cor do campeão
    st.s=st.s||Array.from({length:26},()=>({x:w*(.1+R()*.8),y:h+R()*60,v:1.2+R()*1.8,L:40+R()*70,ph:R()*6,d:R()*.35}));
    c.save(); const fade=1-Math.max(0,t-.75)/.25;
    const vg=c.createRadialGradient(w*.5,h*.55,Math.min(w,h)*.15,w*.5,h*.55,Math.max(w,h)*.7); vg.addColorStop(0,"transparent"); vg.addColorStop(1,`rgba(4,2,12,${.55*fade*Math.min(1,t*4)})`);
    c.fillStyle=vg; c.fillRect(0,0,w,h);
    st.s.forEach(p=>{ if(t<p.d) return; p.y-=p.v*2.2; const sway=Math.sin(p.y*.03+p.ph)*14;
      c.globalAlpha=.8*fade; c.lineCap="round";
      const g=c.createLinearGradient(0,p.y,0,p.y+p.L); g.addColorStop(0,"transparent"); g.addColorStop(.3,col); g.addColorStop(1,"transparent");
      c.strokeStyle=g; c.lineWidth=7; c.beginPath(); c.moveTo(p.x+sway,p.y); c.quadraticCurveTo(p.x-sway,p.y+p.L*.5,p.x+sway*.5,p.y+p.L); c.stroke();
      c.strokeStyle="rgba(6,3,14,.7)"; c.lineWidth=3; c.stroke(); });
    c.restore(); },
  smoke(c,w,h,t,col,R,st){ // névoa que fecha num anel (W da Akali, granada do Graves): fumaça macia, sem manchas pretas
    const cx=w*.5, cy=h*.58, rad=Math.min(w,h)*(.18+.3*FXM.ease(Math.min(1,t*1.6)));
    st.m=st.m||Array.from({length:70},()=>({a:R()*Math.PI*2,r:.75+R()*.5,s:18+R()*26,ph:R()*6,sp:(R()-.5)*.6}));
    c.save(); const fade=1-Math.max(0,t-.72)/.28;
    st.m.forEach(m=>{ const a=m.a+t*m.sp, x=cx+Math.cos(a)*rad*m.r*1.5, y=cy+Math.sin(a)*rad*m.r*.62+Math.sin(t*6+m.ph)*4, r=m.s*(.7+t*.6);
      const g=c.createRadialGradient(x,y,0,x,y,r); g.addColorStop(0,col+"55"); g.addColorStop(.55,col+"22"); g.addColorStop(1,"transparent");
      c.globalAlpha=fade; c.fillStyle=g; c.beginPath(); c.arc(x,y,r,0,7); c.fill(); });
    c.globalAlpha=.35*fade; c.strokeStyle=col; c.lineWidth=1.5; FXM.glow(c,col,16); c.beginPath(); c.ellipse(cx,cy,rad*1.5,rad*.62,0,0,7); c.stroke();
    c.restore(); },
  kunai(c,w,h,t,col,R,st){ // leque de kunais (Q da Akali) e uma shuriken girando (E da Akali, Q do Zed)
    const ox=w*.04, oy=h*.62;
    for(let i=0;i<5;i++){ const a=-.36+i*.15, k=FXM.ease(Math.min(1,Math.max(0,(t-i*.03)/.45))), d=k*w*.8;
      const x=ox+Math.cos(a)*d, y=oy+Math.sin(a)*d*.9; if(k<=0||t>.85) continue;
      c.save(); c.globalAlpha=1-Math.max(0,t-.6)/.25; FXM.glow(c,col,14);
      const g=c.createLinearGradient(x-Math.cos(a)*80,y-Math.sin(a)*72,x,y); g.addColorStop(0,"transparent"); g.addColorStop(1,col);
      c.strokeStyle=g; c.lineWidth=2.5; c.beginPath(); c.moveTo(x-Math.cos(a)*80,y-Math.sin(a)*72); c.lineTo(x,y); c.stroke();
      c.translate(x,y); c.rotate(a); c.fillStyle="#f4fbff"; c.beginPath(); c.moveTo(16,0); c.lineTo(2,-4.5); c.lineTo(-6,0); c.lineTo(2,4.5); c.closePath(); c.fill();
      c.strokeStyle=col; c.lineWidth=2; c.beginPath(); c.moveTo(-6,0); c.lineTo(-14,0); c.stroke(); c.beginPath(); c.arc(-17,0,3,0,7); c.stroke(); c.restore(); }
    const k2=Math.max(0,(t-.35)/.65); if(k2>0){ const x=w*(1.05-k2*1.1), y=h*(.3+Math.sin(k2*Math.PI)*.12);
      c.save(); c.translate(x,y); c.rotate(k2*30); FXM.glow(c,col,18); c.fillStyle="#f4fbff"; c.strokeStyle=col; c.lineWidth=2;
      c.beginPath(); for(let i=0;i<4;i++){ const a=i*Math.PI/2; c.lineTo(Math.cos(a)*20,Math.sin(a)*20); c.lineTo(Math.cos(a+Math.PI/4)*6,Math.sin(a+Math.PI/4)*6); } c.closePath(); c.fill(); c.stroke();
      c.fillStyle="#111a24"; c.beginPath(); c.arc(0,0,3,0,7); c.fill(); c.restore(); } },
  spears(c,w,h,t,col,R,st){ // lanças de verdade: haste longa e ponta em folha, arremessadas em arco
    st.l=st.l||Array.from({length:3},(_,i)=>({d:i*.14,y0:h*(.35+i*.18),arc:30+R()*30}));
    st.l.forEach(s=>{ const k=Math.max(0,Math.min(1,(t-s.d)/.55)); if(!k) return; const e=FXM.ease(k), x=-60+e*(w+140), y=s.y0-Math.sin(e*Math.PI)*s.arc, a=Math.atan2(-Math.cos(e*Math.PI)*s.arc*Math.PI, w+140)*.6;
      c.save(); c.translate(x,y); c.rotate(-a); FXM.glow(c,col,12);
      c.strokeStyle="#8a6a44"; c.lineWidth=4; c.beginPath(); c.moveTo(-90,0); c.lineTo(0,0); c.stroke();
      c.fillStyle="#f4f0e4"; c.strokeStyle=col; c.lineWidth=2; c.beginPath(); c.moveTo(26,0); c.quadraticCurveTo(8,-9,-4,0); c.quadraticCurveTo(8,9,26,0); c.fill(); c.stroke();
      c.globalAlpha=.5; c.strokeStyle=col; c.lineWidth=2; c.beginPath(); c.moveTo(-90,0); c.lineTo(-170,0); c.stroke(); c.restore(); }); },
  hook(c,w,h,t,col,R){ // um gancho só, lançado e puxando de volta (Q do Blitzcrank, do Thresh, do Pyke)
    const sx=-20, sy=h*.62, ex=w*.62, out=t<.5?FXM.ease(t/.5):1-FXM.ease((t-.5)/.5)*.85, x=sx+(ex-sx)*out, y=sy-Math.sin(out*Math.PI)*18;
    c.save(); FXM.glow(c,col,14); c.strokeStyle=col; c.lineWidth=2.5;
    const n=Math.max(2,Math.floor((x-sx)/12)); for(let k=0;k<n;k++){ const f=k/n; c.beginPath(); c.ellipse(sx+(x-sx)*f,sy+(y-sy)*f,6,k%2?1.5:3.5,0,0,7); c.stroke(); }
    c.translate(x,y); c.lineWidth=5; c.strokeStyle="#f4f0e4"; c.beginPath(); c.moveTo(0,0); c.lineTo(14,0); c.arc(14,12,12,-Math.PI/2,Math.PI*.75); c.stroke();
    c.lineWidth=2; c.strokeStyle=col; c.stroke(); c.restore();
    if(t>.45&&t<.65){ c.save(); c.globalAlpha=1-(t-.45)/.2; FXM.glow(c,col,24); c.strokeStyle="#fff"; c.lineWidth=3; c.beginPath(); c.arc(ex+14,sy,10+(t-.45)*200,0,7); c.stroke(); c.restore(); } },
  rope(c,w,h,t,col,R){ // corda com peso, girando e laçando (urso do Kled, gancho do Akshan)
    const ax=w*.2, ay=h*.15, L=h*.55, a=Math.sin(t*Math.PI*2.2)*1.1, x=ax+Math.sin(a)*L, y=ay+Math.cos(a)*L;
    c.save(); c.strokeStyle="#c9a36b"; c.lineWidth=3; c.setLineDash([7,4]); c.beginPath(); c.moveTo(ax,ay); c.quadraticCurveTo((ax+x)/2+20,(ay+y)/2+20,x,y); c.stroke(); c.setLineDash([]);
    FXM.glow(c,col,16); c.fillStyle=col; c.beginPath(); c.arc(x,y,9,0,7); c.fill(); c.restore(); },
  tentacles(c,w,h,t,col,R,st){ // tentáculos grossos que sobem do chão e se curvam (Illaoi)
    st.q=st.q||Array.from({length:4},(_,i)=>({x:w*(.15+i*.23),ph:R()*6,d:i*.08}));
    c.save(); FXM.glow(c,col,12);
    st.q.forEach(q=>{ const k=FXM.ease(Math.max(0,Math.min(1,(t-q.d)/.45)))*(t>.8?1-(t-.8)/.2:1); if(k<=0) return; const H=h*.75*k, pts=[];
      for(let i=0;i<=20;i++){ const f=i/20; pts.push([q.x+Math.sin(f*3+q.ph+t*4)*30*f, h-H*f]); }
      for(let i=0;i<20;i++){ const f=i/20, wd=(1-f)*22+3; c.strokeStyle=i%2?col:"#2a5e3a"; c.lineWidth=wd; c.lineCap="round"; c.beginPath(); c.moveTo(...pts[i]); c.lineTo(...pts[i+1]); c.stroke(); }
      c.fillStyle="#e8ffe8"; for(let i=2;i<18;i+=3){ const [x,y]=pts[i]; c.beginPath(); c.arc(x+(1-i/20)*7,y,2.5,0,7); c.fill(); } });
    c.restore(); },
  tongue(c,w,h,t,col){ // língua que estica, agarra e volta (Q do Tahm Kench)
    const out=t<.45?FXM.ease(t/.45):1-FXM.ease((t-.45)/.55), sx=0, sy=h*.6, ex=w*.75*out;
    c.save(); c.lineCap="round"; c.strokeStyle="#c04a6a"; c.lineWidth=14; c.beginPath(); c.moveTo(sx,sy); c.quadraticCurveTo(ex*.5,sy-40*out,ex,sy); c.stroke();
    c.strokeStyle="#ff9ab4"; c.lineWidth=5; c.stroke(); FXM.glow(c,col,14); c.fillStyle="#e0607e"; c.beginPath(); c.ellipse(ex,sy,16,12,0,0,7); c.fill(); c.restore(); },
  bandages(c,w,h,t,col,R,st){ // faixas de múmia (Amumu): uma faixa lançada (Q) e faixas se desenrolando em espiral (R)
    const cx=w*.5, cy=h*.56, cloth="#e6dcc0", dark="#a89a74", fade=1-Math.max(0,t-.8)/.2;
    const strip=(pts,wd)=>{ c.lineCap="round"; c.lineJoin="round"; c.strokeStyle=dark; c.lineWidth=wd+3; c.beginPath(); pts.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p)); c.stroke();
      c.strokeStyle=cloth; c.lineWidth=wd; c.stroke(); c.strokeStyle="rgba(120,100,70,.55)"; c.lineWidth=1; c.setLineDash([2,7]); c.stroke(); c.setLineDash([]); };
    c.save(); c.globalAlpha=fade;
    const q=FXM.ease(Math.min(1,t/.35)), qx=-20+q*(cx+20);   // a faixa lançada, ondulando
    const qp=[]; for(let x=-20;x<=qx;x+=10) qp.push([x,cy+Math.sin(x*.05-t*14)*10]); if(qp.length>1) strip(qp,9);
    if(t>.3){ const k=FXM.ease(Math.min(1,(t-.3)/.5)), n=6;   // a maldição: faixas girando para fora
      for(let i=0;i<n;i++){ const base=i/n*Math.PI*2+t*2, pts=[];
        for(let f=0;f<=1;f+=.05){ const r=f*Math.min(w,h)*.55*k, a=base+f*2.4; pts.push([cx+Math.cos(a)*r*1.4,cy+Math.sin(a)*r*.8+Math.sin(f*12+t*10)*4]); }
        strip(pts,7); }
      FXM.glow(c,col,30); c.globalAlpha=fade*.5*(1-k*.5); c.fillStyle=col; c.beginPath(); c.arc(cx,cy,26+k*20,0,7); c.fill(); }
    c.restore(); },
  tears(c,w,h,t,col,R,st){ // lágrimas caindo (Amumu)
    st.e=st.e||Array.from({length:22},()=>({x:R()*w,y:-R()*h*.6,v:2+R()*2.5,s:4+R()*4}));
    c.save(); FXM.glow(c,col,10); st.e.forEach(d=>{ d.y+=d.v*2.4; if(d.y>h+20) return; c.fillStyle=col; c.globalAlpha=.85;
      c.beginPath(); c.moveTo(d.x,d.y-d.s*2.2); c.quadraticCurveTo(d.x+d.s,d.y,d.x,d.y+d.s); c.quadraticCurveTo(d.x-d.s,d.y,d.x,d.y-d.s*2.2); c.fill();
      c.fillStyle="#fff"; c.globalAlpha=.7; c.beginPath(); c.arc(d.x-d.s*.3,d.y,d.s*.25,0,7); c.fill(); }); c.restore(); },
  spider(c,w,h,t,col,R,st){ // patas descendo pelos fios (Elise)
    st.p=st.p||Array.from({length:6},()=>({x:R()*w,d:R()*.3}));
    c.save(); c.strokeStyle=col; FXM.glow(c,col,10); st.p.forEach(p=>{ const k=FXM.ease(Math.max(0,Math.min(1,(t-p.d)/.5))); const y=k*h*.6;
      c.lineWidth=1; c.beginPath(); c.moveTo(p.x,0); c.lineTo(p.x,y); c.stroke(); c.fillStyle="#120408"; c.beginPath(); c.ellipse(p.x,y,7,9,0,0,7); c.fill(); c.lineWidth=2;
      for(let i=0;i<4;i++) for(const sd of [-1,1]){ c.beginPath(); c.moveTo(p.x,y); c.lineTo(p.x+sd*14,y-8+i*6); c.lineTo(p.x+sd*20,y+i*7); c.stroke(); } }); c.restore(); },
};

let FX_RUN = null;

/* Camada Three.js por cima do desenho 2D de cada efeito: onda de choque e faíscas na cor do campeão,
   com mistura aditiva (brilho de verdade, o que o 2D não faz bem). Um único WebGLRenderer reaproveitado:
   o WebView2 limita quantos contextos WebGL existem ao mesmo tempo. Sem WebGL, fica só o 2D. */
let FX3;  // criado na primeira animação depois que o Three.js carregou
const makeFX3 = () => {
  if(!window.THREE) return null;
  const T = THREE; let r;
  try{ r = new T.WebGLRenderer({alpha:true, antialias:true, powerPreference:"low-power"}); }catch(e){ return null; }
  r.setClearColor(0, 0); r.domElement.className = "champ-fx champ-fx3";
  const scene = new T.Scene(), cam = new T.OrthographicCamera(0, 1, 0, 1, -10, 10);
  const MAX = 600, pos = new Float32Array(MAX*3), sz = new Float32Array(MAX), al = new Float32Array(MAX);
  const geo = new T.BufferGeometry();
  geo.setAttribute("position", new T.BufferAttribute(pos, 3)); geo.setAttribute("size", new T.BufferAttribute(sz, 1)); geo.setAttribute("alpha", new T.BufferAttribute(al, 1));
  const col = {value: new T.Color("#ffffff")};
  const pm = new T.ShaderMaterial({uniforms:{col, dpr:{value:1}}, transparent:true, depthWrite:false, blending:T.AdditiveBlending,
    vertexShader:`attribute float size; attribute float alpha; varying float vA; uniform float dpr; void main(){ vA=alpha; gl_PointSize=size*dpr; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
    fragmentShader:`uniform vec3 col; varying float vA; void main(){ float d=length(gl_PointCoord-.5)*2.; float a=smoothstep(1.,0.,d); gl_FragColor=vec4(mix(col,vec3(1.),a*a*.6)*a*vA, a*vA); }`});
  const points = new T.Points(geo, pm); points.frustumCulled = false; scene.add(points);
  const rings = [0,1,2].map(() => { const m = new T.Mesh(new T.RingGeometry(.86, 1, 96), new T.MeshBasicMaterial({color:0xffffff, transparent:true, blending:T.AdditiveBlending, depthWrite:false}));
    m.visible = false; scene.add(m); return m; });
  // direção das faíscas por tipo de efeito: fogo sobe, gelo cai, raio é rápido e espalhado...
  const FLOW = {fire:[0,-1.6], light:[0,-1], spirit:[0,-1.2], smoke:[0,-.8], nature:[0,-.6], flowers:[0,-.5], ice:[0,1.2], water:[0,.9], tears:[0,1.3],
    ground:[0,.6], sand:[0,.8], wind:[1.4,0], arrows:[2,0], bullets:[2.2,0], spears:[1.8,0], lightning:[0,0], void:[0,0], shadow:[0,-.4]};
  return {
    play(host, fx, color, per){
      const W = host.clientWidth, H = host.clientHeight, dpr = Math.min(2, window.devicePixelRatio||1);
      r.setPixelRatio(dpr); r.setSize(W, H); pm.uniforms.dpr.value = dpr;
      cam.right = W; cam.bottom = H; cam.updateProjectionMatrix();
      col.value.set(color); rings.forEach(m => m.material.color.set(color));
      host.appendChild(r.domElement); r.domElement.classList.remove("out");
      const P = [];
      fx.forEach((f, i) => {
        const [fx_, fy_] = FLOW[f] || [0, -.3], n = f === "lightning" ? 90 : 60, cx = W*(.35 + .3*((i*37)%10)/10), cy = H*.55;
        for(let k=0;k<n;k++){ const a = Math.random()*6.283, sp = Math.random()*3.2 + .6;
          P.push({t0: i*per*.75 + Math.random()*per*.35, x: cx + (Math.random()-.5)*W*.3, y: cy + (Math.random()-.5)*H*.3,
            vx: Math.cos(a)*sp + fx_*2, vy: Math.sin(a)*sp + fy_*2, s: Math.random()*9 + 4, life: Math.random()*.5 + .6, flick: f === "lightning"}); }
      });
      const start = performance.now(), total = per*fx.length + 500;
      let raf = 0, alive = true;
      const frame = now => {
        if(!alive) return;
        const el = now - start; let k = 0;
        for(const p of P){ const t = (el - p.t0)/1000; if(t < 0 || t > p.life || k >= MAX) continue;
          const life = 1 - t/p.life;
          pos[k*3] = p.x + p.vx*t*60*(1 - t*.5); pos[k*3+1] = p.y + p.vy*t*60*(1 - t*.5); pos[k*3+2] = 0;
          sz[k] = p.s*(.4 + .6*life); al[k] = life*(p.flick ? (Math.random() < .5 ? 1 : .25) : 1); k++; }
        geo.setDrawRange(0, k); ["position","size","alpha"].forEach(a => geo.attributes[a].needsUpdate = true);
        rings.forEach((m, i) => { const t = (el - i*per*.75)/700; m.visible = i < fx.length && t > 0 && t < 1;
          if(!m.visible) return; const e = 1 - Math.pow(1 - t, 3), R = Math.max(W, H)*.55*e + 10;
          m.position.set(W*.5, H*.55, 0); m.scale.set(R, R, 1); m.material.opacity = (1 - t)*.55; });
        r.render(scene, cam);
        if(el < total) raf = requestAnimationFrame(frame); else stop();
      };
      const stop = () => { if(!alive) return; alive = false; cancelAnimationFrame(raf); r.domElement.classList.add("out");
        setTimeout(() => { if(!alive) r.domElement.remove(); }, 400); };
      raf = requestAnimationFrame(frame);
      return stop;
    },
  };
};
function getFX3(){
  if(FX3 !== undefined) return FX3;
  if(!window.THREE){ if(window.loadThree) loadThree().catch(()=>{}); return null; }
  return FX3 = makeFX3();
}

/* ---------- pacote de animações por campeão (ui/vendor/champ-fx): uma animação feita para cada um ----------
   Cada campeão tem um .css e um .js próprios, carregados só quando aparecem (não pesa na abertura do app).
   Quem não estiver no pacote continua com o efeito desenhado acima. */
const PACK = {loaded: {}, slugs: new Set(window.CHAMP_FX_SLUGS || [])};
function packSlug(name, alias){
  const n = String(name||"").normalize("NFD").replace(/[^A-Za-z]/g,"").toLowerCase(), a = String(alias||"").toLowerCase();
  const k = n.startsWith("nunu") ? "nunu" : a === "monkeyking" ? "wukong" : n;
  const slug = [...PACK.slugs].find(s => s.replace(/-/g,"") === k);
  return slug || null;
}
function loadPack(slug){
  if(PACK.loaded[slug]) return PACK.loaded[slug];
  return PACK.loaded[slug] = new Promise((ok, fail) => {
    const base = "vendor/champ-fx/champions/" + slug;
    const css = document.createElement("link"); css.rel = "stylesheet"; css.href = base + ".css"; document.head.appendChild(css);
    const js = document.createElement("script"); js.src = base + ".js";
    js.onload = () => ok(slug); js.onerror = () => { delete PACK.loaded[slug]; fail(); }; document.head.appendChild(js);
  });
}
const packOff = () => (typeof FX!=="undefined" && FX.lite) || document.body.classList.contains("fx-min");
// liga a animação do pacote num elemento (a foto grande do campeão, o card da grade); devolve false se não tem
function packFx(el, name, alias){
  const slug = packSlug(name, alias);
  if(!el || !slug || !window.ChampFX || packOff()) return false;
  if(el._pack){ el._pack.activate(); return true; }
  el.classList.add("champ-card"); el.dataset.champ = slug;
  loadPack(slug).then(() => {
    if(!el.isConnected || el._pack || !ChampFX.registry[slug]) return;
    el._pack = ChampFX.attach(el, {trigger: "manual"});
    if(el._want !== false) el._pack.activate();
  }).catch(() => {});
  el._want = true;
  return true;
}
function packOut(el){ if(!el) return; el._want = false; if(el._pack) el._pack.deactivate(); }
// grade da tela Campeões: a animação do campeão acende ao passar o mouse no card
if(matchMedia("(hover: hover) and (pointer: fine)").matches){
  document.addEventListener("pointerover", e => { const t = e.target.closest && e.target.closest("#champsOut .ch-t"); if(!t || t.contains(e.relatedTarget)) return;
    const c = (window.S && S.byNorm && S.byNorm[norm(t.dataset.chsel||"")]) || {};
    packFx(t, t.dataset.chsel, c.alias); });
  document.addEventListener("pointerout", e => { const t = e.target.closest && e.target.closest("#champsOut .ch-t"); if(!t || t.contains(e.relatedTarget)) return; packOut(t); });
}

function playChampFx(host, name, alias, tags){
  if(packFx(host, name, alias)) return;   // tem animação própria no pacote
  if(!host || (typeof FX!=="undefined" && FX.lite) || (typeof reduceMotion!=="undefined" && reduceMotion)) return;
  if(FX_RUN) FX_RUN.stop();
  const {fx, col} = champFxFor(name, alias, tags);
  const cv = document.createElement("canvas"); cv.className = "champ-fx"; host.appendChild(cv);
  const dpr = Math.min(2, window.devicePixelRatio||1), W = host.clientWidth, H = host.clientHeight;
  cv.width = W*dpr; cv.height = H*dpr; cv.style.width = W+"px"; cv.style.height = H+"px";
  const c = cv.getContext("2d"); c.scale(dpr, dpr);
  const R = FXM.rng([...name].reduce((a,ch)=>(Math.imul(a,31)+ch.charCodeAt(0))|0,7));
  const per = 1000, total = per*fx.length + 500, t0 = performance.now(), states = fx.map(()=>({}));
  let raf = 0, alive = true;
  const frame = now => {
    if(!alive) return;
    const el = now - t0; c.clearRect(0,0,W,H);
    fx.forEach((f,i)=>{ const local = (el - i*per*0.75)/per; if(local<0 || local>1.15) return; const fn = FX_DRAW[f]||FX_DRAW.orbs;
      c.save(); c.globalAlpha = local>1 ? Math.max(0,1-(local-1)/.15) : 1; fn(c,W,H,Math.min(1,local),col,R,states[i]); c.restore(); });
    if(el < total) raf = requestAnimationFrame(frame); else stop();
  };
  const f3 = getFX3(), stop3 = f3 ? f3.play(host, fx, col, per) : null;
  const stop = () => { alive=false; cancelAnimationFrame(raf); if(stop3) stop3(); cv.classList.add("out"); setTimeout(()=>cv.remove(), 400); if(FX_RUN&&FX_RUN.cv===cv) FX_RUN=null; };
  FX_RUN = {cv, stop};
  raf = requestAnimationFrame(frame);
}
