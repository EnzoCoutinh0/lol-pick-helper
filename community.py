"""
Comunidade: feedback, login e builds feitas pelos jogadores.

Usa um projeto do Supabase (banco Postgres com login e API prontos). A chave "anon" do Supabase é
pública por natureza: o que cada pessoa pode ler ou gravar é decidido pelas regras do banco
(community/schema.sql), não pela chave. Para configurar, veja COMUNIDADE.md.

Sem o Supabase configurado, o feedback abre um formulário de issue no GitHub já preenchido e as
builds da comunidade ficam desligadas.
"""
import base64
import hashlib
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import core

# Preencha depois de criar o projeto (Supabase > Project Settings > API). Também dá para trocar sem
# lançar versão nova: o arquivo community.json na pasta de dados tem prioridade.
SUPABASE_URL = ""
SUPABASE_ANON_KEY = ""

PROVIDERS = ("discord", "google")
MAX_TEXT = 2000


class CommunityError(Exception):
    pass


def _rune(x):
    """Uma runa ou árvore como {id, name}, com id inteiro positivo. None se não for válida."""
    if not isinstance(x, dict):
        return None
    try:
        rid = int(x.get("id"))
    except (TypeError, ValueError):
        return None
    if isinstance(x.get("id"), bool) or not 0 < rid < 100000:
        return None
    return {"id": rid, "name": str(x.get("name") or "")[:40]}


def clean_runes(r):
    """Reconstrói a página de runas só com ids inteiros e nomes curtos.

    O campo runes do banco é jsonb livre: qualquer pessoa com login pode gravar o que quiser nele
    direto pela API do Supabase. Tudo o que vem de lá passa por aqui antes de ir para a tela ou para o
    cliente do LoL. Página incompleta ou com algo estranho vira {} (build sem runas).
    """
    if not isinstance(r, dict) or not r:
        return {}
    primary, secondary, keystone = _rune(r.get("primary")), _rune(r.get("secondary")), _rune(r.get("keystone"))
    prim = [_rune(x) for x in r.get("primary_runes") or []] if isinstance(r.get("primary_runes"), list) else []
    sec = [_rune(x) for x in r.get("secondary_runes") or []] if isinstance(r.get("secondary_runes"), list) else []
    shards_in = r.get("shards") if isinstance(r.get("shards"), list) else []
    shards = []
    for s in shards_in[:3]:
        s = s.get("id") if isinstance(s, dict) else s
        try:
            s = int(s)
        except (TypeError, ValueError):
            return {}
        if isinstance(s, bool) or not 0 < s < 100000:
            return {}
        shards.append(s)
    if None in (primary, secondary, keystone) or len(prim) != 3 or len(sec) != 2 or None in prim + sec:
        return {}
    return {"primary": primary, "secondary": secondary, "keystone": keystone,
            "primary_runes": prim, "secondary_runes": sec, "shards": shards if len(shards) == 3 else [5008, 5008, 5011]}


def _settings():
    url, key = SUPABASE_URL, SUPABASE_ANON_KEY
    try:
        with open(os.path.join(core.data_dir(), "community.json"), encoding="utf-8") as f:
            d = json.load(f)
        url, key = d.get("url") or url, d.get("anon_key") or key
    except (OSError, ValueError):
        pass
    return url.rstrip("/"), key


def enabled():
    url, key = _settings()
    return bool(url and key)


def github_issue_url(kind, text, context=None):
    """Formulário de issue do GitHub já preenchido (usado enquanto o Supabase não está configurado)."""
    labels = {"creator": "Faltou criador de conteúdo", "bug": "Problema", "idea": "Sugestão", "data": "Dado errado"}
    title = f"[{labels.get(kind, 'Feedback')}] {text.strip().splitlines()[0][:80] if text.strip() else ''}"
    body = text.strip()
    context = dict(context or {})
    log_text = context.pop("log", "")
    if context:
        body += "\n\n---\n" + "\n".join(f"- {k}: {v}" for k, v in context.items() if v)
    body += f"\n- versão: {core.APP_VERSION}"
    body = body[:3000]
    if log_text:  # o log é cortado antes, para o bloco de código nunca ficar aberto no meio
        room = max(0, 6000 - len(body) - 120)
        body += f"\n\n<details><summary>Registro de erros</summary>\n\n```\n{log_text[-room:]}\n```\n</details>"
    q = urllib.parse.urlencode({"title": title, "body": body})
    return f"https://github.com/{core.UPDATE_REPO}/issues/new?{q}"


