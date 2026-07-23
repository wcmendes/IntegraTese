"""Testes unitários para o gerador de páginas de capa e pré-textuais.

Valida a geração de:
- Capa (cover page)
- Folha de rosto (title page)
- Folha de aprovação (approval page)
- Dedicatória (dedication)
- Epígrafe (epigraph)

Requirements: 2.2, 2.3, 23.1, 23.2, 23.3
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from integratese.assembler.cover_generator import (
    generate_cover_page,
    generate_title_page,
    generate_approval_page,
    generate_dedication,
    generate_epigraph,
    _add_empty_paragraphs,
    _add_centered_bold_paragraph,
)
from integratese.config import (
    BODY_FONT,
    BODY_FONT_SIZE_PT,
    DEDICATORIA_LEFT_INDENT_CM,
    DEDICATORIA_TOP_MARGIN_CM,
    EPIGRAFE_LEFT_INDENT_CM,
    MARGIN_TOP_CM,
)
from integratese.models.metadata import BancaMember, Metadata


# Tolerância para comparações de EMU (rounding de twips internos do python-docx)
EMU_TOLERANCE = 500  # ~0.0005mm de tolerância


def _approx_emu(value, expected_cm: float) -> bool:
    """Verifica se um valor EMU está dentro da tolerância de Cm(expected_cm)."""
    expected = Cm(expected_cm)
    return abs(value - expected) < EMU_TOLERANCE


@pytest.fixture
def sample_metadata_obj() -> Metadata:
    """Fixture com metadados válidos para testes."""
    return Metadata(
        autor="João da Silva",
        titulo="Uma Tese de Exemplo",
        orientador="Prof. Dr. Maria Souza",
        programa="Doutorado em Ciências Contábeis e Administração",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(
                nome="Prof. Dr. Carlos Pereira",
                titulacao="Doutor",
                instituicao="FUCAPE Business School",
            ),
            BancaMember(
                nome="Prof. Dr. Ana Lima",
                titulacao="Doutora",
                instituicao="USP",
            ),
            BancaMember(
                nome="Prof. Dr. Pedro Santos",
                titulacao="Doutor",
                instituicao="FGV",
            ),
        ],
        resumo="Este é o resumo geral da tese.",
        palavras_chave=["contabilidade", "governança"],
        abstract="This is the general abstract.",
        keywords=["accounting", "governance"],
    )


@pytest.fixture
def metadata_with_subtitle(sample_metadata_obj: Metadata) -> Metadata:
    """Fixture com subtítulo para testes de subtítulo."""
    sample_metadata_obj.subtitulo = "um estudo empírico"
    return sample_metadata_obj


@pytest.fixture
def empty_doc() -> Document:
    """Fixture com documento vazio."""
    return Document()


# ---------------------------------------------------------------------------
# Tests: Helper functions
# ---------------------------------------------------------------------------
class TestHelperFunctions:
    def test_add_empty_paragraphs(self, empty_doc: Document):
        _add_empty_paragraphs(empty_doc, 5)
        # O documento já vem com um parágrafo padrão do python-docx
        # Os novos 5 parágrafos são adicionados depois
        paragraphs = empty_doc.paragraphs
        # Verificar que temos pelo menos 5 parágrafos vazios adicionados
        empty_paras = [p for p in paragraphs if p.text == ""]
        assert len(empty_paras) >= 5

    def test_add_empty_paragraphs_zero(self, empty_doc: Document):
        initial_count = len(empty_doc.paragraphs)
        _add_empty_paragraphs(empty_doc, 0)
        assert len(empty_doc.paragraphs) == initial_count

    def test_add_centered_bold_paragraph(self, empty_doc: Document):
        _add_centered_bold_paragraph(empty_doc, "teste de texto")
        # Encontrar o parágrafo adicionado (último)
        p = empty_doc.paragraphs[-1]
        assert p.text == "TESTE DE TEXTO"
        assert p.alignment == WD_ALIGN_PARAGRAPH.CENTER
        assert p.runs[0].bold is True
        assert p.runs[0].font.name == BODY_FONT
        assert p.runs[0].font.size == Pt(BODY_FONT_SIZE_PT)

    def test_add_centered_bold_paragraph_no_uppercase(self, empty_doc: Document):
        _add_centered_bold_paragraph(empty_doc, "Texto Misto", uppercase=False)
        p = empty_doc.paragraphs[-1]
        assert p.text == "Texto Misto"


# ---------------------------------------------------------------------------
# Tests: Cover page (Capa)
# ---------------------------------------------------------------------------
class TestGenerateCoverPage:
    def test_cover_page_contains_institution(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "FUCAPE BUSINESS SCHOOL" in texts

    def test_cover_page_contains_author_uppercase(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "JOÃO DA SILVA" in texts

    def test_cover_page_contains_title_uppercase(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "UMA TESE DE EXEMPLO" in texts

    def test_cover_page_contains_city_uppercase(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "VITÓRIA" in texts

    def test_cover_page_contains_year(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "2025" in texts

    def test_cover_page_institution_is_first_content(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        # Pular o parágrafo padrão vazio do documento
        content_paras = [p for p in empty_doc.paragraphs if p.text.strip()]
        assert content_paras[0].text == "FUCAPE BUSINESS SCHOOL"

    def test_cover_page_has_4_spaces_between_institution_and_author(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        paragraphs = empty_doc.paragraphs
        # Encontrar índice da instituição e do autor
        inst_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "FUCAPE BUSINESS SCHOOL"
        )
        author_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "JOÃO DA SILVA"
        )
        # Entre instituição e autor devem haver 4 parágrafos vazios
        assert author_idx - inst_idx == 5  # 4 vazios + o próprio autor

    def test_cover_page_has_11_spaces_between_author_and_title(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        paragraphs = empty_doc.paragraphs
        author_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "JOÃO DA SILVA"
        )
        title_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "UMA TESE DE EXEMPLO"
        )
        assert title_idx - author_idx == 12  # 11 vazios + título

    def test_cover_page_has_21_spaces_between_title_and_city(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        paragraphs = empty_doc.paragraphs
        title_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "UMA TESE DE EXEMPLO"
        )
        city_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "VITÓRIA"
        )
        assert city_idx - title_idx == 22  # 21 vazios + cidade

    def test_cover_page_with_subtitle(
        self, empty_doc: Document, metadata_with_subtitle: Metadata
    ):
        generate_cover_page(empty_doc, metadata_with_subtitle)
        texts = [p.text for p in empty_doc.paragraphs]
        # Subtítulo deve estar em minúsculas (não uppercase)
        assert "um estudo empírico" in texts
        # Título deve estar em maiúsculas
        assert "UMA TESE DE EXEMPLO" in texts

    def test_cover_page_with_subtitle_spacing(
        self, empty_doc: Document, metadata_with_subtitle: Metadata
    ):
        """Com subtítulo, os 21 espaços contam a partir do título (não do subtítulo)."""
        generate_cover_page(empty_doc, metadata_with_subtitle)
        paragraphs = empty_doc.paragraphs
        # Encontrar subtítulo
        subtitle_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "um estudo empírico"
        )
        city_idx = next(
            i for i, p in enumerate(paragraphs)
            if p.text == "VITÓRIA"
        )
        # Os 21 espaços devem vir após o subtítulo
        assert city_idx - subtitle_idx == 22  # 21 vazios + cidade

    def test_cover_page_all_content_centered(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        content_paras = [
            p for p in empty_doc.paragraphs if p.text.strip()
        ]
        for p in content_paras:
            assert p.alignment == WD_ALIGN_PARAGRAPH.CENTER

    def test_cover_page_all_content_bold(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        content_paras = [
            p for p in empty_doc.paragraphs if p.text.strip()
        ]
        for p in content_paras:
            for run in p.runs:
                assert run.bold is True

    def test_cover_page_all_content_arial_12(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_cover_page(empty_doc, sample_metadata_obj)
        content_paras = [
            p for p in empty_doc.paragraphs if p.text.strip()
        ]
        for p in content_paras:
            for run in p.runs:
                assert run.font.name == "Arial"
                assert run.font.size == Pt(12)


# ---------------------------------------------------------------------------
# Tests: Title page (Folha de rosto)
# ---------------------------------------------------------------------------
class TestGenerateTitlePage:
    def test_title_page_contains_author(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_title_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "JOÃO DA SILVA" in texts

    def test_title_page_contains_title(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_title_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "UMA TESE DE EXEMPLO" in texts

    def test_title_page_contains_advisor_info(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_title_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        advisor_para = [t for t in texts if "Orientador" in t]
        assert len(advisor_para) == 1
        assert "Prof. Dr. Maria Souza" in advisor_para[0]

    def test_title_page_contains_work_nature(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_title_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        nature_paras = [
            t for t in texts
            if "Tese apresentada" in t
        ]
        assert len(nature_paras) == 1
        assert "Doutorado em Ciências Contábeis e Administração" in nature_paras[0]

    def test_title_page_work_nature_indented(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_title_page(empty_doc, sample_metadata_obj)
        nature_para = next(
            p for p in empty_doc.paragraphs
            if "Tese apresentada" in p.text
        )
        assert _approx_emu(nature_para.paragraph_format.left_indent, 8)

    def test_title_page_contains_city_and_year(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_title_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "VITÓRIA" in texts
        assert "2025" in texts

    def test_title_page_with_subtitle(
        self, empty_doc: Document, metadata_with_subtitle: Metadata
    ):
        generate_title_page(empty_doc, metadata_with_subtitle)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "um estudo empírico" in texts


# ---------------------------------------------------------------------------
# Tests: Approval page (Folha de aprovação)
# ---------------------------------------------------------------------------
class TestGenerateApprovalPage:
    def test_approval_page_contains_author(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_approval_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "JOÃO DA SILVA" in texts

    def test_approval_page_contains_title(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_approval_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "UMA TESE DE EXEMPLO" in texts

    def test_approval_page_contains_work_nature(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_approval_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        nature_paras = [t for t in texts if "Tese apresentada" in t]
        assert len(nature_paras) == 1

    def test_approval_page_contains_date_placeholder(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_approval_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        date_paras = [t for t in texts if "Aprovada em" in t]
        assert len(date_paras) == 1

    def test_approval_page_contains_all_banca_members(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_approval_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert any("Prof. Dr. Carlos Pereira" in t for t in texts)
        assert any("Prof. Dr. Ana Lima" in t for t in texts)
        assert any("Prof. Dr. Pedro Santos" in t for t in texts)

    def test_approval_page_contains_banca_institutions(
        self, empty_doc: Document, sample_metadata_obj: Metadata
    ):
        generate_approval_page(empty_doc, sample_metadata_obj)
        texts = [p.text for p in empty_doc.paragraphs]
        assert any("FUCAPE Business School" in t for t in texts)
        assert any("USP" in t for t in texts)
        assert any("FGV" in t for t in texts)

    def test_approval_page_with_subtitle(
        self, empty_doc: Document, metadata_with_subtitle: Metadata
    ):
        generate_approval_page(empty_doc, metadata_with_subtitle)
        texts = [p.text for p in empty_doc.paragraphs]
        assert "um estudo empírico" in texts


# ---------------------------------------------------------------------------
# Tests: Dedication (Dedicatória)
# ---------------------------------------------------------------------------
class TestGenerateDedication:
    def test_dedication_contains_text(self, empty_doc: Document):
        generate_dedication(empty_doc, "Dedico este trabalho aos meus pais.")
        texts = [p.text for p in empty_doc.paragraphs]
        assert any("Dedico este trabalho aos meus pais." in t for t in texts)

    def test_dedication_no_title(self, empty_doc: Document):
        generate_dedication(empty_doc, "Dedicatória texto.")
        texts = [p.text for p in empty_doc.paragraphs]
        # Não deve haver um parágrafo com "DEDICATÓRIA" como título
        assert "DEDICATÓRIA" not in texts

    def test_dedication_left_indent_10cm(self, empty_doc: Document):
        generate_dedication(empty_doc, "Texto dedicatória.")
        dedic_para = next(
            p for p in empty_doc.paragraphs
            if "Texto dedicatória." in p.text
        )
        assert _approx_emu(
            dedic_para.paragraph_format.left_indent,
            DEDICATORIA_LEFT_INDENT_CM,
        )

    def test_dedication_space_before_15cm_from_top(self, empty_doc: Document):
        generate_dedication(empty_doc, "Texto.")
        dedic_para = next(
            p for p in empty_doc.paragraphs if "Texto." in p.text
        )
        # space_before = 15cm - 3cm (margem superior) = 12cm
        expected_cm = DEDICATORIA_TOP_MARGIN_CM - MARGIN_TOP_CM
        assert _approx_emu(
            dedic_para.paragraph_format.space_before, expected_cm
        )

    def test_dedication_line_spacing_1_5(self, empty_doc: Document):
        generate_dedication(empty_doc, "Texto de teste.")
        dedic_para = next(
            p for p in empty_doc.paragraphs
            if "Texto de teste." in p.text
        )
        assert dedic_para.paragraph_format.line_spacing == 1.5

    def test_dedication_font_arial_12(self, empty_doc: Document):
        generate_dedication(empty_doc, "Dedicatória texto.")
        dedic_para = next(
            p for p in empty_doc.paragraphs
            if "Dedicatória texto." in p.text
        )
        for run in dedic_para.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)


# ---------------------------------------------------------------------------
# Tests: Epigraph (Epígrafe)
# ---------------------------------------------------------------------------
class TestGenerateEpigraph:
    def test_epigraph_contains_quoted_text(self, empty_doc: Document):
        generate_epigraph(empty_doc, "A educação é a arma mais poderosa.", "Nelson Mandela")
        texts = [p.text for p in empty_doc.paragraphs]
        assert any('"A educação é a arma mais poderosa."' in t for t in texts)

    def test_epigraph_contains_authorship(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto qualquer.", "Autor, 2020")
        texts = [p.text for p in empty_doc.paragraphs]
        assert any("(Autor, 2020)" in t for t in texts)

    def test_epigraph_no_title(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto.", "Autor")
        texts = [p.text for p in empty_doc.paragraphs]
        assert "EPÍGRAFE" not in texts

    def test_epigraph_left_indent_7cm(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto da epígrafe.", "Autor")
        epigraph_para = next(
            p for p in empty_doc.paragraphs
            if "Texto da epígrafe." in p.text
        )
        assert _approx_emu(
            epigraph_para.paragraph_format.left_indent,
            EPIGRAFE_LEFT_INDENT_CM,
        )

    def test_epigraph_authorship_indent_7cm(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto.", "Mandela, 2010")
        auth_para = next(
            p for p in empty_doc.paragraphs
            if "(Mandela, 2010)" in p.text
        )
        assert _approx_emu(
            auth_para.paragraph_format.left_indent,
            EPIGRAFE_LEFT_INDENT_CM,
        )

    def test_epigraph_line_spacing_1_5(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto de teste.", "Autor")
        epigraph_para = next(
            p for p in empty_doc.paragraphs
            if "Texto de teste." in p.text
        )
        assert epigraph_para.paragraph_format.line_spacing == 1.5

    def test_epigraph_font_arial_12(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto.", "Autor")
        epigraph_para = next(
            p for p in empty_doc.paragraphs
            if '"Texto."' in p.text
        )
        for run in epigraph_para.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)

    def test_epigraph_has_space_before(self, empty_doc: Document):
        generate_epigraph(empty_doc, "Texto.", "Autor")
        epigraph_para = next(
            p for p in empty_doc.paragraphs
            if '"Texto."' in p.text
        )
        # Deve ter space_before significativo para posicionar perto do rodapé
        assert epigraph_para.paragraph_format.space_before is not None
        assert epigraph_para.paragraph_format.space_before > Cm(10)
