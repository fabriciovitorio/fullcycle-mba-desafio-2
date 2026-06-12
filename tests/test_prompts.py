"""
Testes automatizados para validação de prompts.
"""

import sys
from pathlib import Path

import pytest
import yaml

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils import validate_prompt_structure


PROMPTS_FILE = Path(__file__).parent.parent / "prompts" / "bug_to_user_story_v2.yml"
PROMPT_KEY = "bug_to_user_story_v2"


def load_prompts(file_path: str):
    """Carrega prompts do arquivo YAML."""
    with open(file_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_prompt_data():
    """Carrega o prompt principal do projeto."""
    prompts = load_prompts(str(PROMPTS_FILE))
    return prompts[PROMPT_KEY]


class TestPrompts:
    def test_prompt_has_system_prompt(self):
        """Verifica se o campo 'system_prompt' existe e não está vazio."""
        prompt_data = load_prompt_data()
        assert "system_prompt" in prompt_data
        assert isinstance(prompt_data["system_prompt"], str)
        assert prompt_data["system_prompt"].strip() != ""

    def test_prompt_has_role_definition(self):
        """Verifica se o prompt define uma persona (ex: "Você é um Product Manager")."""
        prompt_data = load_prompt_data()
        system_prompt = prompt_data["system_prompt"]
        assert "Você é" in system_prompt or "VocÃª Ã©" in system_prompt

    def test_prompt_mentions_format(self):
        """Verifica se o prompt exige formato Markdown ou User Story padrão."""
        prompt_data = load_prompt_data()
        system_prompt = prompt_data["system_prompt"]
        assert (
            "user story" in system_prompt.lower()
            or "como <ator>, eu quero <objetivo>, para que <benefício>." in system_prompt.lower()
            or "como <ator>, eu quero <objetivo>, para que <benefÃ­cio>." in system_prompt.lower()
        )

    def test_prompt_has_few_shot_examples(self):
        """Verifica se o prompt contém exemplos de entrada/saída (técnica Few-shot)."""
        prompt_data = load_prompt_data()
        system_prompt = prompt_data["system_prompt"]
        assert "Exemplo 1" in system_prompt
        assert "Entrada:" in system_prompt
        assert "Saída:" in system_prompt or "SaÃ­da:" in system_prompt

    def test_prompt_no_todos(self):
        """Garante que você não esqueceu nenhum `[TODO]` no texto."""
        prompt_data = load_prompt_data()
        combined_text = "\n".join(
            str(prompt_data.get(field, ""))
            for field in ["description", "system_prompt", "user_prompt"]
        )
        assert "[TODO]" not in combined_text
        assert "TODO" not in combined_text

    def test_minimum_techniques(self):
        """Verifica (através dos metadados do yaml) se pelo menos 2 técnicas foram listadas."""
        prompt_data = load_prompt_data()
        techniques = prompt_data.get("techniques_applied", [])
        assert isinstance(techniques, list)
        assert len(techniques) >= 2

    def test_prompt_structure_is_valid(self):
        """Verifica a estrutura básica do prompt usando o validador do projeto."""
        prompt_data = load_prompt_data()
        is_valid, errors = validate_prompt_structure(prompt_data)
        assert is_valid, f"Erros de validação encontrados: {errors}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
