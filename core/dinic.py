"""Algoritmo de Dinic (bônus, implementação própria).

Em cada *fase*:
  1. uma BFS rotula cada vértice com seu nível (distância a partir de s);
  2. uma busca em profundidade com ponteiros ``it[u]`` encontra caminhos usando
     só arcos que sobem exatamente um nível (o "grafo de níveis"), até que nenhum
     reste (fluxo bloqueante).
O número de fases é no máximo V, e cada fase custa O(V*E): total O(V^2 * E).

A busca em profundidade é iterativa para não estourar a recursão do Python em
grafos grandes.
"""
from __future__ import annotations

from collections import deque
from math import inf
from time import perf_counter

from .grafo import EPS, Grafo
from .resultado import ResultadoFluxo, montar_passo


def dinic(
    g: Grafo,
    fonte: str,
    sorvedouro: str,
    historico: bool = False,
    snapshots: bool = False,
) -> ResultadoFluxo:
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
        # --- fase: BFS de níveis ---------------------------------------------
        n_buscas += 1
        nivel = [-1] * g.n
        nivel[s] = 0
        fila = deque([s])
        while fila:
            u = fila.popleft()
            for e in g.adj[u]:
                v = g.destino[e]
                if nivel[v] < 0 and g.cap[e] - g.fluxo[e] > EPS:
                    nivel[v] = nivel[u] + 1
                    fila.append(v)
        if nivel[t] < 0:
            break

        # --- fluxo bloqueante no grafo de níveis -----------------------------
        it = [0] * g.n                   # próximo arco a testar em cada vértice
        fim_da_fase = False
        while not fim_da_fase:
            caminho: list[int] = []
            u = s
            while u != t:
                achado = -1
                adj_u = g.adj[u]
                while it[u] < len(adj_u):
                    e = adj_u[it[u]]
                    v = g.destino[e]
                    if g.cap[e] - g.fluxo[e] > EPS and nivel[v] == nivel[u] + 1:
                        achado = e
                        break
                    it[u] += 1
                if achado >= 0:
                    caminho.append(achado)
                    u = g.destino[achado]
                elif u == s:
                    fim_da_fase = True   # nada mais sai de s: fase terminou
                    break
                else:
                    e = caminho.pop()    # beco sem saída: recua e descarta o arco
                    u = g.destino[e ^ 1]
                    it[u] += 1
            if fim_da_fase:
                break

            gargalo = min(g.cap[e] - g.fluxo[e] for e in caminho)
            for e in caminho:
                g.fluxo[e] += gargalo
                g.fluxo[e ^ 1] -= gargalo
            total += gargalo
            n_aumentos += 1
            if historico:
                passos.append(montar_passo(g, n_aumentos, caminho, gargalo, total, snapshots))

    return ResultadoFluxo(
        algoritmo="Dinic",
        valor=total,
        n_aumentos=n_aumentos,
        n_buscas=n_buscas,
        tempo_s=perf_counter() - t0,
        passos=passos,
    )
