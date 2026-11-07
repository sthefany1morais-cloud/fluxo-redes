"""Da descrição do problema (JSON) ao grafo de fluxo, e do fluxo ao relatório.

Pipeline:  dados (dict/JSON) --validar--> construir_rede --> resolver --> relatorio

Redução para fluxo máximo com várias fontes e vários destinos:
    SUPER-FONTE --(quantidade da origem)--> origem ... destino --(quantidade)--> SUPER-SORVEDOURO
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from numbers import Real
from pathlib import Path

from core import EPS, Grafo, corte_minimo, dinic, edmonds_karp

from . import distribuicao, evacuacao, generico

FONTE = "SUPER-FONTE"
SORVEDOURO = "SUPER-SORVEDOURO"
PAPEIS = ("origem", "intermediario", "destino")
TIPOS = {"distribuicao": distribuicao, "evacuacao": evacuacao, "generico": generico}
ALGORITMOS = {"edmonds-karp": edmonds_karp, "dinic": dinic}


# ----------------------------------------------------------------- validação
class ErroEntrada(ValueError):
    """Entrada inválida; ``erros`` traz todas as mensagens encontradas."""

    def __init__(self, erros: list[str]):
        self.erros = erros
        super().__init__("; ".join(erros))


def _numero(x) -> bool:
    return isinstance(x, Real) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


def validar(dados) -> list[str]:
    """Devolve a lista de problemas encontrados na entrada (vazia = válida)."""
    erros: list[str] = []
    if not isinstance(dados, dict):
        return ["a entrada deve ser um objeto JSON"]

    tipo = dados.get("tipo", "generico")
    if tipo not in TIPOS:
        erros.append(f"tipo desconhecido '{tipo}' (use: {', '.join(TIPOS)})")

    nos = dados.get("nos")
    if not isinstance(nos, list) or not nos:
        erros.append("'nos' deve ser uma lista não vazia")
        nos = []
    ids: set[str] = set()
    papeis: dict[str, str] = {}
    for i, n in enumerate(nos, 1):
        if not isinstance(n, dict) or n.get("id") in (None, ""):
            erros.append(f"nó #{i}: falta o campo 'id'")
            continue
        nid = str(n["id"])
        if nid in (FONTE, SORVEDOURO):
            erros.append(f"nó '{nid}': nome reservado")
        if nid in ids:
            erros.append(f"nó '{nid}': id duplicado")
        ids.add(nid)
        papel = n.get("papel", "intermediario")
        if papel not in PAPEIS:
            erros.append(f"nó '{nid}': papel '{papel}' inválido (use: {', '.join(PAPEIS)})")
        papeis[nid] = papel
        q = n.get("quantidade")
        if q is not None and (not _numero(q) or q < 0):
            erros.append(f"nó '{nid}': 'quantidade' deve ser número >= 0")
        pop = n.get("populacao")
        if pop is not None and (not _numero(pop) or pop < 0):
            erros.append(f"nó '{nid}': 'populacao' deve ser número >= 0")
        tem_x, tem_y = n.get("x") is not None, n.get("y") is not None
        if tem_x != tem_y or (tem_x and not (_numero(n["x"]) and _numero(n["y"]))):
            erros.append(f"nó '{nid}': 'x' e 'y' devem ser números e vir juntos")

    if nos and "origem" not in papeis.values():
        erros.append("é preciso ao menos um nó com papel 'origem'")
    if nos and "destino" not in papeis.values():
        erros.append("é preciso ao menos um nó com papel 'destino'")

    arestas = dados.get("arestas")
    if not isinstance(arestas, list):
        erros.append("'arestas' deve ser uma lista")
        arestas = []
    for i, a in enumerate(arestas, 1):
        if not isinstance(a, dict):
            erros.append(f"aresta #{i}: formato inválido")
            continue
        de, para = a.get("de"), a.get("para")
        for campo, valor in (("de", de), ("para", para)):
            if valor is None or str(valor) not in ids:
                erros.append(f"aresta #{i}: '{campo}' = {valor!r} não é um nó existente")
        if de is not None and de == para:
            erros.append(f"aresta #{i}: laço ({de} -> {para}) não é permitido")
        c = a.get("capacidade")
        if not _numero(c) or c < 0:
            erros.append(f"aresta #{i} ({de} -> {para}): capacidade deve ser número >= 0")

    for i, b in enumerate(dados.get("bloqueios", []) or [], 1):
        if not (isinstance(b, (list, tuple)) and len(b) == 2 and all(str(x) in ids for x in b)):
            erros.append(f"bloqueio #{i}: use um par [de, para] de nós existentes")
    return erros


# ------------------------------------------------------------------ a rede
@dataclass
class Rua:
    """Aresta da aplicação (rua, rota, enlace...)."""

    de: str
    para: str
    capacidade: float          # capacidade original (antes de bloquear)
    arco: int                  # índice do arco no grafo
    bloqueada: bool = False


@dataclass
class Rede:
    nome: str
    tipo: str
    rotulos: dict
    grafo: Grafo
    nos: dict[str, dict]
    ruas: list[Rua]
    arco_origem: dict[str, int]      # id da origem  -> arco SUPER-FONTE -> origem
    arco_destino: dict[str, int]     # id do destino -> arco destino -> SUPER-SORVEDOURO
    ilimitados: set[str] = field(default_factory=set)   # ids sem 'quantidade'
    fonte: str = FONTE
    sorvedouro: str = SORVEDOURO

    @property
    def unidade(self) -> str:
        return self.rotulos["unidade"]


def carregar_json(caminho: str | Path) -> dict:
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def construir_rede(dados: dict, bloqueios=()) -> Rede:
    """Valida a entrada e monta o grafo de fluxo (com super-fonte e super-sorvedouro).

    ``bloqueios`` (pares de ids) soma-se aos ``bloqueios`` do próprio JSON; uma
    aresta bloqueada continua no grafo, mas com capacidade 0.
    """
    erros = validar(dados)
    if erros:
        raise ErroEntrada(erros)
    tipo = dados.get("tipo", "generico")
    nos = {str(n["id"]): {**n, "id": str(n["id"]), "papel": n.get("papel", "intermediario")}
           for n in dados["nos"]}
    bloqueados = {frozenset((str(a), str(b)))
                  for a, b in list(dados.get("bloqueios") or []) + list(bloqueios)}

    g = Grafo()
    for nome in nos:
        g.adicionar_no(nome)
    g.adicionar_no(FONTE)
    g.adicionar_no(SORVEDOURO)

    ruas: list[Rua] = []
    for a in dados["arestas"]:
        de, para = str(a["de"]), str(a["para"])
        bloqueada = frozenset((de, para)) in bloqueados
        sentidos = [(de, para)] + ([(para, de)] if a.get("bidirecional") else [])
        for x, y in sentidos:
            e = g.adicionar_aresta(x, y, 0 if bloqueada else a["capacidade"])
            ruas.append(Rua(x, y, a["capacidade"], e, bloqueada))

    infinito = sum(r.capacidade for r in ruas) + 1   # "ilimitado" = maior que qualquer fluxo possível
    arco_origem, arco_destino, ilimitados = {}, {}, set()
    for nid, n in nos.items():
        q = n.get("quantidade")
        if n["papel"] == "origem":
            if q is None:
                ilimitados.add(nid)
            arco_origem[nid] = g.adicionar_aresta(FONTE, nid, infinito if q is None else q)
        elif n["papel"] == "destino":
            if q is None:
                ilimitados.add(nid)
            arco_destino[nid] = g.adicionar_aresta(nid, SORVEDOURO, infinito if q is None else q)

    return Rede(
        nome=dados.get("nome", "sem nome"), tipo=tipo, rotulos=TIPOS[tipo].ROTULOS,
        grafo=g, nos=nos, ruas=ruas, arco_origem=arco_origem,
        arco_destino=arco_destino, ilimitados=ilimitados,
    )


# -------------------------------------------------------------- resolução
@dataclass
class Solucao:
    rede: Rede
    resultado: object        # ResultadoFluxo
    corte: object            # Corte
    resumo: dict


def resolver(rede: Rede, algoritmo: str = "edmonds-karp",
             historico: bool = False, snapshots: bool = False) -> Solucao:
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"algoritmo desconhecido '{algoritmo}' (use: {', '.join(ALGORITMOS)})")
    g = rede.grafo
    resultado = ALGORITMOS[algoritmo](g, rede.fonte, rede.sorvedouro, historico, snapshots)
    corte = corte_minimo(g, rede.fonte)
    return Solucao(rede, resultado, corte, _resumir(rede, corte))


def _resumir(rede: Rede, corte) -> dict:
    g = rede.grafo
    por_origem = {i: (g.fluxo[e], float("inf") if i in rede.ilimitados else g.cap[e])
                  for i, e in rede.arco_origem.items()}
    por_destino = {i: (g.fluxo[e], float("inf") if i in rede.ilimitados else g.cap[e])
                   for i, e in rede.arco_destino.items()}
    saturadas = [r for r in rede.ruas
                 if not r.bloqueada and r.capacidade > EPS and g.fluxo[r.arco] >= g.cap[r.arco] - EPS]
    arcos_rua = {r.arco: r for r in rede.ruas}
    cortes_rua = [arcos_rua[e] for e in corte.arcos if e in arcos_rua]
    cortes_origem = [e for e in corte.arcos if e in rede.arco_origem.values()]
    cortes_destino = [e for e in corte.arcos if e in rede.arco_destino.values()]
    if cortes_rua:
        limite = "rede"
    elif cortes_origem and cortes_destino:
        limite = "oferta e demanda"
    elif cortes_origem:
        limite = "oferta"
    elif cortes_destino:
        limite = "demanda"
    else:
        limite = "nenhum (fluxo nulo)"
    return {
        "por_origem": por_origem,
        "por_destino": por_destino,
        "ruas_saturadas": saturadas,
        "gargalos": cortes_rua,
        "limite": limite,
    }


# -------------------------------------------------------------- relatório
def _num(x: float) -> str:
    return "∞" if x == float("inf") else f"{x:g}"


def relatorio(sol: Solucao) -> str:
    """Relatório em texto simples (usado pela CLI e pela interface)."""
    rede, res, rot = sol.rede, sol.resultado, sol.rede.rotulos
    g, un = rede.grafo, rede.unidade
    L = [
        f"{rot['titulo']}: {rede.nome}",
        f"Vértices: {len(rede.nos)} | {rot['aresta_plural']}: {len(rede.ruas)} "
        f"(rede interna do algoritmo: {g.n} vértices, {g.m} arestas)",
        f"Algoritmo: {res.algoritmo} | caminhos aumentantes: {res.n_aumentos} | "
        f"buscas: {res.n_buscas} | tempo: {res.tempo_s * 1000:.2f} ms",
        "",
        f"FLUXO MÁXIMO: {_num(res.valor)} {un}",
        "",
        f"{rot['origem_plural']} ({rot['qtd_origem']}):",
    ]
    for i, (f, c) in sol.resumo["por_origem"].items():
        L.append(f"  {i}: enviou {_num(f)} de {_num(c)}")
    L.append(f"{rot['destino_plural']} ({rot['qtd_destino']}):")
    for i, (f, c) in sol.resumo["por_destino"].items():
        L.append(f"  {i}: recebeu {_num(f)} de {_num(c)}")

    L += ["", f"CORTE MÍNIMO (capacidade {_num(sol.corte.capacidade)} = fluxo máximo):"]
    for e in sol.corte.arcos:
        L.append(f"  {g.nome_aresta(e)}  (cap. {_num(g.cap[e])})")
    L.append(f"Fator limitante: {sol.resumo['limite']}.")
    if sol.resumo["gargalos"]:
        L.append(f"Gargalos entre as {rot['aresta_plural']}: " +
                 ", ".join(f"{r.de}→{r.para}" for r in sol.resumo["gargalos"]))
    L.append(f"{rot['aresta_plural'].capitalize()} saturadas: {len(sol.resumo['ruas_saturadas'])}"
             f" | bloqueadas: {sum(r.bloqueada for r in rede.ruas)}")

    extra = TIPOS[rede.tipo].relatorio_extra(sol)
    if extra:
        L += [""] + extra
    return "\n".join(L)
