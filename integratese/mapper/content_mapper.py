"""Content Mapper — associação de documentos fonte às seções da tese.

Classe principal que orquestra os três modos de mapeamento:
- Interativo: solicita ao usuário via prompts (CLI)
- Batch (metadata): usa campo 'mapeamento' do Arquivo_Metadados
- Sugestão automática: usa resultados de detecção de estrutura

Requisitos: 10.1, 10.2, 10.3, 10.4, 13.2, 13.3
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from integratese.detector.style_detector import DocumentStructure
from integratese.mapper.suggestions import (
    VALID_SECTIONS,
    MappingSuggestion,
    SuggestionEngine,
    SuggestionResult,
)
from integratese.models.mapping import ArticleMapping, DocumentRef, ThesisMapping
from integratese.models.metadata import Metadata


# Rótulos legíveis para apresentação ao usuário
SECTION_LABELS: dict[str, str] = {
    "introducao_geral": "Introdução Geral",
    "artigo_1": "Artigo 1",
    "artigo_2": "Artigo 2",
    "artigo_3": "Artigo 3",
    "conclusao_geral": "Conclusão Geral",
    "agradecimentos": "Agradecimentos",
    "resumo": "Resumo",
    "abstract": "Abstract",
    "epigrafe": "Epígrafe",
}


class ContentMapper:
    """Mapper de conteúdo dos documentos fonte para seções do template.

    Implementa três modos de operação:
    1. `map_interactive`: solicita mapeamento via prompts interativos
    2. `map_from_metadata`: mapeamento batch via campo 'mapeamento' dos metadados
    3. `suggest_mapping`: sugestão automática baseada em detecção de estrutura

    O mapper utiliza o SuggestionEngine internamente para gerar
    sugestões quando apropriado.
    """

    def __init__(self, suggestion_engine: Optional[SuggestionEngine] = None) -> None:
        """Inicializa o ContentMapper.

        Args:
            suggestion_engine: Motor de sugestões. Se None, cria um com defaults.
        """
        self._suggestion_engine = suggestion_engine or SuggestionEngine()

    def map_interactive(
        self,
        structures: list[DocumentStructure],
        input_fn: Optional[Callable[[str], str]] = None,
        print_fn: Optional[Callable[[str], None]] = None,
    ) -> ThesisMapping:
        """Solicita mapeamento interativo ao usuário.

        Apresenta cada documento ao usuário e solicita a seção
        correspondente no template FUCAPE. Se uma sugestão automática
        estiver disponível, é apresentada como opção padrão.

        Requisitos: 10.1, 10.4, 13.3

        Args:
            structures: Lista de DocumentStructure detectadas.
            input_fn: Função para obter input do usuário (default: builtin input).
            print_fn: Função para imprimir mensagens (default: builtin print).

        Returns:
            ThesisMapping com o mapeamento definido pelo usuário.
        """
        _input = input_fn or input
        _print = print_fn or print

        mapping = ThesisMapping()

        # Gerar sugestões para apresentar como default
        suggestion_result = self._suggestion_engine.suggest(structures)
        suggestion_map: dict[str, MappingSuggestion] = {
            s.source_path: s for s in suggestion_result.suggestions
        }

        _print("\n=== Mapeamento de Documentos para Seções da Tese ===\n")
        _print("Seções disponíveis:")
        for key, label in SECTION_LABELS.items():
            _print(f"  {key} → {label}")
        _print("")

        for structure in structures:
            source = structure.source_path
            suggestion = suggestion_map.get(source)

            _print(f"Documento: {source}")
            _print(f"  Tipo detectado: {structure.detected_type}")
            _print(f"  Confiança: {structure.confidence:.0%}")

            if suggestion:
                _print(f"  Sugestão: {suggestion.suggested_section} ({suggestion.reason})")
                default = suggestion.suggested_section
                prompt = f"  Seção [{default}]: "
            else:
                default = ""
                prompt = "  Seção: "

            user_input = _input(prompt).strip()
            chosen_section = user_input if user_input else default

            # Validar a seção escolhida
            if not chosen_section:
                _print("  ⚠ Nenhuma seção informada — documento não mapeado.")
                _print("")
                continue

            if chosen_section not in VALID_SECTIONS:
                _print(f"  ⚠ Seção '{chosen_section}' inválida — documento não mapeado.")
                _print("")
                continue

            # Aplicar mapeamento
            self._apply_section_mapping(mapping, chosen_section, source)
            _print(f"  ✓ Mapeado para: {SECTION_LABELS.get(chosen_section, chosen_section)}")
            _print("")

        return mapping

    def map_from_metadata(
        self,
        structures: list[DocumentStructure],
        metadata: Metadata,
    ) -> ThesisMapping:
        """Gera mapeamento a partir do campo 'mapeamento' dos metadados.

        Modo batch: utiliza o dicionário `metadata.mapeamento` que
        associa diretamente seções a caminhos de arquivos, sem
        necessidade de interação com o usuário.

        Requisitos: 10.2, 10.3

        Args:
            structures: Lista de DocumentStructure detectadas.
            metadata: Metadados contendo campo 'mapeamento'.

        Returns:
            ThesisMapping com o mapeamento definido nos metadados.

        Raises:
            ValueError: Se metadata.mapeamento é None ou vazio.
        """
        if not metadata.mapeamento:
            raise ValueError(
                "Campo 'mapeamento' ausente ou vazio nos metadados. "
                "Forneça o mapeamento no Arquivo_Metadados ou use o modo interativo."
            )

        mapping = ThesisMapping()

        # Construir lookup de structure por source_path
        structure_by_path: dict[str, DocumentStructure] = {
            s.source_path: s for s in structures
        }

        # Normalizar caminhos no mapeamento
        # O formato esperado é {"artigo_1": "caminho.docx", "introducao_geral": "intro.docx", ...}
        for section_key, file_path_str in metadata.mapeamento.items():
            section_key_normalized = section_key.strip().lower()

            if section_key_normalized not in VALID_SECTIONS:
                continue

            # Resolver caminho (pode ser relativo ao diretório de trabalho)
            file_path = Path(file_path_str)

            self._apply_section_mapping(
                mapping, section_key_normalized, str(file_path)
            )

        return mapping

    def suggest_mapping(
        self,
        structures: list[DocumentStructure],
    ) -> ThesisMapping:
        """Gera sugestão automática de mapeamento baseada na detecção.

        Utiliza o SuggestionEngine para analisar os resultados de
        detecção e sugerir o mapeamento. A sugestão deve ser
        apresentada ao usuário para confirmação antes de prosseguir.

        Requisitos: 13.2, 13.3

        Args:
            structures: Lista de DocumentStructure detectadas.

        Returns:
            ThesisMapping com o mapeamento sugerido automaticamente.
        """
        result = self._suggestion_engine.suggest(structures)
        return result.mapping or ThesisMapping()

    def suggest_mapping_detailed(
        self,
        structures: list[DocumentStructure],
    ) -> SuggestionResult:
        """Gera sugestões detalhadas com justificativas e documentos não mapeados.

        Similar a suggest_mapping mas retorna o resultado completo
        para apresentação ao usuário (com razões e unmapped).

        Args:
            structures: Lista de DocumentStructure detectadas.

        Returns:
            SuggestionResult com sugestões, unmapped e mapping.
        """
        return self._suggestion_engine.suggest(structures)

    def _apply_section_mapping(
        self,
        mapping: ThesisMapping,
        section: str,
        source_path: str,
    ) -> None:
        """Aplica um mapeamento de seção individual ao ThesisMapping.

        Args:
            mapping: ThesisMapping a ser atualizado.
            section: Chave da seção (ex: "artigo_1", "introducao_geral").
            source_path: Caminho do documento fonte.
        """
        doc_ref = DocumentRef(path=Path(source_path))

        if section == "introducao_geral":
            mapping.introduction = doc_ref
        elif section == "conclusao_geral":
            mapping.conclusion = doc_ref
        elif section == "agradecimentos":
            mapping.acknowledgments = doc_ref
        elif section == "resumo":
            mapping.abstract_doc = doc_ref
        elif section == "epigrafe":
            mapping.epigraph = doc_ref
        elif section.startswith("artigo_"):
            try:
                article_num = int(section.split("_")[1])
            except (ValueError, IndexError):
                return

            article_mapping = ArticleMapping(
                source=doc_ref,
                order=article_num,
            )
            mapping.articles[article_num] = article_mapping
