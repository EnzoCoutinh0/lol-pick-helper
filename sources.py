"""
De onde vêm os dados do programa, num lugar só.

Hoje as estatísticas vêm de servidores públicos que outros sites liberam para apps (OP.GG e MetaBot).
Quando a chave de produto da Riot for aprovada, ela NÃO entra no programa (a Riot não permite
distribuir a chave). Ela fica só no GitHub Actions (segredo RIOT_API_KEY), os coletores em tools/
geram arquivos de totais e os publicam no site do projeto (docs/data/*.json). O programa sempre
procura primeiro esses arquivos do site; se não existirem ou não estiverem liberados, usa a fonte
de terceiros. A troca é só configurar o repositório; veja FONTES.md.

Cada conjunto de dados:
  file      nome do arquivo publicado em SITE_URL/data/
  ttl       de quanto em quanto tempo o programa baixa de novo (segundos)
  fallback  fonte usada enquanto o arquivo do site não existe
  needs_key se o coletor do arquivo precisa da chave da Riot (True) ou usa só fontes abertas (False)
"""
import json
import os
import threading
import time
import urllib.error
import urllib.request

import core

DATASETS = {
    "modes":        {"file": "modes.json",        "ttl": 6 * 3600,  "fallback": "metabot", "needs_key": True},
    "videos":       {"file": "videos.json",       "ttl": 12 * 3600, "fallback": None,      "needs_key": False},
    "curated":      {"file": "curated.json",      "ttl": 12 * 3600, "fallback": None,      "needs_key": False},
    "builds":       {"file": "builds.json",       "ttl": 6 * 3600,  "fallback": "opgg",    "needs_key": False},
    "tft_doubles":  {"file": "tft_doubles.json",  "ttl": 6 * 3600,  "fallback": None,      "needs_key": False},
    "tft_archive":  {"file": "tft_archive.json",  "ttl": 24 * 3600, "fallback": None,      "needs_key": False},
}


def http_get(url, timeout=20, as_json=True, headers=None):
    """GET simples com o nome do programa. Devolve o JSON (ou os bytes, com as_json=False)."""
    h = {"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"}
    h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        body = r.read()
    return json.loads(body.decode("utf-8")) if as_json else body


class SharedData:
    """Arquivo publicado no site do projeto, guardado em disco e baixado de novo em segundo plano."""

    def __init__(self, name, on_update=None):
        spec = DATASETS[name]
        self.name, self.file, self.ttl = name, spec["file"], spec["ttl"]
        self.on_update = on_update
        self._path = os.path.join(core.data_dir(), "shared_" + self.file)
        self._lock = threading.Lock()
        self.data, self.t, self.loading = None, 0, False
        try:
            with open(self._path, encoding="utf-8") as f:
                disk = json.load(f)
            self.data, self.t = disk.get("data"), disk.get("t", 0)
        except (OSError, ValueError):
            pass

    def get(self, require_public=False):
        """Os dados mais recentes que temos (e começa a baixar de novo se passou do prazo)."""
        with self._lock:
            if time.time() - self.t > self.ttl and not self.loading:
                self.loading = True
                threading.Thread(target=self._load, daemon=True).start()
        d = self.data
        if not isinstance(d, dict):
            return None
        if require_public and not d.get("public"):
            return None
        return d

    def _load(self):
        try:
            data = http_get(f"{core.SITE_URL}/data/{self.file}")
            self.data = data
            core._write_json(self._path, {"t": time.time(), "data": data})
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.data = None  # ainda não publicado
        except (urllib.error.URLError, OSError, ValueError):
            pass
        finally:
            self.t = time.time()
            self.loading = False
            if self.on_update:
                try:
                    self.on_update()
                except Exception:
                    core.log_error(f"shared {self.name}")
