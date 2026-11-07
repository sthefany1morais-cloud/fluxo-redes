#!/usr/bin/env python3
"""Interface de linha de comando do projeto Fluxo em Redes.

Exemplos:
    python main.py resolver exemplos/evacuacao_pequeno.json
    python main.py resolver exemplos/evacuacao_pequeno.json --passos --saida saida/
    python main.py resolver exemplos/evacuacao_pequeno.json --bloquear "Cruz 1,Cruz 5"
    python main.py resolver exemplos/distribuicao_grande.json --algoritmo dinic --sem-imagem
    python main.py gerar --tipo evacuacao --tamanho 200 --seed 7 --saida exemplos/meu.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from modelos import ALGORITMOS, ErroEntrada, carregar_json, construir_rede, relatorio, resolver
from modelos.gerador import GERADORES, gerar, salvar_json


def cmd_resolver(args) -> int:
    try:
        dados = carregar_json(args.arquivo)
        bloqueios = [tuple(b.split(",", 1)) for b in args.bloquear or []]
        for b in bloqueios:
            if len(b) != 2:
                raise ErroEntrada([f"use --bloquear \"de,para\" (recebido: {b})"])
        rede = construir_rede(dados, bloqueios)
    except FileNotFoundError:
        print(f"Arquivo não encontrado: {args.arquivo}", file=sys.stderr)
        return 1
    except ErroEntrada as e:
        print("Entrada inválida:", file=sys.stderr)
        for msg in e.erros:
            print(f"  - {msg}", file=sys.stderr)
        return 2

    quer_imagem = bool(args.saida) and not args.sem_imagem
    sol = resolver(rede, args.algoritmo, historico=args.passos or quer_imagem,
                   snapshots=quer_imagem)
    print(relatorio(sol))

    if args.passos:
        print("\nPASSOS (caminhos aumentantes):")
        for p in sol.resultado.passos[: args.max_passos]:
            print(f"  {p.numero:>3}. +{p.gargalo:g}  {' -> '.join(p.nos)}  (total {p.fluxo_total:g})")
        resto = len(sol.resultado.passos) - args.max_passos
        if resto > 0:
            print(f"  ... e mais {resto} passos")

    if quer_imagem:
        from visual import salvar_passos
        pasta = Path(args.saida)
        arquivos = salvar_passos(sol, pasta, max_passos=args.max_passos if args.passos else 0)
        print(f"\n{len(arquivos)} imagem(ns) salva(s) em {pasta}/")
    return 0


def cmd_gerar(args) -> int:
    dados = gerar(args.tipo, args.tamanho, args.seed)
    salvar_json(dados, args.saida)
    print(f"Instância '{dados['nome']}' salva em {args.saida} "
          f"({len(dados['nos'])} nós, {len(dados['arestas'])} arestas)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Fluxo máximo em redes (Edmonds-Karp / Dinic)")
    sub = ap.add_subparsers(dest="comando", required=True)

    r = sub.add_parser("resolver", help="calcula fluxo máximo e corte mínimo de um JSON")
    r.add_argument("arquivo")
    r.add_argument("--algoritmo", choices=list(ALGORITMOS), default="edmonds-karp")
    r.add_argument("--passos", action="store_true", help="lista os caminhos aumentantes")
    r.add_argument("--max-passos", type=int, default=20)
    r.add_argument("--bloquear", action="append", metavar="DE,PARA",
                   help="bloqueia a aresta entre dois vértices (pode repetir)")
    r.add_argument("--saida", help="pasta onde salvar as imagens (PNG)")
    r.add_argument("--sem-imagem", action="store_true")
    r.set_defaults(func=cmd_resolver)

    g = sub.add_parser("gerar", help="gera uma instância aleatória em JSON")
    g.add_argument("--tipo", choices=list(GERADORES), required=True)
    g.add_argument("--tamanho", type=int, default=100, help="nº aproximado de vértices")
    g.add_argument("--seed", type=int, default=42)
    g.add_argument("--saida", required=True)
    g.set_defaults(func=cmd_gerar)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
