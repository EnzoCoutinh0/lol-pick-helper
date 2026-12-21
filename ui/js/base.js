/* Constantes, estado (S) e funções de apoio usadas por todas as telas. */
const DD = "https://ddragon.leagueoflegends.com/cdn";
const POS = [["top","Top"],["jungle","Jungle"],["middle","Mid"],["bottom","ADC"],["utility","Suporte"]];
const PARTS = [["base","Força no patch"],["lane","Matchup de rota"],["blind","Segurança às cegas"],["team","Resto do time inimigo"],["synergy","Sinergia com aliados"],["comp","Composição do time"],["me","Seu histórico"],["comfort","Seu domínio"],["manual","Seus ajustes"]];
const S = {state:null, champs:[], byNorm:{}, ddVer:null, champsRev:-1, view:"live", focus:null,
           poolPos:"middle", lastLiveKey:"", lastPoolKey:"", lastBest:null, formsFilled:false, lastEvent:0, drawerChamp:null};

const $ = id => document.getElementById(id);
const norm = s => String(s||"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]/g,"");
const esc = s => String(s??"").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const api = (name, ...args) => window.pywebview.api[name](...args);
const fmt = v => (v>0?"+":v<0?"−":"±") + Math.abs(v).toFixed(1);
const tone = v => v>=1 ? "good" : v<=-1 ? "bad" : "even";
const initials = n => String(n||"?").replace(/[^A-Za-zÀ-ÿ ]/g," ").trim().split(/\s+/).slice(0,2).map(w=>w[0]).join("").toUpperCase() || "?";

function aliasOf(name){ const c = S.byNorm[norm(name)]; return c ? c.alias : String(name).replace(/[^A-Za-z0-9]/g,""); }
// direto do Data Dragon da Riot (plano B da página)
function ddUrl(alias, kind){
  if(kind==="icon") return S.ddVer ? `${DD}/${S.ddVer}/img/champion/${alias}.png` : `${DD}/img/champion/tiles/${alias}_0.jpg`;
  return `${DD}/img/champion/${kind}/${alias}_0.jpg`;
}
// pelo programa: guardada no seu PC depois do primeiro download
function imgUrl(alias, kind){
  const base = S.state && S.state.imgBase;
  return base ? `${base}/img/${kind}/${alias}` : ddUrl(alias, kind);
}
// se falhar: tenta pelo outro caminho, tenta de novo e só então mostra as iniciais
function imgFail(img){
  const tries = +(img.dataset.tries||0);
  img.dataset.tries = tries+1;
  if(tries===0 && img.dataset.alt && img.src!==img.dataset.alt){ img.src = img.dataset.alt; return; }
  if(tries<3){ setTimeout(()=>{ img.src = img.dataset.main + (img.dataset.main.includes("?")?"&":"?") + "r=" + Date.now(); }, 2000*(tries+1)); return; }
  img.replaceWith(Object.assign(document.createElement("div"),{className:"ini",textContent:img.dataset.ini||"?"}));
}
// arte grande que chegou como ícone provisório: tenta de novo em alguns segundos
function imgLoaded(img){
  if(!/^(tiles|loading|splash)$/.test(img.dataset.kind||"")) return;
  const r=+(img.dataset.reload||0);
  if(img.naturalWidth && img.naturalWidth<=160 && r<4){
    img.dataset.reload=r+1;
    setTimeout(()=>{ if(img.isConnected) img.src=img.dataset.main+(img.dataset.main.includes("?")?"&":"?")+"t="+Date.now(); }, 3000*(r+1));
  }
}
function pic(name, kind, alias){
  const a = alias || aliasOf(name), main = imgUrl(a,kind);
  return `<img src="${esc(main)}" data-main="${esc(main)}" data-kind="${kind}" data-alt="${esc(ddUrl(a,kind))}" data-ini="${esc(initials(name))}" alt="" loading="lazy" onload="imgLoaded(this)" onerror="imgFail(this)">`;
}
function stars(n){ n=Math.round(n); return `<span class="stars" aria-label="Domínio ${n} de 5">${"★".repeat(n)}<span class="off">${"★".repeat(5-n)}</span></span>`; }

let toastTimer;
/* aviso curto no rodapé; action = {label, run} mostra um botão (ex.: Desfazer) */
function toast(text, err, action){
  const t=$("toast"); t.textContent=text; t.className="toast on"+(err?" err":"");
  if(action){ const b=document.createElement("button"); b.className="toast-act"; b.textContent=action.label;
    b.onclick=()=>{ t.className="toast"; action.run(); }; t.appendChild(b); }
  clearTimeout(toastTimer); toastTimer=setTimeout(()=>t.className="toast", action?7000:3200);
}

/* pergunta com opções num diálogo do próprio app (sem confirm() do navegador).
   options = [{label, value, note?}]; devolve o value escolhido ou null */
function askChoice(title, text, options){
  return new Promise(resolve=>{
    const d=document.createElement("dialog"); d.className="ask";
    d.innerHTML=`<h3>${esc(title)}</h3>${text?`<p>${esc(text)}</p>`:""}<div class="ask-opts">${options.map((o,i)=>
      `<button class="btn${o.primary?" primary":""}" data-i="${i}">${esc(o.label)}${o.note?`<small>${esc(o.note)}</small>`:""}</button>`).join("")}</div>
      <button class="link ask-x" data-i="-1">Cancelar</button>`;
    const done=v=>{ d.close(); d.remove(); resolve(v); };
    d.addEventListener("click",e=>{ const b=e.target.closest("[data-i]"); if(b) done(+b.dataset.i<0?null:options[+b.dataset.i].value); else if(e.target===d) done(null); });
    d.addEventListener("cancel",e=>{ e.preventDefault(); done(null); });
    document.body.appendChild(d); d.showModal();
  });
}
const askConfirm=(title,text,yes="Confirmar")=>askChoice(title,text,[{label:yes,value:true,primary:true}]).then(v=>!!v);

/* Rola só a tela (.view) até o elemento. scrollIntoView rolava também a área principal da janela,
   que não tem barra de rolagem, e a tela ficava deslocada e "travada". */
function scrollToEl(el, {block="start", smooth=false}={}){
  if(!el) return;
  const box = el.closest(".view") || el.closest("[data-scroll]") || el.parentElement;
  if(!box) return;
  const r = el.getBoundingClientRect(), b = box.getBoundingClientRect();
  let top = box.scrollTop + (r.top - b.top) - 12;
  if(block==="center") top -= (box.clientHeight - r.height) / 2 - 12;
  box.scrollTo({top: Math.max(0, top), behavior: smooth ? "smooth" : "auto"});
}

/* brasão do programa (abertura e tela de espera), no estilo da moldura dourada do cliente do LoL */
function crestSvg(p){ return `<svg class="crest" viewBox="0 0 200 200" aria-hidden="true">
  <defs><linearGradient id="${p}Gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F0E6D2"/><stop offset=".45" stop-color="#C8AA6E"/><stop offset="1" stop-color="#785A28"/></linearGradient>
    <radialGradient id="${p}Gem" cx=".45" cy=".35" r=".75"><stop offset="0" stop-color="#E6FFFE"/><stop offset=".35" stop-color="#0AC8B9"/><stop offset="1" stop-color="#004E6E"/></radialGradient></defs>
  <circle class="cr-o" cx="100" cy="100" r="92" fill="none" stroke="url(#${p}Gold)" stroke-width="1.2" stroke-opacity=".55"/>
  <g class="cr-t" stroke="#C8AA6E" stroke-opacity=".45" stroke-width="1.2"><line x1="100" y1="13" x2="100" y2="17" transform="rotate(15 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(30 100 100)"/><line x1="100" y1="13" x2="100" y2="20" transform="rotate(45 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(60 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(75 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(105 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(120 100 100)"/><line x1="100" y1="13" x2="100" y2="20" transform="rotate(135 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(150 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(165 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(195 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(210 100 100)"/><line x1="100" y1="13" x2="100" y2="20" transform="rotate(225 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(240 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(255 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(285 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(300 100 100)"/><line x1="100" y1="13" x2="100" y2="20" transform="rotate(315 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(330 100 100)"/><line x1="100" y1="13" x2="100" y2="17" transform="rotate(345 100 100)"/></g>
  <circle class="cr-i" cx="100" cy="100" r="78" fill="#0A1428" fill-opacity=".55" stroke="url(#${p}Gold)" stroke-width="3"/>
  <g class="cr-d" fill="url(#${p}Gold)"><path d="M100 3l6 8-6 8-6-8z"/><path d="M197 100l-8 6-8-6 8-6z"/><path d="M100 197l-6-8 6-8 6 8z"/><path d="M3 100l8-6 8 6-8 6z"/></g>
  <g class="cr-g">
    <path d="M100 38l44 62-44 62-44-62z" fill="#091521" stroke="url(#${p}Gold)" stroke-width="3.5" stroke-linejoin="round"/>
    <path class="cr-gem" d="M100 60l28 40-28 40-28-40z" fill="url(#${p}Gem)"/>
    <path d="M100 60v80M72 100h56M100 60l-14 40 14 40 14-40z" fill="none" stroke="#E6FFFE" stroke-opacity=".3" stroke-width="1"/>
  </g>
</svg>`; }
