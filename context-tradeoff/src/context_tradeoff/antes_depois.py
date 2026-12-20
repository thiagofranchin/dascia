"""Antes e depois: prompt longo x prompt enxuto.

Roda os dois prompts de `prompts/` no mesmo modelo, mede tokens, latência e custo,
e gera `ANTES-E-DEPOIS.md` (com o gráfico em `assets/`) para o Kit de prompts.

Uso:  uv run antes-depois            # 3 execuções de cada prompt
      uv run antes-depois -n 5       # 5 execuções (latência mais estável)
"""

import argparse
import statistics
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .config import PROJECT_ROOT
from .custos import PRECOS_POR_1M, custo
from .llm import GROQ_BIG, completar

PROMPT_ANTES = PROJECT_ROOT / "prompts" / "antes-longo.md"
PROMPT_DEPOIS = PROJECT_ROOT / "prompts" / "depois-enxuto.md"
RELATORIO = PROJECT_ROOT / "ANTES-E-DEPOIS.md"
GRAFICO = PROJECT_ROOT / "assets" / "antes-depois.png"

# projeção de custo em escala, num modelo pago (preços do exercício da aula)
MODELO_PROJECAO = "gpt-5.1"
CHAMADAS_PROJECAO = 10_000

COR_ANTES, COR_DEPOIS = "#9e9e9e", "#a3c614"


@dataclass
class Resultado:
    nome: str
    prompt: str
    modelo: str
    resposta: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    latencias: list[float] = field(default_factory=list)          # tempo do modelo (servidor)
    latencias_cliente: list[float] = field(default_factory=list)  # inclui rede e fila

    @property
    def latencia_s(self) -> float:
        """Mediana do tempo do modelo no servidor (sem fila e sem rede)."""
        return statistics.median(self.latencias)

    @property
    def latencia_cliente_s(self) -> float:
        """Mediana do tempo total visto pelo cliente (varia com rede e fila do Groq)."""
        return statistics.median(self.latencias_cliente)

    @property
    def custo_usd(self) -> float:
        return custo(self.input_tokens, self.output_tokens, self.modelo)

    def custo_projetado(self, modelo=MODELO_PROJECAO, chamadas=CHAMADAS_PROJECAO) -> float:
        return custo(self.input_tokens, self.output_tokens, modelo) * chamadas


def comparar(repeticoes: int = 3, modelo: str = GROQ_BIG) -> tuple[Resultado, Resultado]:
    """Roda antes e depois alternadamente (mesmas condições de rede/carga para os dois).

    Tokens e resposta mostrados vêm da 1ª execução; a latência é a mediana de todas.
    Latência do modelo = `usage.total_time` do Groq (leitura do prompt + geração),
    que não inclui fila nem rede; sem esse campo, usa o tempo medido no cliente.
    """
    antes = Resultado("Antes (longo)", PROMPT_ANTES.read_text(encoding="utf-8").strip(), modelo)
    depois = Resultado("Depois (enxuto)", PROMPT_DEPOIS.read_text(encoding="utf-8").strip(), modelo)

    for i in range(repeticoes):
        for r in (antes, depois):
            resp, latencia_cliente = completar(r.prompt, model=modelo)
            latencia = getattr(resp.usage, "total_time", None) or latencia_cliente
            r.latencias.append(latencia)
            r.latencias_cliente.append(latencia_cliente)
            if i == 0:
                r.resposta = (resp.choices[0].message.content or "").strip()
                r.input_tokens = resp.usage.prompt_tokens
                r.output_tokens = resp.usage.completion_tokens
            print(f"  {r.nome:<16} execução {i + 1}/{repeticoes}: "
                  f"modelo {latencia:.2f}s | cliente {latencia_cliente:.2f}s")
    return antes, depois


def variacao(antes: float, depois: float) -> str:
    if not antes:
        return "—"
    return f"{(depois - antes) / antes * 100:+.0f}%".replace("-", "−")


