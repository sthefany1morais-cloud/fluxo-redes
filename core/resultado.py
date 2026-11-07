"""Estruturas devolvidas pelos algoritmos de fluxo máximo."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Passo:
    """Um caminho aumentante encontrado pelo algoritmo."""

    numero: int                 # 1, 2, 3, ...
    arcos: list[int]            # índices dos arcos do caminho (da fonte ao sorvedouro)
    nos: list[str]              # nomes dos vértices do caminho
    gargalo: float              # capacidade residual mínima = fluxo enviado
    fluxo_total: float          # fluxo acumulado após este passo
    fluxos: list[float] | None = None   # cópia do fluxo de todos os arcos (opcional)


@dataclass
class ResultadoFluxo:
    algoritmo: str
    valor: float                # valor do fluxo máximo
    n_aumentos: int             # caminhos aumentantes usados
    n_buscas: int               # BFS executadas (Dinic: inclui as de nível)
    tempo_s: float
    passos: list[Passo] = field(default_factory=list)


def montar_passo(g, numero, arcos, gargalo, total, snapshots) -> Passo:
    """Cria o registro de um passo; ``snapshots`` guarda uma cópia do fluxo."""
    nos = [g.nomes[g.origem(arcos[0])]] + [g.nomes[g.destino[e]] for e in arcos]
    return Passo(
        numero=numero,
        arcos=list(arcos),
        nos=nos,
        gargalo=gargalo,
        fluxo_total=total,
        fluxos=list(g.fluxo) if snapshots else None,
    )
