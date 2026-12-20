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
