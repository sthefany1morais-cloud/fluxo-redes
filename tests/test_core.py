"""Testes do núcleo: Edmonds-Karp, Dinic, corte mínimo e verificador de fluxo."""
import random

import pytest

from core import Grafo, corte_minimo, dinic, edmonds_karp, verificar_fluxo

ALGORITMOS = [edmonds_karp, dinic]


def clrs() -> Grafo:
    """Exemplo clássico do CLRS (Cormen et al.): fluxo máximo = 23."""
    g = Grafo()
    for u, v, c in [("s", "v1", 16), ("s", "v2", 13), ("v1", "v3", 12), ("v2", "v1", 4),
                    ("v2", "v4", 14), ("v3", "v2", 9), ("v3", "t", 20), ("v4", "v3", 7),
                    ("v4", "t", 4)]:
        g.adicionar_aresta(u, v, c)
    return g


def aleatorio(n: int, m: int, seed: int, cap_max: int = 20) -> Grafo:
    rng = random.Random(seed)
    g = Grafo()
    for i in range(n):
        g.adicionar_no(str(i))
    for _ in range(m):
        u, v = rng.sample(range(n), 2)
        g.adicionar_aresta(str(u), str(v), rng.randint(0, cap_max))
    return g


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_exemplo_clrs(alg):
    g = clrs()
    res = alg(g, "s", "t")
    assert res.valor == 23
    assert verificar_fluxo(g, "s", "t") == []


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_sem_caminho(alg):
    g = Grafo()
    g.adicionar_aresta("s", "a", 5)
    g.adicionar_aresta("b", "t", 5)       # não há ligação entre a e b
    res = alg(g, "s", "t")
    assert res.valor == 0 and res.n_aumentos == 0


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_aresta_capacidade_zero(alg):
    g = Grafo()
    g.adicionar_aresta("s", "a", 0)
    g.adicionar_aresta("a", "t", 10)
    assert alg(g, "s", "t").valor == 0


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_fonte_igual_sorvedouro(alg):
    g = clrs()
    with pytest.raises(ValueError):
        alg(g, "s", "s")


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_vertice_inexistente(alg):
    with pytest.raises(KeyError):
        alg(clrs(), "s", "x")


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_arestas_paralelas(alg):
    g = Grafo()
    g.adicionar_aresta("s", "t", 3)
    g.adicionar_aresta("s", "t", 4)
    assert alg(g, "s", "t").valor == 7


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_necessita_arco_reverso(alg):
    """Rede em que a resposta ótima exige desfazer fluxo (arco residual reverso)."""
    g = Grafo()
    for u, v, c in [("s", "a", 1), ("s", "b", 1), ("a", "b", 1), ("a", "t", 1), ("b", "t", 1)]:
        g.adicionar_aresta(u, v, c)
    assert alg(g, "s", "t").valor == 2


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_capacidades_decimais(alg):
    g = Grafo()
    g.adicionar_aresta("s", "a", 2.5)
    g.adicionar_aresta("a", "t", 1.25)
    g.adicionar_aresta("s", "t", 0.5)
    res = alg(g, "s", "t")
    assert res.valor == pytest.approx(1.75)
    assert verificar_fluxo(g, "s", "t") == []


def test_capacidade_negativa_e_laco():
    g = Grafo()
    with pytest.raises(ValueError):
        g.adicionar_aresta("a", "b", -1)
    with pytest.raises(ValueError):
        g.adicionar_aresta("a", "a", 1)


def test_rodar_duas_vezes_da_o_mesmo_resultado():
    g = clrs()
    assert edmonds_karp(g, "s", "t").valor == edmonds_karp(g, "s", "t").valor == 23


def test_historico_e_snapshots():
    g = clrs()
    res = edmonds_karp(g, "s", "t", historico=True, snapshots=True)
    assert len(res.passos) == res.n_aumentos
    assert res.passos[-1].fluxo_total == 23
    assert sum(p.gargalo for p in res.passos) == 23
    assert all(p.nos[0] == "s" and p.nos[-1] == "t" for p in res.passos)
    assert res.passos[0].fluxos is not None and len(res.passos[0].fluxos) == len(g.fluxo)
    # o snapshot do primeiro passo não pode refletir o estado final
    assert res.passos[0].fluxos != g.fluxo


def test_edmonds_karp_usa_sempre_caminho_mais_curto():
    """Propriedade-chave do algoritmo: os comprimentos dos caminhos nunca diminuem."""
    for seed in range(10):
        g = aleatorio(15, 50, seed)
        res = edmonds_karp(g, "0", "14", historico=True)
        tamanhos = [len(p.arcos) for p in res.passos]
        assert tamanhos == sorted(tamanhos)


@pytest.mark.parametrize("alg", ALGORITMOS)
def test_fluxo_maximo_igual_corte_minimo(alg):
    for seed in range(30):
        g = aleatorio(12, 40, seed)
        res = alg(g, "0", "11")
        corte = corte_minimo(g, "0")
        assert corte.capacidade == res.valor
        assert "0" in corte.lado_fonte and "11" not in corte.lado_fonte
        assert verificar_fluxo(g, "0", "11") == []


def test_corte_do_clrs():
    g = clrs()
    edmonds_karp(g, "s", "t")
    corte = corte_minimo(g, "s")
    assert corte.capacidade == 23
    # o corte clássico do CLRS é {s, v1, v2, v4} | {v3, t}
    assert corte.lado_fonte == {"s", "v1", "v2", "v4"}


def test_edmonds_karp_igual_a_dinic():
    for seed in range(40):
        g1, g2 = aleatorio(20, 80, seed), aleatorio(20, 80, seed)
        assert edmonds_karp(g1, "0", "19").valor == dinic(g2, "0", "19").valor


def test_validacao_cruzada_com_networkx():
    """networkx só entra aqui, nos testes: confere a resposta do nosso algoritmo."""
    nx = pytest.importorskip("networkx")
    for seed in range(40):
        g = aleatorio(18, 70, seed)
        D = nx.DiGraph()
        for e in g.arestas():
            u, v = g.nomes[g.origem(e)], g.nomes[g.destino[e]]
            D.add_edge(u, v, capacity=D[u][v]["capacity"] + g.cap[e] if D.has_edge(u, v) else g.cap[e])
        esperado = nx.maximum_flow_value(D, "0", "17") if "0" in D and "17" in D else 0
        assert edmonds_karp(g, "0", "17").valor == esperado


def test_verificador_detecta_fluxo_invalido():
    g = clrs()
    edmonds_karp(g, "s", "t")
    g.fluxo[0] += 100                     # estoura capacidade e quebra a antissimetria
    assert verificar_fluxo(g, "s", "t") != []


def test_grafo_grande_nao_estoura_recursao():
    """Caminho com 5000 vértices: a busca do Dinic é iterativa."""
    g = Grafo()
    for i in range(5000):
        g.adicionar_aresta(f"n{i}", f"n{i + 1}", 3)
    assert dinic(g, "n0", "n5000").valor == 3
    assert edmonds_karp(g, "n0", "n5000").valor == 3
