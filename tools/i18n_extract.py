"""
Junta os textos em português da interface e das mensagens do programa para traduzir.

Uso:  python tools/i18n_extract.py
Lê ui/*.html, ui/js/*.js e os .py (inclusive backend/), e atualiza ui/lang/_textos.json (lista de textos em português).
Para cada idioma em ui/lang/<código>.json, avisa quantos textos ainda faltam traduzir.

Partes que mudam (${...} no JavaScript, {...} nas f-strings do Python) viram "{}" e são preenchidas
na hora pela tradução (ex.: "{} de {} comps" -> "{} of {} comps").
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG_DIR = os.path.join(ROOT, "ui", "lang")
PT = re.compile(r"[áéíóúãõçâêôàÁÉÍÓÚÃÕÇÂÊÔ]|\b(de|do|da|dos|das|para|com|não|você|seu|sua|seus|suas|um|uma|no|na|em|ou|e|o|a|os|as|mais|que|por|sem)\b", re.I)
DOCSTR = re.compile(r"(?s)\"\"\".*?\"\"\"|'''.*?'''")
WORD = re.compile(r"[A-Za-zÀ-ú]{2,}")


def norm(t):
    t = re.sub(r"\s+", " ", t).strip()
    return t


def keep(t):
    if len(t) < 2 or not WORD.search(t):
        return False
    if re.match(r"^[:;,'\")=>+#/.%<]|^\d+\?", t) or re.search(r"\?\"|\bAND\b|\$\(|[=!]==|\.length|innerHTML", t):
        return False
    if "`" in t or re.search(r"[A-Za-z_]\(|\)\s*[:?]|\bS\.\w|\bdata\.|\bself\.|\bawait\b|\bnew \w+\(", t):  # trechos de código
        return False
    if re.search(r"\b(vem de|ver docstring)\b|^[a-z_]+(-[a-z]+)+$|^\.\w+$|\.(jpg|png)$", t):
        return False
    if re.search(r"[{};=]\s*$|^[{(\[]|=>|\bfunction\b|\breturn\b|\bconst\b|\.join\(|\.map\(|&&|\|\||\?\.", t.replace("{}", "")):
        return False
    # nomes de variáveis/classes; uma palavra só com maiúscula no começo ("Habilidades", "Fechar") é texto da tela
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", t) and not PT.search(t) and not re.fullmatch(r"[A-Z][a-z]{2,}", t):
        return False
    return True


def split_template(t):
    """Texto de template do JS: troca ${...} (com chaves aninhadas) por {}."""
    i, depth = 0, 0
    buf = ""
    while i < len(t):
        if t.startswith("${", i) and depth == 0:
            depth, i = 1, i + 2
            buf += "{}"
            continue
        if depth:
            if t[i] == "{":
                depth += 1
            elif t[i] == "}":
                depth -= 1
            i += 1
            continue
        buf += t[i]
        i += 1
    return buf


def from_html(src):
    texts = set()
    s = src
    # textos entre tags (inclusive dentro de templates do JS)
    for m in re.finditer(r">([^<>]+)<", s):
        t = norm(split_template(m.group(1)))
        for part in re.split(r"\{\}(?=[^{}]*$)|`", t) if t.count("`") else [t]:
            part = norm(part)
            if keep(part) and (PT.search(part) or len(part.split()) <= 4):
                texts.add(part)
    # atributos que aparecem na tela
    for m in re.finditer(r'(?:placeholder|title|aria-label)="([^"]{2,})"', s):
        t = norm(split_template(m.group(1)))
        if keep(t) and "${" not in m.group(1)[:2]:
            texts.add(t)
    # strings do JS com cara de português (toasts, mensagens)
    for m in re.finditer(r'"((?:[^"\\\n]|\\.){3,})"|\'((?:[^\'\\\n]|\\.){3,})\'|`([^`]{3,})`', s):
        raw = m.group(1) or m.group(2) or m.group(3) or ""
        if "<" in raw:
            continue
        t = norm(split_template(raw))
        if keep(t) and PT.search(t) and not re.search(r"[#.]\w+\s*\{|:\s*[a-z-]+\s*;", t):
            texts.add(t)
    return texts


def from_py(src):
    texts = set()
    src = DOCSTR.sub("", src)  # docstrings
    src = re.sub(r"(?m)#.*$", "", src)                         # comentários
    src = re.sub(r"(?m)^\s*(core\.)?log(_error)?\(.*$", "", src)  # logs
    for m in re.finditer(r'(?<![A-Za-z_])f?(["\'])((?:(?!\1)[^\\\n]|\\.){3,})\1', src):
        raw = m.group(2)
        t = norm(re.sub(r"\{[^{}]*\}", "{}", raw))
        if keep(t) and PT.search(t) and len(t.split()) >= 2 and not re.search(r"^[\w/.:-]+$|\.json|\.py|https?:|SELECT|INSERT", t):
            texts.add(t)
    return texts


def main():
    texts = set()
    for path in glob.glob(os.path.join(ROOT, "ui", "*.html")) + glob.glob(os.path.join(ROOT, "ui", "*.css")) + \
            glob.glob(os.path.join(ROOT, "ui", "js", "*.js")):
        texts |= from_html(open(path, encoding="utf-8").read())
    for path in glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "backend", "*.py")):
        if os.path.basename(path) in ("loredata.py", "relations.py"):
            continue  # textos de história: ficam no idioma original da fonte
        texts |= from_py(open(path, encoding="utf-8").read())
    texts = sorted(t for t in texts if t)
    os.makedirs(LANG_DIR, exist_ok=True)
    with open(os.path.join(LANG_DIR, "_textos.json"), "w", encoding="utf-8") as f:
        json.dump(texts, f, ensure_ascii=False, indent=0)
    print(f"{len(texts)} textos em português")
    for path in sorted(glob.glob(os.path.join(LANG_DIR, "[a-z][a-z].json"))):
        d = json.load(open(path, encoding="utf-8"))
        missing = [t for t in texts if t not in d]
        print(f"{os.path.basename(path)}: {len(texts) - len(missing)} traduzidos, {len(missing)} faltando")
    return 0


if __name__ == "__main__":
    sys.exit(main())
