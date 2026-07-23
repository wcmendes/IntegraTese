"""Detecção e formatação em itálico de palavras estrangeiras conforme normas FUCAPE.

Identifica termos em língua estrangeira no corpo do texto e aplica itálico,
respeitando as seguintes regras:
- Não aplicar em seções já em idioma estrangeiro (Abstract, keywords em inglês)
- Preservar itálico existente sem duplicar
- Suportar uni-gramas, bi-gramas e tri-gramas
- Aceitar termos adicionais fornecidos pelo usuário
"""

from __future__ import annotations

import logging
import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Optional

from docx.text.paragraph import Paragraph
from docx.text.run import Run

from integratese.models.config import TemplateConfig

logger = logging.getLogger(__name__)

# Dicionário interno de termos estrangeiros comuns em teses acadêmicas
# Inclui termos em latim, inglês e outras línguas usados frequentemente
_DEFAULT_FOREIGN_TERMS: set[str] = {
    # Latim
    "et al.",
    "et al",
    "a priori",
    "a posteriori",
    "ad hoc",
    "in loco",
    "in vitro",
    "in vivo",
    "in situ",
    "ipsis litteris",
    "lato sensu",
    "stricto sensu",
    "per se",
    "per capita",
    "status quo",
    "ex ante",
    "ex post",
    "sui generis",
    "habeas corpus",
    "modus operandi",
    "opus citatum",
    "apud",
    "ibidem",
    "idem",
    "sic",
    "versus",
    # Inglês — termos acadêmicos/técnicos
    "stakeholders",
    "stakeholder",
    "benchmarking",
    "benchmark",
    "feedback",
    "know-how",
    "trade-off",
    "trade-offs",
    "e-mail",
    "software",
    "hardware",
    "framework",
    "frameworks",
    "input",
    "inputs",
    "output",
    "outputs",
    "online",
    "offline",
    "startup",
    "startups",
    "compliance",
    "accountability",
    "governance",
    "rating",
    "rankings",
    "ranking",
    "gap",
    "gaps",
    "proxy",
    "proxies",
    "spread",
    "default",
    "insider",
    "outsider",
    "disclosure",
    "cash flow",
    "market maker",
    "market makers",
    "joint venture",
    "joint ventures",
    "private equity",
    "venture capital",
    "due diligence",
    "big data",
    "machine learning",
    "deep learning",
    "data mining",
    "data warehouse",
    "business intelligence",
    # Francês
    "rapport",
    "laissez-faire",
}

# Seções que são em idioma estrangeiro e não devem receber itálico
_FOREIGN_LANGUAGE_SECTIONS: set[str] = {
    "abstract",
    "keywords",
    "resumen",
    "palabras clave",
}


@dataclass
class ForeignWordMatch:
    """Registro de uma palavra estrangeira detectada.

    Attributes:
        term: O termo estrangeiro detectado (forma normalizada do dicionário).
        original_text: Texto original encontrado no documento.
        paragraph_index: Índice do parágrafo no documento.
        already_italic: Se o termo já estava em itálico.
    """

    term: str
    original_text: str
    paragraph_index: int
    already_italic: bool = False