class Community:
    def __init__(self):
        self._path = os.path.join(core.data_dir(), "community_session.json")
        self._lock = threading.RLock()  # renovar o login é uma vez só, mesmo com várias telas pedindo
        self._session = {}
        self._pending = None  # (verifier, provider, criado em)
        try:
            with open(self._path, encoding="utf-8") as f:
                self._session = json.load(f)
        except (OSError, ValueError):
            pass

    # ---- HTTP --------------------------------------------------------------
    def _req(self, method, path, body=None, auth=True, prefer=None):
        url, key = _settings()
        if not (url and key):
            raise CommunityError("A comunidade ainda não está configurada.")
        h = {"apikey": key, "Content-Type": "application/json", "User-Agent": f"LoLPickHelper/{core.APP_VERSION}"}
        token = self._token() if auth else None
        h["Authorization"] = f"Bearer {token or key}"
        if prefer:
            h["Prefer"] = prefer
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode("utf-8"))
                msg = msg.get("message") or msg.get("msg") or msg.get("error_description") or str(msg)
            except Exception:
                core.log_swallowed()
                msg = f"erro {e.code}"
            if e.code == 401:
                raise CommunityError("Sua sessão expirou. Entre de novo.") from None
            raise CommunityError(f"Comunidade: {msg}") from None
        except (urllib.error.URLError, OSError) as e:
            raise CommunityError(f"Sem conexão com a comunidade ({e}).") from None
        return json.loads(raw) if raw.strip() else None

    # ---- login -------------------------------------------------------------
    def _save(self):
        try:
            core._write_json(self._path, self._session)
        except OSError:
            pass

    def _token(self):
        with self._lock:
            s = self._session
            if not s.get("access_token"):
                return None
            if time.time() > s.get("expires_at", 0) - 60 and s.get("refresh_token"):
                try:
                    self._grant("refresh_token", {"refresh_token": s["refresh_token"]})
                except CommunityError:
                    self._session = {}
                    self._save()
                    return None
            return self._session.get("access_token")

    def _grant(self, grant, body):
        r = self._req("POST", f"/auth/v1/token?grant_type={grant}", body, auth=False)
        if not r or not r.get("access_token"):
            raise CommunityError("O login não foi aceito.")
        user = r.get("user") or {}
        meta = user.get("user_metadata") or {}
        with self._lock:
            self._session = {"access_token": r["access_token"], "refresh_token": r.get("refresh_token"),
                             "expires_at": time.time() + int(r.get("expires_in") or 3600),
                             "user": {"id": user.get("id"),
                                      "name": meta.get("full_name") or meta.get("name") or meta.get("user_name")
                                      or (user.get("email") or "").split("@")[0] or "Jogador",
                                      "avatar": meta.get("avatar_url") or ""}}
            self._save()

    def login_url(self, provider, redirect):
        """Endereço para abrir no navegador; o retorno chega em `redirect` com ?code=..."""
        if provider not in PROVIDERS:
            raise CommunityError("Forma de login desconhecida.")
        url, _key = _settings()
        if not url:
            raise CommunityError("A comunidade ainda não está configurada.")
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(24)  # volta no endereço de retorno: só o login que este app abriu é aceito
        self._pending = (verifier, provider, time.time(), state)
        redirect += ("&" if "?" in redirect else "?") + "state=" + state
        q = urllib.parse.urlencode({"provider": provider, "redirect_to": redirect,
                                    "code_challenge": challenge, "code_challenge_method": "s256"})
        return f"{url}/auth/v1/authorize?{q}"

    def finish_login(self, code, state=""):
        p = self._pending
        if not p or time.time() - p[2] > 900:
            raise CommunityError("O login demorou demais. Tente de novo.")
        if not secrets.compare_digest(str(state or ""), p[3]):
            raise CommunityError("Esse retorno de login não foi aberto por este programa. Tente entrar de novo.")
        self._pending = None
        self._grant("pkce", {"auth_code": code, "code_verifier": p[0]})
        return self.user()

    def logout(self):
        try:
            if self._session.get("access_token"):
                self._req("POST", "/auth/v1/logout", {})
        except CommunityError:
            pass
        with self._lock:
            self._session = {}
            self._save()

    def user(self):
        return self._session.get("user") if self._session.get("access_token") else None

    # ---- feedback ----------------------------------------------------------
    def send_feedback(self, kind, text, context=None):
        text = str(text or "").strip()[:MAX_TEXT]
        if len(text) < 3:
            raise CommunityError("Escreva um pouco mais.")
        self._req("POST", "/rest/v1/feedback", {"kind": str(kind)[:20], "message": text,
                                                "context": context or {}, "app_version": core.APP_VERSION},
                  prefer="return=minimal")

    # ---- builds ------------------------------------------------------------
    BUILD_FIELDS = "id,created_at,user_id,author,champion,role,title,description,items,starter,runes,spells,skill_order,patch,votes"

    def list_builds(self, champion=None, sort="votes", limit=60, mine=False):
        q = {"select": self.BUILD_FIELDS, "limit": str(limit),
             "order": "votes.desc,created_at.desc" if sort == "votes" else "created_at.desc"}
        if champion:
            q["champion"] = f"eq.{champion}"
        if mine and self.user():
            q["user_id"] = f"eq.{self.user()['id']}"
        rows = self._req("GET", "/rest/v1/builds?" + urllib.parse.urlencode(q)) or []
        my = self.my_votes([r["id"] for r in rows]) if self.user() and rows else {}
        for r in rows:
            r["myVote"] = my.get(r["id"], 0)
            r["mine"] = bool(self.user() and r.get("user_id") == self.user()["id"])
            r["runes"] = clean_runes(r.get("runes"))
        return rows

    def my_votes(self, ids):
        q = urllib.parse.urlencode({"select": "build_id,value", "build_id": f"in.({','.join(ids)})"})
        return {v["build_id"]: v["value"] for v in self._req("GET", "/rest/v1/build_votes?" + q) or []}

    def save_build(self, b):
        u = self.user()
        if not u:
            raise CommunityError("Entre com Discord ou Google para publicar builds.")
        clean = {
            "champion": str(b.get("champion") or "")[:40], "role": str(b.get("role") or "")[:12],
            "title": str(b.get("title") or "").strip()[:80], "description": str(b.get("description") or "").strip()[:MAX_TEXT],
            "items": [int(x) for x in (b.get("items") or [])][:6], "starter": [int(x) for x in (b.get("starter") or [])][:4],
            "runes": clean_runes(b.get("runes")),
            "spells": [int(x) for x in (b.get("spells") or [])][:2], "skill_order": str(b.get("skill_order") or "")[:40],
            "patch": str(b.get("patch") or "")[:10], "author": u["name"][:40],
        }
        if not clean["champion"] or len(clean["title"]) < 3 or not clean["items"]:
            raise CommunityError("Dê um nome à build, escolha o campeão e pelo menos um item.")
        if b.get("id"):
            rows = self._req("PATCH", "/rest/v1/builds?" + urllib.parse.urlencode({"id": f"eq.{b['id']}"}), clean,
                             prefer="return=representation")
        else:
            rows = self._req("POST", "/rest/v1/builds", clean, prefer="return=representation")
        return (rows or [None])[0]

    def delete_build(self, build_id):
        self._req("DELETE", "/rest/v1/builds?" + urllib.parse.urlencode({"id": f"eq.{build_id}"}))

    def vote(self, build_id, value):
        if not self.user():
            raise CommunityError("Entre para votar.")
        value = 1 if value > 0 else -1 if value < 0 else 0
        if value == 0:
            self._req("DELETE", "/rest/v1/build_votes?" + urllib.parse.urlencode({"build_id": f"eq.{build_id}",
                                                                                   "user_id": f"eq.{self.user()['id']}"}))
        else:
            self._req("POST", "/rest/v1/build_votes?on_conflict=build_id,user_id",
                      {"build_id": build_id, "value": value}, prefer="resolution=merge-duplicates,return=minimal")

    def report_build(self, build_id, reason):
        self.send_feedback("report", reason or "Build com problema", {"build_id": build_id})
