"""Roda os prompts na Groq e grava as saídas REAIS do modelo.

Parte 1 · K-shot: o mesmo pedido de classificação em zero-shot e em three-shot.
Parte 2 · Chained: prompt 1 extrai dados de um e-mail; prompt 2 recebe essa
saída e escreve a resposta ao cliente.

Gera:
  saidas/resultados.json               -> prompts e respostas exatas da API
  kit-de-prompts/kshot-e-chained.md    -> o material do Kit, montado do JSON

A chave vem de GROQ_API_KEY no .env da raiz do repositório (dascia/.env)
e nunca é impressa nem gravada.

Uso (dentro de kshot-e-chained/):
  uv run scripts/rodar_prompts.py
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

PROJETO = Path(__file__).resolve().parents[1]   # kshot-e-chained/
RAIZ = PROJETO.parent                           # dascia/
SAIDA_JSON = PROJETO / "saidas" / "resultados.json"
SAIDA_MD = PROJETO / "kit-de-prompts" / "kshot-e-chained.md"

MODELO = "openai/gpt-oss-120b"
TEMPERATURA = 0

# ---------------------------------------------------------------- Parte 1
INSTRUCAO = (
    "Classifique a intenção da mensagem do cliente em uma destas categorias: "
    "suporte, técnica ou comercial."
)
MENSAGEM_TESTE = "Isso não está funcionando como eu esperava"
EXEMPLOS = [
    ("Esqueci minha senha e não consigo entrar na conta", "suporte"),
    ("A API retorna erro 500 quando envio um JSON maior que 1 MB", "técnica"),
    ("Vocês têm desconto no plano anual para 50 usuários?", "comercial"),
]


def prompt_zero_shot() -> str:
    return f'{INSTRUCAO}\n\nMensagem: "{MENSAGEM_TESTE}"\nCategoria:'


def prompt_three_shot() -> str:
    exemplos = "\n\n".join(f'Mensagem: "{m}"\nCategoria: {c}' for m, c in EXEMPLOS)
    return f'{INSTRUCAO}\n\nExemplos:\n\n{exemplos}\n\nMensagem: "{MENSAGEM_TESTE}"\nCategoria:'


# ---------------------------------------------------------------- Parte 2
EMAIL = (
    "Olá, aqui é a Mariana Souza. Assinei o plano Pro na semana passada, mas a "
    "cobrança veio duplicada no cartão: duas vezes R$ 89,90 no dia 12. Já tentei "
    "falar pelo chat do site e ninguém respondeu. Quero o estorno da cobrança "
    "extra o quanto antes. Obrigada."
)


def prompt_extracao(email: str) -> str:
    return (
        "Extraia do e-mail abaixo as informações no formato exato a seguir, "
        "sem nenhum texto antes ou depois:\n"
        "NOME: <nome do cliente>\n"
        "PROBLEMA: <o problema, em uma frase>\n"
        "PEDIDO: <o que o cliente pede, em uma frase>\n\n"
        f'E-mail:\n"""\n{email}\n"""'
    )


def prompt_resposta(dados: str) -> str:
    return (
        "Você é atendente de uma empresa de software. Com base nos dados abaixo, "
        "escreva a resposta ao cliente em português: cordial, em no máximo 5 frases, "
        "chamando o cliente pelo nome, reconhecendo o problema e dizendo o próximo "
        "passo para atender o pedido. Não invente prazos nem valores que não estejam "
        "nos dados.\n\n"
        f"Dados:\n{dados}"
    )


# ---------------------------------------------------------------- chamadas
def cliente() -> OpenAI:
    load_dotenv(RAIZ / ".env", override=False)
    chave = (os.environ.get("GROQ_API_KEY") or "").strip()
    if not chave:
        sys.exit(f"GROQ_API_KEY não encontrada em {RAIZ / '.env'}")
    return OpenAI(api_key=chave, base_url="https://api.groq.com/openai/v1")


def chamar(client: OpenAI, prompt: str) -> str:
    resp = client.chat.completions.create(
        model=MODELO,
        temperature=TEMPERATURA,
        messages=[{"role": "user", "content": prompt}],
    )
    return (resp.choices[0].message.content or "").strip()


def rodar() -> dict:
    client = cliente()

    print("Parte 1 · zero-shot ...")
    p_zero = prompt_zero_shot()
    s_zero = chamar(client, p_zero)
    print("Parte 1 · three-shot ...")
    p_three = prompt_three_shot()
    s_three = chamar(client, p_three)

    print("Parte 2 · prompt 1 (extração) ...")
    p1 = prompt_extracao(EMAIL)
    s1 = chamar(client, p1)
    print("Parte 2 · prompt 2 (resposta, com a saída 1) ...")
    p2 = prompt_resposta(s1)
    s2 = chamar(client, p2)

    return {
        "modelo": MODELO,
        "temperatura": TEMPERATURA,
        "executado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "parte1": {
            "mensagem_teste": MENSAGEM_TESTE,
            "zero_shot": {"prompt": p_zero, "saida": s_zero},
            "three_shot": {"prompt": p_three, "saida": s_three},
        },
        "parte2": {
            "entrada": EMAIL,
            "prompt1": p1, "saida1": s1,
            "prompt2": p2, "saida2": s2,
        },
    }


# ---------------------------------------------------------------- markdown
def celula(texto: str) -> str:
    """Texto pronto para uma célula de tabela markdown."""
    return texto.replace("|", "\\|").replace("\n", "<br>")


def bloco(texto: str) -> str:
    return f"~~~text\n{texto}\n~~~"


def montar_md(r: dict) -> str:
    p1, p2 = r["parte1"], r["parte2"]
    return f"""# K-shot e chained prompts

