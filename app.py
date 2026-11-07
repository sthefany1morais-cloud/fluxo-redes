"""Interface web do projeto (Streamlit).

Executar:   streamlit run app.py

Permite escolher uma instância pronta ou enviar um JSON, editar nós/arestas na
tabela, bloquear arestas, rodar Edmonds-Karp ou Dinic e ver o fluxo, o corte
mínimo e o passo a passo dos caminhos aumentantes.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from modelos import ALGORITMOS, ErroEntrada, carregar_json, construir_rede, relatorio, resolver
from modelos.base import PAPEIS, TIPOS
from modelos.tabelas import df_para_registros, montar_dados, pares_unicos
from visual import desenhar

PASTA_EXEMPLOS = Path(__file__).parent / "exemplos"
LIMITE_SNAPSHOTS = 300      # acima disso não guardamos uma cópia do fluxo por passo
NOMES_ALGORITMO = {"edmonds-karp": "Edmonds-Karp  O(V·E²)", "dinic": "Dinic (bônus)  O(V²·E)"}


def num(x: float) -> str:
    return "∞" if x > 1e12 else f"{x:g}"


st.set_page_config(page_title="Fluxo em Redes", page_icon="🌐", layout="wide")
st.title("🌐 Fluxo máximo em redes")
st.caption("Técnicas Avançadas de Programação · algoritmo implementado do zero "
           "(sem bibliotecas de grafos) · Edmonds-Karp e Dinic")

# --------------------------------------------------------------- barra lateral
with st.sidebar:
    st.header("1. Dados de entrada")
    modo = st.radio("Origem dos dados", ["Exemplo pronto", "Enviar arquivo JSON"])
    dados, chave = None, ""
    if modo == "Exemplo pronto":
        arquivos = sorted(p.name for p in PASTA_EXEMPLOS.glob("*.json"))
        escolhido = st.selectbox("Instância", arquivos)
        dados, chave = carregar_json(PASTA_EXEMPLOS / escolhido), escolhido
    else:
        enviado = st.file_uploader("Arquivo .json", type="json")
        if enviado is not None:
            try:
                dados, chave = json.load(enviado), f"upload_{enviado.name}_{enviado.size}"
            except json.JSONDecodeError as erro:
                st.error(f"JSON inválido: {erro}")
    st.header("2. Algoritmo")
    algoritmo = st.selectbox("Algoritmo", list(ALGORITMOS), format_func=NOMES_ALGORITMO.get)

if not isinstance(dados, dict):
    st.info("Escolha um exemplo ou envie um arquivo JSON na barra lateral. "
            "O formato está descrito no README.")
    st.stop()

modelo = TIPOS.get(dados.get("tipo", "generico"), TIPOS["generico"])
rot = modelo.ROTULOS
st.subheader(f"{rot['titulo']}: {dados.get('nome', 'sem nome')}")

# --------------------------------------------------------------- edição dos dados
with st.expander("✏️ Editar dados (nós, arestas e bloqueios)"):
    st.write(f"**Nós** — papel: `origem` ({rot['origem']}), `intermediario` "
             f"({rot['intermediario']}) ou `destino` ({rot['destino']}). "
             f"`quantidade` em {rot['unidade']}.")
    df_nos = pd.DataFrame(dados.get("nos", []))
    for coluna in ("id", "papel", "quantidade", "populacao", "x", "y"):
        if coluna not in df_nos.columns:
            df_nos[coluna] = None
    df_nos = df_nos[["id", "papel", "quantidade", "populacao", "x", "y"]]
    nos_editados = st.data_editor(
        df_nos, num_rows="dynamic", key=f"nos_{chave}",
        column_config={"papel": st.column_config.SelectboxColumn("papel", options=list(PAPEIS))})

    st.write(f"**Arestas** ({rot['aresta_plural']}) com capacidade em {rot['unidade']}.")
    df_arestas = pd.DataFrame(dados.get("arestas", []))
    for coluna, padrao in (("de", None), ("para", None), ("capacidade", None), ("bidirecional", False)):
        if coluna not in df_arestas.columns:
            df_arestas[coluna] = padrao
    df_arestas["bidirecional"] = df_arestas["bidirecional"].fillna(False).astype(bool)
    df_arestas = df_arestas[["de", "para", "capacidade", "bidirecional"]]
    arestas_editadas = st.data_editor(df_arestas, num_rows="dynamic", key=f"arestas_{chave}")

    nos_reg = df_para_registros(nos_editados)
    arestas_reg = df_para_registros(arestas_editadas)
    for a in arestas_reg:                     # False = ausente (mantém o JSON enxuto)
        if a.get("bidirecional") is False:
            a.pop("bidirecional")

    pares = pares_unicos(arestas_reg)
    iniciais = {frozenset(map(str, b)) for b in dados.get("bloqueios", []) or []}
    bloqueios = st.multiselect(
        f"Bloquear {rot['aresta_plural']} (capacidade vira 0 e o fluxo é recalculado)",
        pares, default=[p for p in pares if frozenset(p) in iniciais],
        format_func=lambda p: f"{p[0]} ↔ {p[1]}", key=f"bloq_{chave}")

# --------------------------------------------------------------- execução
if st.button("▶ Executar algoritmo", type="primary"):
    try:
        rede = construir_rede(montar_dados(dados, nos_reg, arestas_reg, bloqueios))
    except ErroEntrada as erro:
        st.session_state.pop("resultado", None)
        st.error("A entrada tem problemas:")
        for mensagem in erro.erros[:20]:
            st.write(f"- {mensagem}")
        if len(erro.erros) > 20:
            st.write(f"... e mais {len(erro.erros) - 20}")
    else:
        guardar_fluxos = len(rede.nos) <= LIMITE_SNAPSHOTS
        solucao = resolver(rede, algoritmo, historico=True, snapshots=guardar_fluxos)
        st.session_state["resultado"] = (solucao, guardar_fluxos, chave)

registro = st.session_state.get("resultado")
if not registro:
    st.stop()
sol, tem_fluxos, chave_resultado = registro
if chave_resultado != chave:
    st.warning("Este resultado é de outra instância. Clique em «Executar» para atualizar.")
res, rede = sol.resultado, sol.rede

# --------------------------------------------------------------- resultados
c1, c2, c3, c4 = st.columns(4)
c1.metric("Fluxo máximo", f"{num(res.valor)} {rede.unidade}")
c2.metric("Corte mínimo", num(sol.corte.capacidade), help="Teorema max-flow min-cut: é igual ao fluxo máximo.")
c3.metric("Caminhos aumentantes", res.n_aumentos)
c4.metric("Tempo", f"{res.tempo_s * 1000:.2f} ms")
st.write(f"**Fator limitante:** {sol.resumo['limite']}.")

aba_resultado, aba_passos, aba_relatorio = st.tabs(["📊 Resultado", "🪜 Passo a passo", "📄 Relatório"])

with aba_resultado:
    mostrar_corte = st.checkbox("Destacar o corte mínimo (gargalos)", value=True)
    st.pyplot(desenhar(rede, corte=sol.corte if mostrar_corte else None,
                       titulo=f"Fluxo máximo = {num(res.valor)} {rede.unidade}"))
    g = rede.grafo
    linhas = []
    for r in rede.ruas:
        fluxo, cap = g.fluxo[r.arco], r.capacidade
        status = ("bloqueada" if r.bloqueada else
                  "SATURADA" if cap > 0 and fluxo >= g.cap[r.arco] - 1e-9 else
                  "com fluxo" if fluxo > 0 else "sem fluxo")
        linhas.append({"de": r.de, "para": r.para, "capacidade": cap, "fluxo": fluxo,
                       "uso (%)": round(100 * fluxo / cap, 1) if cap else 0.0, "status": status})
    st.dataframe(pd.DataFrame(linhas))

with aba_passos:
    passos = res.passos
    if not passos:
        st.info("Nenhum caminho aumentante: não há fluxo possível.")
    else:
        if tem_fluxos:
            k = st.slider("Caminho aumentante", 1, len(passos), 1) if len(passos) > 1 else 1
            p = passos[k - 1]
            st.write(f"**Passo {p.numero}:** envia **{num(p.gargalo)}** {rede.unidade} por "
                     f"`{' → '.join(p.nos)}` (gargalo = menor capacidade residual). "
                     f"Fluxo acumulado: **{num(p.fluxo_total)}**.")
            st.pyplot(desenhar(rede, fluxos=p.fluxos, caminho=p.arcos,
                               titulo=f"Passo {p.numero} de {len(passos)}"))
        else:
            st.info("Grafo grande: o desenho passo a passo foi desativado; a lista abaixo "
                    "mostra todos os caminhos aumentantes.")
        st.dataframe(pd.DataFrame(
            [{"passo": p.numero, "gargalo": p.gargalo, "fluxo acumulado": p.fluxo_total,
              "caminho": " → ".join(p.nos)} for p in passos]))

with aba_relatorio:
    st.code(relatorio(sol), language=None)
