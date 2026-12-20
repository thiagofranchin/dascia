# context-tradeoff

Notebooks de estudo sobre o **trade-off de contexto em LLMs**: quanto mais informação você coloca no prompt, maior o custo e a latência. O projeto mostra isso na prática:

- chamando modelos pelo **Groq** (grátis) e, opcionalmente, pela **OpenAI**, com a mesma interface (SDK `openai`);
- visualizando por que a atenção é **O(n²)**: 3× mais tokens ≈ 9× mais trabalho;
- calculando o **custo por chamada** a partir dos preços por milhão de tokens de entrada e saída.

É a versão local de um notebook originalmente feito para o Google Colab: as chaves de API saem de um arquivo `.env` em vez dos *Secrets* do Colab.

> **📌 Entrega do Kit de prompts:** [ANTES-E-DEPOIS.md](ANTES-E-DEPOIS.md) traz um prompt longo, a versão enxuta (com o pedido principal no começo e no fim) e as duas respostas lado a lado, com tokens, custo e latência medidos, como pede a aula "O trade-off do contexto: Context Rot, Lost in the Middle, custo e latência".

## Requisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (gerencia o Python, o ambiente virtual e as dependências)
- Python 3.12 (o `uv` baixa sozinho se não estiver instalado)
- Uma chave de API do Groq, grátis em [console.groq.com](https://console.groq.com/keys)
- Opcional: uma chave de API da OpenAI

## Instalação

```bash
git clone https://github.com/thiagofranchin/context-tradeoff.git
cd context-tradeoff
uv sync
```

O `uv sync` cria o ambiente virtual em `.venv/` e instala exatamente as versões registradas no `uv.lock`, incluindo o próprio pacote `context_tradeoff` (em modo editável).

## Configuração das chaves

Crie um arquivo `.env` na raiz do projeto:

```
GROQ_API_KEY=sua-chave-do-groq
OPENAI_API_KEY=...
```

- `GROQ_API_KEY` é **obrigatória**. Se estiver faltando, o notebook pergunta a chave via `getpass` na hora.
- `OPENAI_API_KEY` é **opcional**. Deixe `...` (ou apague a linha) para não usar a OpenAI.

O `.env` está no `.gitignore` e nunca vai para o repositório.

## Uso

### Jupyter Lab

```bash
uv run jupyter lab
```

Abra `notebooks/01-context-tradeoff.ipynb` e execute as células em ordem.

### VS Code

Abra a pasta do projeto, abra o notebook e selecione como kernel o Python de `.venv` (`.venv/bin/python`).

### Usando o módulo em outros notebooks

O setup e a função `chat` ficam no pacote `context_tradeoff`, para serem reaproveitados:

```python
from context_tradeoff.config import carregar_chaves
carregar_chaves()            # lê o .env e mostra o status das chaves

from context_tradeoff.llm import chat, GROQ_BIG, OPENAI_MINI

print(chat("Responda em 1 frase: o que é um LLM?"))                 # Groq
print(chat("Olá!", model=OPENAI_MINI, provider="openai"))           # OpenAI (se configurada)
print(chat([{"role": "user", "content": "Olá!"}]))                  # lista de mensagens
```

A `chat` aceita uma string ou uma lista de mensagens, repassa argumentos extras (`temperature`, `max_tokens`, …) para a API e tenta de novo com espera crescente quando bate no limite de requisições (erro 429). Para medir tokens e latência, use `completar`, que devolve a resposta completa da API e o tempo da chamada.

## Antes e depois: prompt longo x prompt enxuto

O relatório [ANTES-E-DEPOIS.md](ANTES-E-DEPOIS.md) é gerado por um comando, a partir de dois arquivos de texto:

| Arquivo | O que vai nele |
|---|---|
| `prompts/antes-longo.md` | O prompt longo que você usa hoje, como está |
| `prompts/depois-enxuto.md` | A versão enxuta: pedido principal no começo, só o contexto essencial, formato da resposta e o pedido repetido no fim |

```bash
uv run antes-depois          # roda cada prompt 3× (alternados) e gera o relatório
uv run antes-depois -n 5     # mais execuções, latência mais estável
```

O comando:

1. roda os dois prompts no mesmo modelo (`openai/gpt-oss-120b` no Groq);
2. mede tokens de entrada e saída (campo `usage` da API), latência do modelo (`usage.total_time` do Groq, sem fila nem rede) e custo;
3. gera `ANTES-E-DEPOIS.md` com a tabela de resultados, o gráfico `assets/antes-depois.png`, a relação com os conceitos da aula (Context Rot, Lost in the Middle, custo e latência), os prompts e as respostas lado a lado.

Para usar o seu próprio prompt, troque o conteúdo dos dois arquivos em `prompts/` e rode o comando de novo. Os preços por milhão de tokens ficam em `src/context_tradeoff/custos.py`.

## Estrutura

```
context-tradeoff/
├── ANTES-E-DEPOIS.md               # entrega: prompts e respostas lado a lado (gerado)
├── assets/antes-depois.png         # gráfico do antes e depois (gerado)
├── prompts/
│   ├── antes-longo.md              # prompt longo (antes)
│   └── depois-enxuto.md            # prompt enxuto (depois)
├── notebooks/
│   └── 01-context-tradeoff.ipynb   # setup, teste do chat, gráfico O(n²), exercício de custo
├── src/context_tradeoff/
│   ├── config.py                   # carregar_chaves(): .env -> getpass
│   ├── llm.py                      # clientes Groq/OpenAI, modelos, chat() e completar()
│   ├── custos.py                   # preços por 1M de tokens e custo()
│   └── antes_depois.py             # comando `antes-depois`: mede e gera o relatório
├── .env                            # suas chaves (não versionado)
├── pyproject.toml                  # dependências do projeto
└── uv.lock                         # versões travadas
```

## Modelos

Definidos em `src/context_tradeoff/llm.py`:

| Constante | Modelo | Provedor |
|---|---|---|
| `GROQ_BIG` | `openai/gpt-oss-120b` | Groq |
| `GROQ_SMALL` | `openai/gpt-oss-120b` | Groq |
| `GROQ_REASONING` | `openai/gpt-oss-120b` | Groq |
| `OPENAI_MINI` | `gpt-5.4-mini` | OpenAI |

## Adicionando dependências

Use o `uv` em vez de `pip install`, para que a lib fique registrada no `pyproject.toml` e no `uv.lock`:

```bash
uv add nome-do-pacote
```
