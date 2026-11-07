"""Testes das modelagens: validação de entrada, super-fonte, bloqueios e exemplos."""
import copy
import glob
import os

import pytest

from core import verificar_fluxo
from modelos import (ErroEntrada, carregar_json, construir_rede, relatorio, resolver, validar)
from modelos.gerador import gerar, salvar_json
from modelos.tabelas import df_para_registros, montar_dados, pares_unicos

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXEMPLOS = sorted(glob.glob(os.path.join(RAIZ, "exemplos", "*.json")))


def minimo(**extra):
    d = {
        "tipo": "evacuacao",
        "nos": [{"id": "A", "papel": "origem", "quantidade": 10},
                {"id": "B"},
                {"id": "C", "papel": "destino", "quantidade": 8}],
        "arestas": [{"de": "A", "para": "B", "capacidade": 6},
                    {"de": "B", "para": "C", "capacidade": 9}],
    }
    d.update(extra)
    return d


# ----------------------------------------------------------------- entrada
def test_entrada_valida():
    assert validar(minimo()) == []


@pytest.mark.parametrize("mutacao, trecho", [
    (lambda d: d["arestas"][0].update(capacidade=-1), "capacidade"),
    (lambda d: d["arestas"][0].update(capacidade="x"), "capacidade"),
    (lambda d: d["arestas"][0].update(para="Z"), "não é um nó existente"),
    (lambda d: d["arestas"][0].update(para="A"), "laço"),
    (lambda d: d["nos"].append({"id": "A"}), "duplicado"),
    (lambda d: d["nos"][1].update(papel="rei"), "papel"),
    (lambda d: d["nos"][0].update(quantidade=-5), "quantidade"),
    (lambda d: d["nos"][1].update(x=1), "'x' e 'y'"),
    (lambda d: d.update(tipo="marte"), "tipo desconhecido"),
    (lambda d: d.update(bloqueios=[["A", "Z"]]), "bloqueio"),
    (lambda d: d["nos"][0].update(papel="intermediario"), "origem"),
    (lambda d: d["nos"][2].update(papel="intermediario"), "destino"),
    (lambda d: d["nos"].append({"id": "SUPER-FONTE"}), "reservado"),
])
def test_entrada_invalida(mutacao, trecho):
    d = copy.deepcopy(minimo())
    mutacao(d)
    erros = validar(d)
    assert erros and any(trecho in e for e in erros), erros
    with pytest.raises(ErroEntrada):
        construir_rede(d)


def test_entrada_que_nao_e_objeto():
    assert validar([1, 2, 3])
    assert validar({"nos": [], "arestas": []})


def test_ids_numericos_viram_texto():
    d = {"nos": [{"id": 1, "papel": "origem"}, {"id": 2, "papel": "destino"}],
         "arestas": [{"de": 1, "para": 2, "capacidade": 7}]}
    sol = resolver(construir_rede(d))
    assert sol.resultado.valor == 7


# -------------------------------------------------------------- modelagem
def test_super_fonte_limita_pela_oferta():
    sol = resolver(construir_rede(minimo()))
    assert sol.resultado.valor == 6                     # gargalo é a rua A->B
    assert sol.resumo["limite"] == "rede"


def test_origem_e_destino_sem_quantidade_sao_ilimitados():
    d = minimo()
    del d["nos"][0]["quantidade"], d["nos"][2]["quantidade"]
    sol = resolver(construir_rede(d))
    assert sol.resultado.valor == 6
    assert "∞" in relatorio(sol)


def test_varias_origens_e_destinos():
    d = {"tipo": "distribuicao",
         "nos": [{"id": "F1", "papel": "origem", "quantidade": 5},
                 {"id": "F2", "papel": "origem", "quantidade": 7},
                 {"id": "C"},
                 {"id": "L1", "papel": "destino", "quantidade": 4},
                 {"id": "L2", "papel": "destino", "quantidade": 20}],
         "arestas": [{"de": "F1", "para": "C", "capacidade": 100},
                     {"de": "F2", "para": "C", "capacidade": 100},
                     {"de": "C", "para": "L1", "capacidade": 100},
                     {"de": "C", "para": "L2", "capacidade": 100}]}
    sol = resolver(construir_rede(d))
    assert sol.resultado.valor == 12
    assert sol.resumo["limite"] == "oferta"
    assert sol.resumo["por_destino"]["L1"][0] <= 4


