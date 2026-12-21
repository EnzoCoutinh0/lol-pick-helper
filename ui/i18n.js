/*
 * Tradução da interface. O programa é escrito em português; para outro idioma, este arquivo troca
 * os textos que aparecem na tela usando ui/lang/<idioma>.json (gerado com tools/i18n_extract.py).
 *
 * Cada chave é o texto em português. "{}" marca uma parte que muda (número, nome...):
 *   "{} de {} comps": "{} of {} comps"
 * Em português nada é feito (custo zero). Textos sem tradução ficam em português.
 * Para não traduzir uma parte da tela, use translate="no" no elemento.
 */
(function(){
  const I = window.I18N = {lang:"pt", dict:null, pats:[], cache:new Map(), orig:new WeakMap(), on:false};
  const SKIP = new Set(["SCRIPT","STYLE","TEXTAREA","CODE","PRE","svg"]);
  const ATTRS = ["placeholder","title","aria-label"];
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  function build(dict){
    I.dict = dict; I.cache.clear(); I.pats = [];
    for(const k of Object.keys(dict)){
      if(!k.includes("{}") || !dict[k]) continue;
      const lit = k.replace(/\{\}/g,"").length;
      if(lit < 3) continue;  // "{} {}" e parecidos pegariam qualquer coisa
      const re = new RegExp("^" + k.split("{}").map(esc).join("(.+?)") + "$", "s");
      I.pats.push([re, dict[k], lit]);
    }
    I.pats.sort((a,b)=>b[2]-a[2]);
  }

  // texto em português -> traduzido (ou null se não houver tradução)
  function tr(s){
    const key = s.replace(/\s+/g," ").trim();
    if(!key || key.length < 2) return null;
    if(I.cache.has(key)) return I.cache.get(key);
    let out = I.dict[key] || null;
    if(!out && /[A-Za-zÀ-ú]/.test(key)){
      for(const [re, t, lit] of I.pats){
        const m = re.exec(key);
        // as partes que mudam são números e nomes, não frases: evita traduzir pedaços de texto sem tradução
        // padrão com pouco texto fixo ("{} de {}", "{} e {}") só vale com números ou nomes conhecidos:
        // senão "Fogo de Raposa" virava "Fogo of Raposa"
        if(m && m.slice(1).every(g => g.length <= 40 && g.split(" ").length <= 5 && (lit >= 6 || /\d/.test(g) || I.dict[g.trim()]))){
          let i = 1; out = t.replace(/\{\}/g, () => { const g = m[i++] ?? ""; return I.dict[g.trim()] || g; }); break; }
      }
    }
    if(I.cache.size > 20000) I.cache.clear();
    I.cache.set(key, out);
    return out;
  }
  I.t = s => (I.on && tr(String(s))) || String(s);

  function doText(n){
    const p = n.parentNode; if(!p || SKIP.has(p.nodeName) || (p.closest && p.closest('[translate="no"]'))) return;
    const src = I.orig.get(n) ?? n.nodeValue;
    const t = tr(src);
    if(t){ if(!I.orig.has(n)) I.orig.set(n, src); const lead = src.match(/^\s*/)[0], tail = src.match(/\s*$/)[0];
      const v = lead + t + tail; if(n.nodeValue !== v) n.nodeValue = v; }
  }
  function doEl(el){
    if(SKIP.has(el.nodeName) || el.getAttribute("translate")==="no") return;
    for(const a of ATTRS){ const v = el.getAttribute(a); if(!v) continue;
      const key = "data-i18n-" + a; const src = el.getAttribute(key) ?? v; const t = tr(src);
      if(t && t !== v){ if(!el.hasAttribute(key)) el.setAttribute(key, src); el.setAttribute(a, t); } }
    if(el.nodeName==="INPUT" && (el.type==="button"||el.type==="submit") && el.value){ const t = tr(el.value); if(t) el.value = t; }
  }
  function walk(root){
    if(root.nodeType === 3){ doText(root); return; }
    if(root.nodeType !== 1 || SKIP.has(root.nodeName) || root.getAttribute("translate")==="no") return;
    doEl(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode(n){ if(n.nodeType===1 && (SKIP.has(n.nodeName) || n.getAttribute("translate")==="no")) return NodeFilter.FILTER_REJECT; return NodeFilter.FILTER_ACCEPT; }});
    let n; while((n = w.nextNode())){ if(n.nodeType === 3) doText(n); else doEl(n); }
  }

  let queue = new Set(), scheduled = false, mo = null;
  function flush(){ scheduled = false; const q = queue; queue = new Set(); mo && mo.disconnect();
    for(const n of q) if(n.isConnected) walk(n);
    mo && mo.observe(document.body, {childList:true, subtree:true, characterData:true, attributes:true, attributeFilter:ATTRS}); }
  function observe(){
    mo = new MutationObserver(list => {
      for(const m of list){
        if(m.type === "childList") m.addedNodes.forEach(n => queue.add(n));
        else if(m.type === "characterData"){ I.orig.delete(m.target); queue.add(m.target); }
        else if(m.type === "attributes"){ m.target.removeAttribute("data-i18n-" + m.attributeName); queue.add(m.target); }
      }
      if(!scheduled){ scheduled = true; queueMicrotask(flush); }
    });
    mo.observe(document.body, {childList:true, subtree:true, characterData:true, attributes:true, attributeFilter:ATTRS});
  }

  // alertas nativos também passam pela tradução
  const _confirm = window.confirm.bind(window), _prompt = window.prompt.bind(window), _alert = window.alert.bind(window);
  window.confirm = m => _confirm(I.t(m)); window.prompt = (m, d) => _prompt(I.t(m), d); window.alert = m => _alert(I.t(m));

  I.start = async function(lang, names){
    I.lang = lang || "pt";
    document.documentElement.lang = {pt:"pt-BR", en:"en", es:"es"}[I.lang] || I.lang;
    if(I.lang === "pt"){ return; }
    try{ const r = await fetch(`lang/${I.lang}.json`, {cache:"no-cache"}); build(Object.assign({}, names||{}, await r.json())); }
    catch(e){ console.warn("i18n", e); return; }
    I.on = true; walk(document.body); observe();
  };
})();
