"""Custo por chamada a partir do preço por 1 milhão de tokens.

Mesma lógica do exercício do notebook 01, em forma de módulo para ser reutilizada.
Preços em dólares por 1M de tokens: confira sempre na página do provedor.
"""

from typing import Literal

PRECOS_POR_1M = {
    # Groq: https://groq.com/pricing (ref. dez/2026: fontes divergem, confira)
    "openai/gpt-oss-120b": {"input": 0.15, "output": 0.60},
    # OpenAI: valores usados no exercício da aula
    "gpt-5.1": {"input": 1.25, "output": 10},
    "gpt-4.1": {"input": 3, "output": 12},
}

COTACAO_DOLAR = 5.0  # R$ por US$ (mesma do exercício)


def custo(
    input_tokens: int,
    output_tokens: int,
    modelo: str,
    currency: Literal["reais", "dolares"] = "dolares",
) -> float:
    """Custo de uma chamada com esses tokens no modelo dado."""
    if modelo not in PRECOS_POR_1M:
        raise ValueError(f"Modelo não encontrado. Modelos disponíveis: {list(PRECOS_POR_1M)}")

    preco = PRECOS_POR_1M[modelo]
    total = (preco["input"] * input_tokens + preco["output"] * output_tokens) / 1_000_000
    return total if currency == "dolares" else total * COTACAO_DOLAR
