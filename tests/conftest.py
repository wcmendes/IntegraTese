"""Shared fixtures and configuration for IntegraTese tests."""

from pathlib import Path

import pytest


@pytest.fixture
def project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).parent.parent


@pytest.fixture
def fixtures_dir() -> Path:
    """Return the test fixtures directory."""
    fixtures = Path(__file__).parent / "fixtures"
    fixtures.mkdir(exist_ok=True)
    return fixtures


@pytest.fixture
def tmp_output(tmp_path: Path) -> Path:
    """Return a temporary output directory for test artifacts."""
    output = tmp_path / "output"
    output.mkdir(exist_ok=True)
    return output


@pytest.fixture
def sample_metadata() -> dict:
    """Return a minimal valid metadata dictionary for testing."""
    return {
        "autor": "João da Silva",
        "titulo": "Uma Tese de Exemplo",
        "orientador": "Prof. Dr. Maria Souza",
        "programa": "Doutorado em Ciências Contábeis e Administração",
        "unidade": "FUCAPE Business School",
        "cidade": "Vitória",
        "ano": 2025,
        "banca": [
            {
                "nome": "Prof. Dr. Carlos Pereira",
                "titulacao": "Doutor",
                "instituicao": "FUCAPE Business School",
            },
            {
                "nome": "Prof. Dr. Ana Lima",
                "titulacao": "Doutora",
                "instituicao": "USP",
            },
        ],
        "resumo": "Este é o resumo geral da tese de exemplo para testes.",
        "palavras_chave": ["contabilidade", "governança", "finanças"],
        "abstract": "This is the general abstract of the sample thesis for testing.",
        "keywords": ["accounting", "governance", "finance"],
    }
