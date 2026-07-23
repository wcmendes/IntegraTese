"""Testes unitários para o módulo de modo interativo do IntegraTese.

Testa prompts de mapeamento, confirmação de sugestões de detecção
e preview interativo da estrutura.

Requirements: 10.1, 13.3, 18.1, 18.2, 18.3, 18.4, 30.1
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from rich.console import Console

from integratese.cli.interactive import InteractiveMode
from integratese.detector.style_detector import DocumentStructure
from integratese.mapper.suggestions import MappingSuggestion, SuggestionResult
from integratese.models.document import Section
from integratese.models.mapping import (
    ArticleMapping,
    DocumentRef,
    ThesisMapping,
)


@pytest.fixture
def console() -> Console:
    """Create a Console that captures output for testing."""
    return Console(file=None, force_terminal=True, width=120)


@pytest.fixture
def interactive(console: Console) -> InteractiveMode:
    """Create an InteractiveMode instance with a test console."""
    return InteractiveMode(console=console)


@pytest.fixture
def sample_structures() -> list[DocumentStructure]:
    """Create sample document structures for testing."""
    sections_article = [
        Section(
            title="Introdução",
            level=1,
            paragraphs=[],
            subsections=[],
            start_index=0,
            end_index=10,
        ),
        Section(
            title="Metodologia",
            level=1,
            paragraphs=[],
            subsections=[],
            start_index=10,
            end_index=20,
        ),
        Section(
            title="Resultados",
            level=1,
            paragraphs=[],
            subsections=[],
            start_index=20,
            end_index=30,
        ),
        Section(
            title="Conclusão",
            level=1,
            paragraphs=[],
            subsections=[],
            start_index=30,
            end_index=40,
        ),
    ]

    return [
        DocumentStructure(
            sections=sections_article,
            detected_type="article",
            confidence=0.85,
            source_path="artigo_1.docx",
        ),
        DocumentStructure(
            sections=[
                Section(
                    title="Introdução Geral",
                    level=1,
                    paragraphs=[],
                    subsections=[],
                    start_index=0,
                    end_index=15,
                )
            ],
            detected_type="introduction",
            confidence=0.90,
            source_path="intro.docx",
        ),
        DocumentStructure(
            sections=[
                Section(
                    title="Conclusão Geral",
                    level=1,
                    paragraphs=[],
                    subsections=[],
                    start_index=0,
                    end_index=10,
                )
            ],
            detected_type="conclusion",
            confidence=0.75,
            source_path="conclusao.docx",
        ),
    ]


@pytest.fixture
def sample_suggestion_result(sample_structures: list[DocumentStructure]) -> SuggestionResult:
    """Create sample suggestion result."""
    suggestions = [
        MappingSuggestion(
            source_path="artigo_1.docx",
            suggested_section="artigo_1",
            confidence=0.85,
            reason="Documento detectado como artigo acadêmico.",
        ),
        MappingSuggestion(
            source_path="intro.docx",
            suggested_section="introducao_geral",
            confidence=0.90,
            reason="Documento detectado como introdução geral.",
        ),
        MappingSuggestion(
            source_path="conclusao.docx",
            suggested_section="conclusao_geral",
            confidence=0.75,
            reason="Documento detectado como conclusão geral.",
        ),
    ]

    mapping = ThesisMapping(
        articles={
            1: ArticleMapping(
                source=DocumentRef(path=Path("artigo_1.docx")),
                order=1,
            )
        },
        introduction=DocumentRef(path=Path("intro.docx")),
        conclusion=DocumentRef(path=Path("conclusao.docx")),
    )

    return SuggestionResult(
        suggestions=suggestions,
        unmapped=[],
        mapping=mapping,
    )


class TestInteractiveModeInit:
    """Tests for InteractiveMode initialization."""

    def test_creates_with_default_console(self) -> None:
        """InteractiveMode should create a console if none provided."""
        mode = InteractiveMode()
        assert mode.console is not None

    def test_creates_with_custom_console(self, console: Console) -> None:
        """InteractiveMode should use provided console."""
        mode = InteractiveMode(console=console)
        assert mode.console is console


class TestConfirmDetectionSuggestions:
    """Tests for confirm_detection_suggestions method."""

    @patch("integratese.cli.interactive.Confirm.ask")
    @patch("integratese.cli.interactive.Prompt.ask")
    def test_accepts_all_suggestions(
        self,
        mock_prompt: MagicMock,
        mock_confirm: MagicMock,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
        sample_suggestion_result: SuggestionResult,
    ) -> None:
        """Should build mapping when all suggestions are accepted."""
        # User accepts all suggestions
        mock_confirm.return_value = True

        mapping = interactive.confirm_detection_suggestions(
            sample_structures, sample_suggestion_result
        )

        assert mapping.introduction is not None
        assert mapping.introduction.path == Path("intro.docx")
        assert 1 in mapping.articles
        assert mapping.articles[1].source.path == Path("artigo_1.docx")
        assert mapping.conclusion is not None
        assert mapping.conclusion.path == Path("conclusao.docx")

    @patch("integratese.cli.interactive.Confirm.ask")
    @patch("integratese.cli.interactive.Prompt.ask")
    def test_rejects_suggestion_prompts_choice(
        self,
        mock_prompt: MagicMock,
        mock_confirm: MagicMock,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
        sample_suggestion_result: SuggestionResult,
    ) -> None:
        """Should prompt for manual choice when suggestion is rejected."""
        # Reject first suggestion, accept rest
        mock_confirm.side_effect = [False, True, True]
        mock_prompt.return_value = "artigo_2"

        mapping = interactive.confirm_detection_suggestions(
            sample_structures, sample_suggestion_result
        )

        # First doc was manually mapped to artigo_2
        assert 2 in mapping.articles
        assert mapping.articles[2].source.path == Path("artigo_1.docx")
        # Second and third accepted as suggested
        assert mapping.introduction is not None
        assert mapping.conclusion is not None

    @patch("integratese.cli.interactive.Confirm.ask")
    @patch("integratese.cli.interactive.Prompt.ask")
    def test_skip_unmaps_document(
        self,
        mock_prompt: MagicMock,
        mock_confirm: MagicMock,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
        sample_suggestion_result: SuggestionResult,
    ) -> None:
        """Should not map document when user chooses 'pular'."""
        mock_confirm.side_effect = [False, True, True]
        mock_prompt.return_value = "pular"

        mapping = interactive.confirm_detection_suggestions(
            sample_structures, sample_suggestion_result
        )

        # First doc not mapped (skipped)
        assert 1 not in mapping.articles
        # Others are mapped
        assert mapping.introduction is not None
        assert mapping.conclusion is not None


class TestShowStructurePreview:
    """Tests for show_structure_preview method."""

    def test_preview_with_full_mapping(
        self,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
    ) -> None:
        """Should render preview without errors for a full mapping."""
        mapping = ThesisMapping(
            articles={
                1: ArticleMapping(
                    source=DocumentRef(path=Path("artigo_1.docx")),
                    order=1,
                )
            },
            introduction=DocumentRef(path=Path("intro.docx")),
            conclusion=DocumentRef(path=Path("conclusao.docx")),
        )

        # Should not raise
        interactive.show_structure_preview(mapping, sample_structures)

    def test_preview_with_empty_mapping(
        self,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
    ) -> None:
        """Should render preview even with empty mapping (unmapped sections)."""
        mapping = ThesisMapping()

        # Should not raise
        interactive.show_structure_preview(mapping, sample_structures)

    def test_preview_with_multiple_articles(
        self,
        interactive: InteractiveMode,
    ) -> None:
        """Should render preview with multiple articles."""
        structures = [
            DocumentStructure(
                sections=[],
                detected_type="article",
                confidence=0.8,
                source_path=f"art{i}.docx",
            )
            for i in range(1, 4)
        ]

        mapping = ThesisMapping(
            articles={
                i: ArticleMapping(
                    source=DocumentRef(path=Path(f"art{i}.docx")),
                    order=i,
                )
                for i in range(1, 4)
            }
        )

        # Should not raise
        interactive.show_structure_preview(mapping, structures)


class TestRunMapping:
    """Tests for the full run_mapping flow."""

    @patch("integratese.cli.interactive.Confirm.ask")
    @patch("integratese.cli.interactive.Prompt.ask")
    def test_full_mapping_flow(
        self,
        mock_prompt: MagicMock,
        mock_confirm: MagicMock,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
    ) -> None:
        """Should complete full mapping flow without errors."""
        # Accept all suggestions then don't adjust
        mock_confirm.side_effect = [True, True, True, False]
        mock_prompt.return_value = "pular"

        mapping = interactive.run_mapping(sample_structures)

        assert mapping is not None
        # At least some documents should be mapped
        has_mapping = (
            mapping.introduction is not None
            or mapping.conclusion is not None
            or len(mapping.articles) > 0
        )
        assert has_mapping

    @patch("integratese.cli.interactive.Confirm.ask")
    @patch("integratese.cli.interactive.Prompt.ask")
    def test_mapping_flow_with_adjustments(
        self,
        mock_prompt: MagicMock,
        mock_confirm: MagicMock,
        interactive: InteractiveMode,
        sample_structures: list[DocumentStructure],
    ) -> None:
        """Should allow adjustments after preview."""
        # Accept all suggestions, then adjust, then stop
        # Flow: 3 accepts, then "adjust?" = True, pick doc 1, pick artigo_3, "adjust?" = False
        mock_confirm.side_effect = [True, True, True, True, False]
        mock_prompt.side_effect = ["1", "artigo_3"]

        mapping = interactive.run_mapping(sample_structures)

        assert mapping is not None


class TestApplySection:
    """Tests for _apply_section method."""

    def test_apply_introducao(self, interactive: InteractiveMode) -> None:
        """Should map to introduction."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "introducao_geral", "intro.docx")
        assert mapping.introduction is not None
        assert mapping.introduction.path == Path("intro.docx")

    def test_apply_conclusao(self, interactive: InteractiveMode) -> None:
        """Should map to conclusion."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "conclusao_geral", "conc.docx")
        assert mapping.conclusion is not None
        assert mapping.conclusion.path == Path("conc.docx")

    def test_apply_agradecimentos(self, interactive: InteractiveMode) -> None:
        """Should map to acknowledgments."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "agradecimentos", "agr.docx")
        assert mapping.acknowledgments is not None
        assert mapping.acknowledgments.path == Path("agr.docx")

    def test_apply_resumo(self, interactive: InteractiveMode) -> None:
        """Should map to abstract_doc."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "resumo", "resumo.docx")
        assert mapping.abstract_doc is not None
        assert mapping.abstract_doc.path == Path("resumo.docx")

    def test_apply_abstract(self, interactive: InteractiveMode) -> None:
        """Should map abstract to abstract_doc."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "abstract", "abstract.docx")
        assert mapping.abstract_doc is not None
        assert mapping.abstract_doc.path == Path("abstract.docx")

    def test_apply_epigrafe(self, interactive: InteractiveMode) -> None:
        """Should map to epigraph."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "epigrafe", "epig.docx")
        assert mapping.epigraph is not None
        assert mapping.epigraph.path == Path("epig.docx")

    def test_apply_artigo(self, interactive: InteractiveMode) -> None:
        """Should map to article with correct number."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "artigo_2", "art2.docx")
        assert 2 in mapping.articles
        assert mapping.articles[2].source.path == Path("art2.docx")
        assert mapping.articles[2].order == 2

    def test_apply_invalid_artigo_number(self, interactive: InteractiveMode) -> None:
        """Should handle invalid article number gracefully."""
        mapping = ThesisMapping()
        interactive._apply_section(mapping, "artigo_xyz", "bad.docx")
        assert len(mapping.articles) == 0