class ForeignWordDictionary:
    """Dicionário de termos estrangeiros para detecção.

    Mantém termos organizados por número de palavras (uni-gramas, bi-gramas,
    tri-gramas) para busca eficiente.

    Args:
        custom_terms: Lista opcional de termos adicionais fornecidos pelo usuário.
    """

    def __init__(self, custom_terms: Optional[list[str]] = None) -> None:
        self._terms: set[str] = set(_DEFAULT_FOREIGN_TERMS)
        if custom_terms:
            for term in custom_terms:
                self._terms.add(term.strip().lower())

        # Organizar por número de palavras para busca eficiente
        self._unigrams: set[str] = set()
        self._bigrams: set[str] = set()
        self._trigrams: set[str] = set()

        for term in self._terms:
            word_count = len(term.split())
            if word_count == 1:
                self._unigrams.add(term.lower())
            elif word_count == 2:
                self._bigrams.add(term.lower())
            elif word_count >= 3:
                self._trigrams.add(term.lower())

    @property
    def all_terms(self) -> set[str]:
        """Retorna todos os termos no dicionário (normalizados em minúsculas)."""
        return {t.lower() for t in self._terms}

    @property
    def unigrams(self) -> set[str]:
        """Termos de uma palavra."""
        return set(self._unigrams)

    @property
    def bigrams(self) -> set[str]:
        """Termos de duas palavras."""
        return set(self._bigrams)

    @property
    def trigrams(self) -> set[str]:
        """Termos de três ou mais palavras."""
        return set(self._trigrams)

    def add_term(self, term: str) -> None:
        """Adiciona um termo ao dicionário.

        Args:
            term: Termo estrangeiro a ser adicionado.
        """
        normalized = term.strip().lower()
        self._terms.add(normalized)
        word_count = len(normalized.split())
        if word_count == 1:
            self._unigrams.add(normalized)
        elif word_count == 2:
            self._bigrams.add(normalized)
        elif word_count >= 3:
            self._trigrams.add(normalized)

    def contains(self, text: str) -> bool:
        """Verifica se um texto corresponde a um termo no dicionário.

        Args:
            text: Texto a verificar (será normalizado).

        Returns:
            True se o texto (normalizado) existe no dicionário.
        """
        return text.strip().lower() in self.all_terms


def _is_foreign_language_section(section_title: str) -> bool:
    """Verifica se o título de seção indica idioma estrangeiro.

    Args:
        section_title: Título da seção (ex: 'Abstract', 'KEYWORDS').

    Returns:
        True se a seção é em idioma estrangeiro.
    """
    normalized = section_title.strip().lower()
    return normalized in _FOREIGN_LANGUAGE_SECTIONS


def _normalize_for_lookup(text: str) -> str:
    """Normaliza texto para lookup no dicionário.

    Remove pontuação no final (exceto pontos que fazem parte do termo como 'et al.')
    e converte para minúsculas.
    """
    return text.strip().lower()


def _strip_trailing_punctuation(text: str) -> str:
    """Remove pontuação final para comparação, preservando pontos internos.

    'stakeholders,' -> 'stakeholders'
    'et al.' -> 'et al.'  (preserva pois faz parte do termo)
    'framework;' -> 'framework'
    """
    # Remove apenas pontuação final que não é ponto (pois 'et al.' tem ponto)
    return re.sub(r"[,;:!?\)\]]+$", "", text)


