"""
Script para fazer push de prompts otimizados ao LangSmith Prompt Hub.

Este script:
1. Le os prompts otimizados de prompts/bug_to_user_story_v2.yml
2. Valida os prompts
3. Faz push publico para o LangSmith Hub
4. Adiciona metadados (tags, descricao, tecnicas utilizadas)
"""

import os
import sys

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langsmith import Client

from utils import (
    check_env_vars,
    load_yaml,
    print_section_header,
    validate_prompt_structure,
)

load_dotenv()


def push_prompt_to_langsmith(prompt_name: str, prompt_data: dict) -> bool:
    """
    Faz push do prompt otimizado para o LangSmith Hub.

    Args:
        prompt_name: Nome completo do prompt no Hub
        prompt_data: Dados do prompt

    Returns:
        True se sucesso, False caso contrario
    """
    try:
        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", prompt_data["system_prompt"]),
                ("human", prompt_data["user_prompt"]),
            ]
        )

        version = prompt_data.get("version", "v1")
        techniques = prompt_data.get("techniques_applied", [])
        tags = [version, "prompt-optimization", "bug-to-task", *techniques]

        client = Client()
        url = client.push_prompt(
            prompt_name,
            object=prompt_template,
            is_public=True,
            description=prompt_data.get("description", ""),
            tags=tags,
        )

        print(f"   Push realizado com sucesso: {url}")
        return True
    except Exception as exc:
        print(f"   Erro ao fazer push do prompt '{prompt_name}': {exc}")
        return False


def validate_prompt(prompt_data: dict) -> tuple[bool, list]:
    """
    Valida a estrutura basica do prompt otimizado.

    Args:
        prompt_data: Dados do prompt

    Returns:
        (is_valid, errors) - Tupla com status e lista de erros
    """
    is_valid, errors = validate_prompt_structure(prompt_data)

    user_prompt = str(prompt_data.get("user_prompt", "")).strip()
    if not user_prompt:
        errors.append("user_prompt esta vazio")
    elif "{bug_report}" not in user_prompt:
        errors.append("user_prompt deve conter a variavel {bug_report}")

    techniques = prompt_data.get("techniques_applied", [])
    if "few_shot_learning" not in techniques:
        errors.append("Prompt deve listar few_shot_learning em techniques_applied")
    if "chain_of_thought" not in techniques:
        errors.append("Prompt deve listar chain_of_thought em techniques_applied")

    return (len(errors) == 0, errors)


def main():
    """Funcao principal."""
    print_section_header("PUSH DE PROMPTS OTIMIZADOS")

    required_vars = ["LANGSMITH_API_KEY", "USERNAME_LANGSMITH_HUB"]
    if not check_env_vars(required_vars):
        return 1

    prompts_file = "prompts/bug_to_user_story_v2.yml"
    prompts_data = load_yaml(prompts_file)

    if not prompts_data:
        print(f"Erro ao carregar {prompts_file}")
        return 1

    prompt_key = "bug_to_user_story_v2"
    prompt_data = prompts_data.get(prompt_key)

    if not prompt_data:
        print(f"Prompt '{prompt_key}' nao encontrado em {prompts_file}")
        return 1

    is_valid, errors = validate_prompt(prompt_data)
    if not is_valid:
        print("Validacao do prompt falhou:")
        for error in errors:
            print(f"   - {error}")
        return 1

    username = os.getenv("USERNAME_LANGSMITH_HUB", "").strip()
    prompt_name = f"{username}/{prompt_key}"

    print(f"Arquivo YAML: {prompts_file}")
    print(f"Prompt destino: {prompt_name}")
    print(f"Descricao: {prompt_data.get('description', '')}")
    print(f"Tecnicas: {', '.join(prompt_data.get('techniques_applied', []))}")

    success = push_prompt_to_langsmith(prompt_name, prompt_data)
    if not success:
        return 1

    print("\nPush concluido com sucesso.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
