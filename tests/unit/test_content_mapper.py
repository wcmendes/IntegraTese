"""Testes unitários para o ContentMapper e SuggestionEngine.

Testa os três modos de mapeamento (interativo, batch, sugestão) e
o motor de sugestões automáticas baseado em detecção de estrutura.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from integratese.detector.style_detector import DocumentStructure
from integratese.mapper.content_mapper import ContentMapper, SECTION_LABELS, VALID_SECTIONS
from integratese.mapper.suggestions import (
    MappingSuggestion,
    SuggestionEngine,
    SuggestionResult,
    VALID_SECTIONS as SUGGESTION_VALID_SECTIONS,
)
from integratese.models.document import Section
from integratese.models.mapping import ThesisMapping
from integratese.models.metadata import BancaMember, Metadata


# --- Fixtures ---


@pytest.fixture
def mapper() -> ContentMapper:
    """Instância padrão do ContentMapper."""
    return ContentMapper()


@pytest.fixture
def suggestion_engine() -> SuggestionEngine:
    """Instância padrão do SuggestionEngine."""
    return SuggestionEngine()


@pytest.fixture
def sample_metadata() -> Metadata:
    """Metadata de exemplo com campo mapeamento."""
    return Metadata(
        autor="João Silva",
        titulo="Tese de Exemplo",
        orientador="Prof. Dr. Maria",
        programa="Doutorado em Administração",
        unidade="FUCAPE",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="Prof. A", titulacao="Dr.", instituicao="UFES"),
            BancaMember(nome="Prof. B", titulacao="Dr.", instituicao="USP"),
        ],
        resumo="Resumo da tese.",
        palavras_chave=["teste", "exemplo"],
        abstract="Thesis abstract.",
        keywords=["test", "example"],
        mapeamento={
            "artigo_1": "artigo1.docx",
            "artigo_2": "artigo2.docx",
            "introducao_geral": "intro.docx",
            "conclusao_geral": "conclusao.docx",
        },
    )


def _make_structure(
    detected_type: str = "unknown",
    confidence: float = 0.7,
    source_path: str = "test.docx",
    sections: list[Section] | None = None,
) -> DocumentStructure:
    """Cria uma DocumentStructure para testes."""
    return DocumentStructure(
        sections=sections or [],
        detected_type=detected_type,
        confidence=confidence,
        source_path=source_path,
    )


# --- Testes do SuggestionEngine ---


class TestSuggestionEngine:
    """Testes para o motor de sugestões automáticas."""

    def test_suggest_article(self, suggestion_engine: SuggestionEngine) -> None:
        """Documento detectado como article é sugerido como artigo_1."""
        structures = [_make_structure("article", 0.85, "artigo.docx")]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 1
        assert result.suggestions[0].suggested_section == "artigo_1"
        assert result.suggestions[0].confidence == 0.85
        assert result.unmapped == []

    def test_suggest_multiple_articles(self, suggestion_engine: SuggestionEngine) -> None:
        """Múltiplos artigos são numerados sequencialmente."""
        structures = [
            _make_structure("article", 0.9, "art1.docx"),
            _make_structure("article", 0.8, "art2.docx"),
            _make_structure("article", 0.7, "art3.docx"),
        ]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 3
        assert result.suggestions[0].suggested_section == "artigo_1"
        assert result.suggestions[1].suggested_section == "artigo_2"
        assert result.suggestions[2].suggested_section == "artigo_3"

    def test_suggest_introduction(self, suggestion_engine: SuggestionEngine) -> None:
        """Documento detectado como introduction é sugerido como introducao_geral."""
        structures = [_make_structure("introduction", 0.8, "intro.docx")]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 1
        assert result.suggestions[0].suggested_section == "introducao_geral"

    def test_suggest_conclusion(self, suggestion_engine: SuggestionEngine) -> None:
        """Documento detectado como conclusion é sugerido como conclusao_geral."""
        structures = [_make_structure("conclusion", 0.75, "conclusao.docx")]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 1
        assert result.suggestions[0].suggested_section == "conclusao_geral"

    def test_unknown_without_sections_is_unmapped(
        self, suggestion_engine: SuggestionEngine
    ) -> None:
        """Documento unknown sem seções vai para unmapped."""
        structures = [_make_structure("unknown", 0.3, "misc.docx")]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 0
        assert "misc.docx" in result.unmapped

    def test_unknown_with_resumo_section(self, suggestion_engine: SuggestionEngine) -> None:
        """Documento unknown com seção 'Resumo' é sugerido como resumo."""
        sections = [
            Section(
                title="Resumo",
                level=1,
                paragraphs=[],
                subsections=[],
                start_index=0,
                end_index=10,
            )
        ]
        structures = [_make_structure("unknown", 0.6, "resumo.docx", sections)]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 1
        assert result.suggestions[0].suggested_section == "resumo"

    def test_unknown_with_abstract_section(self, suggestion_engine: SuggestionEngine) -> None:
        """Documento unknown com seção 'Abstract' é sugerido como abstract."""
        sections = [
            Section(
                title="Abstract",
                level=1,
                paragraphs=[],
                subsections=[],
                start_index=0,
                end_index=10,
            )
        ]
        structures = [_make_structure("unknown", 0.6, "abstract.docx", sections)]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 1
        assert result.suggestions[0].suggested_section == "abstract"

    def test_unknown_with_agradecimentos_section(
        self, suggestion_engine: SuggestionEngine
    ) -> None:
        """Documento unknown com seção 'Agradecimentos' é sugerido como agradecimentos."""
        sections = [
            Section(
                title="Agradecimentos",
                level=1,
                paragraphs=[],
                subsections=[],
                start_index=0,
                end_index=5,
            )
        ]
        structures = [_make_structure("unknown", 0.6, "agradecimentos.docx", sections)]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 1
        assert result.suggestions[0].suggested_section == "agradecimentos"

    def test_min_confidence_filters(self) -> None:
        """Sugestões abaixo da confiança mínima são descartadas."""
        engine = SuggestionEngine(min_confidence=0.8)
        structures = [
            _make_structure("article", 0.7, "low_conf.docx"),
        ]
        result = engine.suggest(structures)

        assert len(result.suggestions) == 0
        assert "low_conf.docx" in result.unmapped

    def test_builds_mapping_from_suggestions(
        self, suggestion_engine: SuggestionEngine
    ) -> None:
        """Sugestões são convertidas em ThesisMapping correto."""
        structures = [
            _make_structure("introduction", 0.8, "intro.docx"),
            _make_structure("article", 0.9, "art1.docx"),
            _make_structure("conclusion", 0.75, "conc.docx"),
        ]
        result = suggestion_engine.suggest(structures)

        assert result.mapping is not None
        assert result.mapping.introduction is not None
        assert result.mapping.introduction.path == Path("intro.docx")
        assert 1 in result.mapping.articles
        assert result.mapping.articles[1].source.path == Path("art1.docx")
        assert result.mapping.conclusion is not None
        assert result.mapping.conclusion.path == Path("conc.docx")

    def test_articles_capped_at_3(self, suggestion_engine: SuggestionEngine) -> None:
        """Artigos são limitados a no máximo 3 no mapeamento."""
        structures = [
            _make_structure("article", 0.9, f"art{i}.docx") for i in range(5)
        ]
        result = suggestion_engine.suggest(structures)

        # Todos são sugeridos, mas artigos 4 e 5 ficam mapeados como artigo_3
        assert len(result.suggestions) == 5
        assert result.suggestions[3].suggested_section == "artigo_3"
        assert result.suggestions[4].suggested_section == "artigo_3"

    def test_mixed_documents(self, suggestion_engine: SuggestionEngine) -> None:
        """Documentos variados são mapeados corretamente."""
        structures = [
            _make_structure("introduction", 0.8, "intro.docx"),
            _make_structure("article", 0.9, "art1.docx"),
            _make_structure("article", 0.85, "art2.docx"),
            _make_structure("conclusion", 0.75, "conc.docx"),
            _make_structure("unknown", 0.3, "misc.docx"),
        ]
        result = suggestion_engine.suggest(structures)

        assert len(result.suggestions) == 4
        assert len(result.unmapped) == 1
        assert "misc.docx" in result.unmapped


# --- Testes do ContentMapper: map_interactive ---


class TestContentMapperInteractive:
    """Testes para o modo interativo de mapeamento."""

    def test_interactive_with_user_input(self, mapper: ContentMapper) -> None:
        """Usuário fornece mapeamento via input."""
        structures = [_make_structure("unknown", 0.5, "doc1.docx")]
        inputs = iter(["artigo_1"])
        printed: list[str] = []

        result = mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        assert 1 in result.articles
        assert result.articles[1].source.path == Path("doc1.docx")

    def test_interactive_accepts_suggestion_default(self, mapper: ContentMapper) -> None:
        """Usuário aceita sugestão padrão (input vazio) quando há sugestão."""
        structures = [_make_structure("article", 0.9, "artigo.docx")]
        inputs = iter([""])  # Aceita default
        printed: list[str] = []

        result = mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        assert 1 in result.articles
        assert result.articles[1].source.path == Path("artigo.docx")

    def test_interactive_overrides_suggestion(self, mapper: ContentMapper) -> None:
        """Usuário sobrescreve sugestão com seção diferente."""
        structures = [_make_structure("article", 0.9, "intro.docx")]
        inputs = iter(["introducao_geral"])  # Sobrescreve sugestão de artigo
        printed: list[str] = []

        result = mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        assert result.introduction is not None
        assert result.introduction.path == Path("intro.docx")
        assert result.articles == {}

    def test_interactive_invalid_section_skips(self, mapper: ContentMapper) -> None:
        """Seção inválida resulta em documento não mapeado."""
        structures = [_make_structure("unknown", 0.5, "doc.docx")]
        inputs = iter(["secao_invalida"])
        printed: list[str] = []

        result = mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        assert result.articles == {}
        assert result.introduction is None
        assert result.conclusion is None

    def test_interactive_empty_input_without_suggestion(
        self, mapper: ContentMapper
    ) -> None:
        """Input vazio sem sugestão resulta em documento não mapeado."""
        structures = [_make_structure("unknown", 0.3, "misc.docx")]
        inputs = iter([""])
        printed: list[str] = []

        result = mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        assert result.articles == {}
        assert result.introduction is None

    def test_interactive_multiple_documents(self, mapper: ContentMapper) -> None:
        """Múltiplos documentos são mapeados sequencialmente."""
        structures = [
            _make_structure("introduction", 0.8, "intro.docx"),
            _make_structure("article", 0.9, "art1.docx"),
            _make_structure("conclusion", 0.7, "conc.docx"),
        ]
        inputs = iter(["", "", ""])  # Aceita todos os defaults
        printed: list[str] = []

        result = mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        assert result.introduction is not None
        assert result.introduction.path == Path("intro.docx")
        assert 1 in result.articles
        assert result.conclusion is not None
        assert result.conclusion.path == Path("conc.docx")

    def test_interactive_prints_document_info(self, mapper: ContentMapper) -> None:
        """Verifica que informações do documento são impressas."""
        structures = [_make_structure("article", 0.85, "artigo.docx")]
        inputs = iter(["artigo_1"])
        printed: list[str] = []

        mapper.map_interactive(
            structures,
            input_fn=lambda _: next(inputs),
            print_fn=printed.append,
        )

        printed_text = "\n".join(printed)
        assert "artigo.docx" in printed_text
        assert "article" in printed_text


# --- Testes do ContentMapper: map_from_metadata ---


class TestContentMapperMetadata:
    """Testes para o modo batch (via metadados)."""

    def test_maps_articles_from_metadata(
        self, mapper: ContentMapper, sample_metadata: Metadata
    ) -> None:
        """Artigos do mapeamento nos metadados são corretamente mapeados."""
        structures = [
            _make_structure("article", 0.9, "artigo1.docx"),
            _make_structure("article", 0.9, "artigo2.docx"),
        ]

        result = mapper.map_from_metadata(structures, sample_metadata)

        assert 1 in result.articles
        assert result.articles[1].source.path == Path("artigo1.docx")
        assert 2 in result.articles
        assert result.articles[2].source.path == Path("artigo2.docx")

    def test_maps_introduction_from_metadata(
        self, mapper: ContentMapper, sample_metadata: Metadata
    ) -> None:
        """Introdução geral do mapeamento nos metadados é mapeada."""
        structures = [_make_structure("introduction", 0.8, "intro.docx")]

        result = mapper.map_from_metadata(structures, sample_metadata)

        assert result.introduction is not None
        assert result.introduction.path == Path("intro.docx")

    def test_maps_conclusion_from_metadata(
        self, mapper: ContentMapper, sample_metadata: Metadata
    ) -> None:
        """Conclusão geral do mapeamento nos metadados é mapeada."""
        structures = [_make_structure("conclusion", 0.75, "conclusao.docx")]

        result = mapper.map_from_metadata(structures, sample_metadata)

        assert result.conclusion is not None
        assert result.conclusion.path == Path("conclusao.docx")

    def test_raises_on_empty_mapeamento(self, mapper: ContentMapper) -> None:
        """Erro quando campo mapeamento é None nos metadados."""
        meta = Metadata(
            autor="A",
            titulo="T",
            orientador="O",
            programa="P",
            unidade="U",
            cidade="C",
            ano=2025,
            banca=[
                BancaMember(nome="X", titulacao="Dr.", instituicao="Y"),
                BancaMember(nome="Z", titulacao="Dr.", instituicao="W"),
            ],
            resumo="R",
            palavras_chave=["k"],
            abstract="A",
            keywords=["k"],
            mapeamento=None,
        )

        with pytest.raises(ValueError, match="mapeamento"):
            mapper.map_from_metadata([], meta)

    def test_raises_on_empty_dict_mapeamento(self, mapper: ContentMapper) -> None:
        """Erro quando campo mapeamento é dict vazio."""
        meta = Metadata(
            autor="A",
            titulo="T",
            orientador="O",
            programa="P",
            unidade="U",
            cidade="C",
            ano=2025,
            banca=[
                BancaMember(nome="X", titulacao="Dr.", instituicao="Y"),
                BancaMember(nome="Z", titulacao="Dr.", instituicao="W"),
            ],
            resumo="R",
            palavras_chave=["k"],
            abstract="A",
            keywords=["k"],
            mapeamento={},
        )

        with pytest.raises(ValueError, match="mapeamento"):
            mapper.map_from_metadata([], meta)

    def test_ignores_invalid_sections_in_metadata(
        self, mapper: ContentMapper
    ) -> None:
        """Seções inválidas no mapeamento de metadados são ignoradas."""
        meta = Metadata(
            autor="A",
            titulo="T",
            orientador="O",
            programa="P",
            unidade="U",
            cidade="C",
            ano=2025,
            banca=[
                BancaMember(nome="X", titulacao="Dr.", instituicao="Y"),
                BancaMember(nome="Z", titulacao="Dr.", instituicao="W"),
            ],
            resumo="R",
            palavras_chave=["k"],
            abstract="A",
            keywords=["k"],
            mapeamento={"secao_invalida": "doc.docx", "artigo_1": "art.docx"},
        )

        result = mapper.map_from_metadata([], meta)

        assert 1 in result.articles
        assert result.introduction is None


# --- Testes do ContentMapper: suggest_mapping ---


class TestContentMapperSuggestion:
    """Testes para o modo de sugestão automática."""

    def test_suggest_mapping_returns_thesis_mapping(
        self, mapper: ContentMapper
    ) -> None:
        """suggest_mapping retorna ThesisMapping válido."""
        structures = [
            _make_structure("article", 0.9, "art.docx"),
            _make_structure("introduction", 0.8, "intro.docx"),
        ]

        result = mapper.suggest_mapping(structures)

        assert isinstance(result, ThesisMapping)
        assert 1 in result.articles
        assert result.introduction is not None

    def test_suggest_mapping_empty_structures(self, mapper: ContentMapper) -> None:
        """Lista vazia de structures retorna mapping vazio."""
        result = mapper.suggest_mapping([])

        assert isinstance(result, ThesisMapping)
        assert result.articles == {}
        assert result.introduction is None

    def test_suggest_mapping_detailed_returns_suggestions(
        self, mapper: ContentMapper
    ) -> None:
        """suggest_mapping_detailed retorna SuggestionResult com detalhes."""
        structures = [
            _make_structure("article", 0.9, "art.docx"),
            _make_structure("unknown", 0.3, "misc.docx"),
        ]

        result = mapper.suggest_mapping_detailed(structures)

        assert isinstance(result, SuggestionResult)
        assert len(result.suggestions) == 1
        assert "misc.docx" in result.unmapped

    def test_suggest_mapping_low_confidence_not_mapped(
        self, mapper: ContentMapper
    ) -> None:
        """Documentos com confiança baixa não são mapeados na sugestão."""
        structures = [_make_structure("unknown", 0.2, "low.docx")]

        result = mapper.suggest_mapping(structures)

        assert result.articles == {}
        assert result.introduction is None
        assert result.conclusion is None

    def test_suggest_mapping_complete_thesis(self, mapper: ContentMapper) -> None:
        """Sugestão para tese completa com intro, 3 artigos e conclusão."""
        structures = [
            _make_structure("introduction", 0.85, "intro.docx"),
            _make_structure("article", 0.9, "art1.docx"),
            _make_structure("article", 0.88, "art2.docx"),
            _make_structure("article", 0.87, "art3.docx"),
            _make_structure("conclusion", 0.8, "conc.docx"),
        ]

        result = mapper.suggest_mapping(structures)

        assert result.introduction is not None
        assert result.conclusion is not None
        assert len(result.articles) == 3
        assert result.articles[1].source.path == Path("art1.docx")
        assert result.articles[2].source.path == Path("art2.docx")
        assert result.articles[3].source.path == Path("art3.docx")


# --- Testes de constantes e validações ---


class TestConstants:
    """Testes para constantes do módulo."""

    def test_valid_sections_contains_expected(self) -> None:
        """VALID_SECTIONS contém todas as seções esperadas do template."""
        expected = {
            "introducao_geral",
            "artigo_1",
            "artigo_2",
            "artigo_3",
            "conclusao_geral",
            "agradecimentos",
            "resumo",
            "abstract",
            "epigrafe",
        }
        assert set(VALID_SECTIONS) == expected

    def test_section_labels_keys_match_valid_sections(self) -> None:
        """Chaves de SECTION_LABELS coincidem com VALID_SECTIONS."""
        assert set(SECTION_LABELS.keys()) == set(VALID_SECTIONS)

    def test_suggestion_valid_sections_match(self) -> None:
        """VALID_SECTIONS em suggestions.py é consistente."""
        assert set(SUGGESTION_VALID_SECTIONS) == set(VALID_SECTIONS)