class ForeignWordDetector:
    """Detecta e aplica itálico em palavras estrangeiras em parágrafos.

    Percorre os runs de um parágrafo, detecta termos do dicionário
    (uni-gramas, bi-gramas, tri-gramas) e aplica formatação itálica,
    respeitando seções em idioma estrangeiro e itálico existente.

    Args:
        template: Configuração de estilos do template.
        dictionary: Dicionário de termos estrangeiros. Se None, usa o padrão.
    """

    def __init__(
        self,
        template: Optional[TemplateConfig] = None,
        dictionary: Optional[ForeignWordDictionary] = None,
    ) -> None:
        self.template = template or TemplateConfig()
        self.dictionary = dictionary or ForeignWordDictionary()

    def apply_foreign_word_italic(
        self,
        paragraph: Paragraph,
        paragraph_index: int = 0,
        section_title: str = "",
    ) -> list[ForeignWordMatch]:
        """Detecta e aplica itálico a palavras estrangeiras em um parágrafo.

        Args:
            paragraph: Parágrafo python-docx a processar.
            paragraph_index: Índice do parágrafo no documento.
            section_title: Título da seção atual (para identificar seções estrangeiras).

        Returns:
            Lista de ForeignWordMatch com os termos detectados.
        """
        # Não aplicar em seções de idioma estrangeiro
        if section_title and _is_foreign_language_section(section_title):
            logger.debug(
                "Seção em idioma estrangeiro '%s' - ignorando detecção de termos.",
                section_title,
            )
            return []

        # Não processar parágrafos vazios
        if not paragraph.text.strip():
            return []

        matches: list[ForeignWordMatch] = []

        # Processar tri-gramas, bi-gramas e depois uni-gramas
        # (ordem do mais longo para o mais curto para evitar matches parciais)
        matches.extend(self._detect_and_apply_ngrams(paragraph, paragraph_index, 3))
        matches.extend(self._detect_and_apply_ngrams(paragraph, paragraph_index, 2))
        matches.extend(self._detect_and_apply_ngrams(paragraph, paragraph_index, 1))

        if matches:
            applied = [m for m in matches if not m.already_italic]
            logger.info(
                "Parágrafo %d: detectados %d termos estrangeiros (%d aplicados itálico).",
                paragraph_index,
                len(matches),
                len(applied),
            )

        return matches

    def _detect_and_apply_ngrams(
        self,
        paragraph: Paragraph,
        paragraph_index: int,
        n: int,
    ) -> list[ForeignWordMatch]:
        """Detecta e aplica itálico para n-gramas no parágrafo.

        Percorre o texto do parágrafo buscando sequências de n palavras que
        correspondam a termos no dicionário.

        Args:
            paragraph: Parágrafo python-docx.
            paragraph_index: Índice do parágrafo.
            n: Número de palavras no n-grama (1, 2 ou 3).

        Returns:
            Lista de matches encontrados.
        """
        if n == 1:
            term_set = self.dictionary.unigrams
        elif n == 2:
            term_set = self.dictionary.bigrams
        else:
            term_set = self.dictionary.trigrams

        if not term_set:
            return []

        matches: list[ForeignWordMatch] = []

        # Construir o texto completo e mapear posições de caractere para runs
        full_text = paragraph.text
        if not full_text.strip():
            return []

        # Criar mapeamento posição -> (run_index, offset_dentro_do_run)
        run_map = self._build_run_map(paragraph)

        # Tokenizar e buscar n-gramas
        # Usamos regex para encontrar todas as palavras e suas posições
        tokens = list(re.finditer(r"\S+", full_text))

        for i in range(len(tokens) - n + 1):
            # Construir o n-grama
            ngram_tokens = tokens[i: i + n]
            ngram_text = " ".join(t.group() for t in ngram_tokens)

            # Normalizar para lookup
            normalized = _normalize_for_lookup(_strip_trailing_punctuation(ngram_text))

            # Também tentar com ponto final (para "et al.")
            normalized_with_dot = _normalize_for_lookup(ngram_text)

            if normalized in term_set or normalized_with_dot in term_set:
                # Encontrou um match!
                start_pos = ngram_tokens[0].start()
                end_pos = ngram_tokens[-1].end()

                # Verificar se já está em itálico
                already_italic = self._is_range_italic(paragraph, run_map, start_pos, end_pos)

                match = ForeignWordMatch(
                    term=normalized if normalized in term_set else normalized_with_dot,
                    original_text=ngram_text,
                    paragraph_index=paragraph_index,
                    already_italic=already_italic,
                )
                matches.append(match)

                if not already_italic:
                    # Aplicar itálico ao range
                    self._apply_italic_to_range(paragraph, run_map, start_pos, end_pos)
                    # Recalcular run_map pois splits podem ter alterado os runs
                    run_map = self._build_run_map(paragraph)

        return matches

    def _build_run_map(self, paragraph: Paragraph) -> list[tuple[int, int, int]]:
        """Constrói mapeamento de posição de caractere para runs.

        Returns:
            Lista de tuplas (run_index, start_char, end_char) ordenadas por posição.
        """
        run_map: list[tuple[int, int, int]] = []
        char_offset = 0
        for run_idx, run in enumerate(paragraph.runs):
            run_len = len(run.text)
            if run_len > 0:
                run_map.append((run_idx, char_offset, char_offset + run_len))
            char_offset += run_len
        return run_map

    def _is_range_italic(
        self,
        paragraph: Paragraph,
        run_map: list[tuple[int, int, int]],
        start_pos: int,
        end_pos: int,
    ) -> bool:
        """Verifica se todo o range de texto já está em itálico.

        Args:
            paragraph: Parágrafo python-docx.
            run_map: Mapeamento de posições para runs.
            start_pos: Posição inicial no texto completo.
            end_pos: Posição final no texto completo.

        Returns:
            True se todo o range está em itálico.
        """
        for run_idx, run_start, run_end in run_map:
            # Verificar se esse run sobrepõe o range
            overlap_start = max(start_pos, run_start)
            overlap_end = min(end_pos, run_end)

            if overlap_start < overlap_end:
                run = paragraph.runs[run_idx]
                if not run.italic:
                    return False

        return True

    def _apply_italic_to_range(
        self,
        paragraph: Paragraph,
        run_map: list[tuple[int, int, int]],
        start_pos: int,
        end_pos: int,
    ) -> None:
        """Aplica itálico a um range de caracteres no parágrafo.

        Divide runs conforme necessário para aplicar itálico apenas ao
        trecho correspondente ao termo estrangeiro.

        Args:
            paragraph: Parágrafo python-docx.
            run_map: Mapeamento de posições para runs.
            start_pos: Posição inicial no texto completo.
            end_pos: Posição final no texto completo.
        """
        # Coletar os runs que precisam ser modificados
        runs_to_process: list[tuple[int, int, int]] = []
        for run_idx, run_start, run_end in run_map:
            overlap_start = max(start_pos, run_start)
            overlap_end = min(end_pos, run_end)
            if overlap_start < overlap_end:
                runs_to_process.append((run_idx, run_start, run_end))

        if not runs_to_process:
            return

        # Processar de trás para frente para não invalidar índices
        for run_idx, run_start, run_end in reversed(runs_to_process):
            run = paragraph.runs[run_idx]
            overlap_start = max(start_pos, run_start)
            overlap_end = min(end_pos, run_end)

            # Posições relativas ao run
            rel_start = overlap_start - run_start
            rel_end = overlap_end - run_start

            if rel_start == 0 and rel_end == len(run.text):
                # Run inteiro é o match — basta aplicar itálico
                run.italic = True
            else:
                # Precisa dividir o run
                self._split_run_and_italicize(paragraph, run_idx, rel_start, rel_end)

    def _split_run_and_italicize(
        self,
        paragraph: Paragraph,
        run_index: int,
        start: int,
        end: int,
    ) -> None:
        """Divide um run em até 3 partes e aplica itálico à parte do meio.

        Args:
            paragraph: Parágrafo python-docx.
            run_index: Índice do run a dividir.
            start: Posição inicial dentro do run (relativa).
            end: Posição final dentro do run (relativa).
        """
        run = paragraph.runs[run_index]
        original_text = run.text
        before_text = original_text[:start]
        target_text = original_text[start:end]
        after_text = original_text[end:]

        # Obter o elemento XML do run e do parágrafo
        run_element = run._r
        paragraph_element = paragraph._p

        # Copiar propriedades do run original para os novos runs
        original_rpr = run_element.find(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rPr"
        )

        # Criar runs: antes (sem itálico), target (com itálico), depois (sem itálico)
        from docx.oxml.ns import qn
        from lxml import etree

        parts: list[tuple[str, bool]] = []
        if before_text:
            parts.append((before_text, False))
        if target_text:
            parts.append((target_text, True))
        if after_text:
            parts.append((after_text, False))

        # Remover o run original
        parent = run_element.getparent()
        run_position = list(parent).index(run_element)

        # Inserir novos runs na posição do original
        new_elements = []
        for text, apply_italic in parts:
            new_r = deepcopy(run_element)
            # Definir o texto
            t_elem = new_r.find(qn("w:t"))
            if t_elem is None:
                t_elem = etree.SubElement(new_r, qn("w:t"))
            t_elem.text = text
            # Preservar espaços
            if text.startswith(" ") or text.endswith(" "):
                t_elem.set(qn("xml:space"), "preserve")

            # Aplicar ou remover itálico conforme necessário
            rpr = new_r.find(qn("w:rPr"))
            if rpr is None:
                rpr = etree.SubElement(new_r, qn("w:rPr"))
                new_r.insert(0, rpr)

            italic_elem = rpr.find(qn("w:i"))
            if apply_italic:
                if italic_elem is None:
                    etree.SubElement(rpr, qn("w:i"))
            else:
                if italic_elem is not None:
                    rpr.remove(italic_elem)
                # Também remover w:iCs se presente
                ics_elem = rpr.find(qn("w:iCs"))
                if ics_elem is not None:
                    rpr.remove(ics_elem)

            new_elements.append(new_r)

        # Remover run original e inserir novos
        parent.remove(run_element)
        for i, elem in enumerate(new_elements):
            parent.insert(run_position + i, elem)
