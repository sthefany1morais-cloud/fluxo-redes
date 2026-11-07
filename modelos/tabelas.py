"""Conversões entre as tabelas editáveis da interface e o dicionário de entrada.

Ficam fora do ``app.py`` para poderem ser testadas sem o Streamlit.
"""
from __future__ import annotations

from numbers import Real


def _vazio(v) -> bool:
    return v is None or v == "" or (isinstance(v, float) and v != v)   # None, "" ou NaN


def _limpar(v):
    if isinstance(v, Real) and not isinstance(v, bool) and float(v).is_integer():
        return int(v)       # 120.0 -> 120 (a tabela do pandas devolve floats)
    return v


def df_para_registros(df) -> list[dict]:
    """Converte um DataFrame em lista de dicts, descartando células vazias/NaN."""
    registros = []
    for linha in df.to_dict(orient="records"):
        reg = {k: _limpar(v) for k, v in linha.items() if not _vazio(v)}
        if reg:
            registros.append(reg)
    return registros


def pares_unicos(arestas: list[dict]) -> list[tuple[str, str]]:
    """Pares (de, para) sem repetir A-B e B-A; serve de opções de bloqueio."""
    vistos, pares = set(), []
    for a in arestas:
        if "de" not in a or "para" not in a:
            continue
        par = (str(a["de"]), str(a["para"]))
        if frozenset(par) not in vistos:
            vistos.add(frozenset(par))
            pares.append(par)
    return pares


def montar_dados(base: dict, nos: list[dict], arestas: list[dict], bloqueios) -> dict:
    """Junta metadados da instância com as tabelas editadas."""
    return {
        "nome": base.get("nome", "sem nome"),
        "tipo": base.get("tipo", "generico"),
        "nos": nos,
        "arestas": arestas,
        "bloqueios": [list(b) for b in bloqueios],
    }
