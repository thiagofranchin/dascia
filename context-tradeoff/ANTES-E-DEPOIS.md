# Antes e depois: o trade-off do contexto

Kit de prompts · aula **"O trade-off do contexto: Context Rot, Lost in the Middle, custo e latência"**

O mesmo pedido feito de duas formas, no mesmo modelo (`openai/gpt-oss-120b`, via Groq):

- **Antes:** o prompt longo, com muito contexto e o pedido principal perdido no meio do texto.
- **Depois:** a versão enxuta, com o pedido principal **no começo e repetido no fim**, e só o contexto que muda a resposta.

## Resultado

| Métrica | Antes (longo) | Depois (enxuto) | Variação |
|---|---:|---:|---:|
| Tokens de entrada | 1,230 | 345 | **−72%** |
| Tokens de saída | 2,924 | 493 | **−83%** |
| Latência do modelo (mediana de 3) | 5.80 s | 1.26 s | **−78%** |
| Custo por chamada (`openai/gpt-oss-120b`) | US$ 0.00194 | US$ 0.00035 | **−82%** |
| Custo em 10,000 chamadas (`gpt-5.1`) | US$ 307.77 | US$ 53.61 | **−83%** |

![Comparação antes e depois](assets/antes-depois.png)

## O que mudou e por quê

| Conceito da aula | No prompt longo (antes) | No prompt enxuto (depois) |
|---|---|---|
| **Lost in the Middle**: o modelo dá mais atenção ao começo e ao fim do contexto | O pedido principal fica no meio, cercado de parágrafos de contexto | O pedido abre o prompt e é repetido no fim |
| **Context Rot**: quanto mais texto irrelevante, pior o modelo usa o que importa | Histórico, processos e preferências que não mudam a resposta, além de instruções contraditórias ("detalhado" e "objetivo") | Só o contexto essencial e um formato de resposta único e claro |
| **Custo**: paga-se por token de entrada e de saída | 1,230 tokens de entrada | 345 tokens de entrada (−72%) |
| **Latência**: mais tokens para ler e para escrever, mais tempo de resposta (atenção é O(n²)) | 5.80 s de modelo | 1.26 s de modelo |

## Os prompts

<table>
<tr><th width="50%">Antes: prompt longo</th><th width="50%">Depois: prompt enxuto</th></tr>
<tr>
<td valign="top">

Olá! Tudo bem? Antes de qualquer coisa, quero te dar bastante contexto para você entender bem a situação, porque sei que contexto é importante para uma boa resposta.

Você é um engenheiro de software sênior, muito experiente, com mais de 15 anos de carreira, que já trabalhou em startups e grandes empresas, conhece Python profundamente, também conhece Java, Go, JavaScript, TypeScript e um pouco de Rust, entende de arquitetura de software, microsserviços, filas, bancos relacionais e não relacionais, boas práticas de código limpo, SOLID, DDD, TDD, e é conhecido por ser muito cuidadoso e detalhista nas revisões, mas também gentil com o time.

Um pouco sobre a empresa: somos um e-commerce de médio porte fundado em 2017, começamos vendendo artigos de papelaria e hoje vendemos também eletrônicos, livros e itens de casa. Temos cerca de 40 pessoas no time de tecnologia, divididas em squads de checkout, catálogo, logística, pagamentos e dados. O sistema começou como um monólito em Django e há uns três anos começamos a migrar algumas partes para microsserviços em FastAPI. Ainda temos bastante código legado, e algumas partes não têm testes. Usamos PostgreSQL como banco principal, Redis para cache, RabbitMQ para filas e tudo roda em Kubernetes na AWS. O CI é no GitHub Actions e o deploy é feito com Argo CD. Usamos Python 3.12 em todos os serviços novos.

Sobre o nosso guia de estilo: seguimos a PEP 8, usamos o Ruff como linter e formatador, nomes de variáveis em português nas regras de negócio e em inglês na infraestrutura (sabemos que é estranho, é uma decisão histórica), type hints são recomendados mas não obrigatórios no código legado, docstrings no padrão Google, funções idealmente com menos de 30 linhas, evitamos classes quando uma função resolve, preferimos dataclasses a dicionários soltos no código novo, mas o código legado usa muito dicionário. Também evitamos dependências novas sem aprovação do time de plataforma. Logs devem ser estruturados em JSON. Não usamos print em produção.

