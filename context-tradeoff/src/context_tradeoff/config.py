"""Carregamento das chaves de API.

Versão local do setup do Colab: em vez de `google.colab.userdata` (Secrets),
lê o arquivo `.env` na raiz do projeto. Se a GROQ_API_KEY não estiver lá,
pergunta via `getpass`; a OPENAI_API_KEY é opcional e só vem do `.env`.
"""

import getpass
import os
from pathlib import Path

from dotenv import load_dotenv

# raiz do projeto: src/context_tradeoff/config.py -> sobe 2 níveis
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

# valores que contam como "não preenchido" (o .env começa com "...")
_PLACEHOLDERS = {"", "..."}


def _chave_valida(nome: str) -> str | None:
    """Devolve a chave se estiver preenchida; remove do ambiente se for placeholder."""
    valor = (os.environ.get(nome) or "").strip()
    if valor in _PLACEHOLDERS:
        os.environ.pop(nome, None)
        return None
    os.environ[nome] = valor
    return valor


def carregar_chaves(perguntar: bool = True, verbose: bool = True) -> None:
    """Coloca GROQ_API_KEY (obrigatória) e OPENAI_API_KEY (opcional) em os.environ.

    Ordem: variável de ambiente já definida -> arquivo .env -> getpass (só Groq).
    """
    load_dotenv(ENV_FILE, override=False)

    if not _chave_valida("GROQ_API_KEY") and perguntar:
        os.environ["GROQ_API_KEY"] = getpass.getpass(
            "GROQ_API_KEY (grátis em console.groq.com): "
        ).strip()
        _chave_valida("GROQ_API_KEY")

    # OpenAI é opcional: só vale se estiver no .env (não pergunta a cada execução)
    _chave_valida("OPENAI_API_KEY")

    if verbose:
        print("GROQ_API_KEY:  ", "ok" if os.environ.get("GROQ_API_KEY") else "faltando")
        print("OPENAI_API_KEY:", "ok" if os.environ.get("OPENAI_API_KEY") else "(pulado — preencha no .env para usar)")
