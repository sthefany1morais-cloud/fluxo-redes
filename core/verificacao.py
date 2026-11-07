"""Verificador independente de um fluxo: confere as duas restrições do modelo."""
from __future__ import annotations

from .grafo import Grafo

TOL = 1e-6


def verificar_fluxo(g: Grafo, fonte: str, sorvedouro: str) -> list[str]:
    """Devolve a lista de violações (vazia = fluxo válido).

    Confere: (1) 0 <= f(e) <= c(e); (2) antissimetria f(e) = -f(e^1);
    (3) conservação em todo vértice que não é fonte nem sorvedouro;
    (4) o que sai da fonte é igual ao que chega ao sorvedouro.
    """
    erros: list[str] = []
    for e in g.arestas():
        f, c = g.fluxo[e], g.cap[e]
        if f < -TOL or f > c + TOL:
            erros.append(f"capacidade violada em {g.nome_aresta(e)}: fluxo {f} / cap {c}")
        if abs(g.fluxo[e] + g.fluxo[e ^ 1]) > TOL:
            erros.append(f"antissimetria violada em {g.nome_aresta(e)}")

    s, t = g.indice[fonte], g.indice[sorvedouro]
    for u in range(g.n):
        if u in (s, t):
            continue
        liquido = sum(g.fluxo[e] for e in g.adj[u])
        if abs(liquido) > TOL:
            erros.append(f"conservação violada em {g.nomes[u]}: saldo {liquido}")

    saida = sum(g.fluxo[e] for e in g.adj[s])
    entrada = -sum(g.fluxo[e] for e in g.adj[t])
    if abs(saida - entrada) > TOL:
        erros.append(f"fluxo que sai de s ({saida}) difere do que chega a t ({entrada})")
    return erros
