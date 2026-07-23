"""Montador de documento de tese completa no formato FUCAPE.

Contém a classe ThesisAssembler que orquestra a montagem do
documento final a partir do ThesisMapping e dos metadados,
respeitando a ordem de seções obrigatória do template FUCAPE.

Também contém funcionalidade de atualização incremental — substituição
de um artigo específico mantendo o restante do documento intacto.
"""

from __future__ import annotations

import copy
import re
from typing import Optional

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

from integratese.models.config import TemplateConfig
from integratese.models.document import (
    ArticleContent,
    Paragraph,
    Section,
)
from integratese.models.mapping import ThesisMapping
from integratese.models.metadata import Metadata
from integratese.references.numbering import renumber_article_elements


# Ordem obrigatória das seções pré-textuais e textuais da tese FUCAPE
THESIS_SECTION_ORDER: list[str] = [
    "capa",
    "folha_de_rosto",
    "ficha_catalografica",
    "folha_de_aprovacao",
    "dedicatoria",
    "agradecimentos",
    "epigrafe",
    "resumo",
    "abstract",
    "listas",
    "sumario",
    "introducao",
    "artigos",
    "conclusao",
]


class ThesisAssembler:
    """Monta o documento final de tese no formato FUCAPE.

    Orquestra a inserção de seções pré-textuais, textuais e pós-textuais
    na ordem correta, delegando a geração de conteúdo específico
    (capa, sumário, listas) para métodos internos.

    Args:
        config: Configuração de estilos do template. Usa defaults FUCAPE se None.
    """

    def __init__(self, config: Optional[TemplateConfig] = None) -> None:
        self.config = config or TemplateConfig()

    def assemble_thesis(
        self,
        mapping: ThesisMapping,
        metadata: Metadata,
        articles: Optional[list[ArticleContent]] = None,
        introduction_paragraphs: Optional[list[Paragraph]] = None,
        conclusion_paragraphs: Optional[list[Paragraph]] = None,
    ) -> Document:
        """Monta o documento completo da tese na ordem FUCAPE.

        Respeita o perfil configurado nos metadados:
        - "defesa": todos os elementos obrigatórios são requeridos
        - "qualificacao": resumo, abstract, introdução e conclusão são opcionais

        Args:
            mapping: Mapeamento de documentos fonte para seções.
            metadata: Metadados da tese (autor, título, banca, etc.).
            articles: Lista de conteúdos de artigos já parseados.
            introduction_paragraphs: Parágrafos da introdução geral.
            conclusion_paragraphs: Parágrafos da conclusão geral.

        Returns:
            Documento Word (python-docx Document) montado.

        Raises:
            ValueError: Se o perfil "defesa" está selecionado e elementos
                obrigatórios estão ausentes.
        """
        doc = Document()
        articles = articles or []
        introduction_paragraphs = introduction_paragraphs or []
        conclusion_paragraphs = conclusion_paragraphs or []

        # Validar elementos obrigatórios conforme perfil
        profile_errors = self._validate_profile(
            metadata, introduction_paragraphs, conclusion_paragraphs
        )
        if profile_errors:
            raise ValueError(
                "Elementos obrigatórios ausentes para o perfil "
                f"'{metadata.perfil}': " + "; ".join(profile_errors)
            )

        # Aplicar margens do template
        self._apply_page_setup(doc)

        # Seções pré-textuais
        self._add_capa(doc, metadata)
        self._add_folha_de_rosto(doc, metadata)
        self._add_ficha_catalografica(doc, metadata)
        self._add_folha_de_aprovacao(doc, metadata)
        self._add_dedicatoria(doc, metadata)
        self._add_agradecimentos(doc, mapping)
        self._add_epigrafe(doc, mapping)

        # Resumo e Abstract — opcionais em qualificação
        if metadata.perfil == "qualificacao":
            if metadata.resumo and metadata.resumo.strip():
                self._add_resumo(doc, metadata)
            if metadata.abstract and metadata.abstract.strip():
                self._add_abstract(doc, metadata)
        else:
            self._add_resumo(doc, metadata)
            self._add_abstract(doc, metadata)

        self._add_listas_placeholder(doc)
        self._add_sumario_placeholder(doc)

        # Parte textual — introdução opcional em qualificação
        if metadata.perfil == "qualificacao":
            if introduction_paragraphs:
                self._add_introducao(doc, introduction_paragraphs)
        else:
            self._add_introducao(doc, introduction_paragraphs)

        # Artigos na ordem configurada
        ordered_articles = self._get_ordered_articles(
            articles, metadata, mapping
        )
        for idx, article in enumerate(ordered_articles, start=1):
            self._add_article(doc, article, idx)

        # Conclusão — opcional em qualificação
        if metadata.perfil == "qualificacao":
            if conclusion_paragraphs:
                self._add_conclusao(doc, conclusion_paragraphs)
        else:
            self._add_conclusao(doc, conclusion_paragraphs)

        return doc

    def _validate_profile(
        self,
        metadata: Metadata,
        introduction_paragraphs: list[Paragraph],
        conclusion_paragraphs: list[Paragraph],
    ) -> list[str]:
        """Valida elementos obrigatórios conforme o perfil selecionado.

        Para o perfil "defesa", todos os elementos são obrigatórios.
        Para o perfil "qualificacao", resumo, abstract, introdução e conclusão
        são opcionais.

        Args:
            metadata: Metadados com perfil configurado.
            introduction_paragraphs: Parágrafos da introdução.
            conclusion_paragraphs: Parágrafos da conclusão.

        Returns:
            Lista de mensagens de erro. Vazia se tudo é válido.
        """
        if metadata.perfil != "defesa":
            return []

        errors: list[str] = []

        if not metadata.resumo or not metadata.resumo.strip():
            errors.append("Resumo geral é obrigatório no perfil 'defesa'")

        if not metadata.abstract or not metadata.abstract.strip():
            errors.append("Abstract é obrigatório no perfil 'defesa'")

        # Introdução e conclusão são obrigatórias na defesa, mas se
        # não foram fornecidas como parágrafos, o sistema ainda gera
        # a seção com título (conforme comportamento existente).
        # A validação real será feita pelo Validator.

        return errors

    def replace_article(
        self,
        doc: Document,
        article_index: int,
        new_article: ArticleContent,
        total_articles: int,
    ) -> Document:
        """Substitui um artigo específico no documento existente mantendo o restante intacto.

        Implementa atualização incremental: localiza as fronteiras do artigo
        indicado, remove seus parágrafos e insere o novo conteúdo no mesmo local.
        Renumera os elementos do artigo atualizado e marca o sumário para
        atualização automática.

        Os Campos_Zotero dos demais artigos permanecem inalterados pois
        apenas os parágrafos do artigo substituído são removidos e recriados.

        Args:
            doc: Documento Word existente (tese já montada).
            article_index: Índice do artigo a substituir (1-indexed).
            new_article: Novo conteúdo do artigo.
            total_articles: Número total de artigos na tese.

        Returns:
            Documento Word com o artigo substituído.

        Raises:
            ValueError: Se article_index estiver fora do intervalo válido.
        """
        if article_index < 1 or article_index > total_articles:
            raise ValueError(
                f"article_index deve estar entre 1 e {total_articles}, "
                f"recebeu: {article_index}"
            )

        # Renumerar elementos do novo artigo
        renumber_article_elements(new_article)

        # Sincronizar runs com os textos renumerados
        self._sync_runs_after_renumbering(new_article)

        # Encontrar as fronteiras do artigo no documento
        start_idx, end_idx = self._find_article_boundaries(
            doc, article_index, total_articles
        )

        if start_idx is None:
            raise ValueError(
                f"Não foi possível localizar o artigo {article_index} no documento."
            )

        # Remover parágrafos do artigo antigo
        self._remove_paragraphs(doc, start_idx, end_idx)

        # Inserir novo artigo na posição do antigo
        self._insert_article_at(doc, start_idx, new_article, article_index)

        # Marcar o documento para atualização do TOC ao abrir
        self._mark_toc_for_update(doc)

        return doc

    def _find_article_boundaries(
        self,
        doc: Document,
        article_index: int,
        total_articles: int,
    ) -> tuple[Optional[int], Optional[int]]:
        """Encontra os índices de início e fim de um artigo no documento.

        Os artigos são delimitados pelos títulos (Seção Primária em uppercase)
        que aparecem após a INTRODUÇÃO. O final do artigo é o início do
        próximo artigo, a CONCLUSÃO, ou o fim do documento.

        Args:
            doc: Documento Word.
            article_index: Índice do artigo (1-indexed).
            total_articles: Número total de artigos no documento.

        Returns:
            Tupla (start_idx, end_idx) com os índices de parágrafos.
            end_idx é exclusivo (primeiro parágrafo do próximo bloco).
            Retorna (None, None) se não encontrar.
        """
        paragraphs = doc.paragraphs
        article_starts: list[int] = []

        # Encontrar onde a introdução termina e os artigos começam
        # Usamos a PRIMEIRA ocorrência de "INTRODUÇÃO" bold (título da tese),
        # não as eventuais subseções internas dos artigos.
        intro_idx: Optional[int] = None
        conclusao_idx: Optional[int] = None

        for i, p in enumerate(paragraphs):
            text = p.text.strip()
            if text == "INTRODUÇÃO" and intro_idx is None:
                # Apenas a primeira ocorrência bold = título da tese
                has_bold = any(r.bold for r in p.runs)
                if has_bold:
                    intro_idx = i
            elif text == "CONCLUSÃO":
                # A última CONCLUSÃO bold é a da tese (após todos os artigos)
                has_bold = any(r.bold for r in p.runs)
                if has_bold:
                    conclusao_idx = i

        if intro_idx is None:
            return (None, None)

        # Após a introdução, procurar títulos de artigos (Seção Primária)
        # Os artigos estão entre INTRODUÇÃO e CONCLUSÃO
        search_start = intro_idx + 1
        search_end = conclusao_idx if conclusao_idx is not None else len(paragraphs)

        for i in range(search_start, search_end):
            p = paragraphs[i]
            # Detectar título de artigo: parágrafo com texto em maiúsculas
            # que tem formatação de Heading (bold) e é suficientemente longo
            # para ser um título de artigo (não é subtítulo de seção interna)
            if self._is_article_title_paragraph(p, paragraphs, i, search_start):
                article_starts.append(i)

        if not article_starts or article_index > len(article_starts):
            return (None, None)

        start_idx = article_starts[article_index - 1]

        # O fim é o próximo artigo, a CONCLUSÃO, ou o fim do documento
        if article_index < len(article_starts):
            end_idx = article_starts[article_index]
        elif conclusao_idx is not None:
            end_idx = conclusao_idx
        else:
            end_idx = len(paragraphs)

        return (start_idx, end_idx)

    def _is_article_title_paragraph(
        self,
        paragraph,
        all_paragraphs: list,
        current_idx: int,
        search_start: int,
    ) -> bool:
        """Determina se um parágrafo é o título de um artigo.

        Heurística: o parágrafo é título de artigo se:
        1. Está em uppercase (ou quase)
        2. Tem runs em bold
        3. Não é um título de subseção do artigo (RESUMO, REFERÊNCIAS, etc.)
        4. Não está vazio

        Args:
            paragraph: O parágrafo a verificar.
            all_paragraphs: Lista de todos os parágrafos.
            current_idx: Índice do parágrafo atual.
            search_start: Índice do início da busca (após introdução).

        Returns:
            True se o parágrafo parece ser um título de artigo.
        """
        text = paragraph.text.strip()

        if not text:
            return False

        # Títulos que NÃO são títulos de artigos (são seções internas)
        non_article_titles = {
            "RESUMO", "ABSTRACT", "INTRODUÇÃO", "REFERÊNCIAS",
            "CONCLUSÃO", "CONCLUSÕES", "METODOLOGIA",
            "RESULTADOS", "RESULTADOS E DISCUSSÃO",
            "REFERENCIAL TEÓRICO", "REVISÃO DE LITERATURA",
            "REVISÃO DA LITERATURA",
            "DISCUSSÃO", "CONSIDERAÇÕES FINAIS",
            "AGRADECIMENTOS", "SUMÁRIO", "FOLHA DE APROVAÇÃO",
        }

        # Verificar se começa com APÊNDICE ou ANEXO
        if text.startswith("APÊNDICE") or text.startswith("ANEXO"):
            return False

        if text in non_article_titles:
            return False

        # Verificar se está em uppercase
        if not text.isupper():
            return False

        # Verificar se tem bold nos runs
        has_bold = False
        for run in paragraph.runs:
            if run.bold:
                has_bold = True
                break

        if not has_bold:
            return False

        # Filtro adicional: um título de artigo tipicamente tem mais de
        # 3 palavras (para distinguir de seções como "ANÁLISE DE DADOS")
        # Mas isso é uma heurística frágil — priorizamos a detecção via
        # posição: o primeiro título bold uppercase após a introdução/
        # page break tende a ser um artigo
        return True

    def _remove_paragraphs(self, doc: Document, start_idx: int, end_idx: int) -> None:
        """Remove parágrafos do documento por índice.

        Remove os elementos XML correspondentes aos parágrafos no intervalo
        [start_idx, end_idx) diretamente do body do documento.

        Args:
            doc: Documento Word.
            start_idx: Índice do primeiro parágrafo a remover (inclusivo).
            end_idx: Índice do último parágrafo a remover (exclusivo).
        """
        body = doc.element.body
        paragraphs = doc.paragraphs

        # Coletar os elementos XML a remover
        elements_to_remove = []
        for i in range(start_idx, min(end_idx, len(paragraphs))):
            elements_to_remove.append(paragraphs[i]._p)

        # Remover do body
        for elem in elements_to_remove:
            body.remove(elem)

    def _insert_article_at(
        self,
        doc: Document,
        position_idx: int,
        article: ArticleContent,
        article_index: int,
    ) -> None:
        """Insere um artigo em uma posição específica no documento.

        Cria os parágrafos do artigo e os insere antes do parágrafo
        que agora está na posição `position_idx` (após remoção do antigo).

        Args:
            doc: Documento Word.
            position_idx: Índice onde inserir (antes do parágrafo nesta posição).
            article: Conteúdo do novo artigo.
            article_index: Número do artigo (1-indexed).
        """
        body = doc.element.body

        # Determinar o elemento de referência para inserção
        paragraphs = doc.paragraphs
        if position_idx < len(paragraphs):
            reference_element = paragraphs[position_idx]._p
        else:
            reference_element = None

        # Construir parágrafos do artigo em um documento temporário
        temp_doc = Document()
        self._add_article(temp_doc, article, article_index)

        # Transferir parágrafos do doc temporário para o doc principal
        temp_body = temp_doc.element.body
        temp_elements = list(temp_body)

        for elem in temp_elements:
            # Deep copy do elemento para o novo documento
            new_elem = copy.deepcopy(elem)
            if reference_element is not None:
                body.insert(body.index(reference_element), new_elem)
            else:
                body.append(new_elem)

    def _sync_runs_after_renumbering(self, article: ArticleContent) -> None:
        """Sincroniza os textos dos runs com o texto do parágrafo após renumeração.

        O módulo de renumeração modifica `paragraph.text` mas não os runs
        individuais. Este método propaga as alterações para que a inserção
        no documento Word use os valores renumerados.

        Para parágrafos com um único run, substitui diretamente.
        Para parágrafos com múltiplos runs, reconstrói o texto distribuindo-o.

        Args:
            article: Artigo com parágrafos já renumerados em `.text`.
        """
        from integratese.references.numbering import _get_all_article_paragraphs

        all_paragraphs = _get_all_article_paragraphs(article)
        for para in all_paragraphs:
            if not para.runs:
                continue
            # Se o parágrafo tem um único run, sincronizar diretamente
            if len(para.runs) == 1:
                para.runs[0].text = para.text
            else:
                # Para múltiplos runs, recalcular o texto concatenado dos runs
                # e comparar com o texto renumerado do parágrafo
                old_concat = "".join(r.text for r in para.runs)
                if old_concat != para.text:
                    # Redistribuir o novo texto no primeiro run, limpar os demais
                    para.runs[0].text = para.text
                    for run in para.runs[1:]:
                        run.text = ""

    def _mark_toc_for_update(self, doc: Document) -> None:
        """Marca o documento para que o Word atualize o TOC ao abrir.

        Adiciona ou atualiza a propriedade updateFields nas settings do
        documento, forçando a atualização do sumário na próxima abertura.

        Args:
            doc: Documento Word.
        """
        settings_element = doc.settings.element

        existing = settings_element.find(qn("w:updateFields"))
        if existing is not None:
            existing.set(qn("w:val"), "true")
        else:
            from docx.oxml import OxmlElement
            update_fields = OxmlElement("w:updateFields")
            update_fields.set(qn("w:val"), "true")
            settings_element.append(update_fields)

    def get_section_order(self) -> list[str]:
        """Retorna a ordem obrigatória das seções da tese FUCAPE.

        Returns:
            Lista de nomes de seções na ordem em que aparecem no documento.
        """
        return list(THESIS_SECTION_ORDER)

    # ------------------------------------------------------------------
    # Configuração de página
    # ------------------------------------------------------------------

    def _apply_page_setup(self, doc: Document) -> None:
        """Aplica margens e formato A4 ao documento."""
        for section in doc.sections:
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            section.top_margin = Cm(self.config.margin_top)
            section.bottom_margin = Cm(self.config.margin_bottom)
            section.left_margin = Cm(self.config.margin_left)
            section.right_margin = Cm(self.config.margin_right)

    # ------------------------------------------------------------------
    # Seções pré-textuais
    # ------------------------------------------------------------------

    def _add_capa(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona a página de capa."""
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(metadata.unidade.upper())
        run.bold = True
        run.font.name = self.config.heading_font
        run.font.size = Pt(self.config.heading_size)

        # Autor (após espaçamentos)
        p_autor = doc.add_paragraph()
        p_autor.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_autor = p_autor.add_run(metadata.autor.upper())
        run_autor.bold = True
        run_autor.font.name = self.config.heading_font
        run_autor.font.size = Pt(self.config.heading_size)

        # Título
        p_titulo = doc.add_paragraph()
        p_titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        titulo_text = metadata.titulo.upper()
        if metadata.subtitulo:
            titulo_text += f": {metadata.subtitulo}"
        run_titulo = p_titulo.add_run(titulo_text)
        run_titulo.bold = True
        run_titulo.font.name = self.config.heading_font
        run_titulo.font.size = Pt(self.config.heading_size)

        # Cidade e Ano
        p_cidade = doc.add_paragraph()
        p_cidade.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_cidade = p_cidade.add_run(metadata.cidade.upper())
        run_cidade.bold = True
        run_cidade.font.name = self.config.heading_font
        run_cidade.font.size = Pt(self.config.heading_size)

        p_ano = doc.add_paragraph()
        p_ano.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_ano = p_ano.add_run(str(metadata.ano))
        run_ano.bold = True
        run_ano.font.name = self.config.heading_font
        run_ano.font.size = Pt(self.config.heading_size)

        # Quebra de página após capa
        doc.add_page_break()

    def _add_folha_de_rosto(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona a folha de rosto."""
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(metadata.autor.upper())
        run.bold = True
        run.font.name = self.config.heading_font
        run.font.size = Pt(self.config.heading_size)

        p_titulo = doc.add_paragraph()
        p_titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        titulo_text = metadata.titulo.upper()
        if metadata.subtitulo:
            titulo_text += f": {metadata.subtitulo}"
        run_titulo = p_titulo.add_run(titulo_text)
        run_titulo.bold = True
        run_titulo.font.name = self.config.heading_font
        run_titulo.font.size = Pt(self.config.heading_size)

        # Natureza do trabalho
        natureza = (
            f"Tese apresentada ao {metadata.programa} da "
            f"{metadata.unidade} como requisito parcial para "
            f"obtenção do título de Doutor."
        )
        p_nat = doc.add_paragraph()
        p_nat.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run_nat = p_nat.add_run(natureza)
        run_nat.font.name = self.config.body_font
        run_nat.font.size = Pt(self.config.body_size)

        # Orientador
        p_orient = doc.add_paragraph()
        run_orient = p_orient.add_run(f"Orientador: {metadata.orientador}")
        run_orient.font.name = self.config.body_font
        run_orient.font.size = Pt(self.config.body_size)

        # Cidade e Ano
        p_local = doc.add_paragraph()
        p_local.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_local = p_local.add_run(f"{metadata.cidade.upper()}\n{metadata.ano}")
        run_local.bold = True
        run_local.font.name = self.config.heading_font
        run_local.font.size = Pt(self.config.heading_size)

        doc.add_page_break()

    def _add_ficha_catalografica(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona placeholder para ficha catalográfica (opcional)."""
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("[FICHA CATALOGRÁFICA]")
        run.font.name = self.config.body_font
        run.font.size = Pt(self.config.body_size)
        doc.add_page_break()

    def _add_folha_de_aprovacao(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona a folha de aprovação com dados da banca."""
        # Título
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("FOLHA DE APROVAÇÃO")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        # Autor e título
        p_autor = doc.add_paragraph()
        run_autor = p_autor.add_run(metadata.autor)
        run_autor.font.name = self.config.body_font
        run_autor.font.size = Pt(self.config.body_size)

        p_titulo = doc.add_paragraph()
        titulo_text = metadata.titulo
        if metadata.subtitulo:
            titulo_text += f": {metadata.subtitulo}"
        run_titulo = p_titulo.add_run(titulo_text)
        run_titulo.bold = True
        run_titulo.font.name = self.config.body_font
        run_titulo.font.size = Pt(self.config.body_size)

        # Membros da banca
        for membro in metadata.banca:
            p_membro = doc.add_paragraph()
            run_membro = p_membro.add_run(
                f"{membro.nome} — {membro.titulacao} — {membro.instituicao}"
            )
            run_membro.font.name = self.config.body_font
            run_membro.font.size = Pt(self.config.body_size)

        doc.add_page_break()

    def _add_dedicatoria(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona página de dedicatória (opcional).

        Posicionamento: texto a 15cm da margem superior, recuado 10cm da esquerda.
        Sem título na página.
        """
        # Página de dedicatória é opcional — adicionamos placeholder
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run("[DEDICATÓRIA]")
        run.font.name = self.config.body_font
        run.font.size = Pt(self.config.body_size)
        doc.add_page_break()

    def _add_agradecimentos(self, doc: Document, mapping: ThesisMapping) -> None:
        """Adiciona página de agradecimentos (opcional)."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("AGRADECIMENTOS")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        if mapping.acknowledgments:
            p = doc.add_paragraph()
            run = p.add_run("[Conteúdo de agradecimentos do documento fonte]")
            run.font.name = self.config.body_font
            run.font.size = Pt(self.config.body_size)

        doc.add_page_break()

    def _add_epigrafe(self, doc: Document, mapping: ThesisMapping) -> None:
        """Adiciona página de epígrafe (opcional).

        Posicionamento: texto a 2cm da margem inferior, recuado 7cm da esquerda.
        Sem título na página.
        """
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run("[EPÍGRAFE]")
        run.font.name = self.config.body_font
        run.font.size = Pt(self.config.body_size)
        doc.add_page_break()

    def _add_resumo(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona a seção de resumo geral."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("RESUMO")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        p_resumo = doc.add_paragraph()
        p_resumo.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_resumo.paragraph_format.line_spacing = 1.5
        p_resumo.paragraph_format.first_line_indent = Cm(0)
        run_resumo = p_resumo.add_run(metadata.resumo)
        run_resumo.font.name = self.config.body_font
        run_resumo.font.size = Pt(self.config.body_size)

        # Palavras-chave
        p_kw = doc.add_paragraph()
        p_kw.paragraph_format.line_spacing = 1.5
        p_kw.paragraph_format.first_line_indent = Cm(0)
        kw_text = "Palavras-chave: " + "; ".join(metadata.palavras_chave) + "."
        run_kw = p_kw.add_run(kw_text)
        run_kw.font.name = self.config.body_font
        run_kw.font.size = Pt(self.config.body_size)

        doc.add_page_break()

    def _add_abstract(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona a seção de abstract.

        Posiciona o abstract após o resumo. Se há idiomas adicionais,
        posiciona os resumos adicionais após o abstract (Requisito 26.2).
        """
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("ABSTRACT")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        p_abstract = doc.add_paragraph()
        p_abstract.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_abstract.paragraph_format.line_spacing = 1.5
        p_abstract.paragraph_format.first_line_indent = Cm(0)
        run_abstract = p_abstract.add_run(metadata.abstract)
        run_abstract.font.name = self.config.body_font
        run_abstract.font.size = Pt(self.config.body_size)

        # Keywords
        p_kw = doc.add_paragraph()
        p_kw.paragraph_format.line_spacing = 1.5
        p_kw.paragraph_format.first_line_indent = Cm(0)
        kw_text = "Keywords: " + "; ".join(metadata.keywords) + "."
        run_kw = p_kw.add_run(kw_text)
        run_kw.font.name = self.config.body_font
        run_kw.font.size = Pt(self.config.body_size)

        # Idiomas adicionais — posicionados após Abstract (Requisito 26.2)
        if metadata.idiomas_adicionais:
            for idioma_info in metadata.idiomas_adicionais:
                doc.add_page_break()
                self._add_resumo_adicional(doc, idioma_info)

        doc.add_page_break()

    def _add_resumo_adicional(self, doc: Document, idioma_info: dict) -> None:
        """Adiciona um resumo em idioma adicional.

        Formatação conforme normas FUCAPE (Requisito 26):
        - Título centralizado, negrito, maiúsculas, Arial 12
        - Texto justificado, espaçamento 1,5 entre linhas
        - Palavras-chave correspondentes ao idioma
        """
        idioma = idioma_info.get("idioma", "").upper()
        resumo_text = idioma_info.get("resumo", "")
        palavras = idioma_info.get("palavras_chave", [])

        # Determinar título conforme idioma
        IDIOMA_TITLES: dict[str, str] = {
            "ES": "RESUMEN",
            "FR": "RÉSUMÉ",
            "DE": "ZUSAMMENFASSUNG",
            "IT": "RIASSUNTO",
        }
        IDIOMA_KW_LABELS: dict[str, str] = {
            "ES": "Palabras clave",
            "FR": "Mots-clés",
            "DE": "Schlüsselwörter",
            "IT": "Parole chiave",
        }

        title_text = IDIOMA_TITLES.get(idioma, f"RESUMO ({idioma})")
        kw_label = IDIOMA_KW_LABELS.get(idioma, "Palavras-chave")

        # Título — centralizado, negrito, maiúsculas, Arial 12
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run(title_text)
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        # Texto — justificado, espaçamento 1,5
        p_text = doc.add_paragraph()
        p_text.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_text.paragraph_format.line_spacing = 1.5
        run_text = p_text.add_run(resumo_text)
        run_text.font.name = self.config.body_font
        run_text.font.size = Pt(self.config.body_size)

        # Palavras-chave correspondentes ao idioma
        if palavras:
            p_kw = doc.add_paragraph()
            p_kw.paragraph_format.line_spacing = 1.5
            kw_text = f"{kw_label}: " + "; ".join(palavras) + "."
            run_kw = p_kw.add_run(kw_text)
            run_kw.font.name = self.config.body_font
            run_kw.font.size = Pt(self.config.body_size)

    def _add_listas_placeholder(self, doc: Document) -> None:
        """Adiciona placeholder para listas (ilustrações, tabelas).

        A geração real de listas é delegada ao ListGenerator
        após a montagem completa do documento.
        """
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("[LISTAS — geradas após montagem completa]")
        run.font.name = self.config.body_font
        run.font.size = Pt(self.config.body_size)
        doc.add_page_break()

    def _add_sumario_placeholder(self, doc: Document) -> None:
        """Adiciona placeholder para sumário.

        O sumário real (campo TOC do Word) é gerado pelo TocGenerator
        após a montagem completa do documento.
        """
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("SUMÁRIO")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        p = doc.add_paragraph()
        run = p.add_run("[Campo TOC será inserido pelo TocGenerator]")
        run.font.name = self.config.body_font
        run.font.size = Pt(self.config.body_size)
        doc.add_page_break()

    # ------------------------------------------------------------------
    # Parte textual
    # ------------------------------------------------------------------

    def _add_introducao(
        self, doc: Document, paragraphs: list[Paragraph]
    ) -> None:
        """Adiciona a introdução geral da tese."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run_title = p_title.add_run("INTRODUÇÃO")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        self._insert_paragraphs(doc, paragraphs)
        doc.add_page_break()

    def _add_conclusao(
        self, doc: Document, paragraphs: list[Paragraph]
    ) -> None:
        """Adiciona a conclusão geral da tese."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run_title = p_title.add_run("CONCLUSÃO")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        self._insert_paragraphs(doc, paragraphs)

    # ------------------------------------------------------------------
    # Inserção de artigos
    # ------------------------------------------------------------------

    def _add_article(
        self, doc: Document, article: ArticleContent, index: int
    ) -> None:
        """Insere um artigo completo com sua estrutura interna.

        Estrutura do artigo:
        1. Título do artigo (Seção Primária)
        2. Resumo do artigo + palavras-chave
        3. Seções do artigo (introdução, referencial, metodologia, etc.)
        4. Referências do artigo
        5. Apêndices do artigo
        6. Anexos do artigo

        Args:
            doc: Documento Word em construção.
            article: Conteúdo do artigo já parseado.
            index: Número do artigo (1-indexed).
        """
        # Título do artigo como Seção Primária
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
        title_text = article.title.upper()
        run_title = p_title.add_run(title_text)
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        # Resumo do artigo
        if article.resumo:
            self._add_article_resumo(doc, article)

        # Seções do artigo
        for section in article.sections:
            self._add_section(doc, section)

        # Referências do artigo
        if article.references:
            self._add_article_references(doc, article.references)

        # Apêndices do artigo
        if article.appendices:
            self._add_article_appendices(doc, article.appendices, index)

        # Anexos do artigo
        if article.annexes:
            self._add_article_annexes(doc, article.annexes, index)

        doc.add_page_break()

    def _add_article_resumo(
        self, doc: Document, article: ArticleContent
    ) -> None:
        """Adiciona resumo e palavras-chave do artigo."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run_title = p_title.add_run("RESUMO")
        run_title.bold = False
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        p_resumo = doc.add_paragraph()
        p_resumo.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run_resumo = p_resumo.add_run(article.resumo)
        run_resumo.font.name = self.config.body_font
        run_resumo.font.size = Pt(self.config.body_size)

        if article.palavras_chave:
            p_kw = doc.add_paragraph()
            kw_text = "Palavras-chave: " + "; ".join(article.palavras_chave) + "."
            run_kw = p_kw.add_run(kw_text)
            run_kw.font.name = self.config.body_font
            run_kw.font.size = Pt(self.config.body_size)

    def _add_article_references(
        self, doc: Document, references: list[Paragraph]
    ) -> None:
        """Adiciona seção de referências do artigo."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run_title = p_title.add_run("REFERÊNCIAS")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        self._insert_paragraphs(doc, references)

    def _add_article_appendices(
        self, doc: Document, appendices: list[Section], article_index: int
    ) -> None:
        """Adiciona apêndices do artigo com letras reiniciadas."""
        for i, appendix in enumerate(appendices):
            letter = chr(ord("A") + i)
            p_title = doc.add_paragraph()
            p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
            title_text = f"APÊNDICE {letter} — {appendix.title.upper()}"
            run_title = p_title.add_run(title_text)
            run_title.bold = True
            run_title.font.name = self.config.heading_font
            run_title.font.size = Pt(self.config.heading_size)

            self._insert_paragraphs(doc, appendix.paragraphs)

    def _add_article_annexes(
        self, doc: Document, annexes: list[Section], article_index: int
    ) -> None:
        """Adiciona anexos do artigo com letras reiniciadas."""
        for i, annex in enumerate(annexes):
            letter = chr(ord("A") + i)
            p_title = doc.add_paragraph()
            p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
            title_text = f"ANEXO {letter} — {annex.title.upper()}"
            run_title = p_title.add_run(title_text)
            run_title.bold = True
            run_title.font.name = self.config.heading_font
            run_title.font.size = Pt(self.config.heading_size)

            self._insert_paragraphs(doc, annex.paragraphs)

    # ------------------------------------------------------------------
    # Inserção de seções hierárquicas
    # ------------------------------------------------------------------

    def _add_section(self, doc: Document, section: Section) -> None:
        """Adiciona uma seção e suas subseções recursivamente.

        Aplica formatação de heading conforme o nível hierárquico:
        - Level 1: maiúsculas + negrito (Seção Primária)
        - Level 2: maiúsculas + sem negrito (Seção Secundária)
        - Level 3: sentence case + negrito (Seção Terciária)
        - Level 4: sentence case + sem negrito (Seção Quaternária)
        """
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT

        # Formatar título conforme nível
        if section.level <= 2:
            title_text = section.title.upper()
        else:
            title_text = section.title.capitalize() if section.title else ""

        is_bold = section.level in (1, 3)
        run_title = p_title.add_run(title_text)
        run_title.bold = is_bold
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        # Parágrafos da seção
        self._insert_paragraphs(doc, section.paragraphs)

        # Subseções recursivas
        for subsection in section.subsections:
            self._add_section(doc, subsection)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _insert_paragraphs(
        self, doc: Document, paragraphs: list[Paragraph],
        source_doc: Optional[Document] = None,
    ) -> None:
        """Insere uma lista de parágrafos do modelo interno no documento Word.

        Transfere texto e formatação básica (negrito, itálico, fonte) de cada
        run para o documento destino. Quando o parágrafo contém elementos
        complexos (imagens w:drawing/w:pict ou campos Zotero w:fldChar),
        usa deep copy do XML para preservá-los intactos, and transfers image
        relationships to the target document.
        """
        for para in paragraphs:
            # Se o parágrafo tem XML element com drawings/pictures/fields,
            # use deep copy para preservar imagens e campos Zotero
            if hasattr(para, '_element') and para._element is not None:
                xml_str = para._element.xml if hasattr(para._element, 'xml') else ''
                has_complex_content = (
                    'w:drawing' in xml_str
                    or 'w:pict' in xml_str
                    or 'w:fldChar' in xml_str
                )
                if has_complex_content:
                    new_elem = copy.deepcopy(para._element)
                    # Transfer image relationships if source document is available
                    if source_doc is not None:
                        self._transfer_image_relationships(new_elem, source_doc, doc)
                    doc.element.body.append(new_elem)
                    continue

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

            if para.runs:
                for run_model in para.runs:
                    run = p.add_run(run_model.text)
                    run.bold = run_model.bold
                    run.italic = run_model.italic
                    if run_model.font_name:
                        run.font.name = run_model.font_name
                    else:
                        run.font.name = self.config.body_font
                    if run_model.font_size:
                        run.font.size = Pt(run_model.font_size)
                    else:
                        run.font.size = Pt(self.config.body_size)
            else:
                # Fallback: usar texto do parágrafo diretamente
                run = p.add_run(para.text)
                run.font.name = self.config.body_font
                run.font.size = Pt(self.config.body_size)

    def _transfer_image_relationships(
        self, element, source_doc: Document, target_doc: Document
    ) -> None:
        """Transfer image relationships from source to target document.

        Finds all embedded image references (a:blip r:embed and v:imagedata r:id)
        in the element XML, copies the image parts from the source document to the
        target document, and updates the relationship IDs in the element.

        Args:
            element: The deep-copied XML element containing image references.
            source_doc: Source document that owns the original image relationships.
            target_doc: Target document where images should be added.
        """
        # Handle DrawingML images (a:blip with r:embed)
        blip_tag = qn('a:blip')
        embed_attr = qn('r:embed')
        for blip in element.iter(blip_tag):
            embed_id = blip.get(embed_attr)
            if embed_id:
                try:
                    source_rel = source_doc.part.rels[embed_id]
                    image_part = source_rel.target_part
                    new_rel_id = target_doc.part.relate_to(image_part, source_rel.reltype)
                    blip.set(embed_attr, new_rel_id)
                except (KeyError, AttributeError):
                    pass

        # Handle VML images (v:imagedata with r:id)
        vml_ns = '{urn:schemas-microsoft-com:vml}'
        rid_attr = qn('r:id')
        for imagedata in element.iter(f'{vml_ns}imagedata'):
            rid = imagedata.get(rid_attr)
            if rid:
                try:
                    source_rel = source_doc.part.rels[rid]
                    image_part = source_rel.target_part
                    new_rel_id = target_doc.part.relate_to(image_part, source_rel.reltype)
                    imagedata.set(rid_attr, new_rel_id)
                except (KeyError, AttributeError):
                    pass

        # Handle r:link attributes (linked images, less common)
        link_attr = qn('r:link')
        for blip in element.iter(blip_tag):
            link_id = blip.get(link_attr)
            if link_id:
                try:
                    source_rel = source_doc.part.rels[link_id]
                    image_part = source_rel.target_part
                    new_rel_id = target_doc.part.relate_to(image_part, source_rel.reltype)
                    blip.set(link_attr, new_rel_id)
                except (KeyError, AttributeError):
                    pass

    def _get_ordered_articles(
        self,
        articles: list[ArticleContent],
        metadata: Metadata,
        mapping: ThesisMapping,
    ) -> list[ArticleContent]:
        """Retorna os artigos na ordem configurada pelo usuário.

        Usa `metadata.ordem_artigos` se disponível, caso contrário
        usa a ordem dos artigos no mapping ou a ordem fornecida.

        A numeração de elementos gráficos é independente por artigo,
        garantindo que a reordenação não afeta a numeração interna
        (Requisito 27.3).

        Args:
            articles: Lista de artigos na ordem original.
            metadata: Metadados com possível ordem configurada.
            mapping: Mapeamento com order em cada ArticleMapping.

        Returns:
            Lista de artigos reordenada.
        """
        if not articles:
            return []

        # Se há ordem explícita nos metadados (Requisito 27.1)
        if metadata.ordem_artigos:
            ordered = []
            for idx in metadata.ordem_artigos:
                # idx é 1-indexed, converter para 0-indexed
                if 1 <= idx <= len(articles):
                    ordered.append(articles[idx - 1])
            # Incluir artigos não referenciados na ordem explícita ao final
            referenced_indices = set(metadata.ordem_artigos)
            for i, article in enumerate(articles, start=1):
                if i not in referenced_indices:
                    ordered.append(article)
            return ordered

        # Se há mapeamento com order definido
        if mapping.articles:
            # Criar lista de (order, article_index)
            order_pairs = sorted(
                mapping.articles.items(), key=lambda x: x[1].order
            )
            ordered = []
            for article_key, article_mapping in order_pairs:
                # article_key é 1-indexed
                if 1 <= article_key <= len(articles):
                    ordered.append(articles[article_key - 1])
            if ordered:
                return ordered

        # Ordem padrão: como fornecido
        return articles
