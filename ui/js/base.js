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
function toast(text, err){
  const t=$("toast"); t.textContent=text; t.className="toast on"+(err?" err":"");
  clearTimeout(toastTimer); toastTimer=setTimeout(()=>t.className="toast",3200);
}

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
