"""
Script para fazer pull de prompts do LangSmith Prompt Hub.

Este script:
1. Conecta ao LangSmith usando credenciais do .env
2. Faz pull dos prompts do Hub
3. Salva localmente em prompts/bug_to_user_story_v1.yml

SIMPLIFICADO: Usa serializacao nativa do LangChain para extrair prompts.
"""

import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain import hub
from langsmith import Client

from utils import check_env_vars, print_section_header, save_yaml

load_dotenv()


PROMPT_FULL_NAME = "leonanluppi/bug_to_user_story_v1"
PROMPT_KEY = "bug_to_user_story_v1"


def infer_message_role(message: Any) -> str:
    """Infere o tipo da mensagem a partir da classe do template."""
    class_name = message.__class__.__name__.lower()

    if "system" in class_name:
        return "system"
    if "human" in class_name or "user" in class_name:
        return "user"
    if "ai" in class_name or "assistant" in class_name:
        return "assistant"
    return "unknown"


def extract_template_text(obj: Any) -> str:
    """Extrai o texto principal de um prompt ou message template."""
    if hasattr(obj, "prompt") and hasattr(obj.prompt, "template"):
        return obj.prompt.template

    if hasattr(obj, "template"):
        return obj.template

    if hasattr(obj, "messages"):
        parts = [extract_template_text(message) for message in obj.messages]
        return "\n\n".join(part for part in parts if part)

    return str(obj)


def serialize_prompt(prompt_key: str, prompt: Any, prompt_full_name: str) -> dict:
    """Converte o prompt puxado do Hub para o formato YAML esperado pelo projeto."""
    system_prompt = ""
    user_prompt = ""

    for message in getattr(prompt, "messages", []):
        role = infer_message_role(message)
        template = extract_template_text(message)

        if role == "system" and not system_prompt:
            system_prompt = template
        elif role == "user" and not user_prompt:
            user_prompt = template

    if not system_prompt:
        system_prompt = extract_template_text(prompt)

    version = prompt_key.rsplit("_", 1)[-1] if "_" in prompt_key else "v1"
    prompt_data = {
        "description": getattr(prompt, "name", None) or f"Prompt puxado de {prompt_full_name}",
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
        "version": version,
    }

    metadata = getattr(prompt, "metadata", None)
    if isinstance(metadata, dict):
        if metadata.get("tags"):
            prompt_data["tags"] = metadata["tags"]
        if metadata.get("created_at"):
            prompt_data["created_at"] = metadata["created_at"]

    return prompt_data


def pull_prompts_from_langsmith():
    """Faz pull do prompt inicial do LangSmith Hub e salva localmente."""
    if not check_env_vars(["LANGSMITH_API_KEY", "LANGSMITH_ENDPOINT"]):
        return False

    project_root = Path(__file__).resolve().parent.parent
    output_path = project_root / "prompts" / f"{PROMPT_KEY}.yml"

    print_section_header("Pull do Prompt do LangSmith")
    print(f"Conectando ao LangSmith em: {os.getenv('LANGSMITH_ENDPOINT')}")

    try:
        Client(
            api_key=os.getenv("LANGSMITH_API_KEY"),
            api_url=os.getenv("LANGSMITH_ENDPOINT"),
        )
        print("   Cliente LangSmith configurado com sucesso")
    except Exception as e:
        print(f"Erro ao configurar cliente do LangSmith: {e}")
        return False

    try:
        print(f"Fazendo pull de: {PROMPT_FULL_NAME}")
        prompt = hub.pull(PROMPT_FULL_NAME)
        print("   Prompt carregado com sucesso")
    except Exception as e:
        print(f"Erro ao fazer pull do prompt: {e}")
        return False

    prompt_data = serialize_prompt(PROMPT_KEY, prompt, PROMPT_FULL_NAME)

    print(f"Salvando prompt em: {output_path}")
    if not save_yaml({PROMPT_KEY: prompt_data}, str(output_path)):
        return False

    print("   Prompt salvo com sucesso")
    return True


def main():
    """Funcao principal."""
    success = pull_prompts_from_langsmith()
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
