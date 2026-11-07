"""Modelagem 1: rede de distribuição (fábricas -> centros -> lojas).

* vértice ``origem``        = fábrica (quantidade = produção, caminhões/dia)
* vértice ``intermediario`` = centro de distribuição
* vértice ``destino``       = loja (quantidade = demanda, caminhões/dia)
* aresta                    = rota com capacidade em caminhões/dia
"""
from __future__ import annotations

ROTULOS = {
    "titulo": "Rede de distribuição",
    "origem": "Fábrica", "origem_plural": "Fábricas",
    "destino": "Loja", "destino_plural": "Lojas",
    "intermediario": "Centro de distribuição",
    "aresta": "rota", "aresta_plural": "rotas",
    "qtd_origem": "produção", "qtd_destino": "demanda",
    "unidade": "caminhões/dia",
}


def relatorio_extra(sol) -> list[str]:
    """Linhas adicionais do relatório, específicas da distribuição."""
    linhas = []
    demanda = sum(c for _, c in sol.resumo["por_destino"].values())
    if demanda and demanda != float("inf"):
        linhas.append(
            f"Demanda atendida: {sol.resultado.valor:g} de {demanda:g} "
            f"({100 * sol.resultado.valor / demanda:.1f}%)"
        )
    return linhas
