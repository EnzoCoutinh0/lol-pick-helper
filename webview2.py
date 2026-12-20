"""
Confere, antes de abrir a janela, se o Windows tem o que a interface precisa.

A interface roda no Microsoft Edge WebView2, carregado pelo .NET Framework 4.6.2 ou mais novo.
O pywebview só procura o WebView2 nas chaves de registro do EdgeUpdate. Windows customizados
(Tiny11, Atlas, ReviOS e parecidos) costumam apagar essas chaves, ou o WebView2 inteiro; aí o
pywebview cai no motor antigo do Internet Explorer e a janela abre em branco ou quebrada.

Aqui o WebView2 também é procurado pela pasta. Se ele existe mas não está no registro, o caminho
é passado direto para o pywebview. Se não existe, ou se falta o .NET, a janela não é aberta e o
programa explica o que instalar.
"""
import glob
import os
import platform

RUNTIME_KEYS = (
    "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",  # WebView2 Runtime
    "{2CD8A007-E189-409D-A2C8-9AF4EF3C72AA}",  # Beta
    "{0D50BFEC-CD6A-4F9A-964C-C7416E3ACB10}",  # Dev
    "{65C35B14-6C1D-4122-AC46-7148CC9D6497}",  # Canary
)
MIN_VERSION = (86, 0, 622, 0)   # o mínimo que o pywebview aceita
NET_462 = 394802                # valor "Release" do .NET Framework 4.6.2
EXE = "msedgewebview2.exe"


class Falta(Exception):
    """Falta um componente do Windows. `componente` é "webview2" ou "dotnet"."""

    def __init__(self, componente, detalhe=""):
        super().__init__(f"{componente} ausente {detalhe}".strip())
        self.componente = componente


def _versao(texto):
    try:
        return tuple(int(p) for p in str(texto).split("."))
    except ValueError:
        return ()


def _reg_valor(raiz, caminho, nome):
    try:
        import winreg
    except ImportError:  # fora do Windows (testes)
        return None
    try:
        with winreg.OpenKey(getattr(winreg, raiz), caminho) as k:
            return winreg.QueryValueEx(k, nome)[0]
    except OSError:
        return None


def dotnet_release():
    """Valor "Release" do .NET Framework 4.x instalado (0 se não houver)."""
    v = _reg_valor("HKEY_LOCAL_MACHINE", r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full", "Release")
    return v if isinstance(v, int) else 0


def versoes_no_registro():
    """Versões do WebView2 nas mesmas chaves de registro que o pywebview lê."""
    x86 = platform.machine() == "x86"
    achadas = []
    for chave in RUNTIME_KEYS:
        for raiz in ("HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE"):
            if x86 or raiz == "HKEY_CURRENT_USER":
                caminho = rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{chave}"
            else:
                caminho = rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{chave}"
            pv = _reg_valor(raiz, caminho, "pv")
            if _versao(pv) >= MIN_VERSION:
                achadas.append(str(pv))
    return achadas


def arquivos_da_versao(pv, bases=None):
    """True se a pasta da versão registrada existe com o msedgewebview2.exe."""
    return any(os.path.isfile(os.path.join(b, pv, EXE)) for b in (bases if bases is not None else _bases()))


def registro_ok():
    """
    True se o WebView2 está no registro E os arquivos dessa versão existem.
    Windows customizados às vezes apagam a pasta e deixam o registro: aí o WebView2 falha ao iniciar
    ("Couldn't find a compatible Webview2 Runtime installation") e a janela fica escura.
    """
    return any(arquivos_da_versao(pv) for pv in versoes_no_registro())


def registro_quebrado():
    """True se o WebView2 está no registro mas nenhuma versão registrada tem os arquivos."""
    versoes = versoes_no_registro()
    return bool(versoes) and not any(arquivos_da_versao(pv) for pv in versoes)


def _bases():
    env = os.environ
    bases = []
    # versão fixa colocada ao lado do programa (pasta WebView2)
    import core
    bases.append(core.resource_path("WebView2"))
    for var in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432", "LOCALAPPDATA"):
        if env.get(var):
            bases.append(os.path.join(env[var], "Microsoft", "EdgeWebView", "Application"))
    return bases


def pasta_runtime(bases=None):
    """Pasta com o msedgewebview2.exe mais novo encontrado no disco, ou None."""
    achadas = []
    for base in (bases if bases is not None else _bases()):
        if os.path.isfile(os.path.join(base, EXE)):
            achadas.append(((999,), base))  # versão fixa: a própria pasta já é o runtime
        for exe in glob.glob(os.path.join(glob.escape(base), "*", EXE)):
            pasta = os.path.dirname(exe)
            v = _versao(os.path.basename(pasta))
            if v >= MIN_VERSION:
                achadas.append((v, pasta))
    return max(achadas)[1] if achadas else None


def preparar(settings):
    """
    Confere o Windows antes de abrir a janela. Levanta Falta se não der para abrir.
    Devolve a pasta do WebView2 usada (None quando o registro já basta).
    """
    import core
    if os.name != "nt":
        return None
    release = dotnet_release()
    if release < NET_462:
        raise Falta("dotnet", f"(release {release})")
    if registro_ok():
        return None
    pasta = pasta_runtime()
    if not pasta:
        if registro_quebrado():
            core.log.warning("WebView2 no registro (%s), mas sem os arquivos", ", ".join(versoes_no_registro()))
            raise Falta("webview2_quebrado", "(no registro, mas sem os arquivos)")
        raise Falta("webview2", "(nem no registro nem nas pastas de costume)")
    core.log.info("WebView2 fora do registro; usando a pasta %s", pasta)
    settings["WEBVIEW2_RUNTIME_PATH"] = pasta
    return pasta


# ----------------------------------------------------------------------------
# Janela escura: o WebView2 abre mas não desenha a página
# ----------------------------------------------------------------------------
# Em Windows customizados o processo de vídeo do WebView2 às vezes não sobe (drivers ou serviços
# removidos) e a janela fica só com a cor de fundo. Sem aceleração de vídeo ele desenha normalmente.
SEM_GPU_ARG = "--sem-gpu"
SEM_GPU_ARQUIVO = "webview_sem_gpu"
ESPERA_PAGINA = 25  # segundos para a página carregar antes de tentar o modo sem aceleração
ARGS_PADRAO = "--disable-features=ElasticOverscroll --allow-file-access-from-files"
ARGS_SEM_GPU = "--disable-gpu --disable-gpu-compositing"


def _marca_sem_gpu():
    import core
    return os.path.join(core.data_dir(), SEM_GPU_ARQUIVO)


def modo_sem_gpu(argv):
    """True se esta abertura deve ser sem aceleração (pedido na linha de comando ou já decidido antes)."""
    return SEM_GPU_ARG in argv or os.path.exists(_marca_sem_gpu())


def aplicar_sem_gpu(environ):
    """Liga o modo sem aceleração para o WebView2 (vale para o processo e os filhos)."""
    environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = f"{ARGS_PADRAO} {ARGS_SEM_GPU}"


def lembrar_sem_gpu():
    try:
        with open(_marca_sem_gpu(), "w", encoding="utf-8") as f:
            f.write("a página não carregou com aceleração de vídeo\n")
    except OSError:
        pass


def comando_reabrir(argv, executavel, congelado):
    """Linha de comando para abrir o programa de novo no modo sem aceleração."""
    args = [a for a in argv[1:] if a != SEM_GPU_ARG] + [SEM_GPU_ARG]
    return [executavel] + args if congelado else [executavel, os.path.abspath(argv[0])] + args