No ano passado tivemos um incidente sério em que um relatório financeiro mostrou valores errados por causa de um arredondamento com float, e desde então o time de dados pede que os cálculos de dinheiro sejam revisados com mais cuidado. Também tivemos um problema de performance numa Black Friday por causa de uma consulta N+1 no catálogo, mas isso já foi resolvido. O time de pagamentos está migrando de gateway, e o time de logística está integrando uma nova transportadora, então o momento é de bastante mudança.

O que eu preciso de você, na verdade, é o seguinte: aponte os 3 bugs mais graves da função abaixo e proponha a correção de cada um.

```python
def processar_pedidos(pedidos, desconto_padrao=[]):
    total = 0
    for i in range(1, len(pedidos)):
        p = pedidos[i]
        if p["status"] == "pago":
            total += p["valor"] * (1 - p.get("desconto", 0) / 100)
    media = total / len(pedidos)
    return {"total": total, "media": media}
```

Essa função é usada no painel do cliente para mostrar quanto ele já gastou e o valor médio dos pedidos pagos. O campo desconto é um percentual de 0 a 100 e nem todo pedido tem desconto. Quem escreveu essa função já saiu da empresa.

Algumas outras coisas que talvez sejam úteis: o painel do cliente foi redesenhado em 2023 pelo time de produto, com base em pesquisas com usuários que mostraram que as pessoas queriam ver o histórico de compras com mais facilidade. O front-end é em React com Next.js e consome uma API REST. Estamos avaliando migrar para GraphQL, mas ainda não decidimos. O time de dados também usa essa função em um job noturno que gera relatórios para o financeiro, e esse job roda às 3h da manhã num CronJob do Kubernetes.

Sobre o processo de revisão: normalmente cada PR precisa de duas aprovações, uma de alguém do squad e outra de alguém de fora. Gostamos de comentários construtivos, que expliquem o porquê e não apenas o quê. Se possível, sugira testes também, porque queremos aumentar a cobertura, que hoje está em torno de 58% no monólito e 81% nos microsserviços. Usamos pytest e o factory_boy para criar dados de teste. A meta da empresa para o ano que vem é chegar a 75% no monólito.

Sobre o formato da resposta, pode ser bem detalhado, gostamos de explicações completas. Mas ao mesmo tempo o pessoal do time não tem muito tempo para ler textos longos, então tente ser objetivo. Use markdown se achar melhor. Se quiser, pode comentar também sobre legibilidade, nomes de variáveis, performance, segurança e qualquer outra coisa que achar relevante, porque toda melhoria é bem-vinda.

Por fim, lembre que o time é formado por pessoas com níveis diferentes de experiência, desde estagiários até especialistas, então tente usar uma linguagem acessível, mas sem perder a precisão técnica. Nosso valor como time é "aprender juntos", então o tom deve ser de colaboração. Também estamos com uma iniciativa de documentação interna no Notion, então se a explicação puder ser reaproveitada lá, melhor ainda. Obrigado desde já pela ajuda, fico no aguardo!

</td>
<td valign="top">

Tarefa: aponte os 3 bugs mais graves da função abaixo e proponha a correção de cada um.

Contexto essencial:
- Python 3.12. A função mostra, no painel do cliente, o total gasto e o valor médio dos pedidos **pagos**.
- `desconto` é um percentual de 0 a 100 e é opcional.
- Valores são dinheiro: cuidado com arredondamento.

```python
def processar_pedidos(pedidos, desconto_padrao=[]):
    total = 0
    for i in range(1, len(pedidos)):
        p = pedidos[i]
        if p["status"] == "pago":
            total += p["valor"] * (1 - p.get("desconto", 0) / 100)
    media = total / len(pedidos)
    return {"total": total, "media": media}
```

Formato da resposta:
1. Lista numerada, do bug mais grave ao menos grave: o bug, por que é grave (1 frase) e a correção.
2. No fim, a função corrigida completa.
3. No máximo 200 palavras fora do código.

Lembrete: a tarefa é apontar os 3 bugs mais graves da função acima e propor a correção de cada um.

</td>
</tr>
</table>

## As respostas lado a lado

<table>
<tr><th width="50%">Resposta ao prompt longo</th><th width="50%">Resposta ao prompt enxuto</th></tr>
<tr>
<td valign="top">

## 📋 Revisão da função `processar_pedidos`

Abaixo estão os **3 bugs mais graves** que encontrei, a **proposta de correção** para cada um e, ao final, sugestões de **melhorias de legibilidade, performance e segurança** além de **exemplos de testes** que podem ser adicionados ao repositório.

