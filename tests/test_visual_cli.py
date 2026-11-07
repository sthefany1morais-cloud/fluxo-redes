"""Testes da visualização, da CLI e um smoke test do app.py (Streamlit simulado)."""
import os
import runpy
import sys
from unittest.mock import MagicMock

import pytest

from main import main
from modelos import carregar_json, construir_rede, resolver
from visual import desenhar, salvar_passos

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEQUENO = os.path.join(RAIZ, "exemplos", "evacuacao_pequeno.json")


def test_desenho_gera_figura_e_png(tmp_path):
    sol = resolver(construir_rede(carregar_json(PEQUENO)), historico=True, snapshots=True)
    fig = desenhar(sol.rede, corte=sol.corte, titulo="teste")
    fig.savefig(tmp_path / "a.png")
    assert (tmp_path / "a.png").stat().st_size > 5000
    arquivos = salvar_passos(sol, tmp_path / "passos")
    assert len(arquivos) == sol.resultado.n_aumentos + 1


def test_desenho_sem_coordenadas_e_grafo_grande():
    d = carregar_json(PEQUENO)
    for n in d["nos"]:
        n.pop("x"), n.pop("y")
    desenhar(resolver(construir_rede(d)).rede)            # layout automático em camadas
    grande = carregar_json(os.path.join(RAIZ, "exemplos", "evacuacao_grande.json"))
    desenhar(resolver(construir_rede(grande)).rede)       # sem rótulos, nós pequenos


def test_cli_resolver(capsys, tmp_path):
    assert main(["resolver", PEQUENO, "--passos", "--saida", str(tmp_path)]) == 0
    saida = capsys.readouterr().out
    assert "FLUXO MÁXIMO: 65" in saida and "CORTE MÍNIMO" in saida
    assert (tmp_path / "final_corte_minimo.png").exists()


def test_cli_bloquear_e_dinic(capsys):
    assert main(["resolver", PEQUENO, "--algoritmo", "dinic", "--bloquear", "Cruz 1,Cruz 5"]) == 0
    assert "FLUXO MÁXIMO: 45" in capsys.readouterr().out


def test_cli_erros(capsys, tmp_path):
    assert main(["resolver", str(tmp_path / "nao_existe.json")]) == 1
    ruim = tmp_path / "ruim.json"
    ruim.write_text('{"nos": [{"id": "a", "papel": "origem"}], "arestas": []}')
    assert main(["resolver", str(ruim)]) == 2
    assert "destino" in capsys.readouterr().err


def test_cli_gerar(tmp_path, capsys):
    destino = tmp_path / "g.json"
    assert main(["gerar", "--tipo", "distribuicao", "--tamanho", "50", "--saida", str(destino)]) == 0
    assert main(["resolver", str(destino), "--sem-imagem"]) == 0


def _app_com_streamlit_falso(monkeypatch, instancia):
    """Executa app.py inteiro com um Streamlit simulado (sem servidor web)."""
    pytest.importorskip("pandas")
    st = MagicMock()
    estado = {}
    st.session_state = estado
    st.radio.return_value = "Exemplo pronto"
    st.selectbox.side_effect = [instancia, "edmonds-karp"]
    st.button.return_value = True
    st.checkbox.return_value = True
    st.slider.return_value = 2
    st.multiselect.return_value = []
    st.data_editor.side_effect = lambda df, **kw: df
    st.columns.side_effect = lambda n: [MagicMock() for _ in range(n)]
    st.tabs.side_effect = lambda nomes: [MagicMock() for _ in nomes]
    monkeypatch.setitem(sys.modules, "streamlit", st)
    runpy.run_path(os.path.join(RAIZ, "app.py"), run_name="__main__")
    return st, estado


@pytest.mark.parametrize("instancia", ["evacuacao_pequeno.json", "distribuicao_pequeno.json",
                                       "generico_clrs.json"])
def test_app_smoke(monkeypatch, instancia):
    st, estado = _app_com_streamlit_falso(monkeypatch, instancia)
    sol, _, _ = estado["resultado"]
    assert sol.resultado.valor > 0
    assert st.pyplot.call_count >= 2          # aba resultado + aba passo a passo
    st.error.assert_not_called()
