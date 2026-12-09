"""Comunidade: feedback, login e builds."""
import webbrowser

import core
import community


class ComunidadeMixin:
    # ---- comunidade: feedback, login e builds -------------------------------
    def _cm(self, fn, *a):
        try:
            return {"ok": True, "data": fn(*a)}
        except community.CommunityError as e:
            return {"ok": False, "msg": str(e)}
        except Exception as e:
            core.log_error("comunidade")
            return {"ok": False, "msg": f"Erro inesperado ({e})."}

    SR_SPELLS = (4, 14, 12, 6, 7, 3, 21, 1, 11)

    def community_state(self):
        sp = self._extras.get("spells", {})
        return {"enabled": community.enabled(), "user": self._community.user(),
                "spells": [{"id": i, "name": (sp.get(i) or {}).get("name", str(i))} for i in self.SR_SPELLS]}

    def log_text(self):
        """Fim do registro de erros (log.txt), sem o nome do usuário do Windows."""
        return core.log_tail()

    def copy_log(self):
        text = core.log_tail()
        return {"ok": bool(text) and self.copy_text(text), "empty": not text}

    def feedback_send(self, kind, text, context=None, with_log=False):
        """Manda o feedback. Sem a comunidade configurada, abre o formulário do GitHub já preenchido."""
        context = dict(context or {})
        if with_log:
            # o formulário do GitHub vai pela URL, que tem limite de tamanho: lá vai só o finalzinho
            context["log"] = core.log_tail(1500 if not community.enabled() else 6000)
        if not community.enabled():
            webbrowser.open(community.github_issue_url(kind, str(text or ""), context))
            return {"ok": True, "github": True}
        return self._cm(self._community.send_feedback, kind, text, context)

    def community_login(self, provider):
        r = self._cm(self._community.login_url, provider, self._images.base + "/auth/callback")
        if r["ok"]:
            webbrowser.open(r["data"])
        return r

    def community_logout(self):
        self._community.logout()
        return {"ok": True}

    def builds_list(self, champion=None, sort="votes", mine=False):
        r = self._cm(self._community.list_builds, self._canon(champion) if champion else None, sort, 60, bool(mine))
        if r["ok"]:
            for b in r["data"]:
                b.update({k: v for k, v in self._champ_obj(b["champion"]).items() if k != "name"})
        return r

    def build_save(self, build):
        build = dict(build or {})
        build["champion"] = self._canon(build.get("champion") or "")
        build.setdefault("patch", ".".join(str(self._dd_version or "").split(".")[:2]))
        return self._cm(self._community.save_build, build)

    def build_delete(self, build_id):
        return self._cm(self._community.delete_build, str(build_id))

    def build_vote(self, build_id, value):
        return self._cm(self._community.vote, str(build_id), int(value))

    def build_report(self, build_id, reason=""):
        return self._cm(self._community.report_build, str(build_id), str(reason or ""))

    def open_url(self, url):
        if str(url).startswith("https://"):
            webbrowser.open(url)
        return True