---  

### 1️⃣ Bug – **Mutable default argument (`desconto_padrao=[]`)**

#### Por que é um problema?
- Em Python, valores padrão são avaliados **uma única vez** no momento da definição da função.  
- Quando o parâmetro é uma lista (ou qualquer objeto mutável) e a função o modifica, a alteração persiste nas chamadas subsequentes, gerando comportamento inesperado e difícil de depurar.

#### Correção
```python
from typing import List, Dict, Any, Optional

def processar_pedidos(
    pedidos: List[Dict[str, Any]],
    desconto_padrao: Optional[List[int]] = None,
) -> Dict[str, float]:
    if desconto_padrao is None:
        desconto_padrao = []
    # resto da lógica …
```

*Mesmo que, atualmente, `desconto_padrao` não seja usado, deixar o padrão mutável pode gerar bugs futuros. Trocamos por `None` e inicializamos dentro da função.*

---

### 2️⃣ Bug – **Iteração incorreta (ignora o primeiro pedido)**  

```python
for i in range(1, len(pedidos)):
    p = pedidos[i]
```

#### Por que é um problema?
- O índice começa em **1**, portanto o pedido de posição **0** nunca é considerado.  
- Em um cenário real (ex.: cliente com um único pedido pago) o total será `0` e a média ficará errada, além de gerar `ZeroDivisionError` quando `len(pedidos) == 0`.

#### Correção
```python
for p in pedidos:                     # iteração direta, mais legível
    if p.get("status") == "pago":
        # cálculo …
```

---

### 3️⃣ Bug – **Divisão por zero e cálculo de média incorreto**  

```python
media = total / len(pedidos)
```

#### Por que é um problema?
- **ZeroDivisionError** quando `pedidos` estiver vazio.  
- A “média” deve ser calculada **apenas sobre os pedidos pagos** (ou sobre o total de itens considerados), não sobre *todos* os pedidos, porque o `total` soma só os pagos.  
- Além disso, usar `float` para dinheiro pode gerar erros de arredondamento (o incidente financeiro mencionado).

#### Correção (usando `Decimal`)

```python
from decimal import Decimal, ROUND_HALF_UP, getcontext

# Configura a precisão para 2 casas decimais (cents)
getcontext().prec = 12   # mantemos precisão interna suficiente

def _aplicar_desconto(valor: Decimal, desconto: Decimal) -> Decimal:
    """Aplica desconto percentual e devolve o valor já arredondado em cents."""
    fator = (Decimal("100") - desconto) / Decimal("100")
    return (valor * fator).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

```python
def processar_pedidos(
    pedidos: List[Dict[str, Any]],
    desconto_padrao: Optional[List[int]] = None,
) -> Dict[str, Decimal]:
    if desconto_padrao is None:
        desconto_padrao = []

    total = Decimal("0.00")
    qtd_pagos = 0

    for p in pedidos:
        if p.get("status") == "pago":
            valor = Decimal(str(p["valor"]))          # garante precisão
            desconto = Decimal(str(p.get("desconto", 0)))
            total += _aplicar_desconto(valor, desconto)
            qtd_pagos += 1

    media = (total / qtd_pagos).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) \
        if qtd_pagos else Decimal("0.00")

    return {"total": total, "media": media}
