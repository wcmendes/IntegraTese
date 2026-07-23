"""Carregamento e validação de metadados a partir de arquivos YAML/JSON.

Módulo responsável por:
- Carregar arquivos de metadados (.yaml, .yml, .json)
- Validar campos obrigatórios
- Gerar template de metadados para preenchimento pelo usuário
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from integratese.exceptions import ValidationError
from integratese.models.metadata import REQUIRED_FIELDS, Metadata


def load_metadata(path: Path) -> Metadata:
    """Carrega e valida metadados a partir de um arquivo YAML ou JSON.

    Args:
        path: Caminho para o arquivo de metadados (.yaml, .yml ou .json).

    Returns:
        Instância de Metadata validada.

    Raises:
        ValidationError: Se o arquivo não existe, tem formato inválido,
            ou contém campos obrigatórios ausentes/vazios.
    """
    if not path.exists():
        raise ValidationError(
            f"Arquivo de metadados não encontrado: {path}",
            severity="fatal",
            suggestion="Verifique o caminho do arquivo ou gere um template com 'integratese template-meta'",
        )

    raw_data = _read_file(path)
    _validate_required_fields(raw_data)

    metadata = Metadata.from_dict(raw_data)
    errors = metadata.validate()
    if errors:
        raise ValidationError(
            f"Metadados inválidos: {'; '.join(errors)}",
            severity="fatal",
            suggestion="Corrija os campos indicados no arquivo de metadados",
        )

    return metadata


def _read_file(path: Path) -> dict[str, Any]:
    """Lê e parseia o conteúdo de um arquivo YAML ou JSON.

    Args:
        path: Caminho para o arquivo.

    Returns:
        Dicionário com os dados do arquivo.

    Raises:
        ValidationError: Se o formato não é suportado ou o conteúdo é inválido.
    """
    suffix = path.suffix.lower()

    if suffix in (".yaml", ".yml"):
        return _parse_yaml(path)
    elif suffix == ".json":
        return _parse_json(path)
    else:
        raise ValidationError(
            f"Formato de arquivo não suportado: '{suffix}'. Use .yaml, .yml ou .json",
            severity="fatal",
            suggestion="Renomeie o arquivo com extensão .yaml, .yml ou .json",
        )


def _parse_yaml(path: Path) -> dict[str, Any]:
    """Parseia um arquivo YAML.

    Raises:
        ValidationError: Se o YAML é inválido ou não contém um dicionário.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValidationError(
            f"Erro ao parsear arquivo YAML: {e}",
            severity="fatal",
            suggestion="Verifique a sintaxe YAML do arquivo",
        )

    if not isinstance(data, dict):
        raise ValidationError(
            "Arquivo YAML deve conter um mapeamento (dicionário) no nível raiz",
            severity="fatal",
            suggestion="O arquivo deve começar com campos chave: valor",
        )

    return data


def _parse_json(path: Path) -> dict[str, Any]:
    """Parseia um arquivo JSON.

    Raises:
        ValidationError: Se o JSON é inválido ou não contém um objeto.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValidationError(
            f"Erro ao parsear arquivo JSON: {e}",
            severity="fatal",
            suggestion="Verifique a sintaxe JSON do arquivo",
        )

    if not isinstance(data, dict):
        raise ValidationError(
            "Arquivo JSON deve conter um objeto no nível raiz",
            severity="fatal",
            suggestion="O arquivo deve ser um objeto JSON { ... }",
        )

    return data


def _validate_required_fields(data: dict[str, Any]) -> None:
    """Valida que todos os campos obrigatórios estão presentes no dicionário.

    Raises:
        ValidationError: Se algum campo obrigatório está ausente ou vazio.
    """
    missing: list[str] = []

    for field_name in REQUIRED_FIELDS:
        value = data.get(field_name)
        if value is None:
            missing.append(field_name)
        elif isinstance(value, str) and not value.strip():
            missing.append(field_name)

    if missing:
        raise ValidationError(
            f"Campos obrigatórios ausentes no arquivo de metadados: {', '.join(missing)}",
            severity="fatal",
            suggestion=f"Adicione os campos: {', '.join(missing)} ao arquivo de metadados",
        )


def generate_metadata_template(output_path: Path) -> Path:
    """Gera um arquivo template de metadados YAML com todos os campos documentados.

    Args:
        output_path: Caminho onde o template será salvo.

    Returns:
        Caminho do arquivo gerado.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(_METADATA_TEMPLATE_CONTENT, encoding="utf-8")
    return output_path


