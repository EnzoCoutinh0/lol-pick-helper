"""Janelas por cima do jogo: só com o jogo na frente, nunca por cima de outro programa."""
import pytest

from backend import topo


def test_reconhece_o_jogo_e_o_cliente():
    assert topo.tipo_da_janela("League of Legends (TM) Client", "RiotWindowClass") == "jogo"
    assert topo.tipo_da_janela("League of Legends", "RCLIENT") == "cliente"
    assert topo.tipo_da_janela("League of Legends - YouTube", "Chrome_WidgetWin_1") == "outro"


@pytest.mark.parametrize("frente, fixa, esperado", [
    ("jogo", False, (True, False)),
    ("jogo", True, (True, True)),
    ("cliente", True, (False, True)),
    ("outro", True, (False, False)),       # navegador: nada fica por cima, nem com a opção ligada
    ("outro", False, (False, False)),
    ("principal", True, (False, None)),
    ("janelinha", True, (None, None)),     # clicar na janelinha não a derruba
    (None, True, (None, None)),
])
def test_quem_fica_por_cima(frente, fixa, esperado):
    assert topo.querem_topo(frente, fixa) == esperado


class _User32:
    """Finge o Windows: guarda a ordem dos SetWindowPos e quem está no topo."""

    def __init__(self, no_topo=(), minimizadas=()):
        self.no_topo, self.minimizadas, self.chamadas = set(no_topo), set(minimizadas), []

    def IsIconic(self, h):
        return h in self.minimizadas

    def GetWindowLongW(self, h, _):
        return topo.WS_EX_TOPMOST if h in self.no_topo else 0

    def SetWindowPos(self, h, depois_de, *_):
        self.chamadas.append((h, depois_de))
        if depois_de == topo.HWND_TOPMOST:
            self.no_topo.add(h)
        elif depois_de == topo.HWND_NOTOPMOST:
            self.no_topo.discard(h)


def test_sai_do_topo_e_vai_para_tras_do_navegador():
    u = _User32(no_topo=[1])
    topo._aplicar(u, 1, False, 50)
    assert u.chamadas == [(1, topo.HWND_NOTOPMOST), (1, 50)]
    topo._aplicar(u, 1, False, 50)  # já saiu: não mexe de novo
    assert len(u.chamadas) == 2


def test_janela_minimizada_ou_sem_mudanca_fica_quieta():
    u = _User32(minimizadas=[1])
    topo._aplicar(u, 1, True, 50)
    topo._aplicar(u, 2, None, 50)
    assert u.chamadas == []


def test_minimizar_nao_estraga_a_posicao_salva():
    from backend.partida import PartidaMixin
    p = PartidaMixin()
    p._cfg = {"assist_geom": {"x": 1500, "y": 60}}
    p._assist_geom((-32000, -32000), "move")
    assert p._cfg["assist_geom"] == {"x": 1500, "y": 60}


def test_posicao_salva_incompleta():
    assert topo.posicao_salva({}) is None
    assert topo.posicao_salva({"x": "a", "y": 1}) is None
