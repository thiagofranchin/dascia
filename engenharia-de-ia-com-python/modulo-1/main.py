"""
# PROJETO 1 — PROMPT PACKER (BÁSICO)

## Criar um programa que recebe (via terminal):
- role
- tom de voz
- tarefa
- número máximo de palavras

## Regras obrigatórias:
- O programa deve montar um prompt final usando f-strings, no formato:
  - Role: ...
  - Tom de voz: ...
  - Tarefa: ...
  - Instruções: ...
- O programa deve estimar a quantidade de palavras do prompt final usando a heurística:
  - 1 palavra ≈ 6.11 caracteres
- O programa deve checar se a quantidade estimada de palavras ficou dentro de uma faixa aceitável:
  - entre (máximo de palavras - 10) e (máximo de palavras + 10)

## Esse programa deve retornar:
- prompt final (string)
- quantidade de palavras estimada (float ou int)
- está dentro do intervalo aceitável? (bool)
"""

# Recebendo entradas do usuário (lá ele)
role = input("Digite o cargo: ")
tom_de_voz = input("Tom de voz: ")
tarefa = input("Digite a tarefa: ")
numero_maximo_de_palavras = int(input("Digite o número máximo de palavras: "))

# Montando o prompt final
SYSTEM_PROMPT = f"""
# Cargo
Você é um {role} com mais de 10 anos de experiência.

# Tom de voz
Você fala com um tom de voz: {tom_de_voz}.

# Tarefa
Tarefa a ser executada: {tarefa}.

# Instruções
Pense, sempre, passo a passo, para executar as tarefas solicitadas.
"""

# Quantidade de palavras estimadas
numero_caracteres_prompt = len(SYSTEM_PROMPT)
numero_estimadas_de_palavras = numero_caracteres_prompt // 6.11

# Validação de intervalo
dentro_intervalo_aceitavel = numero_maximo_de_palavras - 10 <= numero_estimadas_de_palavras <= numero_maximo_de_palavras + 10

# Resultado
print(f"Prompt final: {SYSTEM_PROMPT}")
print(f"Quantidade de palavras estimada: {numero_estimadas_de_palavras}")
print("\n--------------------------------\n")
print(f"Está dentro do intervalo aceitável: {dentro_intervalo_aceitavel}")