class TestRemoveDocumentMapping:
    """Tests for _remove_document_mapping method."""

    def test_removes_introduction(self, interactive: InteractiveMode) -> None:
        """Should remove introduction mapping."""
        mapping = ThesisMapping(
            introduction=DocumentRef(path=Path("intro.docx"))
        )
        interactive._remove_document_mapping(mapping, "intro.docx")
        assert mapping.introduction is None

    def test_removes_article(self, interactive: InteractiveMode) -> None:
        """Should remove article mapping."""
        mapping = ThesisMapping(
            articles={
                1: ArticleMapping(
                    source=DocumentRef(path=Path("art1.docx")),
                    order=1,
                )
            }
        )
        interactive._remove_document_mapping(mapping, "art1.docx")
        assert 1 not in mapping.articles

    def test_does_not_remove_unmatched(self, interactive: InteractiveMode) -> None:
        """Should not affect mapping when path doesn't match."""
        mapping = ThesisMapping(
            introduction=DocumentRef(path=Path("intro.docx"))
        )
        interactive._remove_document_mapping(mapping, "other.docx")
        assert mapping.introduction is not None


class TestDocumentWithNoSuggestion:
    """Tests for documents without automatic suggestions."""

    @patch("integratese.cli.interactive.Confirm.ask")
    @patch("integratese.cli.interactive.Prompt.ask")
    def test_unknown_document_prompts_manual(
        self,
        mock_prompt: MagicMock,
        mock_confirm: MagicMock,
        interactive: InteractiveMode,
    ) -> None:
        """Should prompt manual mapping for unknown document type."""
        structures = [
            DocumentStructure(
                sections=[],
                detected_type="unknown",
                confidence=0.3,
                source_path="mystery.docx",
            )
        ]

        suggestion_result = SuggestionResult(
            suggestions=[],
            unmapped=["mystery.docx"],
            mapping=ThesisMapping(),
        )

        mock_prompt.return_value = "artigo_1"

        mapping = interactive.confirm_detection_suggestions(
            structures, suggestion_result
        )

        assert 1 in mapping.articles
        assert mapping.articles[1].source.path == Path("mystery.docx")
