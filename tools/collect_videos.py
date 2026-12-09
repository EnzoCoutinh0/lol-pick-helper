"""
Escolhe um vídeo exato do YouTube para cada campeão e cada tipo de conteúdo e salva em
docs/data/videos.json (publicado no site do programa; o app baixa esse arquivo).

Roda no GitHub Actions uma vez por dia com o segredo YOUTUBE_API_KEY. A cota grátis da API dá para
cerca de 95 buscas por dia, então o arquivo vai sendo completado aos poucos e as escolhas ficam fixas
(só são refeitas depois de 120 dias).

Para cada busca: pega os 10 primeiros resultados, fica só com vídeos que citam o campeão no título
e têm mais de 2 minutos, e escolhe o de mais visualizações com boa taxa de curtidas.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

OUT = os.environ.get("OUT", "docs/data/videos.json")
KEY = os.environ.get("YOUTUBE_API_KEY", "")
MAX = int(os.environ.get("MAX_SEARCHES", "95"))
API = "https://www.googleapis.com/youtube/v3/"

CATS = [  # (tipo, busca, idioma)
    ("guia_pt", "como jogar de {c} guia league of legends", "pt"),
    ("mono_br", "mono {c} league of legends gameplay", "pt"),
    ("guide_en", "{c} guide league of legends", "en"),
    ("otp", "{c} one trick challenger gameplay league of legends", "en"),
    ("lore_pt", "história {c} lore league of legends", "pt"),
    ("spotlight", "{c} champion spotlight league of legends", "en"),
]
PT_HINT = re.compile(r"\b(como|jogar|guia|melhor|de|do|da|para|explicativa|dicas|build|runas|história|lore)\b", re.I)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "LoLPickHelper-collector"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def seconds(iso):
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h, mi, se = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + se


def champions():
    ver = get("https://ddragon.leagueoflegends.com/api/versions.json")[0]
    data = get(f"https://ddragon.leagueoflegends.com/cdn/{ver}/data/pt_BR/champion.json")["data"]
    return sorted(c["name"] for c in data.values())


def pick(champ, query, lang):
    q = query.format(c=champ)
    found = get(API + "search?" + urllib.parse.urlencode({"part": "snippet", "type": "video", "maxResults": 10, "q": q, "key": KEY,
                                                          "relevanceLanguage": lang, "safeSearch": "moderate", "videoEmbeddable": "true"}))
    ids = [it["id"]["videoId"] for it in found.get("items") or [] if (it.get("id") or {}).get("videoId")]
    if not ids:
        return None
    info = get(API + "videos?" + urllib.parse.urlencode({"part": "snippet,statistics,contentDetails", "id": ",".join(ids), "key": KEY}))
    want = norm(champ.split()[0]) if champ not in ("Nunu e Willump",) else "nunu"
    best, best_score = None, -1
    for v in info.get("items") or []:
        sn, st = v.get("snippet") or {}, v.get("statistics") or {}
        title = sn.get("title") or ""
        if want not in norm(title) and want not in norm(sn.get("description") or "")[:300]:
            continue
        if seconds((v.get("contentDetails") or {}).get("duration")) < 120:
            continue
        if lang == "pt" and not PT_HINT.search(title):
            continue
        views, likes = int(st.get("viewCount") or 0), int(st.get("likeCount") or 0)
        ratio = likes / views if views else 0
        score = views * min(1.0, ratio / 0.03) * (2 if want in norm(title) else 1)
        if score > best_score:
            best_score, best = score, {"id": v["id"], "title": title, "channel": sn.get("channelTitle") or "", "views": views,
                                       "likes": likes, "t": int(time.time())}
    return best or {"id": "", "t": int(time.time())}


def main():
    if not KEY:
        print("Sem YOUTUBE_API_KEY.")
        return 0
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {"v": 1, "champs": {}}
    champs = champions()
    todo = []
    for cat, query, lang in CATS:  # primeiro todos os guias, depois o resto
        for c in champs:
            cur = (data["champs"].get(c) or {}).get(cat)
            if not cur or time.time() - cur.get("t", 0) > 120 * 86400:
                todo.append((c, cat, query, lang))
    done = 0
    for c, cat, query, lang in todo[:MAX]:
        try:
            v = pick(c, query, lang)
        except Exception as e:  # cota acabou ou erro de rede: salva o que já tem
            print("parou:", e)
            break
        if v is not None:
            data["champs"].setdefault(c, {})[cat] = v
        done += 1
    data["t"] = int(time.time())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{done} buscas, faltam {max(0, len(todo) - done)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
