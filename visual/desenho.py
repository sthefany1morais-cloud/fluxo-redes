"""Desenho do grafo, do fluxo e do corte mínimo (matplotlib, sem pyplot).

Só a *desenho* usa bibliotecas externas; o algoritmo é todo do pacote ``core``.
"""
from __future__ import annotations

import math
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

from core import EPS
from modelos.base import FONTE, SORVEDOURO

COR_NO = {"origem": "#8fd694", "destino": "#8ab6f9", "intermediario": "#e3e3e3",
          "super": "#bdbdbd"}
COR_FLUXO, COR_SATURADA = "#1f77b4", "#ff7f0e"
COR_CAMINHO, COR_CORTE, COR_BLOQ, COR_VAZIA = "#2ca02c", "#d6249f", "#d62728", "#b9b9b9"


def posicoes(rede) -> dict[str, tuple[float, float]]:
    """Posição (x, y) de cada vértice.

    Usa as coordenadas do JSON quando todos os vértices as têm; caso contrário
    organiza em camadas pela distância (BFS) a partir das origens.
    """
    nos = rede.nos
    if all(n.get("x") is not None and n.get("y") is not None for n in nos.values()):
        pos = {i: (float(n["x"]), float(n["y"])) for i, n in nos.items()}
    else:
        camada = {i: 0 for i, n in nos.items() if n["papel"] == "origem"}
        fila = list(camada)
        viz: dict[str, list[str]] = {i: [] for i in nos}
        for r in rede.ruas:
            viz[r.de].append(r.para)
        while fila:
            u = fila.pop(0)
            for v in viz[u]:
                if v not in camada:
                    camada[v] = camada[u] + 1
                    fila.append(v)
        extra = max(camada.values(), default=0) + 1
        grupos: dict[int, list[str]] = {}
        for i in nos:
            grupos.setdefault(camada.get(i, extra), []).append(i)
        pos = {}
        for k, ids in grupos.items():
            for j, i in enumerate(ids):
                pos[i] = (float(k), j - (len(ids) - 1) / 2)
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    largura = (max(xs) - min(xs)) or 1.0
    folga = 0.18 * largura + 0.6
    ym = sum(ys) / len(ys)
    pos[FONTE] = (min(xs) - folga, ym)
    pos[SORVEDOURO] = (max(xs) + folga, ym)
    return pos


def _num(x: float) -> str:
    return "∞" if x > 1e12 else f"{x:g}"