_METADATA_TEMPLATE_CONTENT = """\
# =============================================================================
# IntegraTese - Template de Metadados da Tese
# =============================================================================
# Preencha os campos abaixo com as informações da sua tese.
# Campos marcados com (obrigatório) devem ser preenchidos.
# Campos marcados com (opcional) podem ser removidos ou deixados em branco.
#
# Formatos aceitos: YAML (.yaml, .yml) ou JSON (.json)
# =============================================================================

# --- Dados do Autor e Trabalho (obrigatório) ---

# Nome completo do autor
autor: "Nome Completo do Autor"

# Título da tese (obrigatório)
titulo: "Título da Tese de Doutorado"

# Subtítulo da tese (opcional)
subtitulo: null

# Nome completo do orientador (obrigatório)
orientador: "Prof. Dr. Nome do Orientador"

# Programa de pós-graduação (obrigatório)
programa: "Programa de Pós-Graduação em Administração"

# Unidade FUCAPE (obrigatório)
unidade: "FUCAPE Business School"

# Cidade (obrigatório)
cidade: "Vitória"

# Ano de defesa (obrigatório)
ano: 2025

# --- Banca Examinadora ---
# Lista de membros da banca com nome, titulação e instituição
banca:
  - nome: "Prof. Dr. Membro Um"
    titulacao: "Doutor em Administração"
    instituicao: "FUCAPE Business School"
  - nome: "Prof. Dr. Membro Dois"
    titulacao: "Doutor em Contabilidade"
    instituicao: "Universidade Federal do Espírito Santo"
  - nome: "Prof. Dr. Membro Três"
    titulacao: "Doutor em Economia"
    instituicao: "Universidade de São Paulo"

# --- Resumo e Abstract (obrigatório) ---

# Resumo geral da tese em português (150-500 palavras)
resumo: |
  Insira aqui o resumo geral da tese em português.
  O resumo deve conter entre 150 e 500 palavras.

# Palavras-chave do resumo (3-5 termos)
palavras_chave:
  - "Palavra-chave 1"
  - "Palavra-chave 2"
  - "Palavra-chave 3"

# Abstract em inglês (150-500 palavras)
abstract: |
  Insert here the general abstract in English.
  The abstract should contain between 150 and 500 words.

# Keywords (3-5 terms)
keywords:
  - "Keyword 1"
  - "Keyword 2"
  - "Keyword 3"

# --- Configurações Opcionais ---

# Perfil do documento: "defesa" (padrão) ou "qualificacao"
# - defesa: exige todos os elementos obrigatórios e banca com mínimo 2 membros
# - qualificacao: permite elementos opcionais (resumo, abstract, intro, conclusão)
perfil: "defesa"

# Número de artigos na tese (padrão: 3)
num_artigos: 3

# Ordem de apresentação dos artigos (opcional)
# Se não informado, usa a ordem natural (1, 2, 3)
# Exemplo: [2, 1, 3] apresenta o artigo 2 primeiro
ordem_artigos: null

# Caminho para template .docx customizado (opcional)
# Se não informado, usa o template padrão FUCAPE
template_customizado: null

# --- Idiomas Adicionais (opcional) ---
# Resumos em idiomas além de português e inglês
# idiomas_adicionais:
#   - idioma: "es"
#     resumo: "Resumen en español..."
#     palavras_chave: ["Palabra 1", "Palabra 2"]

# --- Termos Estrangeiros Adicionais (opcional) ---
# Palavras que devem receber formatação itálica no texto
# termos_estrangeiros_adicionais:
#   - "benchmarking"
#   - "compliance"

# --- Assistente de IA (opcional) ---
# Provider de IA para detecção de estrutura e classificação
# Opções: "gemini" ou "groq"
# ai_provider: "gemini"
# ai_api_key: "SUA_API_KEY"  # Ou defina via variável de ambiente

# --- Mapeamento Direto (modo batch, opcional) ---
# Associação direta de arquivos às seções da tese
# Útil para execução automatizada sem interação
# mapeamento:
#   introducao: "caminho/para/introducao.docx"
#   artigo_1: "caminho/para/artigo1.docx"
#   artigo_2: "caminho/para/artigo2.docx"
#   artigo_3: "caminho/para/artigo3.docx"
#   conclusao: "caminho/para/conclusao.docx"
"""
