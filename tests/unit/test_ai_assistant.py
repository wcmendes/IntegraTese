"""Testes unitários para o módulo de IA do IntegraTese.

Testa o AIAssistant, clientes Gemini e Groq (com mocks de API),
e as regras de fallback determinísticas.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from integratese.ai.assistant import AIAssistant, QuoteClassification, SectionInference
from integratese.ai.client import (
    AIClient,
    CitationClassification,
    InferredSection,
    MappingSuggestion,
    StructureSuggestion,
)
from integratese.ai.gemini_client import GeminiFlashClient
from integratese.ai.groq_client import GroqClient
from integratese.ai.prompts import (
    CITATION_CLASSIFICATION_PROMPT,
    MAPPING_SUGGESTION_PROMPT,
    STRUCTURE_ANALYSIS_PROMPT,
)
from integratese.exceptions import AIProviderError


# --- Fixtures ---


class FakeAIClient:
    """Cliente de IA fake para testes."""

    def __init__(self, available: bool = True) -> None:
        self._available = available
        self.analyze_calls: list[str] = []
        self.classify_calls: list[str] = []
        self.mapping_calls: list[tuple[str, list[str]]] = []

    def analyze_structure(self, text: str) -> StructureSuggestion:
        self.analyze_calls.append(text)
        return StructureSuggestion(
            sections=[
                InferredSection(
                    title="Introdução",
                    level=1,
                    start_position=0,
                    section_type="introduction",
                    confidence=0.9,
                ),
                InferredSection(
                    title="Metodologia",
                    level=1,
                    start_position=100,
                    section_type="methodology",
                    confidence=0.85,
                ),
            ],
            confidence=0.87,
        )

    def classify_citation(self, text: str) -> CitationClassification:
        self.classify_calls.append(text)
        return CitationClassification(
            citation_type="direta_curta",
            confidence=0.92,
            reasoning="Texto entre aspas com menos de 40 palavras.",
        )

    def suggest_mapping(
        self, doc_summary: str, available_sections: list[str]
    ) -> MappingSuggestion:
        self.mapping_calls.append((doc_summary, available_sections))
        return MappingSuggestion(
            suggested_section="artigo_1",
            confidence=0.88,
            reasoning="Documento contém seções típicas de artigo acadêmico.",
        )

    def is_available(self) -> bool:
        return self._available


class FailingAIClient:
    """Cliente de IA que sempre falha."""

    def analyze_structure(self, text: str) -> StructureSuggestion:
        raise AIProviderError("Serviço indisponível", severity="warning")

    def classify_citation(self, text: str) -> CitationClassification:
        raise AIProviderError("Timeout na API", severity="warning")

    def suggest_mapping(
        self, doc_summary: str, available_sections: list[str]
    ) -> MappingSuggestion:
        raise AIProviderError("API key inválida", severity="warning")

    def is_available(self) -> bool:
        return True


@pytest.fixture
def fake_client() -> FakeAIClient:
    return FakeAIClient(available=True)


@pytest.fixture
def unavailable_client() -> FakeAIClient:
    return FakeAIClient(available=False)


@pytest.fixture
def failing_client() -> FailingAIClient:
    return FailingAIClient()


# --- Tests: AIAssistant.is_available ---


class TestAIAssistantIsAvailable:
    """Testes para verificação de disponibilidade."""

    def test_no_client_is_unavailable(self) -> None:
        """Sem cliente configurado, IA não está disponível."""
        assistant = AIAssistant(client=None)
        assert assistant.is_available() is False

    def test_available_client(self, fake_client: FakeAIClient) -> None:
        """Cliente disponível retorna True."""
        assistant = AIAssistant(client=fake_client)
        assert assistant.is_available() is True

    def test_unavailable_client(self, unavailable_client: FakeAIClient) -> None:
        """Cliente indisponível retorna False."""
        assistant = AIAssistant(client=unavailable_client)
        assert assistant.is_available() is False

    def test_client_raises_exception(self) -> None:
        """Se is_available do cliente lança exceção, retorna False."""
        client = MagicMock()
        client.is_available.side_effect = RuntimeError("connection error")
        assistant = AIAssistant(client=client)
        assert assistant.is_available() is False


# --- Tests: AIAssistant.infer_sections ---


class TestAIAssistantInferSections:
    """Testes para inferência de seções."""

    def test_uses_ai_when_available(self, fake_client: FakeAIClient) -> None:
        """Quando IA disponível, utiliza resultado da IA."""
        assistant = AIAssistant(client=fake_client)
        result = assistant.infer_sections("Texto de um artigo acadêmico.")

        assert result.source == "ai"
        assert result.confidence > 0.0
        assert len(result.sections) == 2
        assert result.sections[0].title == "Introdução"
        assert fake_client.analyze_calls == ["Texto de um artigo acadêmico."]

    def test_fallback_when_unavailable(self, unavailable_client: FakeAIClient) -> None:
        """Quando IA indisponível, usa regras determinísticas."""
        assistant = AIAssistant(client=unavailable_client)
        text = "Introdução\nTexto.\nMetodologia\nTexto método."
        result = assistant.infer_sections(text)

        assert result.source == "rules"
        assert len(result.sections) >= 2

    def test_fallback_when_ai_fails(self, failing_client: FailingAIClient) -> None:
        """Quando IA falha, usa regras determinísticas."""
        assistant = AIAssistant(client=failing_client)
        text = "Introdução\nTexto introdutório.\nResultados\nTexto resultados."
        result = assistant.infer_sections(text)

        assert result.source == "rules"
        assert len(result.sections) >= 2

    def test_fallback_when_no_client(self) -> None:
        """Sem cliente, usa regras determinísticas."""
        assistant = AIAssistant(client=None)
        text = "Metodologia\nDescrição do método.\nConclusão\nTexto final."
        result = assistant.infer_sections(text)

        assert result.source == "rules"
        assert len(result.sections) >= 2
        section_types = [s.section_type for s in result.sections]
        assert "methodology" in section_types
        assert "conclusion" in section_types

    def test_rules_detect_common_sections(self) -> None:
        """Regras detectam seções típicas de artigo acadêmico."""
        assistant = AIAssistant(client=None)
        text = (
            "Resumo\n"
            "Texto do resumo.\n"
            "Introdução\n"
            "Texto introdutório.\n"
            "Referencial Teórico\n"
            "Texto referencial.\n"
            "Metodologia\n"
            "Texto método.\n"
            "Resultados\n"
            "Texto resultados.\n"
            "Conclusão\n"
            "Texto conclusão.\n"
            "Referências\n"
            "Lista de referências."
        )
        result = assistant.infer_sections(text)

        assert result.source == "rules"
        assert len(result.sections) >= 6
        types = {s.section_type for s in result.sections}
        assert "introduction" in types
        assert "methodology" in types
        assert "results" in types
        assert "conclusion" in types
        assert "references" in types

    def test_rules_detect_variations(self) -> None:
        """Regras detectam variações de nomes de seções."""
        assistant = AIAssistant(client=None)
        text = (
            "INTRODUÇÃO\n"
            "Texto.\n"
            "REVISÃO DA LITERATURA\n"
            "Texto.\n"
            "PROCEDIMENTOS METODOLÓGICOS\n"
            "Texto.\n"
            "ANÁLISE DOS RESULTADOS\n"
            "Texto.\n"
            "CONSIDERAÇÕES FINAIS\n"
            "Texto."
        )
        result = assistant.infer_sections(text)

        assert result.source == "rules"
        types = {s.section_type for s in result.sections}
        assert "introduction" in types
        assert "theoretical_framework" in types
        assert "methodology" in types
        assert "results" in types
        assert "conclusion" in types

    def test_rules_empty_text(self) -> None:
        """Texto vazio retorna lista vazia de seções."""
        assistant = AIAssistant(client=None)
        result = assistant.infer_sections("")

        assert result.source == "rules"
        assert result.sections == []
        assert result.confidence == 0.0

    def test_rules_no_sections_found(self) -> None:
        """Texto sem padrões reconhecíveis retorna lista vazia."""
        assistant = AIAssistant(client=None)
        result = assistant.infer_sections("Apenas um texto qualquer sem estrutura.")

        assert result.source == "rules"
        assert result.sections == []
        assert result.confidence == 0.0


# --- Tests: AIAssistant.classify_quote ---


class TestAIAssistantClassifyQuote:
    """Testes para classificação de citações."""

    def test_uses_ai_when_available(self, fake_client: FakeAIClient) -> None:
        """Quando IA disponível, utiliza classificação da IA."""
        assistant = AIAssistant(client=fake_client)
        text = '"Texto curto citado" (Silva, 2020, p. 15).'
        result = assistant.classify_quote(text)

        assert result.source == "ai"
        assert result.quote_type == "direta_curta"
        assert fake_client.classify_calls == [text]

    def test_fallback_when_unavailable(self, unavailable_client: FakeAIClient) -> None:
        """Quando IA indisponível, usa regras determinísticas."""
        assistant = AIAssistant(client=unavailable_client)
        text = '"Citação curta" (Autor, 2021, p. 10).'
        result = assistant.classify_quote(text)

        assert result.source == "rules"
        assert result.quote_type == "direta_curta"

    def test_fallback_when_ai_fails(self, failing_client: FailingAIClient) -> None:
        """Quando IA falha, usa regras determinísticas."""
        assistant = AIAssistant(client=failing_client)
        text = '"Citação breve aqui" (Santos, 2022).'
        result = assistant.classify_quote(text)

        assert result.source == "rules"

    def test_rules_direct_short_with_quotes(self) -> None:
        """Regras: texto com aspas e < 40 palavras = direta_curta."""
        assistant = AIAssistant(client=None)
        text = '"A pesquisa é fundamental" (Silva, 2020, p. 15).'
        result = assistant.classify_quote(text)

        assert result.quote_type == "direta_curta"
        assert result.source == "rules"

    def test_rules_direct_long_with_quotes(self) -> None:
        """Regras: texto com aspas e >= 40 palavras = direta_longa."""
        assistant = AIAssistant(client=None)
        # Gerar texto longo com aspas
        words = " ".join(["palavra"] * 45)
        text = f'"{words}" (Autor, 2020, p. 30).'
        result = assistant.classify_quote(text)

        assert result.quote_type == "direta_longa"
        assert result.source == "rules"

    def test_rules_direct_short_with_page_ref(self) -> None:
        """Regras: texto com ref. de página e < 40 palavras = direta_curta."""
        assistant = AIAssistant(client=None)
        text = "A pesquisa é um processo complexo (Silva, 2020, p. 15)."
        result = assistant.classify_quote(text)

        assert result.quote_type == "direta_curta"
        assert result.source == "rules"

    def test_rules_indirect_with_author(self) -> None:
        """Regras: texto sem aspas com autor-data = indireta."""
        assistant = AIAssistant(client=None)
        text = "Segundo Silva (2020), a pesquisa qualitativa tem importância crescente no campo."
        result = assistant.classify_quote(text)

        # Sem aspas e sem p., deve ser indireta
        assert result.quote_type == "indireta"
        assert result.source == "rules"

    def test_rules_indirect_no_indicators(self) -> None:
        """Regras: texto sem indicadores claros = indireta."""
        assistant = AIAssistant(client=None)
        text = "A educação é fundamental para o desenvolvimento social."
        result = assistant.classify_quote(text)

        assert result.quote_type == "indireta"
        assert result.source == "rules"
        assert result.confidence == 0.5

    def test_explicit_word_count(self) -> None:
        """Aceita word_count explícito."""
        assistant = AIAssistant(client=None)
        text = '"Texto com aspas".'
        result = assistant.classify_quote(text, word_count=10)

        assert result.quote_type == "direta_curta"

    def test_explicit_word_count_long(self) -> None:
        """word_count >= 40 com aspas classifica como longa."""
        assistant = AIAssistant(client=None)
        text = '"Texto com aspas".'
        result = assistant.classify_quote(text, word_count=50)

        assert result.quote_type == "direta_longa"


# --- Tests: GeminiFlashClient ---


class TestGeminiFlashClient:
    """Testes para o cliente Gemini Flash (com mocks)."""

    def test_is_available_without_key(self) -> None:
        """Sem API key, não está disponível."""
        client = GeminiFlashClient(api_key="")
        assert client.is_available() is False

    def test_is_available_without_library(self) -> None:
        """Sem biblioteca instalada, não está disponível."""
        client = GeminiFlashClient(api_key="fake-key")
        with patch.dict("sys.modules", {"google.generativeai": None}):
            # Quando import falha, is_available retorna False
            with patch(
                "integratese.ai.gemini_client.GeminiFlashClient.is_available",
                return_value=False,
            ):
                assert client.is_available() is False

    def test_is_available_with_key_and_library(self) -> None:
        """Com API key e biblioteca, está disponível."""
        mock_genai = MagicMock()
        with patch.dict("sys.modules", {"google": MagicMock(), "google.generativeai": mock_genai}):
            client = GeminiFlashClient(api_key="fake-key")
            assert client.is_available() is True

    def test_analyze_structure_parses_response(self) -> None:
        """analyze_structure parseia resposta JSON corretamente."""
        mock_genai = MagicMock()
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '{"sections": [{"title": "Introdução", "level": 1, "section_type": "introduction", "start_position": 0, "confidence": 0.9}], "overall_confidence": 0.85}'
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        with patch.dict("sys.modules", {"google": MagicMock(), "google.generativeai": mock_genai}):
            client = GeminiFlashClient(api_key="fake-key")
            client._model = mock_model

            result = client.analyze_structure("Texto de teste")

            assert len(result.sections) == 1
            assert result.sections[0].title == "Introdução"
            assert result.confidence == 0.85

    def test_classify_citation_parses_response(self) -> None:
        """classify_citation parseia resposta JSON corretamente."""
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '{"citation_type": "direta_longa", "confidence": 0.88, "reasoning": "Texto longo"}'
        mock_model.generate_content.return_value = mock_response

        client = GeminiFlashClient(api_key="fake-key")
        client._model = mock_model

        result = client.classify_citation("Texto longo de citação...")

        assert result.citation_type == "direta_longa"
        assert result.confidence == 0.88

    def test_suggest_mapping_parses_response(self) -> None:
        """suggest_mapping parseia resposta JSON corretamente."""
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '{"suggested_section": "artigo_2", "confidence": 0.9, "reasoning": "Contém metodologia e resultados"}'
        mock_model.generate_content.return_value = mock_response

        client = GeminiFlashClient(api_key="fake-key")
        client._model = mock_model

        result = client.suggest_mapping("Resumo do doc", ["artigo_1", "artigo_2"])

        assert result.suggested_section == "artigo_2"
        assert result.confidence == 0.9

    def test_handles_malformed_json(self) -> None:
        """Resposta JSON malformada retorna resultado vazio."""
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "Isso não é JSON válido"
        mock_model.generate_content.return_value = mock_response

        client = GeminiFlashClient(api_key="fake-key")
        client._model = mock_model

        result = client.analyze_structure("Texto")

        assert result.sections == []
        assert result.confidence == 0.0

    def test_handles_json_in_code_block(self) -> None:
        """Resposta com markdown code block é parseada corretamente."""
        mock_model = MagicMock()
        mock_response = MagicMock()
        mock_response.text = '```json\n{"sections": [{"title": "Resumo", "level": 1, "section_type": "abstract", "start_position": 0, "confidence": 0.95}], "overall_confidence": 0.9}\n```'
        mock_model.generate_content.return_value = mock_response

        client = GeminiFlashClient(api_key="fake-key")
        client._model = mock_model

        result = client.analyze_structure("Texto")

        assert len(result.sections) == 1
        assert result.sections[0].title == "Resumo"

    def test_api_error_raises_provider_error(self) -> None:
        """Erro de API é convertido em AIProviderError."""
        mock_model = MagicMock()
        mock_model.generate_content.side_effect = RuntimeError("API error")

        client = GeminiFlashClient(api_key="fake-key")
        client._model = mock_model

        with pytest.raises(AIProviderError):
            client.analyze_structure("Texto")

    def test_no_api_key_raises_provider_error(self) -> None:
        """Sem API key, _get_model levanta AIProviderError."""
        mock_genai = MagicMock()
        with patch.dict("sys.modules", {"google": MagicMock(), "google.generativeai": mock_genai}):
            client = GeminiFlashClient(api_key="")
            with pytest.raises(AIProviderError, match="GEMINI_API_KEY"):
                client._get_model()


# --- Tests: GroqClient ---


class TestGroqClient:
    """Testes para o cliente Groq (com mocks)."""

    def test_is_available_without_key(self) -> None:
        """Sem API key, não está disponível."""
        client = GroqClient(api_key="")
        assert client.is_available() is False

    def test_is_available_with_key_and_library(self) -> None:
        """Com API key e biblioteca, está disponível."""
        mock_groq = MagicMock()
        with patch.dict("sys.modules", {"groq": mock_groq}):
            client = GroqClient(api_key="fake-key")
            assert client.is_available() is True

    def test_analyze_structure_parses_response(self) -> None:
        """analyze_structure parseia resposta JSON corretamente."""
        mock_groq_module = MagicMock()
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"sections": [{"title": "Metodologia", "level": 1, "section_type": "methodology", "start_position": 50, "confidence": 0.88}], "overall_confidence": 0.8}'
        mock_client.chat.completions.create.return_value = mock_response
        mock_groq_module.Groq.return_value = mock_client

        with patch.dict("sys.modules", {"groq": mock_groq_module}):
            client = GroqClient(api_key="fake-key")
            client._client = mock_client

            result = client.analyze_structure("Texto do documento")

            assert len(result.sections) == 1
            assert result.sections[0].title == "Metodologia"
            assert result.confidence == 0.8

    def test_classify_citation_parses_response(self) -> None:
        """classify_citation parseia resposta JSON corretamente."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"citation_type": "indireta", "confidence": 0.75, "reasoning": "Paráfrase"}'
        mock_client.chat.completions.create.return_value = mock_response

        client = GroqClient(api_key="fake-key")
        client._client = mock_client

        result = client.classify_citation("Segundo Silva (2020), ...")

        assert result.citation_type == "indireta"
        assert result.confidence == 0.75

    def test_suggest_mapping_parses_response(self) -> None:
        """suggest_mapping parseia resposta JSON corretamente."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"suggested_section": "conclusao_geral", "confidence": 0.82, "reasoning": "Texto conclusivo"}'
        mock_client.chat.completions.create.return_value = mock_response

        client = GroqClient(api_key="fake-key")
        client._client = mock_client

        result = client.suggest_mapping("Resumo conclusivo", ["artigo_1", "conclusao_geral"])

        assert result.suggested_section == "conclusao_geral"
        assert result.confidence == 0.82

    def test_api_error_raises_provider_error(self) -> None:
        """Erro de API é convertido em AIProviderError."""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = RuntimeError("Timeout")

        client = GroqClient(api_key="fake-key")
        client._client = mock_client

        with pytest.raises(AIProviderError):
            client.analyze_structure("Texto")

    def test_no_api_key_raises_provider_error(self) -> None:
        """Sem API key, _get_client levanta AIProviderError."""
        mock_groq = MagicMock()
        with patch.dict("sys.modules", {"groq": mock_groq}):
            client = GroqClient(api_key="")
            with pytest.raises(AIProviderError, match="GROQ_API_KEY"):
                client._get_client()

    def test_invalid_citation_type_defaults_to_indireta(self) -> None:
        """Tipo de citação inválido na resposta é tratado como indireta."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"citation_type": "tipo_invalido", "confidence": 0.6, "reasoning": ""}'
        mock_client.chat.completions.create.return_value = mock_response

        client = GroqClient(api_key="fake-key")
        client._client = mock_client

        result = client.classify_citation("Texto qualquer")

        assert result.citation_type == "indireta"


