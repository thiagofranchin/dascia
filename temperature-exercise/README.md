# Temperature Exercise

Exercício que mostra o efeito da **temperature** nas respostas de um LLM.

## O que faz

O script `src/padaria.py` cria um atendente virtual da "Padaria Pão Quente" e envia os mesmos pedidos ao modelo com duas temperatures:

- **0.2**: respostas mais previsíveis e consistentes
- **0.9**: respostas mais variadas e criativas

Assim dá para comparar as saídas lado a lado. O modelo usado é o `openai/gpt-oss-120b`, via **Groq** (gratuito).

## Como usar

Requer o [uv](https://docs.astral.sh/uv/getting-started/installation/) e Python 3.12.

1. Copie o arquivo de exemplo e preencha a `GROQ_API_KEY` (gere em [console.groq.com](https://console.groq.com)):

   ```bash
   cp .env.example .env
   ```

2. Instale e rode:

   ```bash
   uv sync
   uv run python src/padaria.py
   ```

> O `.env` guarda sua chave e **não** vai para o repositório.
