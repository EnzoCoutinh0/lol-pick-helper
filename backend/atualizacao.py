"""Atualização automática pelas releases do GitHub."""
import json
import os
import re
import subprocess
import threading
import urllib.error
import urllib.request
import urllib.parse

import core

from backend.comum import log


class AtualizacaoMixin:
    # ---- atualização automática ----------------------------------------
    @staticmethod
    def _version_tuple(v):
        return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3]) or (0,)

    def _check_update(self):
        """Procura uma versão nova publicada no GitHub (uma vez ao abrir e a cada 6 horas)."""
        while not self._stop.is_set():
            if self._cfg.get("update_notify", True):
                self._check_update_once()
            self._stop.wait(6 * 3600)

    def _check_update_once(self):
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{core.UPDATE_REPO}/releases/latest",
                                         headers={"Accept": "application/vnd.github+json",
                                                  "User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=15) as r:
                rel = json.loads(r.read().decode("utf-8"))
            assets = rel.get("assets", [])
            asset = next((a for a in assets if a.get("name", "").lower().endswith(".exe")), None)
            sums = next((a for a in assets if a.get("name", "").upper() == "SHA256SUMS.TXT"), None)
            if asset and self._version_tuple(rel.get("tag_name")) > self._version_tuple(core.APP_VERSION):
                self._update = {"version": str(rel.get("tag_name", "")).lstrip("v"), "url": asset["browser_download_url"],
                                "name": asset.get("name", ""), "sums_url": (sums or {}).get("browser_download_url"),
                                "notes": (rel.get("body") or "")[:600], "size": asset.get("size", 0), "state": "available"}
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            core.log_swallowed()  # sem internet ou GitHub fora: fica no log para explicar a falta do aviso

    @staticmethod
    def _update_url_ok(url):
        """Só baixa atualização de uma release deste repositório no GitHub."""
        u = urllib.parse.urlparse(str(url or ""))
        return u.scheme == "https" and u.hostname == "github.com" and \
            u.path.startswith(f"/{core.UPDATE_REPO}/releases/download/")

    @staticmethod
    def _expected_sha256(text, name):
        """Acha o SHA-256 do arquivo `name` num SHA256SUMS ("<hash>  <arquivo>", um por linha)."""
        for line in str(text).splitlines():
            m = re.fullmatch(r"\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*", line)
            if m and name and m.group(2).lower() == name.lower():
                return m.group(1).lower()
        return None

    def install_update(self):
        """Baixa o instalador da versão nova, abre e fecha o programa para ele atualizar."""
        lock = self.__dict__.setdefault("_update_lock", threading.Lock())
        if not lock.acquire(blocking=False):  # dois cliques: o segundo não baixa de novo
            return {"ok": False, "msg": "A atualização já está sendo baixada."}
        try:
            return self._install_update()
        finally:
            lock.release()

    def _install_update(self):
        up = self._update
        if not up:
            return {"ok": False, "msg": "Nenhuma atualização disponível."}
        import hashlib
        import tempfile
        manual = f"Baixe a versão {up['version']} pelo site: {core.SITE_URL}"
        if not self._update_url_ok(up.get("url")) or not self._update_url_ok(up.get("sums_url")):
            return {"ok": False, "msg": f"Essa versão não tem a soma de verificação do instalador. {manual}"}
        up["state"] = "downloading"
        safe_version = re.sub(r"[^0-9A-Za-z.-]", "", str(up["version"]))[:20] or "nova"
        path = os.path.join(tempfile.gettempdir(), f"LoLPickHelper-Setup-{safe_version}.exe")
        try:
            req = urllib.request.Request(up["sums_url"], headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                expected = self._expected_sha256(r.read(64 * 1024).decode("utf-8", "replace"), up.get("name", ""))
            if not expected:
                up["state"] = "available"
                return {"ok": False, "msg": f"A soma de verificação do instalador não foi encontrada. {manual}"}
            digest = hashlib.sha256()
            req = urllib.request.Request(up["url"], headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                    f.write(chunk)
            if digest.hexdigest() != expected:
                os.remove(path + ".part")
                up["state"] = "available"
                log.warning("Atualização %s: SHA-256 não confere (esperado %s, veio %s)", up["version"], expected, digest.hexdigest())
                return {"ok": False, "msg": f"O instalador baixado não confere com a soma de verificação e foi apagado. {manual}"}
            os.replace(path + ".part", path)
        except (urllib.error.URLError, OSError) as e:
            up["state"] = "available"
            log.warning("Atualização %s: falha no download: %r", up.get("version"), e)
            return {"ok": False, "msg": f"Não consegui baixar a atualização ({e.__class__.__name__})."}
        try:
            if os.name == "nt":
                subprocess.Popen([path, "/SILENT", "/SP-", "/NORESTART", "/CLOSEAPPLICATIONS"], close_fds=True)
        except OSError:
            # antivírus ou permissão bloquearam o instalador baixado
            up["state"] = "available"
            core.log_swallowed()
            return {"ok": False, "msg": "O Windows ou o antivírus não deixou abrir o instalador. "
                                        f"Abra o arquivo {os.path.basename(path)} na pasta Temp, ou {manual[0].lower()}{manual[1:]}"}
        up["state"] = "installing"
        threading.Timer(1.5, lambda: self._window and self._window.destroy()).start()
        return {"ok": True, "msg": f"Instalando a versão {up['version']}…"}