def test_bloqueio_reduz_ou_mantem_o_fluxo():
    d = carregar_json(os.path.join(RAIZ, "exemplos", "evacuacao_pequeno.json"))
    base = resolver(construir_rede(d)).resultado.valor
    sol = resolver(construir_rede(d, bloqueios=[("Cruz 1", "Cruz 5")]))
    assert sol.resultado.valor < base
    assert sum(r.bloqueada for r in sol.rede.ruas) == 1
    assert verificar_fluxo(sol.rede.grafo, sol.rede.fonte, sol.rede.sorvedouro) == []


def test_bloquear_nos_dois_sentidos():
    d = minimo()
    d["arestas"][0]["bidirecional"] = True
    rede = construir_rede(d, bloqueios=[("B", "A")])     # ordem invertida
    assert all(r.bloqueada for r in rede.ruas if {r.de, r.para} == {"A", "B"})
    assert resolver(rede).resultado.valor == 0


def test_bloqueios_no_proprio_json():
    d = minimo(bloqueios=[["A", "B"]])
    assert resolver(construir_rede(d)).resultado.valor == 0


def test_bidirecional_cria_duas_mãos():
    d = minimo()
    d["arestas"][0]["bidirecional"] = True
    assert len(construir_rede(d).ruas) == 3


def test_tempo_estimado_na_evacuacao():
    d = minimo()
    d["nos"][0]["populacao"] = 60
    txt = relatorio(resolver(construir_rede(d)))
    assert "10.0 min" in txt                             # 60 pessoas / 6 por minuto


def test_algoritmo_desconhecido():
    with pytest.raises(ValueError):
        resolver(construir_rede(minimo()), "bellman")


# ---------------------------------------------------------- exemplos prontos
@pytest.mark.parametrize("caminho", EXEMPLOS, ids=[os.path.basename(c) for c in EXEMPLOS])
def test_todos_os_exemplos(caminho):
    dados = carregar_json(caminho)
    assert validar(dados) == []
    valores = []
    for algoritmo in ("edmonds-karp", "dinic"):
        sol = resolver(construir_rede(dados), algoritmo)
        g = sol.rede.grafo
        assert verificar_fluxo(g, sol.rede.fonte, sol.rede.sorvedouro) == []
        assert sol.corte.capacidade == sol.resultado.valor      # max-flow min-cut
        valores.append(sol.resultado.valor)
    assert valores[0] == valores[1]


def test_clrs_pelo_json():
    d = carregar_json(os.path.join(RAIZ, "exemplos", "generico_clrs.json"))
    assert resolver(construir_rede(d)).resultado.valor == 23


# ----------------------------------------------------------------- gerador
@pytest.mark.parametrize("tipo", ["distribuicao", "evacuacao"])
def test_gerador_reprodutivel_e_valido(tipo):
    a, b, c = gerar(tipo, 60, 1), gerar(tipo, 60, 1), gerar(tipo, 60, 2)
    assert a == b and a != c
    assert validar(a) == []
    assert resolver(construir_rede(a)).resultado.valor > 0


def test_salvar_e_recarregar(tmp_path):
    d = gerar("evacuacao", 30, 5)
    salvar_json(d, tmp_path / "x.json")
    assert carregar_json(tmp_path / "x.json") == d


# ---------------------------------------------------------- tabelas (interface)
def test_tabelas_df_para_registros():
    pd = pytest.importorskip("pandas")
    df = pd.DataFrame([{"id": "A", "quantidade": 120.0, "x": None},
                       {"id": "B", "quantidade": float("nan"), "x": 1.5},
                       {"id": None, "quantidade": None, "x": None}])
    assert df_para_registros(df) == [{"id": "A", "quantidade": 120}, {"id": "B", "x": 1.5}]


def test_tabelas_pares_e_montagem():
    arestas = [{"de": "A", "para": "B"}, {"de": "B", "para": "A"}, {"de": "B", "para": "C"}]
    assert pares_unicos(arestas) == [("A", "B"), ("B", "C")]
    d = montar_dados({"nome": "n", "tipo": "evacuacao"}, [], [], [("A", "B")])
    assert d["bloqueios"] == [["A", "B"]] and d["tipo"] == "evacuacao"
