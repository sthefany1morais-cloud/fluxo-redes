"""Modelagem 2: evacuação de uma área (áreas de risco -> ruas -> abrigos).

O grafo é uma *representação abstrata* de uma região (não um mapa real):

* vértice ``origem``        = área de risco (quantidade = taxa de saída, pessoas/min;
                              ``populacao`` opcional = pessoas a evacuar)
* vértice ``intermediario`` = cruzamento
* vértice ``destino``       = abrigo (quantidade = taxa máxima de recepção, pessoas/min)
* aresta                    = rua com capacidade em pessoas/min (``bidirecional``
                              cria as duas mãos)
* ``bloqueios``             = ruas interditadas (capacidade 0): permite simular
                              "e se essa rua for bloqueada?"
"""
from __future__ import annotations

ROTULOS = {
    "titulo": "Evacuação de área",
    "origem": "Área de risco", "origem_plural": "Áreas de risco",
    "destino": "Abrigo", "destino_plural": "Abrigos",
    "intermediario": "Cruzamento",
    "aresta": "rua", "aresta_plural": "ruas",
    "qtd_origem": "taxa de saída", "qtd_destino": "taxa de recepção",
    "unidade": "pessoas/min",
}


def relatorio_extra(sol) -> list[str]:
    """Estimativa simples de tempo de evacuação (ignora o tempo de percurso)."""
    rede = sol.rede
    populacao = sum(n.get("populacao", 0) for n in rede.nos.values()
                    if n.get("papel") == "origem")
    fluxo = sol.resultado.valor
    if populacao and fluxo > 0:
        return [
            f"População a evacuar: {populacao:g} pessoas",
            f"Tempo estimado de evacuação: {populacao / fluxo:.1f} min "
            "(população / fluxo máximo; ignora o tempo de deslocamento)",
        ]
    return []