```

*Com `Decimal` evitamos os erros de ponto flutuante que já causaram o relatório financeiro errado.*  

---  

## ✅ Versão final da função (pronta para PR)

```python
"""Módulo utils.pedidos

Funções auxiliares para cálculo de totais e médias de pedidos.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Any, Dict, List, Optional

# Mantemos 12 casas decimais internamente – suficiente para a maioria dos cálculos.
getcontext().prec = 12


def _aplicar_desconto(valor: Decimal, desconto: Decimal) -> Decimal:
    """Aplica o desconto percentual ao valor e arredonda para duas casas decimais.

    Args:
        valor: Valor bruto do pedido (em moeda corrente).
        desconto: Percentual de desconto (0‑100).

    Returns:
        Valor já com desconto e arredondado (cents).
    """
    fator = (Decimal("100") - desconto) / Decimal("100")
    return (valor * fator).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def processar_pedidos(
    pedidos: List[Dict[str, Any]],
    desconto_padrao: Optional[List[int]] = None,
) -> Dict[str, Decimal]:
    """Calcula o total gasto e a média dos pedidos pagos.

    - Apenas pedidos com ``status == "pago"`` são considerados.
    - Desconto opcional é tratado como percentual (0‑100).
    - Usa ``Decimal`` para evitar problemas de precisão com ``float``.
    - Retorna ``0.00`` para total e média quando não há pedidos pagos.

    Args:
        pedidos: Lista de dicionários contendo ao menos as chaves ``status`` e ``valor``.
        desconto_padrao: Reserva para futuro uso – mantido por compatibilidade.

    Returns:
        Dicionário ``{'total': Decimal, 'media': Decimal}``.
    """
    if desconto_padrao is None:
        desconto_padrao = []

    total = Decimal("0.00")
    qtd_pagos = 0

    for pedido in pedidos:
        if pedido.get("status") == "pago":
            valor_bruto = Decimal(str(pedido["valor"]))
            desconto = Decimal(str(pedido.get("desconto", 0)))
            total += _aplicar_desconto(valor_bruto, desconto)
            qtd_pagos += 1

    media = (
        (total / qtd_pagos).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if qtd_pagos
        else Decimal("0.00")
    )

    return {"total": total, "media": media}
```

---  

## 🧪 Proposta de testes (pytest + factory_boy)

```python
# tests/test_processar_pedidos.py
import pytest
from decimal import Decimal
from utils.pedidos import processar_pedidos

@pytest.fixture
def pedidos_factory():
    """Factory simples para criar pedidos."""
    def _factory(qtd=1, status="pago", valor=100.0, desconto=0):
        return [
            {"status": status, "valor": valor, "desconto": desconto}
            for _ in range(qtd)
        ]
    return _factory


def test_total_sem_desconto(pedidos_factory):
    pedidos = pedidos_factory(qtd=3, valor=50.0)  # 3 pedidos pagos de R$50
    result = processar_pedidos(pedidos)
    assert result["total"] == Decimal("150.00")
    assert result["media"] == Decimal("50.00")


def test_total_com_desconto(pedidos_factory):
    pedidos = [
        {"status": "pago", "valor": 200.0, "desconto": 10},   # 180,00
        {"status": "pago", "valor": 100.0, "desconto": 0},    # 100,00
    ]
    result = processar_pedidos(pedidos)
    assert result["total"] == Decimal("280.00")
    assert result["media"] == Decimal("140.00")


def test_ignora_status_nao_pago(pedidos_factory):
    pedidos = [
        {"status": "pendente", "valor": 100.0},
        {"status": "pago", "valor": 200.0},
    ]
    result = processar_pedidos(pedidos)
    assert result["total"] == Decimal("200.00")
    assert result["media"] == Decimal("200.00")


def test_sem_pedidos(pedidos_factory):
    result = processar_pedidos([])
    assert result["total"] == Decimal("0.00")
    assert result["media"] == Decimal("0.00")


def test_media_calcula_somente_pagos(pedidos_factory):
    pedidos = [
        {"status": "pago", "valor": 120.0},
        {"status": "cancelado", "valor": 80.0},
        {"status": "pago", "valor": 80.0},
    ]
    result = processar_pedidos(pedidos)
    # total = 200, média = 200 / 2 = 100
    assert result["total"] == Decimal("200.00")
    assert result["media"] == Decimal("100.00")
```

*Dicas rápidas*  
- **`factory_boy`**: caso a base de dados evolua, pode‑se criar um `PedidoFactory` que gera objetos ORM e, em seguida, convertê‑los para dicionário (`model_to_dict`).  
- **Cobertura**: esses 5 testes já cobrem 100 % das ramificações da função (lista vazia, apenas não‑pagos, com/sem desconto, múltiplos itens).  

---  

## 📈 Outras melhorias recomendadas

| Área | Problema / Oportunidade | Ação sugerida |
|------|------------------------|----------------|
| **Legibilidade** | Variáveis em português + inglês misturadas (ex.: `p`, `desconto`) | Use nomes auto‑explicativos: `pedido`, `valor_bruto`, `desconto_percentual`. |
| **Complexidade** | Função tem 2 responsabilidades (cálculo + arredondamento). | Separe o cálculo de desconto (`_aplicar_desconto`) – já feito. |
| **Performance** | Nenhum problema de performance evidente, mas o laço pode ser substituído por compreensão de lista se houver necessidade de otimização futura. | Manter laço simples; micro‑otimizações só são necessárias após medição. |
| **Segurança** | Dados vêm de fonte externa (API). Se algum campo faltar, `KeyError` pode ser lançado. | Use `pedido.get("valor")` e valide tipo/valor antes de converter para `Decimal`. |
| **Logs** | Não há registro de casos anômalos (ex.: desconto > 100). | Inserir log estruturado em JSON (ex.: `logger.warning("Desconto inválido", extra={...})`). |
| **Testabilidade** | Função depende de `Decimal` global; para teste unitário pode‑se injetar a função de arredondamento. | Não crítico agora – mantido simples. |
| **Documentação** | Docstring atual está bem, mas pode ser incluído link para a política de tratamento monetário (Notion). | Adicionar `See also: https://notion.company.com/politica-monetaria`. |

---  

## 📋 Checklist para o Pull Request

- [ ] Substituir `desconto_padrao=[]` por `None`.
- [ ] Corrigir iteração para percorrer **todos** os pedidos.
- [ ] Utilizar `Decimal` e tratar divisão por zero.
- [ ] Adicionar docstring detalhada (Google style) – já incluída.
- [ ] Atualizar lint (`ruff`) – o novo código cumpre PEP‑8 e não gera warnings.
- [ ] Incluir os testes acima no diretório `tests/`.
- [ ] Atualizar cobertura no badge do README (deve subir para > 80 % no módulo).
- [ ] Criar ticket de documentação no Notion descrevendo a política de uso de `Decimal` nos serviços de finanças.

---  

## 🙌 Conclusão

A correção aborda **bugs críticos** (mutable default, elemento perdido e divisão por zero) e **garante a precisão monetária** usando `Decimal`, alinhando‑se à lição aprendida com o incidente de arredondamento. A proposta de testes aumenta a confiança do time e ajuda a alcançar a meta de 75 % de cobertura no monólito.

Qualquer dúvida ou ponto que precise de ajuste (por exemplo, integrar a validação de campos ou o logger estruturado) é só chamar. Vamos melhorar juntos! 🚀

</td>
<td valign="top">

**1.** `desconto_padrao=[]` como valor padrão – lista mutável pode ser compartilhada entre chamadas, provocando efeitos colaterais.  
*Correção:* usar `None` e inicializar dentro da função.

**2.** `for i in range(1, len(pedidos))` ignora o primeiro pedido.  
*Correção:* iterar diretamente sobre `pedidos` (`for p in pedidos:`).

**3.** Cálculo da média usa `len(pedidos)` ao invés do número de pedidos **pagos**, gerando divisão por zero ou média incorreta.  
*Correção:* contar somente os pedidos pagos e dividir por esse total.

**Função corrigida**

```python
from decimal import Decimal, ROUND_HALF_UP

def processar_pedidos(pedidos, desconto_padrao=None):
    if desconto_padrao is None:
        desconto_padrao = {}
    total = Decimal('0')
    qtd_pagados = 0

    for p in pedidos:
        if p.get("status") == "pago":
            desconto = p.get("desconto", desconto_padrao.get("desconto", 0))
            valor = Decimal(str(p["valor"]))
            total += valor * (Decimal('1') - Decimal(desconto) / Decimal('100'))
            qtd_pagados += 1

    if qtd_pagados:
        media = (total / qtd_pagados).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    else:
        media = Decimal('0.00')

    total = total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return {"total": float(total), "media": float(media)}
```

</td>
</tr>
</table>

## Metodologia

- Modelo `openai/gpt-oss-120b` via API do Groq, parâmetros padrão. Os dois prompts rodaram 3× cada, alternados.
- Tokens vêm do campo `usage` da API (1ª execução, a mesma das respostas mostradas). Os tokens de saída incluem o raciocínio interno do modelo.
- Latência do modelo = `usage.total_time` do Groq (leitura do prompt + geração da resposta, sem fila nem rede), mediana das 3 execuções. O tempo total visto no cliente ficou de fora da tabela porque varia com a rede e com a fila do plano gratuito do Groq (nesta rodada: 7.0 s a 18.7 s, nos dois prompts).
- Preços por 1M de tokens: `openai/gpt-oss-120b` US$ 0.15 (entrada) / US$ 0.6 (saída); `gpt-5.1` com os valores do exercício da aula. Confira os preços atuais no site de cada provedor.
- Gerado em 16/12/2026 com `uv run antes-depois` (código em `src/context_tradeoff/antes_depois.py`).