Saídas reais do modelo `{r['modelo']}` (Groq), temperatura {r['temperatura']},
geradas por [`scripts/rodar_prompts.py`](../scripts/rodar_prompts.py) em {r['executado_em']}.
As respostas exatas estão em [`saidas/resultados.json`](../saidas/resultados.json).

## Parte 1 · K-shot (zero-shot × three-shot)

**Tarefa:** classificar a intenção da mensagem em `suporte`, `técnica` ou `comercial`.
**Mensagem de teste (ambígua de propósito):** "{p1['mensagem_teste']}"

### Prompt zero-shot

{bloco(p1['zero_shot']['prompt'])}

### Prompt three-shot

{bloco(p1['three_shot']['prompt'])}

### Saídas lado a lado

| Zero-shot | Three-shot |
|---|---|
| {celula(p1['zero_shot']['saida'])} | {celula(p1['three_shot']['saida'])} |

**Comparação:** COMPARACAO_PENDENTE

## Parte 2 · Chained prompts

**Tarefa:** a partir do e-mail de um cliente, gerar uma resposta.
O prompt 1 extrai os dados em formato fixo; o prompt 2 recebe essa saída e escreve a resposta.

**Entrada (e-mail do cliente):**

> {p2['entrada']}

### 1. Prompt 1 · extração

{bloco(p2['prompt1'])}

### 2. Saída 1

{bloco(p2['saida1'])}

### 3. Prompt 2 · resposta (já com a saída 1)

{bloco(p2['prompt2'])}

### 4. Saída 2

{bloco(p2['saida2'])}
"""


def main() -> None:
    resultado = rodar()
    SAIDA_JSON.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_JSON.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SAIDA_MD.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_MD.write_text(montar_md(resultado), encoding="utf-8")
    print(f"\nGravado: {SAIDA_JSON.relative_to(PROJETO)}")
    print(f"Gravado: {SAIDA_MD.relative_to(PROJETO)}")
    print("Falta: escrever a linha de comparação (COMPARACAO_PENDENTE) depois de ler as saídas.")


if __name__ == "__main__":
    main()
