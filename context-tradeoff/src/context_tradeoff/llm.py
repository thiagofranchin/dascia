"""Clientes de LLM e a função `chat` usada ao longo dos notebooks."""

import os
import time

from openai import OpenAI

from .config import carregar_chaves

# garante as chaves no ambiente (não pergunta de novo se já estiverem lá)
if not os.environ.get("GROQ_API_KEY"):
    carregar_chaves(verbose=False)

# Groq via SDK da OpenAI (mesma interface dos slides; só muda a base_url)
groq = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.environ["GROQ_API_KEY"],
)

# OpenAI "de verdade" (opcional)
openai_client = OpenAI() if os.environ.get("OPENAI_API_KEY") else None

# Modelos que vamos usar
GROQ_BIG       = "openai/gpt-oss-120b"   # bom em geral, tool calling paralelo
GROQ_SMALL     = "openai/gpt-oss-120b"   # rápido/barato
GROQ_REASONING = "openai/gpt-oss-120b"   # reasoning + structured output estrito
OPENAI_MINI    = "gpt-5.4-mini"          # OpenAI


def completar(prompt, model=GROQ_BIG, provider="groq", retries=4, **kw):
    """Igual ao `chat`, mas devolve (resposta completa da API, latência em segundos).

    A resposta completa traz `resp.usage` (tokens de entrada e saída), usado para
    medir custo; a latência é medida só na chamada que deu certo.
    """
    # uma string vira a mensagem do usuário; a forma "lista" você só usa a partir da 1.5
    messages = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt

    client = groq if provider == "groq" else openai_client
    if client is None:
        raise RuntimeError("Cliente OpenAI não configurado (preencha OPENAI_API_KEY no .env).")

    for tentativa in range(retries):
        try:
            inicio = time.perf_counter()
            resp = client.chat.completions.create(model=model, messages=messages, **kw)
            return resp, time.perf_counter() - inicio
        except Exception as e:
            if "429" in str(e) and tentativa < retries - 1:
                time.sleep(2 ** tentativa)
            else:
                raise


def chat(prompt, model=GROQ_BIG, provider="groq", retries=4, **kw):
    """Manda um texto para o modelo e devolve a resposta (string).

    Por enquanto, é só passar uma string: chat("sua pergunta").
    (Lá na seção 1.5 você vai ver o que acontece por baixo desse `prompt`.)
    Tem retry com backoff para o limite de requisições (erro 429).
    """
    resp, _ = completar(prompt, model=model, provider=provider, retries=retries, **kw)
    return resp.choices[0].message.content