def desenhar(rede, fluxos=None, caminho=None, corte=None, titulo=None,
             rotulos=None, mostrar_super=None, figsize=None) -> Figure:
    """Devolve uma Figure do grafo.

    fluxos   : lista de fluxo por arco (padrão: o fluxo atual do grafo) — permite
               desenhar qualquer passo salvo no histórico;
    caminho  : índices de arcos do caminho aumentante a destacar (verde);
    corte    : Corte a destacar (arestas em magenta, lado da fonte com borda);
    rotulos  : mostra "fluxo/capacidade" nas arestas (padrão: só em grafos pequenos);
    mostrar_super : desenha SUPER-FONTE / SUPER-SORVEDOURO (padrão: grafos pequenos).
    """
    g = rede.grafo
    fluxos = g.fluxo if fluxos is None else fluxos
    grande = len(rede.nos) > 40
    rotulos = (not grande) if rotulos is None else rotulos
    mostrar_super = (len(rede.nos) <= 30) if mostrar_super is None else mostrar_super
    pos = posicoes(rede)
    caminho = set(caminho or [])
    arcos_corte = set(corte.arcos) if corte else set()

    fig = Figure(figsize=figsize or ((7, 5) if not grande else (11, 9)), dpi=110)
    ax = fig.add_subplot(111)
    ax.set_axis_off()
    ax.set_aspect("equal", adjustable="datalim")
    tam_no = 900 if not grande else 28
    raio_pt = math.sqrt(tam_no) / 2 + 1

    # --- arestas -----------------------------------------------------------
    arcos = [(r.arco, r.de, r.para, r.bloqueada) for r in rede.ruas]
    if mostrar_super:
        arcos += [(e, FONTE, i, False) for i, e in rede.arco_origem.items()]
        arcos += [(e, i, SORVEDOURO, False) for i, e in rede.arco_destino.items()]
    existentes = {(u, v) for _, u, v, _ in arcos}
    cap_max = max((g.cap[e] for e, *_ in arcos if g.cap[e] < 1e12), default=1) or 1
    for e, u, v, bloq in arcos:
        f, c = fluxos[e], g.cap[e]
        super_arco = u == FONTE or v == SORVEDOURO
        if bloq:
            cor, larg, estilo = COR_BLOQ, 1.3, "--"
        elif e in arcos_corte:
            cor, larg, estilo = COR_CORTE, 3.4, "-"
        elif e in caminho:
            cor, larg, estilo = COR_CAMINHO, 3.6, "-"
        elif f > EPS:
            cor = COR_SATURADA if f >= c - EPS else COR_FLUXO
            larg, estilo = 1.2 + 4.0 * min(f, cap_max) / cap_max, "-"
        else:
            cor, larg, estilo = COR_VAZIA, 0.9 if not grande else 0.5, "-"
        if super_arco and cor == COR_VAZIA:
            estilo = ":"
        rad = (0.24 if not grande else 0.10) if (v, u) in existentes else 0.0
        (x1, y1), (x2, y2) = pos[u], pos[v]
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9 if not grande else 4,
            connectionstyle=f"arc3,rad={rad}", shrinkA=raio_pt, shrinkB=raio_pt,
            lw=larg, color=cor, linestyle=estilo, zorder=2))
        if rotulos:
            dx, dy = x2 - x1, y2 - y1
            mx = (x1 + x2) / 2 + 0.5 * rad * dy
            my = (y1 + y2) / 2 - 0.5 * rad * dx
            ilimitado = super_arco and (v if u == FONTE else u) in rede.ilimitados
            ax.text(mx, my, f"{_num(f)}/{'∞' if ilimitado else _num(c)}", fontsize=6.5,
                    ha="center", va="center",
                    zorder=4, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    # --- vértices ------------------------------------------------------------
    nomes = list(rede.nos) + ([FONTE, SORVEDOURO] if mostrar_super else [])
    lado_s = corte.lado_fonte if corte else set()
    for i in nomes:
        papel = rede.nos[i]["papel"] if i in rede.nos else "super"
        x, y = pos[i]
        ax.scatter([x], [y], s=tam_no, c=COR_NO[papel], zorder=3,
                   edgecolors=COR_CORTE if i in lado_s else "#555555",
                   linewidths=2.2 if i in lado_s else 0.8)
        if not grande:
            rotulo = {FONTE: "S*", SORVEDOURO: "T*"}.get(i, i)
            if len(rotulo) > 7 and " " in rotulo:
                rotulo = rotulo.replace(" ", "\n", 1)      # "Bairro\nNorte" cabe no círculo
            ax.text(x, y, rotulo, fontsize=6.5 if len(rotulo) > 6 else 8, ha="center",
                    va="center", zorder=5, linespacing=0.95)

    # --- título e legenda ------------------------------------------------------
    if titulo:
        ax.set_title(titulo, fontsize=10)
    leg = [Line2D([0], [0], color=COR_FLUXO, lw=3, label="com fluxo"),
           Line2D([0], [0], color=COR_SATURADA, lw=3, label="saturada"),
           Line2D([0], [0], color=COR_VAZIA, lw=1.5, label="sem fluxo")]
    if caminho:
        leg.append(Line2D([0], [0], color=COR_CAMINHO, lw=3, label="caminho aumentante"))
    if corte:
        leg.append(Line2D([0], [0], color=COR_CORTE, lw=3, label="corte mínimo"))
    if any(r.bloqueada for r in rede.ruas):
        leg.append(Line2D([0], [0], color=COR_BLOQ, lw=1.5, ls="--", label="bloqueada"))
    ax.legend(handles=leg, loc="lower center", bbox_to_anchor=(0.5, -0.08),
              ncol=len(leg), fontsize=7, frameon=False)
    ax.autoscale_view()
    fig.tight_layout()
    return fig


def salvar_figura(fig: Figure, caminho: str | Path) -> None:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, bbox_inches="tight")


def salvar_passos(sol, pasta: str | Path, max_passos: int = 20) -> list[Path]:
    """Salva um PNG por caminho aumentante (até ``max_passos``) e o resultado final.

    Exige que a solução tenha sido calculada com ``historico=True, snapshots=True``.
    """
    pasta = Path(pasta)
    arquivos = []
    rede, res = sol.rede, sol.resultado
    for p in res.passos[:max_passos]:
        fig = desenhar(rede, fluxos=p.fluxos, caminho=p.arcos,
                       titulo=f"Passo {p.numero}: +{_num(p.gargalo)} por {' → '.join(p.nos)}  "
                              f"(fluxo total {_num(p.fluxo_total)})")
        arq = pasta / f"passo_{p.numero:02d}.png"
        salvar_figura(fig, arq)
        arquivos.append(arq)
    fig = desenhar(rede, corte=sol.corte,
                   titulo=f"Fluxo máximo = {_num(res.valor)} {rede.unidade} "
                          f"| corte mínimo = {_num(sol.corte.capacidade)}")
    arq = pasta / "final_corte_minimo.png"
    salvar_figura(fig, arq)
    arquivos.append(arq)
    return arquivos
