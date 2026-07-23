"""Testes unitários para o StyleEngine.

Testa aplicação de estilos de texto corporal FUCAPE e detecção/correção
de estilos conflitantes usando documentos .docx criados programaticamente.
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from integratese.models.config import TemplateConfig
from integratese.styles.engine import StyleChange, StyleEngine


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def engine() -> StyleEngine:
    """StyleEngine com configuração padrão FUCAPE."""
    return StyleEngine()


@pytest.fixture
def custom_engine() -> StyleEngine:
    """StyleEngine com configuração customizada para testes."""
    config = TemplateConfig(
        body_font="Times New Roman",
        body_size=14.0,
        body_line_spacing=1.5,
        body_paragraph_indent=2.0,
        body_spacing_before=12.0,
        body_spacing_after=12.0,
        body_alignment="left",
    )
    return StyleEngine(config)


def _create_paragraph(
    text: str = "Texto de exemplo para teste.",
    font_name: str = "Calibri",
    font_size_pt: float = 11.0,
    alignment: int = WD_ALIGN_PARAGRAPH.LEFT,
    space_before_pt: float = 0.0,
    space_after_pt: float = 0.0,
    line_spacing: float = 1.0,
    first_line_indent_cm: float | None = None,
):
    """Cria um parágrafo python-docx com formatação específica para teste."""
    doc = Document()
    paragraph = doc.add_paragraph(text)

    # Configurar formatação do parágrafo
    pf = paragraph.paragraph_format
    pf.alignment = alignment
    pf.space_before = Pt(space_before_pt)
    pf.space_after = Pt(space_after_pt)
    pf.line_spacing = line_spacing
    if first_line_indent_cm is not None:
        pf.first_line_indent = Cm(first_line_indent_cm)

    # Configurar formatação dos runs
    for run in paragraph.runs:
        run.font.name = font_name
        run.font.size = Pt(font_size_pt)

    return paragraph


def _create_doc_with_paragraphs(
    paragraphs_data: list[dict],
) -> list:
    """Cria múltiplos parágrafos em um único documento para testes de correct_conflicting_styles."""
    doc = Document()
    result = []

    for data in paragraphs_data:
        text = data.get("text", "Parágrafo de teste.")
        p = doc.add_paragraph(text)

        pf = p.paragraph_format
        pf.alignment = data.get("alignment", WD_ALIGN_PARAGRAPH.LEFT)
        pf.space_before = Pt(data.get("space_before_pt", 0.0))
        pf.space_after = Pt(data.get("space_after_pt", 0.0))
        pf.line_spacing = data.get("line_spacing", 1.0)
        if data.get("first_line_indent_cm") is not None:
            pf.first_line_indent = Cm(data["first_line_indent_cm"])

        for run in p.runs:
            run.font.name = data.get("font_name", "Calibri")
            run.font.size = Pt(data.get("font_size_pt", 11.0))

        result.append(p)

    return result


# ---------------------------------------------------------------------------
# Testes: StyleChange dataclass
# ---------------------------------------------------------------------------


class TestStyleChange:
    """Testes para a dataclass StyleChange."""

    def test_str_representation_paragraph_level(self):
        change = StyleChange(
            paragraph_index=0,
            paragraph_text="Texto exemplo para verificação",
            property_name="alignment",
            original_value="left",
            new_value="justify",
        )
        result = str(change)
        assert "par[0]" in result
        assert "alignment" in result
        assert "'left'" in result
        assert "'justify'" in result

    def test_str_representation_run_level(self):
        change = StyleChange(
            paragraph_index=2,
            paragraph_text="Outro texto",
            property_name="font_name",
            original_value="Times New Roman",
            new_value="Arial",
            run_index=1,
        )
        result = str(change)
        assert "par[2].run[1]" in result
        assert "font_name" in result
        assert "'Times New Roman'" in result
        assert "'Arial'" in result

    def test_text_truncation_in_str(self):
        long_text = "A" * 100
        change = StyleChange(
            paragraph_index=0,
            paragraph_text=long_text,
            property_name="font_size",
            original_value="11pt",
            new_value="12pt",
        )
        result = str(change)
        # Texto deve ser truncado em 50 caracteres
        assert "A" * 50 in result
        assert "A" * 51 not in result


# ---------------------------------------------------------------------------
# Testes: apply_body_text
# ---------------------------------------------------------------------------


class TestApplyBodyText:
    """Testes para StyleEngine.apply_body_text."""

    def test_applies_arial_font(self, engine: StyleEngine):
        paragraph = _create_paragraph(font_name="Times New Roman")
        changes = engine.apply_body_text(paragraph)

        for run in paragraph.runs:
            assert run.font.name == "Arial"
        font_changes = [c for c in changes if c.property_name == "font_name"]
        assert len(font_changes) > 0
        assert font_changes[0].original_value == "Times New Roman"
        assert font_changes[0].new_value == "Arial"

    def test_applies_12pt_size(self, engine: StyleEngine):
        paragraph = _create_paragraph(font_size_pt=10.0)
        changes = engine.apply_body_text(paragraph)

        for run in paragraph.runs:
            assert run.font.size == Pt(12)
        size_changes = [c for c in changes if c.property_name == "font_size"]
        assert len(size_changes) > 0
        assert size_changes[0].original_value == "10.0pt"
        assert size_changes[0].new_value == "12.0pt"

    def test_applies_justify_alignment(self, engine: StyleEngine):
        paragraph = _create_paragraph(alignment=WD_ALIGN_PARAGRAPH.CENTER)
        changes = engine.apply_body_text(paragraph)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY
        align_changes = [c for c in changes if c.property_name == "alignment"]
        assert len(align_changes) == 1
        assert align_changes[0].original_value == "center"
        assert align_changes[0].new_value == "justify"

    def test_applies_double_line_spacing(self, engine: StyleEngine):
        paragraph = _create_paragraph(line_spacing=1.0)
        changes = engine.apply_body_text(paragraph)

        assert paragraph.paragraph_format.line_spacing == 2.0
        spacing_changes = [c for c in changes if c.property_name == "line_spacing"]
        assert len(spacing_changes) == 1

    def test_applies_first_line_indent(self, engine: StyleEngine):
        paragraph = _create_paragraph(first_line_indent_cm=None)
        changes = engine.apply_body_text(paragraph)

        # Tolerância para arredondamento EMU (Cm(1.25) ≈ 450000 EMU)
        assert abs(int(paragraph.paragraph_format.first_line_indent) - int(Cm(1.25))) <= 1000
        indent_changes = [c for c in changes if c.property_name == "first_line_indent"]
        assert len(indent_changes) == 1
        assert indent_changes[0].new_value == "1.25cm"

    def test_applies_spacing_before_6pt(self, engine: StyleEngine):
        paragraph = _create_paragraph(space_before_pt=0.0)
        changes = engine.apply_body_text(paragraph)

        assert paragraph.paragraph_format.space_before == Pt(6)
        before_changes = [c for c in changes if c.property_name == "spacing_before"]
        assert len(before_changes) == 1
        assert before_changes[0].new_value == "6.0pt"

    def test_applies_spacing_after_6pt(self, engine: StyleEngine):
        paragraph = _create_paragraph(space_after_pt=0.0)
        changes = engine.apply_body_text(paragraph)

        assert paragraph.paragraph_format.space_after == Pt(6)
        after_changes = [c for c in changes if c.property_name == "spacing_after"]
        assert len(after_changes) == 1
        assert after_changes[0].new_value == "6.0pt"

    def test_no_changes_when_already_correct(self, engine: StyleEngine):
        paragraph = _create_paragraph(
            font_name="Arial",
            font_size_pt=12.0,
            alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
            space_before_pt=6.0,
            space_after_pt=6.0,
            line_spacing=2.0,
            first_line_indent_cm=1.25,
        )
        changes = engine.apply_body_text(paragraph)

        assert len(changes) == 0

    def test_all_properties_applied_at_once(self, engine: StyleEngine):
        # Parágrafo com tudo errado
        paragraph = _create_paragraph(
            font_name="Calibri",
            font_size_pt=11.0,
            alignment=WD_ALIGN_PARAGRAPH.LEFT,
            space_before_pt=0.0,
            space_after_pt=0.0,
            line_spacing=1.15,
            first_line_indent_cm=0.0,
        )
        changes = engine.apply_body_text(paragraph)

        # Verificar que todas as propriedades foram corrigidas
        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY
        assert paragraph.paragraph_format.space_before == Pt(6)
        assert paragraph.paragraph_format.space_after == Pt(6)
        assert paragraph.paragraph_format.line_spacing == 2.0
        assert abs(int(paragraph.paragraph_format.first_line_indent) - int(Cm(1.25))) <= 1000
        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)

        # Deve haver múltiplas changes registradas
        assert len(changes) >= 5  # alignment, before, after, line_spacing, indent, font, size

    def test_multiple_runs_formatted(self, engine: StyleEngine):
        """Verifica que todos os runs de um parágrafo são formatados."""
        doc = Document()
        paragraph = doc.add_paragraph()
        run1 = paragraph.add_run("Primeiro trecho ")
        run1.font.name = "Times New Roman"
        run1.font.size = Pt(10)
        run2 = paragraph.add_run("segundo trecho")
        run2.font.name = "Calibri"
        run2.font.size = Pt(14)

        changes = engine.apply_body_text(paragraph)

        assert run1.font.name == "Arial"
        assert run1.font.size == Pt(12)
        assert run2.font.name == "Arial"
        assert run2.font.size == Pt(12)

        font_changes = [c for c in changes if c.property_name == "font_name"]
        assert len(font_changes) == 2
        assert font_changes[0].run_index == 0
        assert font_changes[1].run_index == 1

    def test_paragraph_index_recorded(self, engine: StyleEngine):
        paragraph = _create_paragraph(font_name="Calibri")
        changes = engine.apply_body_text(paragraph, paragraph_index=5)

        for change in changes:
            assert change.paragraph_index == 5

    def test_paragraph_text_preview_recorded(self, engine: StyleEngine):
        text = "Este é o texto do parágrafo que deve aparecer na change."
        paragraph = _create_paragraph(text=text, font_name="Calibri")
        changes = engine.apply_body_text(paragraph)

        for change in changes:
            assert change.paragraph_text == text

    def test_preserves_text_content(self, engine: StyleEngine):
        text = "O conteúdo do texto não deve ser alterado pela formatação."
        paragraph = _create_paragraph(text=text, font_name="Calibri")
        engine.apply_body_text(paragraph)

        assert paragraph.text == text

    def test_custom_template_values(self, custom_engine: StyleEngine):
        paragraph = _create_paragraph(
            font_name="Arial",
            font_size_pt=12.0,
            alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
        )
        changes = custom_engine.apply_body_text(paragraph)

        # Custom engine quer Times New Roman 14pt, alinhado à esquerda
        for run in paragraph.runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(14)
        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT
        assert paragraph.paragraph_format.line_spacing == 1.5

        assert len(changes) > 0


# ---------------------------------------------------------------------------
# Testes: correct_conflicting_styles
# ---------------------------------------------------------------------------


class TestCorrectConflictingStyles:
    """Testes para StyleEngine.correct_conflicting_styles."""

    def test_corrects_multiple_paragraphs(self, engine: StyleEngine):
        paragraphs = _create_doc_with_paragraphs([
            {"text": "Primeiro parágrafo.", "font_name": "Times New Roman", "font_size_pt": 11.0},
            {"text": "Segundo parágrafo.", "font_name": "Calibri", "font_size_pt": 14.0},
            {"text": "Terceiro parágrafo.", "font_name": "Courier New", "font_size_pt": 10.0},
        ])

        changes = engine.correct_conflicting_styles(paragraphs)

        # Todos devem estar com Arial 12
        for p in paragraphs:
            for run in p.runs:
                assert run.font.name == "Arial"
                assert run.font.size == Pt(12)

        # Deve haver changes para todas as fontes/tamanhos incorretos
        font_changes = [c for c in changes if c.property_name == "font_name"]
        assert len(font_changes) == 3

    def test_returns_empty_when_all_correct(self, engine: StyleEngine):
        paragraphs = _create_doc_with_paragraphs([
            {
                "text": "Parágrafo correto.",
                "font_name": "Arial",
                "font_size_pt": 12.0,
                "alignment": WD_ALIGN_PARAGRAPH.JUSTIFY,
                "space_before_pt": 6.0,
                "space_after_pt": 6.0,
                "line_spacing": 2.0,
                "first_line_indent_cm": 1.25,
            },
        ])

        changes = engine.correct_conflicting_styles(paragraphs)

        assert len(changes) == 0

    def test_corrects_mixed_spacing(self, engine: StyleEngine):
        paragraphs = _create_doc_with_paragraphs([
            {"text": "Espaçamento simples.", "line_spacing": 1.0, "font_name": "Arial", "font_size_pt": 12.0},
            {"text": "Espaçamento 1.5.", "line_spacing": 1.5, "font_name": "Arial", "font_size_pt": 12.0},
        ])

        changes = engine.correct_conflicting_styles(paragraphs)

        for p in paragraphs:
            assert p.paragraph_format.line_spacing == 2.0

        spacing_changes = [c for c in changes if c.property_name == "line_spacing"]
        assert len(spacing_changes) == 2

    def test_paragraph_indices_sequential(self, engine: StyleEngine):
        paragraphs = _create_doc_with_paragraphs([
            {"text": "A", "font_name": "Calibri"},
            {"text": "B", "font_name": "Calibri"},
            {"text": "C", "font_name": "Calibri"},
        ])

        changes = engine.correct_conflicting_styles(paragraphs)

        indices = sorted(set(c.paragraph_index for c in changes))
        assert indices == [0, 1, 2]

    def test_changes_accumulated_in_engine(self, engine: StyleEngine):
        """Verifica que changes são acumuladas no engine para log."""
        paragraphs = _create_doc_with_paragraphs([
            {"text": "Par 1.", "font_name": "Calibri"},
        ])

        engine.correct_conflicting_styles(paragraphs)
        assert len(engine.changes) > 0

    def test_clear_changes(self, engine: StyleEngine):
        """Verifica que clear_changes limpa o registro."""
        paragraphs = _create_doc_with_paragraphs([
            {"text": "Par 1.", "font_name": "Calibri"},
        ])

        engine.correct_conflicting_styles(paragraphs)
        assert len(engine.changes) > 0

        engine.clear_changes()
        assert len(engine.changes) == 0

    def test_empty_paragraph_list(self, engine: StyleEngine):
        changes = engine.correct_conflicting_styles([])
        assert changes == []

    def test_detects_font_conflicts_from_multiple_sources(self, engine: StyleEngine):
        """Simula documentos fonte com fontes diferentes sendo corrigidos."""
        paragraphs = _create_doc_with_paragraphs([
            # Documento fonte 1: Times New Roman
            {"text": "Do artigo 1.", "font_name": "Times New Roman", "font_size_pt": 12.0},
            # Documento fonte 2: Calibri
            {"text": "Do artigo 2.", "font_name": "Calibri", "font_size_pt": 11.0},
            # Documento fonte 3: Arial mas tamanho errado
            {"text": "Do artigo 3.", "font_name": "Arial", "font_size_pt": 10.0},
        ])

        changes = engine.correct_conflicting_styles(paragraphs)

        # Verificar que todas as fontes estão corretas
        for p in paragraphs:
            for run in p.runs:
                assert run.font.name == "Arial"
                assert run.font.size == Pt(12)

        # Verificar original_values registrados
        font_changes = [c for c in changes if c.property_name == "font_name"]
        original_fonts = {c.original_value for c in font_changes}
        assert "Times New Roman" in original_fonts
        assert "Calibri" in original_fonts

    def test_preserves_text_content_in_all_paragraphs(self, engine: StyleEngine):
        texts = ["Primeiro texto.", "Segundo texto.", "Terceiro texto."]
        paragraphs = _create_doc_with_paragraphs([
            {"text": t, "font_name": "Calibri"} for t in texts
        ])

        engine.correct_conflicting_styles(paragraphs)

        for p, expected_text in zip(paragraphs, texts):
            assert p.text == expected_text