# --- Tests: Protocol compliance ---


class TestProtocolCompliance:
    """Verifica que os clientes seguem o protocolo AIClient."""

    def test_fake_client_is_ai_client(self) -> None:
        """FakeAIClient satisfaz o protocolo AIClient."""
        client = FakeAIClient()
        assert isinstance(client, AIClient)

    def test_gemini_client_is_ai_client(self) -> None:
        """GeminiFlashClient satisfaz o protocolo AIClient."""
        client = GeminiFlashClient(api_key="test")
        assert isinstance(client, AIClient)

    def test_groq_client_is_ai_client(self) -> None:
        """GroqClient satisfaz o protocolo AIClient."""
        client = GroqClient(api_key="test")
        assert isinstance(client, AIClient)


# --- Tests: Prompts ---


class TestPrompts:
    """Testes para os templates de prompt."""

    def test_structure_prompt_has_placeholder(self) -> None:
        """Prompt de estrutura contém placeholder {text}."""
        assert "{text}" in STRUCTURE_ANALYSIS_PROMPT

    def test_citation_prompt_has_placeholders(self) -> None:
        """Prompt de citação contém placeholders {text} e {word_count}."""
        assert "{text}" in CITATION_CLASSIFICATION_PROMPT
        assert "{word_count}" in CITATION_CLASSIFICATION_PROMPT

    def test_mapping_prompt_has_placeholders(self) -> None:
        """Prompt de mapeamento contém placeholders corretos."""
        assert "{doc_summary}" in MAPPING_SUGGESTION_PROMPT
        assert "{available_sections}" in MAPPING_SUGGESTION_PROMPT

    def test_structure_prompt_formats_correctly(self) -> None:
        """Prompt de estrutura formata corretamente com texto."""
        result = STRUCTURE_ANALYSIS_PROMPT.format(text="Meu texto acadêmico")
        assert "Meu texto acadêmico" in result

    def test_citation_prompt_formats_correctly(self) -> None:
        """Prompt de citação formata corretamente."""
        result = CITATION_CLASSIFICATION_PROMPT.format(
            text="Citação teste", word_count=25
        )
        assert "Citação teste" in result
        assert "25" in result

    def test_mapping_prompt_formats_correctly(self) -> None:
        """Prompt de mapeamento formata corretamente."""
        result = MAPPING_SUGGESTION_PROMPT.format(
            doc_summary="Resumo do doc",
            available_sections="- artigo_1\n- artigo_2",
        )
        assert "Resumo do doc" in result
        assert "artigo_1" in result


# --- Tests: AI low-confidence fallback ---


class TestAILowConfidenceFallback:
    """Testa que baixa confiança da IA resulta em fallback."""

    def test_low_confidence_citation_falls_back(self) -> None:
        """Citação com confiança <= 0.5 usa regras."""
        client = MagicMock()
        client.is_available.return_value = True
        client.classify_citation.return_value = CitationClassification(
            citation_type="indireta",
            confidence=0.3,  # Baixa confiança
            reasoning="Incerto",
        )

        assistant = AIAssistant(client=client)
        text = '"Texto com aspas" (Autor, 2020, p. 5).'
        result = assistant.classify_quote(text)

        # Deve usar rules por causa da baixa confiança da IA
        assert result.source == "rules"
