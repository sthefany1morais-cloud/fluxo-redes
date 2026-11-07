"""Modelagem genérica: qualquer rede de fluxo (usada nos testes e no exemplo CLRS).

Uma ``origem`` sem ``quantidade`` tem oferta ilimitada e um ``destino`` sem
``quantidade`` tem demanda ilimitada; assim, uma rede clássica com uma fonte e um
sorvedouro é descrita apenas pelas arestas.
"""
from __future__ import annotations

ROTULOS = {
    "titulo": "Rede genérica",
    "origem": "Fonte", "origem_plural": "Fontes",
    "destino": "Sorvedouro", "destino_plural": "Sorvedouros",
    "intermediario": "Vértice",
    "aresta": "aresta", "aresta_plural": "arestas",
    "qtd_origem": "oferta", "qtd_destino": "demanda",
    "unidade": "unidades",
}


def relatorio_extra(sol) -> list[str]:
    return []
