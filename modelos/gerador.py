"""Geradores de instâncias aleatórias (com semente fixa, para reprodutibilidade).

Servem para criar entradas de vários tamanhos sem escrever JSON à mão:

* distribuição: grafo em camadas  fábricas -> centros (2 camadas) -> lojas;
* evacuação:    malha de ruas (grade) com avenidas, áreas de risco à esquerda e
                abrigos à direita.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path


def gerar_distribuicao(n: int, seed: int = 42) -> dict:
    """Instância de distribuição com cerca de ``n`` vértices."""
    rng = random.Random(seed)
    nf = max(2, round(0.15 * n))
    nl = max(2, round(0.25 * n))
    nc = max(2, n - nf - nl)
    c1 = math.ceil(nc / 2)
    camadas = [
        [f"F{i + 1}" for i in range(nf)],
        [f"D{i + 1}" for i in range(c1)],
        [f"D{c1 + i + 1}" for i in range(nc - c1)],
        [f"L{i + 1}" for i in range(nl)],
    ]
    nos = []
    for k, camada in enumerate(camadas):
        for j, nid in enumerate(camada):
            no = {"id": nid, "x": k, "y": round(j / max(1, len(camada) - 1), 3)}
            if k == 0:
                no.update(papel="origem", quantidade=rng.randint(80, 160))
            elif k == 3:
                no.update(papel="destino", quantidade=rng.randint(50, 110))
            else:
                no["papel"] = "intermediario"
            nos.append(no)

    arestas = []
    for a, b in zip(camadas, camadas[1:]):
        ligados = set()
        for u in a:
            for v in rng.sample(b, min(len(b), rng.randint(2, 4))):
                ligados.add((u, v))
        for v in b:                       # todo vértice recebe ao menos uma rota
            if not any(p[1] == v for p in ligados):
                ligados.add((rng.choice(a), v))
        for u, v in sorted(ligados):
            arestas.append({"de": u, "para": v, "capacidade": rng.randint(10, 50)})

    return {"nome": f"Distribuição aleatória (~{n} vértices, seed {seed})",
            "tipo": "distribuicao", "nos": nos, "arestas": arestas}


def gerar_evacuacao(n: int, seed: int = 42) -> dict:
    """Instância de evacuação: grade de ruas com cerca de ``n`` cruzamentos."""
    rng = random.Random(seed)
    linhas = max(3, round(math.sqrt(n)))
    colunas = max(3, math.ceil(n / linhas))
    nid = lambda r, c: f"C{r + 1}-{c + 1}"

    k = max(2, linhas // 3)
    risco = set(rng.sample(range(linhas), min(linhas, k)))
    abrigo = set(rng.sample(range(linhas), min(linhas, k)))

    nos = []
    for r in range(linhas):
        for c in range(colunas):
            no = {"id": nid(r, c), "papel": "intermediario", "x": c, "y": linhas - 1 - r}
            if c == 0 and r in risco:
                no.update(papel="origem", quantidade=rng.randint(15, 40),
                          populacao=rng.randint(200, 800))
            elif c == colunas - 1 and r in abrigo:
                no.update(papel="destino", quantidade=rng.randint(30, 80))
            nos.append(no)

    arestas = []
    for r in range(linhas):
        for c in range(colunas):
            if c + 1 < colunas:           # rua horizontal (avenida a cada 3 linhas)
                cap = 50 if r % 3 == 0 else rng.choice([10, 20, 30])
                arestas.append({"de": nid(r, c), "para": nid(r, c + 1),
                                "capacidade": cap, "bidirecional": True})
            if r + 1 < linhas:            # rua vertical
                arestas.append({"de": nid(r, c), "para": nid(r + 1, c),
                                "capacidade": rng.choice([10, 20, 30]), "bidirecional": True})

    return {"nome": f"Cidade em grade {linhas}x{colunas} (seed {seed})",
            "tipo": "evacuacao", "nos": nos, "arestas": arestas}


GERADORES = {"distribuicao": gerar_distribuicao, "evacuacao": gerar_evacuacao}


def gerar(tipo: str, n: int, seed: int = 42) -> dict:
    if tipo not in GERADORES:
        raise ValueError(f"tipo desconhecido '{tipo}' (use: {', '.join(GERADORES)})")
    return GERADORES[tipo](n, seed)


def salvar_json(dados: dict, caminho: str | Path) -> None:
    """Grava o JSON com um nó/aresta por linha (legível e compacto)."""
    def linha(x):
        return json.dumps(x, ensure_ascii=False)

    partes = [f'  "nome": {linha(dados["nome"])},', f'  "tipo": {linha(dados["tipo"])},']
    for campo in ("nos", "arestas"):
        itens = ",\n".join("    " + linha(i) for i in dados[campo])
        partes.append(f'  "{campo}": [\n{itens}\n  ]' + ("," if campo == "nos" else ""))
    if dados.get("bloqueios"):
        partes[-1] += ","
        partes.append(f'  "bloqueios": {linha(dados["bloqueios"])}')
    Path(caminho).write_text("{\n" + "\n".join(partes) + "\n}\n", encoding="utf-8")
