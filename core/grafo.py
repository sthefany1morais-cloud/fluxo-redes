"""Estrutura de dados do grafo de fluxo, com a rede residual embutida.

Cada aresta (u, v, c) é guardada como um *par de arcos* em vetores paralelos:

* o arco de índice par ``e`` é a aresta original u -> v, com capacidade ``c``;
* o arco ``e ^ 1`` é o arco reverso v -> u, com capacidade 0.

A capacidade residual de um arco é ``cap[e] - fluxo[e]``. Como mantemos
``fluxo[e ^ 1] == -fluxo[e]``, empurrar fluxo por ``e`` aumenta automaticamente
a capacidade residual do arco reverso (é isso que permite "desfazer" fluxo).

Esta é uma implementação própria: nenhuma biblioteca de grafos é usada.
"""
from __future__ import annotations

EPS = 1e-9  # tolerância para comparar capacidades residuais com zero


class Grafo:
    """Grafo dirigido com capacidades, listas de adjacência e fluxo por arco."""

    def __init__(self) -> None:
        self.nomes: list[str] = []          # índice -> nome do vértice
        self.indice: dict[str, int] = {}    # nome -> índice do vértice
        self.adj: list[list[int]] = []      # vértice -> arcos que saem dele
        self.destino: list[int] = []        # arco -> vértice de destino
        self.cap: list[float] = []          # arco -> capacidade
        self.fluxo: list[float] = []        # arco -> fluxo atual

    # ------------------------------------------------------------ tamanho
    @property
    def n(self) -> int:
        """Número de vértices."""
        return len(self.nomes)

    @property
    def m(self) -> int:
        """Número de arestas originais (sem contar os arcos reversos)."""
        return len(self.destino) // 2

    # --------------------------------------------------------- construção
    def adicionar_no(self, nome: str) -> int:
        if nome not in self.indice:
            self.indice[nome] = len(self.nomes)
            self.nomes.append(nome)
            self.adj.append([])
        return self.indice[nome]

    def adicionar_aresta(self, origem: str, destino: str, capacidade: float) -> int:
        """Adiciona a aresta origem -> destino e devolve o índice do arco."""
        if capacidade < 0:
            raise ValueError(f"capacidade negativa em {origem} -> {destino}")
        if origem == destino:
            raise ValueError(f"laço não permitido: {origem} -> {destino}")
        u = self.adicionar_no(origem)
        v = self.adicionar_no(destino)
        e = len(self.destino)
        # arco direto
        self.destino.append(v)
        self.cap.append(capacidade)
        self.fluxo.append(0)
        self.adj[u].append(e)
        # arco reverso (capacidade 0)
        self.destino.append(u)
        self.cap.append(0)
        self.fluxo.append(0)
        self.adj[v].append(e + 1)
        return e

    # ------------------------------------------------------------ consulta
    def origem(self, e: int) -> int:
        """Vértice de origem do arco ``e`` (é o destino do arco reverso)."""
        return self.destino[e ^ 1]

    def residual(self, e: int) -> float:
        return self.cap[e] - self.fluxo[e]

    def arestas(self) -> range:
        """Índices dos arcos originais (os pares)."""
        return range(0, len(self.destino), 2)

    def nome_aresta(self, e: int) -> str:
        return f"{self.nomes[self.origem(e)]} -> {self.nomes[self.destino[e]]}"

    def valor_fluxo(self, fonte: str) -> float:
        """Fluxo líquido que sai da fonte (soma dos fluxos dos arcos incidentes)."""
        s = self.indice[fonte]
        return sum(self.fluxo[e] for e in self.adj[s])

    # ------------------------------------------------------------ utilidades
    def resetar(self) -> None:
        """Zera o fluxo de todos os arcos (mantém as capacidades)."""
        self.fluxo = [0] * len(self.fluxo)

    def copiar(self) -> "Grafo":
        h = Grafo()
        h.nomes = list(self.nomes)
        h.indice = dict(self.indice)
        h.adj = [list(a) for a in self.adj]
        h.destino = list(self.destino)
        h.cap = list(self.cap)
        h.fluxo = list(self.fluxo)
        return h
