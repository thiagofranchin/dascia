# K-shot e chained prompts

Saídas reais do modelo `openai/gpt-oss-120b` (Groq), temperatura 0,
geradas por [`scripts/rodar_prompts.py`](../scripts/rodar_prompts.py) em 2026-12-21T14:02:59-03:00.
As respostas exatas estão em [`saidas/resultados.json`](../saidas/resultados.json).

## Parte 1 · K-shot (zero-shot × three-shot)

**Tarefa:** classificar a intenção da mensagem em `suporte`, `técnica` ou `comercial`.
**Mensagem de teste (ambígua de propósito):** "Isso não está funcionando como eu esperava"

### Prompt zero-shot

~~~text
Classifique a intenção da mensagem do cliente em uma destas categorias: suporte, técnica ou comercial.

Mensagem: "Isso não está funcionando como eu esperava"
Categoria:
~~~

### Prompt three-shot

~~~text
Classifique a intenção da mensagem do cliente em uma destas categorias: suporte, técnica ou comercial.

Exemplos:

Mensagem: "Esqueci minha senha e não consigo entrar na conta"
Categoria: suporte

Mensagem: "A API retorna erro 500 quando envio um JSON maior que 1 MB"
Categoria: técnica

Mensagem: "Vocês têm desconto no plano anual para 50 usuários?"
Categoria: comercial

Mensagem: "Isso não está funcionando como eu esperava"
Categoria:
~~~

### Saídas lado a lado

| Zero-shot | Three-shot |
|---|---|
| Técnica | Categoria: técnica |

**Comparação:** os dois classificaram como técnica, então os exemplos não mudaram a decisão nesta mensagem. Mudaram só o formato: o zero-shot respondeu "Técnica" com maiúscula, e o three-shot copiou o padrão dos exemplos (rótulo em minúsculas, exatamente como na lista), mas repetiu o prefixo "Categoria:".

## Parte 2 · Chained prompts

**Tarefa:** a partir do e-mail de um cliente, gerar uma resposta.
O prompt 1 extrai os dados em formato fixo; o prompt 2 recebe essa saída e escreve a resposta.

**Entrada (e-mail do cliente):**

> Olá, aqui é a Mariana Souza. Assinei o plano Pro na semana passada, mas a cobrança veio duplicada no cartão: duas vezes R$ 89,90 no dia 12. Já tentei falar pelo chat do site e ninguém respondeu. Quero o estorno da cobrança extra o quanto antes. Obrigada.

### 1. Prompt 1 · extração

~~~text
Extraia do e-mail abaixo as informações no formato exato a seguir, sem nenhum texto antes ou depois:
NOME: <nome do cliente>
PROBLEMA: <o problema, em uma frase>
PEDIDO: <o que o cliente pede, em uma frase>

E-mail:
"""
Olá, aqui é a Mariana Souza. Assinei o plano Pro na semana passada, mas a cobrança veio duplicada no cartão: duas vezes R$ 89,90 no dia 12. Já tentei falar pelo chat do site e ninguém respondeu. Quero o estorno da cobrança extra o quanto antes. Obrigada.
"""
~~~

### 2. Saída 1

~~~text
NOME: Mariana Souza
PROBLEMA: cobrança duplicada no cartão
PEDIDO: estorno da cobrança extra
~~~

### 3. Prompt 2 · resposta (já com a saída 1)

~~~text
Você é atendente de uma empresa de software. Com base nos dados abaixo, escreva a resposta ao cliente em português: cordial, em no máximo 5 frases, chamando o cliente pelo nome, reconhecendo o problema e dizendo o próximo passo para atender o pedido. Não invente prazos nem valores que não estejam nos dados.

Dados:
NOME: Mariana Souza
PROBLEMA: cobrança duplicada no cartão
PEDIDO: estorno da cobrança extra
~~~

### 4. Saída 2

~~~text
Olá, Mariana Souza. Identificamos a cobrança duplicada em seu cartão e entendemos a necessidade do estorno da cobrança extra. Vamos iniciar o processo de devolução imediatamente. Para concluir, pedimos que confirme os últimos quatro dígitos do cartão e o número da transação. Assim que recebermos essas informações, daremos continuidade ao seu pedido.
~~~