def grafico(antes: Resultado, depois: Resultado, caminho: Path | None = None):
    """Barras lado a lado das 4 métricas; salva em `caminho` se informado."""
    import matplotlib.pyplot as plt

    metricas = [
        ("Tokens de entrada", antes.input_tokens, depois.input_tokens, "{:,.0f}"),
        ("Tokens de saída", antes.output_tokens, depois.output_tokens, "{:,.0f}"),
        ("Latência do modelo (s)", antes.latencia_s, depois.latencia_s, "{:.2f}"),
        ("Custo/chamada (US$)", antes.custo_usd, depois.custo_usd, "{:.5f}"),
    ]
    fig, axes = plt.subplots(1, len(metricas), figsize=(13, 3.8))
    for ax, (titulo, va, vd, fmt) in zip(axes, metricas):
        barras = ax.bar(["Antes\n(longo)", "Depois\n(enxuto)"], [va, vd], color=[COR_ANTES, COR_DEPOIS])
        ax.bar_label(barras, labels=[fmt.format(va), fmt.format(vd)], padding=3, fontsize=9)
        ax.set_title(f"{titulo}\n{variacao(va, vd)}", fontsize=10)
        ax.set_yticks([])
        ax.margins(y=0.25)
        for lado in ("top", "right", "left"):
            ax.spines[lado].set_visible(False)
    fig.suptitle(f"Prompt longo x enxuto — {antes.modelo}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    if caminho:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(caminho, dpi=150, bbox_inches="tight")
    return fig


def _lado_a_lado(titulo_esq: str, esq: str, titulo_dir: str, dir_: str) -> str:
    """Tabela HTML de 2 colunas; as linhas em branco fazem o GitHub renderizar o markdown dentro."""
    return (
        "<table>\n"
        f'<tr><th width="50%">{titulo_esq}</th><th width="50%">{titulo_dir}</th></tr>\n'
        '<tr>\n<td valign="top">\n\n'
        f"{esq}\n\n"
        '</td>\n<td valign="top">\n\n'
        f"{dir_}\n\n"
        "</td>\n</tr>\n</table>\n"
    )


def relatorio(antes: Resultado, depois: Resultado, caminho_grafico: Path = GRAFICO) -> str:
    n = len(antes.latencias)
    p_in = PRECOS_POR_1M[antes.modelo]["input"]
    p_out = PRECOS_POR_1M[antes.modelo]["output"]
    img = caminho_grafico.relative_to(PROJECT_ROOT).as_posix()
    v_in = variacao(antes.input_tokens, depois.input_tokens)

    linhas = [
        ("Tokens de entrada", f"{antes.input_tokens:,}", f"{depois.input_tokens:,}", v_in),
        ("Tokens de saída", f"{antes.output_tokens:,}", f"{depois.output_tokens:,}",
         variacao(antes.output_tokens, depois.output_tokens)),
        (f"Latência do modelo (mediana de {n})", f"{antes.latencia_s:.2f} s", f"{depois.latencia_s:.2f} s",
         variacao(antes.latencia_s, depois.latencia_s)),
        (f"Custo por chamada (`{antes.modelo}`)", f"US$ {antes.custo_usd:.5f}", f"US$ {depois.custo_usd:.5f}",
         variacao(antes.custo_usd, depois.custo_usd)),
        (f"Custo em {CHAMADAS_PROJECAO:,} chamadas (`{MODELO_PROJECAO}`)",
         f"US$ {antes.custo_projetado():.2f}", f"US$ {depois.custo_projetado():.2f}",
         variacao(antes.custo_projetado(), depois.custo_projetado())),
    ]
    tabela = "| Métrica | Antes (longo) | Depois (enxuto) | Variação |\n|---|---:|---:|---:|\n"
    tabela += "\n".join(f"| {m} | {a} | {d} | **{v}** |" for m, a, d, v in linhas)

    return f"""# Antes e depois: o trade-off do contexto

Kit de prompts · aula **"O trade-off do contexto: Context Rot, Lost in the Middle, custo e latência"**

O mesmo pedido feito de duas formas, no mesmo modelo (`{antes.modelo}`, via Groq):

- **Antes:** o prompt longo, com muito contexto e o pedido principal perdido no meio do texto.
- **Depois:** a versão enxuta, com o pedido principal **no começo e repetido no fim**, e só o contexto que muda a resposta.

## Resultado

{tabela}

![Comparação antes e depois]({img})

## O que mudou e por quê

| Conceito da aula | No prompt longo (antes) | No prompt enxuto (depois) |
|---|---|---|
| **Lost in the Middle**: o modelo dá mais atenção ao começo e ao fim do contexto | O pedido principal fica no meio, cercado de parágrafos de contexto | O pedido abre o prompt e é repetido no fim |
| **Context Rot**: quanto mais texto irrelevante, pior o modelo usa o que importa | Histórico, processos e preferências que não mudam a resposta, além de instruções contraditórias ("detalhado" e "objetivo") | Só o contexto essencial e um formato de resposta único e claro |
| **Custo**: paga-se por token de entrada e de saída | {antes.input_tokens:,} tokens de entrada | {depois.input_tokens:,} tokens de entrada ({v_in}) |
| **Latência**: mais tokens para ler e para escrever, mais tempo de resposta (atenção é O(n²)) | {antes.latencia_s:.2f} s de modelo | {depois.latencia_s:.2f} s de modelo |

## Os prompts

{_lado_a_lado("Antes: prompt longo", antes.prompt, "Depois: prompt enxuto", depois.prompt)}
## As respostas lado a lado

{_lado_a_lado("Resposta ao prompt longo", antes.resposta, "Resposta ao prompt enxuto", depois.resposta)}
## Metodologia

- Modelo `{antes.modelo}` via API do Groq, parâmetros padrão. Os dois prompts rodaram {n}× cada, alternados.
- Tokens vêm do campo `usage` da API (1ª execução, a mesma das respostas mostradas). Os tokens de saída incluem o raciocínio interno do modelo.
- Latência do modelo = `usage.total_time` do Groq (leitura do prompt + geração da resposta, sem fila nem rede), mediana das {n} execuções. O tempo total visto no cliente ficou de fora da tabela porque varia com a rede e com a fila do plano gratuito do Groq (nesta rodada: {min(antes.latencias_cliente + depois.latencias_cliente):.1f} s a {max(antes.latencias_cliente + depois.latencias_cliente):.1f} s, nos dois prompts).
- Preços por 1M de tokens: `{antes.modelo}` US$ {p_in} (entrada) / US$ {p_out} (saída); `{MODELO_PROJECAO}` com os valores do exercício da aula. Confira os preços atuais no site de cada provedor.
- Gerado em {date.today():%d/%m/%Y} com `uv run antes-depois` (código em `src/context_tradeoff/antes_depois.py`).
"""


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")  # salva o PNG sem abrir janela

    parser = argparse.ArgumentParser(description="Compara o prompt longo com o enxuto e gera ANTES-E-DEPOIS.md.")
    parser.add_argument("-n", "--repeticoes", type=int, default=3, help="execuções de cada prompt (padrão: 3)")
    parser.add_argument("-m", "--modelo", default=GROQ_BIG, help=f"modelo do Groq (padrão: {GROQ_BIG})")
    args = parser.parse_args()

    print(f"Rodando {args.repeticoes}× cada prompt em {args.modelo}...")
    antes, depois = comparar(args.repeticoes, args.modelo)
    grafico(antes, depois, GRAFICO)
    RELATORIO.write_text(relatorio(antes, depois), encoding="utf-8")
    print(f"\nTokens de entrada: {antes.input_tokens:,} -> {depois.input_tokens:,} "
          f"({variacao(antes.input_tokens, depois.input_tokens)})")
    print(f"Relatório: {RELATORIO.relative_to(PROJECT_ROOT)}  |  Gráfico: {GRAFICO.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
