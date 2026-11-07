#!/usr/bin/env python3
"""Mede tempo e nº de caminhos aumentantes em instâncias de vários tamanhos.

    python benchmark.py                 # tamanhos padrão
    python benchmark.py --tamanhos 10 100 1000 --repeticoes 5

Gera em docs/resultados/: benchmark.csv, benchmark.md e benchmark.png.
Em cada execução confere que o fluxo é válido, que fluxo máximo = corte mínimo
e que os dois algoritmos concordam.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from core import verificar_fluxo
from modelos import construir_rede, resolver
from modelos.gerador import GERADORES, gerar

SAIDA = Path(__file__).parent / "docs" / "resultados"


def medir(dados, algoritmo, repeticoes):
    melhor, sol = float("inf"), None
    for _ in range(repeticoes):
        rede = construir_rede(dados)
        sol = resolver(rede, algoritmo)
        melhor = min(melhor, sol.resultado.tempo_s)
    g = sol.rede.grafo
    assert verificar_fluxo(g, sol.rede.fonte, sol.rede.sorvedouro) == [], "fluxo inválido!"
    assert sol.corte.capacidade == sol.resultado.valor, "max-flow != min-cut!"
    return sol, melhor


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tamanhos", type=int, nargs="+", default=[10, 30, 100, 300, 1000, 2000])
    ap.add_argument("--repeticoes", type=int, default=3)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    linhas = []
    for tipo in GERADORES:
        for n in args.tamanhos:
            dados = gerar(tipo, n, args.seed)
            valores = set()
            for alg in ("edmonds-karp", "dinic"):
                sol, tempo = medir(dados, alg, args.repeticoes)
                valores.add(sol.resultado.valor)
                g = sol.rede.grafo
                linhas.append({
                    "aplicacao": tipo, "tamanho_nominal": n, "algoritmo": alg,
                    "vertices": len(sol.rede.nos), "arestas": g.m,
                    "fluxo_maximo": sol.resultado.valor,
                    "aumentos": sol.resultado.n_aumentos,
                    "buscas": sol.resultado.n_buscas,
                    "tempo_ms": round(tempo * 1000, 3),
                })
                print(f"{tipo:13} n={n:5} {alg:12} V={linhas[-1]['vertices']:5} "
                      f"E={linhas[-1]['arestas']:6} fluxo={linhas[-1]['fluxo_maximo']:>8g} "
                      f"aumentos={linhas[-1]['aumentos']:5} tempo={linhas[-1]['tempo_ms']:9.2f} ms")
            assert len(valores) == 1, "os algoritmos discordam!"

    SAIDA.mkdir(parents=True, exist_ok=True)
    with open(SAIDA / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    cab = ["aplicacao", "vertices", "arestas", "algoritmo", "fluxo_maximo", "aumentos", "tempo_ms"]
    md = ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)]
    md += ["| " + " | ".join(str(l[c]) for c in cab) + " |" for l in linhas]
    (SAIDA / "benchmark.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    from matplotlib.figure import Figure
    fig = Figure(figsize=(9, 4), dpi=120)
    for k, tipo in enumerate(GERADORES):
        ax = fig.add_subplot(1, 2, k + 1)
        for alg, cor in (("edmonds-karp", "#1f77b4"), ("dinic", "#ff7f0e")):
            pts = [(l["arestas"], l["tempo_ms"]) for l in linhas
                   if l["aplicacao"] == tipo and l["algoritmo"] == alg]
            ax.plot(*zip(*pts), marker="o", color=cor, label=alg)
        ax.set_xscale("log"), ax.set_yscale("log")
        ax.set_xlabel("arestas (E)"), ax.set_ylabel("tempo (ms)")
        ax.set_title(tipo), ax.grid(alpha=0.3), ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(SAIDA / "benchmark.png")
    print(f"\nResultados salvos em {SAIDA}/")


if __name__ == "__main__":
    main()
