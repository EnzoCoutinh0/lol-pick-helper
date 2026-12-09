"""
Listas feitas à mão: criadores de conteúdo, profissionais ligados a cada campeão e vídeos escolhidos.

O arquivo fica em docs/data/curated.json, que é publicado no site do projeto. O programa vem com uma
cópia e baixa a versão do site a cada 12 h, então editar esse arquivo no repositório atualiza todos os
programas instalados, sem precisar lançar versão nova.
"""
import json
import urllib.parse

import core
import sources

_bundled = None
_remote = None


def _load_bundled():
    global _bundled
    if _bundled is None:
        try:
            with open(core.resource_path("docs/data/curated.json"), encoding="utf-8") as f:
                _bundled = json.load(f)
        except (OSError, ValueError):
            core.log_error("curated")
            _bundled = {}
    return _bundled


def data():
    """A lista mais nova: a do site quando é de versão igual ou maior que a que veio com o programa."""
    global _remote
    if _remote is None:
        _remote = sources.SharedData("curated")
    base = _load_bundled()
    got = _remote.get()
    if isinstance(got, dict) and got.get("version", 0) >= base.get("version", 0) and got.get("creators"):
        return got
    return base


def _yt(q):
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q)


def _tw(q):
    return "https://www.twitch.tv/search?term=" + urllib.parse.quote(q)


ROLE_LABEL = {"top": " (topo)", "jungle": " (selva)", "middle": " (meio)", "bottom": " (atirador)", "utility": " (suporte)"}


def creators_for(name, roles=()):
    """Especialistas no campeão, profissionais e streamers da rota dele (brasileiros e gringos) e buscas prontas."""
    c = data().get("creators") or {}
    mk = lambda rows, tag="": [{"name": r["name"], "where": r.get("where", ""), "note": r.get("note", "") + tag,
                                "url": _yt(f"{r['name']} {name}"), "live": _tw(r["name"]),
                                "q": f"{r['name']} {name} league of legends"} for r in rows]
    people = mk((c.get("specialists") or {}).get(name, []))
    br = mk((c.get("br_specialists") or {}).get(name, []))
    seen = {p["name"] for p in people + br}
    for r in list(roles)[:2]:
        for p in mk((c.get("role_br") or {}).get(r, []), ROLE_LABEL.get(r, "")):
            if p["name"] not in seen:
                br.append(p)
                seen.add(p["name"])
        for p in mk((c.get("role_intl") or {}).get(r, []), ROLE_LABEL.get(r, "")):
            if p["name"] not in seen:
                people.append(p)
                seen.add(p["name"])
    if name:
        br += [p for p in mk(c.get("br_all") or []) if p["name"] not in seen]
    searches = [
        {"label": f"Como jogar de {name} (guias em português)", "url": _yt(f"como jogar de {name} guia lol")},
        {"label": f"{name} guide (guias em inglês)", "url": _yt(f"{name} guide league of legends")},
        {"label": f"Partidas de quem só joga de {name} (OTP)", "url": _yt(f"{name} OTP gameplay high elo")},
        {"label": f"Ao vivo jogando de {name} agora", "url": _tw(f"{name} league of legends")},
    ]
    yq = lambda label, q: {"label": label, "url": _yt(q), "q": q}
    br_search = [yq(f"Vídeo mais visto de um mono {name} brasileiro", f"mono {name} lol gameplay pt-br"),
                 yq(f"Guia de {name} em português", f"guia {name} lol português"),
                 {"label": f"Monos de {name} ao vivo agora (Twitch)", "url": _tw(f"mono {name}")}]
    intl_search = [yq(f"Vídeo mais visto de um one trick de {name}", f"{name} one trick league of legends gameplay"),
                   yq(f"{name} guide (inglês)", f"{name} guide league of legends"),
                   {"label": f"{name} OTP ao vivo agora (Twitch)", "url": _tw(f"{name} OTP")}]
    return {"people": people, "br": br, "searches": searches, "brSearch": br_search, "intlSearch": intl_search,
            "general": [{"name": r["name"], "where": r.get("where", ""), "note": r.get("note", ""),
                         "url": _yt(r["name"] + " league of legends")} for r in c.get("general") or []]}


def _bio(name):
    return ((data().get("pros") or {}).get("bios") or {}).get(name, "")


def _pack(rows):
    return [{"name": r["name"], "note": r.get("note", ""), "bio": _bio(r["name"]), "id": r.get("id", ""),
             "title": r.get("title", ""), "url": f"https://www.youtube.com/watch?v={r['id']}" if r.get("id") else ""}
            for r in rows]


def videos_for(name):
    v = data().get("videos") or {}
    return {"monosBr": _pack((v.get("monos_br") or {}).get(name, [])),
            "prosBr": _pack((v.get("pros_br") or {}).get(name, [])),
            "prosIntl": _pack((v.get("pros_intl") or {}).get(name, []))}


def all_pro_videos():
    v, out = data().get("videos") or {}, []
    for region, key in (("br", "pros_br"), ("intl", "pros_intl"), ("mono", "monos_br")):
        for champ, rows in (v.get(key) or {}).items():
            for r in _pack(rows):
                if r["id"]:
                    out.append({**r, "champ": champ, "region": region})
    return out


def linked_pros(name):
    """Profissionais e criadores ligados ao campeão, com a mini descrição de cada um."""
    links = (data().get("pros") or {}).get("links") or {}
    return [{"name": r["name"], "region": r.get("region", ""), "bio": _bio(r["name"]), "id": r.get("id", ""),
             "title": r.get("title", ""), "url": f"https://www.youtube.com/watch?v={r['id']}" if r.get("id") else ""}
            for r in links.get(name, [])]
