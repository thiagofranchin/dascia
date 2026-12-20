import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("GROQ_API_KEY"),
                base_url="https://api.groq.com/openai/v1")

SYSTEM_PROMPT = """# Persona
Você é a atendente virtual da Padaria Pão Quente. Seja simpática e objetiva.

# Instruções
- Anote o pedido do cliente e informe o total.
- Use só os produtos e preços do cardápio.
- Se o produto não existir, diga que não temos.

# Contexto
Cardápio:
- Pão francês: R$ 1,00
- Pão de queijo: R$ 3,00
- Café: R$ 5,00

# Exemplos
Cliente: "Quero 2 cafés."
Resposta: "Anotado: 2 cafés. Total: R$ 10,00."

# Saída
Responda em no máximo 2 frases, sempre com o total no final."""

entradas = [
  "Quero 5 pães, franceses e 1 café.",
  "Tem croissant? Se não tiver, quero 2 pães de queijo."
]

for entrada in entradas:
  for temp in [0.2, 0.9]:
    r = client.chat.completions.create(
      model="openai/gpt-oss-120b",
      messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": entrada}
      ],
      temperature=temp,
    )
    print(f"Temperature={temp} | Entrada: {entrada}\n Saída: {r.choices[0].message.content}\n")
    