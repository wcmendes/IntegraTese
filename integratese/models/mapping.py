"""Modelos de mapeamento de documentos fonte para a estrutura da tese.

Contém as dataclasses que representam como os documentos fonte se
associam às seções do template FUCAPE — tanto para tese completa
quanto para referências individuais de seções.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class DocumentRef:
    """Referência a um documento fonte ou seção específica dentro de um documento.

    Permite apontar para um arquivo inteiro ou para uma faixa de
    parágrafos dentro de um documento já parseado.
    """

    path: Path
    start_paragraph: Optional[int] = None  # Índice do primeiro parágrafo (inclusivo)
    end_paragraph: Optional[int] = None  # Índice do último parágrafo (exclusivo)
    description: Optional[str] = None  # Descrição legível da seção


@dataclass
class ArticleMapping:
    """Mapeamento de conteúdo para um artigo específico na tese.

    Define qual documento fonte alimenta cada artigo e quais seções
    internas foram identificadas ou mapeadas pelo usuário.
    """

    source: DocumentRef
    title: Optional[str] = None
    order: int = 0  # Posição do artigo na tese (1-indexed)
    sections_map: dict[str, DocumentRef] = field(default_factory=dict)


@dataclass
class ThesisMapping:
    """Mapeamento completo de todos os documentos fonte para a estrutura da tese.

    Associa cada artigo e seção pré/pós-textual ao documento fonte correspondente.
    """

    articles: dict[int, ArticleMapping] = field(default_factory=dict)
    introduction: Optional[DocumentRef] = None
    conclusion: Optional[DocumentRef] = None
    acknowledgments: Optional[DocumentRef] = None
    abstract_doc: Optional[DocumentRef] = None
    epigraph: Optional[DocumentRef] = None
