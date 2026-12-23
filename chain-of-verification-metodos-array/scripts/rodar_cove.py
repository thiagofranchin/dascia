"""Chain-of-Verification (CoVe): mesma pergunta respondida sem e com verificação.

A chave vem de GROQ_API_KEY no .env da raiz (dascia/.env) e nunca é impressa.

Uso (dentro de chain-of-verification-metodos-array/):
  uv run scripts/rodar_cove.py
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

PROJETO = Path(__file__).resolve().parents[1]   # chain-of-verification-metodos-array/
RAIZ = PROJETO.parent                           # dascia/
SAIDA_JSON = PROJETO / "saidas" / "resultados.json"
SAIDA_MD = PROJETO / "kit-de-prompts" / "chain-of-verification.md"

MODELO = "openai/gpt-oss-120b"
TEMPERATURA = 0

PERGUNTA = (
    "Liste todos os métodos de Array do JavaScript que alteram (mutam) o array "
    "original e diga o que cada um retorna."
)


def cliente() -> OpenAI:
    load_dotenv(RAIZ / ".env", override=False)
    chave = (os.environ.get("GROQ_API_KEY") or "").strip()
    if not chave:
        sys.exit(f"GROQ_API_KEY não encontrada em {RAIZ / '.env'}")
    return OpenAI(api_key=chave, base_url="https://api.groq.com/openai/v1", max_retries=8)


def chamar(client: OpenAI, prompt: str) -> str:
    resp = client.chat.completions.create(
        model=MODELO,
        temperature=TEMPERATURA,
        reasoning_effort="low",          # raciocínio curto: sobra token pra resposta
        max_completion_tokens=3000,      # cabe na cota grátis da Groq (8000 tokens/min)
        messages=[{"role": "user", "content": prompt}],
    )
    escolha = resp.choices[0]
    if escolha.finish_reason == "length":
        print("  AVISO: resposta cortada pelo limite de tokens")
    return (escolha.message.content or "").strip()


# ---------------------------------------------------------------- Passo 3: etapas CoVe
def prompt_base(pergunta: str) -> str:
    # Etapa 1: a pergunta pura, sem técnica nenhuma (resposta "sem CoVe")
    return pergunta


def prompt_planejar(pergunta: str, resposta_base: str) -> str:
    # Etapa 2: o modelo lê a própria resposta e lista o que precisa ser conferido
    return (
        "Abaixo estão uma pergunta e uma resposta preliminar. Escreva de 5 a 8 "
        "perguntas de verificação curtas e independentes que conferem os fatos "
        "dessa resposta (por exemplo, se um método realmente altera o array, o "
        "que ele retorna, ou se algum método ficou de fora). Cada pergunta deve "
        "fazer sentido sozinha, sem depender da resposta preliminar.\n"
        "Responda só com as perguntas, uma por linha, sem numeração.\n\n"
        f"Pergunta: {pergunta}\n\n"
        f"Resposta preliminar:\n{resposta_base}"
    )


def prompt_verificar(pergunta_verificacao: str) -> str:
    # Etapa 3: cada verificação sozinha, SEM a resposta base
    return (
        "Responda de forma curta e objetiva, em português, sobre JavaScript:\n"
        f"{pergunta_verificacao}"
    )


def prompt_final(pergunta: str, resposta_base: str, verificacoes: list[dict]) -> str:
    # Etapa 4: junta tudo e reescreve a resposta, corrigindo o que não bateu
    pares = "\n\n".join(
        f"P: {v['pergunta']}\nR: {v['resposta']}" for v in verificacoes
    )
    return (
        "Você recebeu uma pergunta, uma resposta preliminar e o resultado de "
        "perguntas de verificação respondidas de forma independente. Escreva a "
        "resposta final corrigida: mantenha o que as verificações confirmaram e "
        "corrija ou acrescente o que elas contradisseram. No fim, inclua uma seção "
        "'Correções feitas' listando o que mudou em relação à resposta preliminar "
        "(ou 'Nenhuma', se nada mudou).\n\n"
        f"Pergunta: {pergunta}\n\n"
        f"Resposta preliminar:\n{resposta_base}\n\n"
        f"Verificações:\n{pares}"
    )


def separar_perguntas(texto: str) -> list[str]:
    """Uma pergunta por linha; limpa marcadores como '1.', '-', '*'."""
    perguntas = []
    for linha in texto.splitlines():
        linha = linha.strip().lstrip("-*•").strip()
        if linha[:2].rstrip(".").isdigit() and ". " in linha:
            linha = linha.split(". ", 1)[1]
        if linha:
            perguntas.append(linha)
    return perguntas


def rodar() -> dict:
    client = cliente()

    print("Etapa 1 · resposta base (sem CoVe) ...")
    p1 = prompt_base(PERGUNTA)
    base = chamar(client, p1)

    print("Etapa 2 · planejando verificações ...")
    p2 = prompt_planejar(PERGUNTA, base)
    plano = chamar(client, p2)
    perguntas = separar_perguntas(plano)

    verificacoes = []
    for i, q in enumerate(perguntas, 1):
        print(f"Etapa 3 · verificação {i}/{len(perguntas)} ...")
        pv = prompt_verificar(q)
        verificacoes.append({"pergunta": q, "prompt": pv, "resposta": chamar(client, pv)})

    print("Etapa 4 · resposta final verificada ...")
    p4 = prompt_final(PERGUNTA, base, verificacoes)
    final = chamar(client, p4)

    return {
        "modelo": MODELO,
        "temperatura": TEMPERATURA,
        "executado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "pergunta": PERGUNTA,
        "etapa1_base": {"prompt": p1, "saida": base},
        "etapa2_plano": {"prompt": p2, "saida": plano},
        "etapa3_verificacoes": verificacoes,
        "etapa4_final": {"prompt": p4, "saida": final},
    }


# ---------------------------------------------------------------- Passo 4: gravar
def bloco(texto: str) -> str:
    """Texto exato (prompt) num bloco de código."""
    return f"~~~text\n{texto}\n~~~"


def citar(texto: str) -> str:
    """Resposta do modelo como citação: o markdown dela continua renderizando."""
    return "\n".join(f"> {linha}" if linha else ">" for linha in texto.splitlines())


def montar_md(r: dict) -> str:
    verifs = "\n\n".join(
        f"**{i}. {v['pergunta']}**\n\n{citar(v['resposta'])}"
        for i, v in enumerate(r["etapa3_verificacoes"], 1)
    )
    return f"""# Chain-of-Verification (CoVe): métodos de Array que mutam

