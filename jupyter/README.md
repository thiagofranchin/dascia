# Jupyter

Ambiente Python pronto para usar notebooks Jupyter em análise de dados.

## O que vem instalado

- **Jupyter** e **ipykernel**: rodar notebooks
- **pandas**: tabelas e dados
- **numpy**: cálculos numéricos
- **matplotlib**: gráficos

## Estrutura

| Caminho | O que é |
|---|---|
| `notebooks/00-teste.ipynb` | Notebook de teste: confirma que o ambiente funciona |
| `src/dascia/` | Pacote Python do projeto (ainda vazio) |

## Como usar

Requer o [uv](https://docs.astral.sh/uv/getting-started/installation/) e Python 3.12.

```bash
uv sync                # instala as dependências
uv run jupyter lab     # abre o Jupyter no navegador
```
