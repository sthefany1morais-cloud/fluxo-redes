# Fluxo máximo em redes — Edmonds-Karp e Dinic

Projeto final de **Técnicas Avançadas de Programação (TAP)** · Tema 6: **Fluxo em Redes**

> **Equipe:** _Artur Peres dos Santos, Marianne Lima Remigio e Sthefany Maria de Morais Jerônimo_ · **Professora:** _Marcia Cristina Rafael de Lima_

O projeto implementa **do zero** (sem bibliotecas de grafos) os algoritmos de fluxo máximo
**Edmonds-Karp** (principal) e **Dinic** (bônus), extrai o **corte mínimo** (teorema max-flow min-cut)
e aplica tudo a duas modelagens:

| Aplicação | Origem | Intermediário | Destino | Capacidade das arestas |
|---|---|---|---|---|
| **Evacuação de área** (principal) | áreas de risco | cruzamentos | abrigos | pessoas/min |
| **Rede de distribuição** | fábricas | centros de distribuição | lojas | caminhões/dia |

O grafo é uma representação abstrata (cidade fictícia), não um mapa real. A mesma entrada JSON
descreve qualquer rede — a lógica do algoritmo nunca muda entre conjuntos de dados.

## Como executar

Requisitos: Python 3.10+.

```bash
pip install -r requirements.txt     # streamlit, pandas, matplotlib (+ pytest, networkx para os testes)
```

### Interface web (demonstração)

```bash
streamlit run app.py
```

Escolha uma instância pronta ou envie um JSON; edite nós/arestas na tabela; bloqueie ruas ("e se essa rua
for interditada?"); execute Edmonds-Karp ou Dinic; veja o fluxo, o corte mínimo (gargalos), o passo a passo
dos caminhos aumentantes e o relatório.

### Linha de comando (não precisa do Streamlit)

```bash
python main.py resolver exemplos/evacuacao_pequeno.json                       # relatório
python main.py resolver exemplos/evacuacao_pequeno.json --passos --saida saida/   # + PNG de cada passo
python main.py resolver exemplos/evacuacao_pequeno.json --bloquear "Cruz 1,Cruz 5"
python main.py resolver exemplos/distribuicao_grande.json --algoritmo dinic --sem-imagem
python main.py gerar --tipo evacuacao --tamanho 200 --seed 7 --saida exemplos/meu.json
python benchmark.py                                                           # tabela de tempos
python -m pytest                                                              # testes
```

## Entradas de exemplo (`exemplos/`)

| Arquivo | Vértices | Descrição |
|---|---|---|
| `evacuacao_pequeno.json` | 11 | Vila fictícia, desenhada à mão (usada na demonstração) |
| `evacuacao_medio.json` | 100 | Cidade em grade 10×10, gerada com seed 42 |
| `evacuacao_grande.json` | 1024 | Cidade em grade 32×32, gerada com seed 42 |
| `distribuicao_pequeno.json` | 8 | 2 fábricas, 3 centros, 3 lojas |
| `distribuicao_medio.json` | 100 | Grafo em camadas, seed 42 |
| `distribuicao_grande.json` | 1000 | Grafo em camadas, seed 42 |
| `generico_clrs.json` | 6 | Exemplo clássico do CLRS (fluxo máximo = **23**) |

### Formato do JSON

```json
{
  "nome": "Minha cidade",
  "tipo": "evacuacao",                  // "evacuacao" | "distribuicao" | "generico"
  "nos": [
    {"id": "Bairro A", "papel": "origem", "quantidade": 40, "populacao": 300, "x": 0, "y": 3},
    {"id": "Cruz 1"},                    // papel padrão: "intermediario"
    {"id": "Escola", "papel": "destino", "quantidade": 35}
  ],
  "arestas": [
    {"de": "Bairro A", "para": "Cruz 1", "capacidade": 30},
    {"de": "Cruz 1", "para": "Escola", "capacidade": 25, "bidirecional": true}
  ],
  "bloqueios": [["Cruz 1", "Escola"]]   // opcional: arestas interditadas
}
```

* `papel`: `origem`, `intermediario` ou `destino`. `quantidade` da origem = oferta (produção ou taxa de saída);
  do destino = demanda/capacidade de recepção. Se omitida, é **ilimitada**.
* `x`, `y` (opcionais, sempre juntos) posicionam o vértice no desenho; sem eles, o layout é automático.
* `populacao` (opcional, só evacuação) permite estimar o tempo de evacuação.
* A entrada é validada (capacidade negativa, vértice inexistente, id duplicado, etc.) com mensagens claras.

## Como funciona

1. `modelos/base.py` valida o JSON e monta o grafo, acrescentando uma **super-fonte** (ligada às origens com a
   oferta como capacidade) e um **super-sorvedouro** (ligado aos destinos), reduzindo o problema a um único par s–t.
2. `core/edmonds_karp.py` (ou `dinic.py`) calcula o fluxo máximo sobre a rede residual.
3. `core/corte_minimo.py` faz uma BFS residual e devolve o corte mínimo — os **gargalos** da rede.
4. `visual/desenho.py` desenha fluxo (espessura/cor), caminho aumentante e corte.

## Estrutura do projeto

```
fluxo-redes/
├── app.py                  # interface Streamlit
├── main.py                 # linha de comando (resolver / gerar)
├── benchmark.py            # medições de tempo (gera docs/resultados/)
├── core/                   # núcleo GENÉRICO, sem bibliotecas de grafos
│   ├── grafo.py            #   grafo com rede residual embutida (arcos em pares)
│   ├── edmonds_karp.py     #   algoritmo principal
│   ├── dinic.py            #   bônus
│   ├── corte_minimo.py     #   corte mínimo a partir do fluxo
│   └── verificacao.py      #   verificador independente de fluxo válido
├── modelos/                # aplicações sobre o núcleo
│   ├── base.py             #   validação, construção da rede, resolução e relatório
│   ├── distribuicao.py · evacuacao.py · generico.py
│   ├── gerador.py          #   instâncias aleatórias com seed fixa
│   └── tabelas.py          #   conversões da interface
├── visual/desenho.py       # desenho com matplotlib
├── exemplos/               # entradas de teste (JSON)
├── tests/                  # 74 testes (pytest)
└── docs/                   # documento, slides, imagens e resultados do benchmark
```

## Complexidade

| Algoritmo | Tempo | Espaço |
|---|---|---|
| Edmonds-Karp | O(V · E²) | O(V + E) |
| Dinic | O(V² · E) | O(V + E) |

## Testes

`python -m pytest` executa 74 testes: exemplo do CLRS, casos de borda (sem caminho, capacidade zero,
fonte = sorvedouro, arestas paralelas, capacidades decimais, arco reverso), propriedade
**fluxo máximo = corte mínimo** em grafos aleatórios, concordância Edmonds-Karp × Dinic,
validação de fluxo (capacidade + conservação), entradas inválidas, bloqueios, CLI e um teste de fumaça do `app.py`.
O `networkx` é usado **apenas nos testes**, como conferência independente do nosso algoritmo.

## Documentação

* `docs/Documentacao_Fluxo_em_Redes.docx` — fundamentação teórica e documentação técnica
* `docs/Slides_Fluxo_em_Redes.pptx` — slides da apresentação
* `docs/resultados/` — `benchmark.csv`, `benchmark.md`, `benchmark.png`
* `docs/imagens/` — figuras geradas pelo próprio programa
