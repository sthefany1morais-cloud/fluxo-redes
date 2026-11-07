"""Algoritmo de Edmonds-Karp (implementação própria).

Ford-Fulkerson com uma regra de escolha: o caminho aumentante é sempre o de
**menor número de arestas** na rede residual, encontrado por BFS.

Pseudocódigo
------------
    EDMONDS-KARP(G, s, t)
        para toda aresta (u, v): f(u, v) <- 0
        repita
            P <- BFS em G_f de s até t        # caminho mais curto com residual > 0
            se não existe P: pare
            gargalo <- min{ c_f(e) : e em P }
            para cada e = (u, v) em P:
                f(u, v) <- f(u, v) + gargalo
                f(v, u) <- f(v, u) - gargalo
        devolva |f| = soma dos fluxos que saem de s

Complexidade: O(V * E^2) no tempo (O(V*E) aumentos, cada um com uma BFS O(E))
e O(V + E) no espaço.
"""
from __future__ import annotations

from collections import deque
from math import inf
from time import perf_counter

from .grafo import EPS, Grafo
from .resultado import ResultadoFluxo, montar_passo


def edmonds_karp(
    g: Grafo,
    fonte: str,
    sorvedouro: str,
    historico: bool = False,
    snapshots: bool = False,
) -> ResultadoFluxo:
    """Calcula o fluxo máximo de ``fonte`` a ``sorvedouro``.

    O fluxo fica gravado em ``g.fluxo``. Se ``historico`` for verdadeiro, cada
    caminho aumentante é registrado (e, com ``snapshots``, também o estado do
    fluxo naquele instante, usado na visualização passo a passo).
    """
    if fonte not in g.indice or sorvedouro not in g.indice:
        raise KeyError("fonte ou sorvedouro inexistente no grafo")
    s, t = g.indice[fonte], g.indice[sorvedouro]
    if s == t:
        raise ValueError("fonte e sorvedouro devem ser vértices diferentes")

    t0 = perf_counter()
    g.resetar()
    total = 0
    n_aumentos = 0
    n_buscas = 0
    passos = []

    while True:
        # --- 1) BFS na rede residual: acha o caminho com menos arestas -------
        n_buscas += 1
        arco_pai = [-1] * g.n            # arco usado para chegar em cada vértice
        visitado = [False] * g.n
        visitado[s] = True
        fila = deque([s])
        while fila and not visitado[t]:
            u = fila.popleft()
            for e in g.adj[u]:
                v = g.destino[e]
                if not visitado[v] and g.cap[e] - g.fluxo[e] > EPS:
                    visitado[v] = True
                    arco_pai[v] = e
                    fila.append(v)
                    if v == t:
                        break
        if not visitado[t]:
            break                        # não há mais caminho aumentante

        # --- 2) gargalo: menor capacidade residual do caminho ----------------
        gargalo = inf
        v = t
        while v != s:
            e = arco_pai[v]
            gargalo = min(gargalo, g.cap[e] - g.fluxo[e])
            v = g.destino[e ^ 1]

        # --- 3) aumenta o fluxo ao longo do caminho --------------------------
        caminho = []
        v = t
        while v != s:
            e = arco_pai[v]
            g.fluxo[e] += gargalo
            g.fluxo[e ^ 1] -= gargalo
            caminho.append(e)
            v = g.destino[e ^ 1]
        caminho.reverse()

        total += gargalo
        n_aumentos += 1
        if historico:
            passos.append(montar_passo(g, n_aumentos, caminho, gargalo, total, snapshots))

    return ResultadoFluxo(
        algoritmo="Edmonds-Karp",
        valor=total,
        n_aumentos=n_aumentos,
        n_buscas=n_buscas,
        tempo_s=perf_counter() - t0,
        passos=passos,
    )
