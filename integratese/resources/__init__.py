"""Recursos embutidos do IntegraTese.

Fornece acesso aos arquivos de recursos incluídos no pacote:
- metadata_template.yaml: Modelo de metadados para o usuário preencher
- foreign_words.json: Dicionário de termos estrangeiros para itálico
- fucape_template.docx: Template base com estilos FUCAPE configurados
"""

from pathlib import Path

RESOURCES_DIR = Path(__file__).parent

METADATA_TEMPLATE_PATH = RESOURCES_DIR / "metadata_template.yaml"
FOREIGN_WORDS_PATH = RESOURCES_DIR / "foreign_words.json"
FUCAPE_TEMPLATE_PATH = RESOURCES_DIR / "fucape_template.docx"