Saídas reais do modelo `{r['modelo']}` (Groq), temperatura {r['temperatura']},
geradas por [`scripts/rodar_cove.py`](../scripts/rodar_cove.py) em {r['executado_em']}.
Os prompts e as respostas exatas estão em [`saidas/resultados.json`](../saidas/resultados.json).

**Pergunta:** {r['pergunta']}

## 1. Resposta sem CoVe

{citar(r['etapa1_base']['saida'])}

## 2. Com CoVe

A técnica tem 4 etapas: (1) resposta base, (2) o modelo planeja perguntas de
verificação, (3) responde cada uma **numa chamada separada, sem ver a resposta base**,
e (4) reescreve a resposta usando as verificações.

### Prompt de planejamento (etapa 2)

{bloco(r['etapa2_plano']['prompt'])}

### Verificações e respostas independentes (etapa 3)

{verifs}

### Prompt final (etapa 4)

{bloco(r['etapa4_final']['prompt'])}

### Resposta com CoVe

{citar(r['etapa4_final']['saida'])}

## O que a conferência pegou

ANALISE_PENDENTE
"""


def main() -> None:
    r = rodar()
    SAIDA_JSON.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_JSON.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SAIDA_MD.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_MD.write_text(montar_md(r), encoding="utf-8")
    print(f"\nGravado: {SAIDA_JSON.relative_to(PROJETO)}")
    print(f"Gravado: {SAIDA_MD.relative_to(PROJETO)}")
    print("Falta: escrever a análise (ANALISE_PENDENTE) depois de ler as respostas.")


if __name__ == "__main__":
    main()