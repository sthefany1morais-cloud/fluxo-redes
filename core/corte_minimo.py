"""Corte mínimo a partir de um fluxo máximo (teorema max-flow min-cut).

Depois que o fluxo máximo foi calculado, nenhum caminho aumentante existe. O
conjunto S de vértices ainda alcançáveis a partir da fonte na rede residual e o
complemento T = V - S formam um corte (S, T) cuja capacidade é igual ao valor
do fluxo máximo. As arestas que cruzam de S para T são os *gargalos* da rede.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .grafo import EPS, Grafo


@dataclass
class Corte:
    lado_fonte: set[str]      # vértices alcançáveis a partir de s (conjunto S)
    arcos: list[int]          # arcos saturados que cruzam de S para T
    capacidade: float         # soma das capacidades desses arcos (= fluxo máximo)


def corte_minimo(g: Grafo, fonte: str) -> Corte:
    """Extrai o corte mínimo. Deve ser chamado após o algoritmo de fluxo."""
    s = g.indice[fonte]
    alcancavel = [False] * g.n
    alcancavel[s] = True
    fila = deque([s])
    while fila:
        u = fila.popleft()
        for e in g.adj[u]:
            v = g.destino[e]
            if not alcancavel[v] and g.cap[e] - g.fluxo[e] > EPS:
                alcancavel[v] = True
                fila.append(v)

    arcos = [
        e
        for e in g.arestas()
        if alcancavel[g.origem(e)] and not alcancavel[g.destino[e]] and g.cap[e] > EPS
    ]
    return Corte(
        lado_fonte={g.nomes[i] for i in range(g.n) if alcancavel[i]},
        arcos=arcos,
        capacidade=sum(g.cap[e] for e in arcos),
    )
