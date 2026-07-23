"""Montador de documento de tese completa no formato FUCAPE.

Contém a classe ThesisAssembler que orquestra a montagem do
documento final a partir do ThesisMapping e dos metadados,
respeitando a ordem de seções obrigatória do template FUCAPE.
"""

from __future__ import annotations

from typing import Optional

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

from integratese.models.config import TemplateConfig
from integratese.models.document import (
    ArticleContent,
    Paragraph,
    Section,
)
from integratese.models.mapping import ThesisMapping
from integratese.models.metadata import Metadata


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

        Args:
            mapping: Mapeamento de documentos fonte para seções.
            metadata: Metadados da tese (autor, título, banca, etc.).
            articles: Lista de conteúdos de artigos já parseados.
            introduction_paragraphs: Parágrafos da introdução geral.
            conclusion_paragraphs: Parágrafos da conclusão geral.

        Returns:
            Documento Word (python-docx Document) montado.
        """
        doc = Document()
        articles = articles or []
        introduction_paragraphs = introduction_paragraphs or []
        conclusion_paragraphs = conclusion_paragraphs or []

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
        self._add_resumo(doc, metadata)
        self._add_abstract(doc, metadata)
        self._add_listas_placeholder(doc)
        self._add_sumario_placeholder(doc)

        # Parte textual
        self._add_introducao(doc, introduction_paragraphs)

        # Artigos na ordem configurada
        ordered_articles = self._get_ordered_articles(
            articles, metadata, mapping
        )
        for idx, article in enumerate(ordered_articles, start=1):
            self._add_article(doc, article, idx)

        # Conclusão
        self._add_conclusao(doc, conclusion_paragraphs)

        return doc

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
        run_resumo = p_resumo.add_run(metadata.resumo)
        run_resumo.font.name = self.config.body_font
        run_resumo.font.size = Pt(self.config.body_size)

        # Palavras-chave
        p_kw = doc.add_paragraph()
        kw_text = "Palavras-chave: " + "; ".join(metadata.palavras_chave) + "."
        run_kw = p_kw.add_run(kw_text)
        run_kw.font.name = self.config.body_font
        run_kw.font.size = Pt(self.config.body_size)

        doc.add_page_break()

    def _add_abstract(self, doc: Document, metadata: Metadata) -> None:
        """Adiciona a seção de abstract."""
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_title = p_title.add_run("ABSTRACT")
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        p_abstract = doc.add_paragraph()
        p_abstract.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run_abstract = p_abstract.add_run(metadata.abstract)
        run_abstract.font.name = self.config.body_font
        run_abstract.font.size = Pt(self.config.body_size)

        # Keywords
        p_kw = doc.add_paragraph()
        kw_text = "Keywords: " + "; ".join(metadata.keywords) + "."
        run_kw = p_kw.add_run(kw_text)
        run_kw.font.name = self.config.body_font
        run_kw.font.size = Pt(self.config.body_size)

        # Idiomas adicionais
        if metadata.idiomas_adicionais:
            for idioma_info in metadata.idiomas_adicionais:
                doc.add_page_break()
                self._add_resumo_adicional(doc, idioma_info)

        doc.add_page_break()

    def _add_resumo_adicional(self, doc: Document, idioma_info: dict) -> None:
        """Adiciona um resumo em idioma adicional."""
        idioma = idioma_info.get("idioma", "").upper()
        resumo_text = idioma_info.get("resumo", "")
        palavras = idioma_info.get("palavras_chave", [])

        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_text = f"RESUMEN" if idioma == "ES" else f"RESUMO ({idioma})"
        run_title = p_title.add_run(title_text)
        run_title.bold = True
        run_title.font.name = self.config.heading_font
        run_title.font.size = Pt(self.config.heading_size)

        p_text = doc.add_paragraph()
        p_text.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run_text = p_text.add_run(resumo_text)
        run_text.font.name = self.config.body_font
        run_text.font.size = Pt(self.config.body_size)

        if palavras:
            p_kw = doc.add_paragraph()
            kw_text = "Palabras clave: " if idioma == "ES" else "Palavras-chave: "
            kw_text += "; ".join(palavras) + "."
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
        self, doc: Document, paragraphs: list[Paragraph]
    ) -> None:
        """Insere uma lista de parágrafos do modelo interno no documento Word.

        Transfere texto e formatação básica (negrito, itálico, fonte) de cada
        run para o documento destino.
        """
        for para in paragraphs:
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

    def _get_ordered_articles(
        self,
        articles: list[ArticleContent],
        metadata: Metadata,
        mapping: ThesisMapping,
    ) -> list[ArticleContent]:
        """Retorna os artigos na ordem configurada pelo usuário.

        Usa `metadata.ordem_artigos` se disponível, caso contrário
        usa a ordem dos artigos no mapping ou a ordem fornecida.

        Args:
            articles: Lista de artigos na ordem original.
            metadata: Metadados com possível ordem configurada.
            mapping: Mapeamento com order em cada ArticleMapping.

        Returns:
            Lista de artigos reordenada.
        """
        if not articles:
            return []

        # Se há ordem explícita nos metadados
        if metadata.ordem_artigos:
            ordered = []
            for idx in metadata.ordem_artigos:
                # idx é 1-indexed, converter para 0-indexed
                if 1 <= idx <= len(articles):
                    ordered.append(articles[idx - 1])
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
