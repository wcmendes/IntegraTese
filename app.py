"""IntegraTese — Interface Web com Streamlit.

Aplicação web para integração de documentos Word em teses de doutorado
seguindo o template FUCAPE. Fornece interface gráfica para os modos
tese, artigo, preview, validação e configurações.
"""

from __future__ import annotations

import io
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import streamlit as st

# ---------------------------------------------------------------------------
# Configuração da página
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="IntegraTese — Integrador de Teses FUCAPE",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# CSS customizado
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    .stApp { max-width: 1200px; margin: 0 auto; }
    .main-header {
        text-align: center;
        padding: 1rem 0;
        border-bottom: 3px solid #3498db;
        margin-bottom: 1.5rem;
    }
    .main-header h1 { color: #2c3e50; margin-bottom: 0.3rem; }
    .main-header p { color: #7f8c8d; font-size: 0.95rem; }
    .validation-card {
        padding: 0.8rem 1rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
        border-left: 4px solid;
    }
    .validation-card.error {
        background: #fdecea;
        border-color: #e74c3c;
    }
    .validation-card.warning {
        background: #fff3cd;
        border-color: #f39c12;
    }
    footer { text-align: center; color: #999; font-size: 0.8rem; margin-top: 2rem; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown("""
<div class="main-header">
    <h1>📄 IntegraTese</h1>
    <p>Integrador de documentos Word para teses de doutorado — Template FUCAPE</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Inicialização do session_state
# ---------------------------------------------------------------------------

if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = []
if "parsed_docs" not in st.session_state:
    st.session_state.parsed_docs = []
if "validation_report" not in st.session_state:
    st.session_state.validation_report = None
if "generated_docx" not in st.session_state:
    st.session_state.generated_docx = None
if "generated_pdf" not in st.session_state:
    st.session_state.generated_pdf = None
if "foreign_terms" not in st.session_state:
    st.session_state.foreign_terms = []

# ---------------------------------------------------------------------------
# Sidebar — Navegação
# ---------------------------------------------------------------------------

with st.sidebar:
    st.image("https://img.shields.io/badge/IntegraTese-v0.1.0-3498db?style=for-the-badge", width=200)
    st.markdown("---")
    page = st.radio(
        "🧭 Navegação",
        ["🎓 Modo Tese", "📝 Modo Artigo", "📐 Template de Revista", "🔍 Preview", "✅ Validação", "⚙️ Configurações"],
        index=0,
    )
    st.markdown("---")
    st.caption("Desenvolvido por William C. Mendes")
    st.caption("[GitHub](https://github.com/wcmendes) · [FUCAPE](https://fucape.br)")


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------


def save_uploaded_files(uploaded) -> list[Path]:
    """Salva arquivos uploaded em diretório temporário e retorna Paths."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="integratese_"))
    paths: list[Path] = []
    for f in uploaded:
        file_path = tmp_dir / f.name
        file_path.write_bytes(f.getvalue())
        paths.append(file_path)
    return paths


def parse_documents(paths: list[Path]):
    """Faz parse dos documentos usando o DocumentParser."""
    from integratese.parser.document_parser import DocumentParser
    parser = DocumentParser()
    return parser.parse_multiple(paths)


def detect_structure(parsed_docs):
    """Detecta estrutura dos documentos via StyleDetector e HeuristicDetector."""
    from integratese.detector import StyleDetector, HeuristicDetector
    style_det = StyleDetector()
    heur_det = HeuristicDetector()
    results = []
    for doc in parsed_docs:
        structure = style_det.detect(doc)
        if structure.confidence < 0.5:
            structure = heur_det.detect(doc)
        results.append(structure)
    return results


def build_metadata_from_form(form_data: dict):
    """Constrói objeto Metadata a partir dos dados do formulário."""
    from integratese.models.metadata import Metadata, BancaMember

    banca_members = []
    for m in form_data.get("banca", []):
        if m.get("nome", "").strip():
            banca_members.append(BancaMember(
                nome=m["nome"],
                titulacao=m.get("titulacao", ""),
                instituicao=m.get("instituicao", ""),
            ))

    return Metadata(
        autor=form_data["autor"],
        titulo=form_data["titulo"],
        orientador=form_data["orientador"],
        programa=form_data.get("programa", "Ciências Contábeis e Administração"),
        unidade=form_data.get("unidade", "FUCAPE VIX"),
        cidade=form_data.get("cidade", "Vitória"),
        ano=form_data.get("ano", datetime.now().year),
        banca=banca_members,
        resumo=form_data.get("resumo", ""),
        palavras_chave=form_data.get("palavras_chave", []),
        abstract=form_data.get("abstract", ""),
        keywords=form_data.get("keywords", []),
        subtitulo=form_data.get("subtitulo"),
        perfil=form_data.get("perfil", "defesa"),
        num_artigos=form_data.get("num_artigos", 3),
        ordem_artigos=form_data.get("ordem_artigos"),
    )


def assemble_thesis(metadata, parsed_docs, structures):
    """Monta a tese usando ThesisAssembler."""
    from integratese.assembler.thesis_assembler import ThesisAssembler
    from integratese.models.mapping import ThesisMapping, ArticleMapping, DocumentRef
    from integratese.models.document import ArticleContent

    assembler = ThesisAssembler()

    # Construir mapping a partir dos documentos detectados
    mapping = ThesisMapping()
    articles: list[ArticleContent] = []
    introduction_paragraphs = []
    conclusion_paragraphs = []

    for idx, (doc, structure) in enumerate(zip(parsed_docs, structures)):
        if structure.detected_type == "article":
            article_idx = len(articles) + 1
            mapping.articles[article_idx] = ArticleMapping(
                source=DocumentRef(path=doc.path),
                title=structure.sections[0].title if structure.sections else doc.path.stem,
                order=article_idx,
            )
            # Construir ArticleContent das seções
            article_content = ArticleContent(
                title=structure.sections[0].title if structure.sections else doc.path.stem,
                sections=structure.sections,
                zotero_fields=doc.zotero_fields,
            )
            articles.append(article_content)
        elif structure.detected_type == "introduction":
            introduction_paragraphs = doc.paragraphs[1:]  # skip the heading
            mapping.introduction = DocumentRef(path=doc.path)
        elif structure.detected_type == "conclusion":
            conclusion_paragraphs = doc.paragraphs[1:]
            mapping.conclusion = DocumentRef(path=doc.path)
        else:
            # Documentos desconhecidos: tratar como artigo
            article_idx = len(articles) + 1
            mapping.articles[article_idx] = ArticleMapping(
                source=DocumentRef(path=doc.path),
                title=doc.path.stem,
                order=article_idx,
            )
            article_content = ArticleContent(
                title=doc.path.stem,
                sections=structure.sections,
                zotero_fields=doc.zotero_fields,
            )
            articles.append(article_content)

    # Aplicar ordem customizada se fornecida
    if metadata.ordem_artigos:
        ordered = []
        for i in metadata.ordem_artigos:
            if 1 <= i <= len(articles):
                ordered.append(articles[i - 1])
        if ordered:
            articles = ordered

    metadata.num_artigos = len(articles)

    # Montar documento
    doc = assembler.assemble_thesis(
        mapping=mapping,
        metadata=metadata,
        articles=articles,
        introduction_paragraphs=introduction_paragraphs,
        conclusion_paragraphs=conclusion_paragraphs,
    )
    return doc


def export_to_pdf(docx_bytes: bytes, filename: str) -> Optional[bytes]:
    """Exporta documento DOCX para PDF via LibreOffice."""
    from integratese.exporter.pdf_exporter import PDFExporter

    exporter = PDFExporter()
    if not exporter.check_libreoffice_available():
        return None

    tmp_dir = Path(tempfile.mkdtemp(prefix="integratese_pdf_"))
    docx_path = tmp_dir / filename
    docx_path.write_bytes(docx_bytes)
    pdf_path = tmp_dir / filename.replace(".docx", ".pdf")

    result = exporter.export(docx_path, pdf_path)
    if result.success and result.output_path and result.output_path.exists():
        return result.output_path.read_bytes()
    return None


def run_validation(parsed_docs, metadata=None):
    """Executa validação nos documentos parseados."""
    from integratese.models.validation import ValidationIssue, ValidationReport, DocumentStatistics
    import time

    all_reports = []

    for doc in parsed_docs:
        start = time.time()
        issues: list = []

        # Heading checker
        try:
            from integratese.validator.heading_checker import HeadingChecker
            hc = HeadingChecker()
            hc_issues = hc.check(doc.headings, doc.paragraphs)
            issues.extend(hc_issues)
        except Exception:
            pass

        # Image checker
        try:
            from integratese.validator.image_checker import ImageChecker
            from integratese.parser.image_extractor import ImageExtractor
            from docx import Document as DocxDoc
            ic = ImageChecker()
            img_doc = DocxDoc(str(doc.path))
            images = ImageExtractor().extract(img_doc)
            ic_issues = ic.check(images)
            issues.extend(ic_issues)
        except Exception:
            pass

        # Word count (resumo se disponível nos metadados)
        try:
            from integratese.validator.word_count import WordCountChecker
            wc = WordCountChecker()
            if metadata and metadata.resumo:
                wc_issues = wc.check_resumo_geral(metadata.resumo)
                issues.extend(wc_issues)
            if metadata and metadata.abstract:
                wc_issues = wc.check_abstract_geral(metadata.abstract)
                issues.extend(wc_issues)
        except Exception:
            pass

        elapsed = time.time() - start
        zotero_count = len(doc.zotero_fields) if hasattr(doc, 'zotero_fields') and doc.zotero_fields else 0
        stats = DocumentStatistics(
            total_paragraphs=len(doc.paragraphs),
            total_zotero_fields=zotero_count,
            total_images=0,
            total_tables=0,
            total_equations=0,
            total_footnotes=0,
            processing_time_seconds=elapsed,
        )
        report = ValidationReport(issues=issues, statistics=stats)
        all_reports.append((doc.path.name, report))

    return all_reports


def record_history(mode: str, sources: list[str], result: str, duration: float, error_msg=None):
    """Registra execução no histórico."""
    try:
        from integratese.services.history import HistoryTracker, ExecutionRecord
        tracker = HistoryTracker()
        record = ExecutionRecord(
            timestamp=datetime.now().isoformat(),
            mode=mode,
            sources=sources,
            result=result,
            duration_seconds=duration,
            error_message=error_msg,
        )
        tracker.record_execution(record)
    except Exception:
        pass


def _render_section_tree(section, level=0):
    """Renderiza uma seção como item de árvore hierárquica."""
    indent = "　" * level  # fullwidth space for visual indentation
    icons = ["📁", "📂", "📄", "📃"]
    icon = icons[min(level, len(icons) - 1)]
    title_text = section.title if section.title else "(sem título)"
    para_count = len(section.paragraphs) if hasattr(section, 'paragraphs') else 0
    st.markdown(f"{indent}{icon} **{title_text}** _(nível {section.level}, {para_count} parágrafos)_")

    if hasattr(section, 'subsections'):
        for sub in section.subsections:
            _render_section_tree(sub, level + 1)


# ===========================================================================
# PÁGINA: Modo Tese
# ===========================================================================

if page == "🎓 Modo Tese":
    st.header("🎓 Modo Tese")
    st.markdown("Monte sua tese de doutorado a partir de múltiplos artigos Word.")

    tab_upload, tab_meta, tab_gerar = st.tabs(
        ["📂 Upload de Arquivos", "📋 Metadados", "🚀 Gerar Tese"]
    )

    # --- Tab Upload ---
    with tab_upload:
        uploaded = st.file_uploader(
            "Arraste seus arquivos .docx aqui",
            type=["docx"],
            accept_multiple_files=True,
            help="Envie os artigos, introdução e conclusão em formato Word (.docx)",
            key="thesis_uploader",
        )

        if uploaded:
            st.session_state.uploaded_files = uploaded
            st.success(f"✓ {len(uploaded)} arquivo(s) carregado(s)")

            st.markdown("**Ordem dos artigos:**")
            for i, f in enumerate(uploaded, 1):
                st.markdown(f"  {i}. `{f.name}`")

            with st.expander("⚙️ Reordenar artigos"):
                st.info("Atribua números de ordem para cada arquivo (1 = primeiro artigo).")
                order_values = []
                for i, f in enumerate(uploaded):
                    val = st.number_input(
                        f"Ordem de '{f.name}'",
                        min_value=1,
                        max_value=len(uploaded),
                        value=i + 1,
                        key=f"order_{i}",
                    )
                    order_values.append(val)
                st.session_state["custom_order"] = order_values

    # --- Tab Metadados ---
    with tab_meta:
        st.subheader("Informações da Tese")

        col1, col2 = st.columns(2)
        with col1:
            autor = st.text_input("Autor *", key="meta_autor", placeholder="Nome completo")
            titulo = st.text_input("Título da Tese *", key="meta_titulo")
            subtitulo = st.text_input("Subtítulo (opcional)", key="meta_subtitulo")
            orientador = st.text_input("Orientador *", key="meta_orientador", placeholder="Prof. Dr. ...")

        with col2:
            programa = st.text_input("Programa *", value="Ciências Contábeis e Administração", key="meta_programa")
            unidade = st.text_input("Unidade *", value="FUCAPE VIX", key="meta_unidade")
            cidade = st.text_input("Cidade *", value="Vitória", key="meta_cidade")
            ano = st.number_input("Ano *", min_value=2000, max_value=2030, value=datetime.now().year, key="meta_ano")

        perfil = st.selectbox("Perfil", ["defesa", "qualificacao"], key="meta_perfil",
                              help="'qualificacao' torna resumo, abstract, introdução e conclusão opcionais")

        st.markdown("---")
        st.subheader("Resumo e Abstract")

        resumo = st.text_area("Resumo (Português) *", height=150, key="meta_resumo",
                              placeholder="150-500 palavras...")
        palavras_chave_str = st.text_input("Palavras-chave *", key="meta_palavras",
                                           placeholder="Separadas por vírgula: palavra1, palavra2, ...")
        abstract = st.text_area("Abstract (English) *", height=150, key="meta_abstract",
                                placeholder="150-500 words...")
        keywords_str = st.text_input("Keywords *", key="meta_keywords",
                                     placeholder="Separated by comma: keyword1, keyword2, ...")

        st.markdown("---")
        st.subheader("Banca Examinadora")

        num_banca = st.number_input("Número de membros", min_value=2, max_value=7, value=3, key="meta_num_banca")
        banca_members = []
        for i in range(int(num_banca)):
            with st.expander(f"Membro {i + 1}", expanded=(i == 0)):
                bcol1, bcol2, bcol3 = st.columns(3)
                with bcol1:
                    b_nome = st.text_input("Nome", key=f"banca_nome_{i}", placeholder="Prof. Dr. ...")
                with bcol2:
                    b_tit = st.text_input("Titulação", key=f"banca_tit_{i}", placeholder="Doutor(a)")
                with bcol3:
                    b_inst = st.text_input("Instituição", key=f"banca_inst_{i}", placeholder="FUCAPE")
                banca_members.append({"nome": b_nome, "titulacao": b_tit, "instituicao": b_inst})


    # --- Tab Gerar ---
    with tab_gerar:
        st.subheader("Gerar Documento Final")

        export_pdf = st.checkbox("📄 Exportar também em PDF (requer LibreOffice instalado)", key="export_pdf")

        if st.button("🚀 Gerar Tese", type="primary", use_container_width=True):
            # Validar pré-condições
            if not st.session_state.uploaded_files:
                st.error("❌ Nenhum arquivo foi carregado. Vá para a aba 'Upload de Arquivos'.")
            elif not st.session_state.get("meta_autor") or not st.session_state.get("meta_titulo"):
                st.error("❌ Preencha ao menos Autor e Título na aba 'Metadados'.")
            else:
                start_time = time.time()
                progress = st.progress(0, text="Iniciando processamento...")

                try:
                    # 1. Salvar arquivos
                    progress.progress(10, text="Salvando arquivos...")
                    paths = save_uploaded_files(st.session_state.uploaded_files)

                    # 2. Parse
                    progress.progress(25, text="Analisando documentos...")
                    parsed_docs = parse_documents(paths)
                    st.session_state.parsed_docs = parsed_docs

                    # 3. Detecção de estrutura
                    progress.progress(40, text="Detectando estrutura...")
                    structures = detect_structure(parsed_docs)

                    # 4. Construir metadados
                    progress.progress(50, text="Processando metadados...")
                    palavras_chave = [p.strip() for p in palavras_chave_str.split(",") if p.strip()] if palavras_chave_str else []
                    keywords = [k.strip() for k in keywords_str.split(",") if k.strip()] if keywords_str else []

                    custom_order = st.session_state.get("custom_order")

                    form_data = {
                        "autor": autor,
                        "titulo": titulo,
                        "subtitulo": subtitulo if subtitulo else None,
                        "orientador": orientador,
                        "programa": programa,
                        "unidade": unidade,
                        "cidade": cidade,
                        "ano": int(ano),
                        "perfil": perfil,
                        "resumo": resumo,
                        "palavras_chave": palavras_chave,
                        "abstract": abstract,
                        "keywords": keywords,
                        "banca": banca_members,
                        "num_artigos": len(parsed_docs),
                        "ordem_artigos": custom_order,
                    }
                    metadata = build_metadata_from_form(form_data)

                    # 5. Montar tese
                    progress.progress(65, text="Montando tese...")
                    doc = assemble_thesis(metadata, parsed_docs, structures)

                    # 6. Salvar DOCX em memória
                    progress.progress(80, text="Gerando arquivo DOCX...")
                    docx_buffer = io.BytesIO()
                    doc.save(docx_buffer)
                    docx_bytes = docx_buffer.getvalue()
                    st.session_state.generated_docx = docx_bytes

                    # 7. Exportar PDF se solicitado
                    pdf_bytes = None
                    if export_pdf:
                        progress.progress(90, text="Exportando PDF...")
                        pdf_bytes = export_to_pdf(docx_bytes, "tese_final.docx")
                        st.session_state.generated_pdf = pdf_bytes

                    progress.progress(100, text="Concluído!")
                    elapsed = time.time() - start_time

                    # Registrar no histórico
                    record_history(
                        mode="tese",
                        sources=[f.name for f in st.session_state.uploaded_files],
                        result="success",
                        duration=elapsed,
                    )

                    st.success(f"✅ Tese gerada com sucesso em {elapsed:.1f}s!")

                    # Botões de download
                    col_dl1, col_dl2 = st.columns(2)
                    with col_dl1:
                        st.download_button(
                            "📥 Baixar Tese (.docx)",
                            data=docx_bytes,
                            file_name="tese_final.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True,
                        )
                    with col_dl2:
                        if pdf_bytes:
                            st.download_button(
                                "📥 Baixar Tese (.pdf)",
                                data=pdf_bytes,
                                file_name="tese_final.pdf",
                                mime="application/pdf",
                                use_container_width=True,
                            )
                        elif export_pdf:
                            st.warning("⚠️ LibreOffice não encontrado. PDF não gerado.")

                except Exception as e:
                    elapsed = time.time() - start_time
                    record_history(
                        mode="tese",
                        sources=[f.name for f in st.session_state.uploaded_files],
                        result="failure",
                        duration=elapsed,
                        error_msg=str(e),
                    )
                    st.error(f"❌ Erro ao gerar tese: {e}")
                    st.exception(e)


# ===========================================================================
# PÁGINA: Modo Artigo
# ===========================================================================

elif page == "📝 Modo Artigo":
    st.header("📝 Modo Artigo")
    st.markdown("Formate um artigo individual no padrão FUCAPE. O sistema detecta automaticamente título, resumo e palavras-chave do seu documento.")

    art_file = st.file_uploader(
        "Envie seu artigo .docx",
        type=["docx"],
        accept_multiple_files=False,
        key="article_uploader",
    )

    if art_file:
        st.success(f"✓ Arquivo carregado: `{art_file.name}`")

        skip_capa = st.checkbox(
            "Apenas formatar (sem gerar página de informações/capa)",
            value=True,
            help="Se marcado, aplica formatação FUCAPE ao conteúdo sem adicionar uma capa com metadados",
        )

        with st.expander("📐 Usar template customizado (opcional)"):
            custom_tmpl = st.file_uploader("Template .docx", type=["docx"], key="art_custom_template")
            if custom_tmpl:
                st.info(f"Template: `{custom_tmpl.name}` — será usado em vez do padrão FUCAPE")

        with st.expander("📋 Metadados (opcional — detectados automaticamente do documento)", expanded=False):
            st.info("Se deixar em branco, o sistema tentará extrair do documento automaticamente.")
            col1, col2 = st.columns(2)
            with col1:
                art_titulo = st.text_input("Título do Artigo", key="art_titulo")
                art_autor = st.text_input("Autor", key="art_autor")
            with col2:
                art_vinculo = st.text_input("Vínculo Institucional", key="art_vinculo", placeholder="FUCAPE")
                art_email = st.text_input("E-mail", key="art_email")

        if st.button("📝 Formatar Artigo", type="primary", use_container_width=True):
            start_time = time.time()
            progress = st.progress(0, text="Processando artigo...")

            try:
                from integratese.assembler.article_assembler import ArticleAssembler, ArticleMetadata
                from docx import Document as DocxDocument

                # Salvar arquivo
                progress.progress(20, text="Carregando documento...")
                tmp_dir = Path(tempfile.mkdtemp(prefix="integratese_art_"))
                art_path = tmp_dir / art_file.name
                art_path.write_bytes(art_file.getvalue())

                # Abrir documento fonte
                source_doc = DocxDocument(str(art_path))

                # Extrair metadados automaticamente se não fornecidos
                progress.progress(40, text="Detectando metadados...")
                assembler = ArticleAssembler()

                # Usar template customizado se fornecido
                if custom_tmpl:
                    from integratese.assembler.template_loader import load_custom_template
                    tmpl_tmp_dir = Path(tempfile.mkdtemp(prefix="integratese_tmpl_"))
                    tmpl_path = tmpl_tmp_dir / custom_tmpl.name
                    tmpl_path.write_bytes(custom_tmpl.getvalue())
                    try:
                        custom_config = load_custom_template(tmpl_path)
                        assembler = ArticleAssembler(template=custom_config)
                    except Exception:
                        # Fallback: extract margins/fonts manually
                        from integratese.models.config import TemplateConfig
                        tmpl_doc = DocxDocument(str(tmpl_path))
                        custom_config = TemplateConfig()
                        if tmpl_doc.sections:
                            s = tmpl_doc.sections[0]
                            if s.top_margin: custom_config.margin_top = s.top_margin.cm
                            if s.bottom_margin: custom_config.margin_bottom = s.bottom_margin.cm
                            if s.left_margin: custom_config.margin_left = s.left_margin.cm
                            if s.right_margin: custom_config.margin_right = s.right_margin.cm
                        try:
                            normal = tmpl_doc.styles['Normal']
                            if normal.font.name:
                                custom_config.body_font = normal.font.name
                                custom_config.heading_font = normal.font.name
                            if normal.font.size:
                                custom_config.body_size = normal.font.size.pt
                        except (KeyError, AttributeError):
                            pass
                        assembler = ArticleAssembler(template=custom_config)

                if not art_titulo:
                    auto_meta = assembler.extract_metadata_from_doc(source_doc)
                    art_meta = auto_meta
                    if art_autor:
                        art_meta.autor = art_autor
                    st.info(f"Título detectado: **{art_meta.titulo}**")
                else:
                    art_meta = ArticleMetadata(
                        titulo=art_titulo,
                        autor=art_autor or "",
                        vinculo_institucional=art_vinculo or "",
                        email=art_email or "",
                    )

                # Montar artigo formatado
                progress.progress(70, text="Formatando artigo...")
                formatted_doc = assembler.assemble(art_meta, source_doc, skip_info_page=skip_capa)

                # Salvar em buffer
                progress.progress(90, text="Finalizando...")
                buf = io.BytesIO()
                formatted_doc.save(buf)
                art_bytes = buf.getvalue()

                progress.progress(100, text="Concluído!")
                elapsed = time.time() - start_time

                record_history("artigo", [art_file.name], "success", elapsed)
                st.success(f"✅ Artigo formatado com sucesso em {elapsed:.1f}s!")

                st.download_button(
                    "📥 Baixar Artigo Formatado (.docx)",
                    data=art_bytes,
                    file_name=f"artigo_formatado_{art_path.stem}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )

            except Exception as e:
                elapsed = time.time() - start_time
                record_history("artigo", [art_file.name], "failure", elapsed, str(e))
                st.error(f"❌ Erro ao formatar artigo: {e}")
                st.exception(e)


# ===========================================================================
# PÁGINA: Template de Revista
# ===========================================================================

elif page == "📐 Template de Revista":
    st.header("📐 Aplicar Template de Revista")
    st.markdown(
        "Aplique a formatação de um template de revista ou congresso ao seu artigo. "
        "O conteúdo (texto, imagens, campos Zotero) é preservado integralmente — "
        "apenas a formatação (fonte, margens, espaçamento) é alterada."
    )

    col1, col2 = st.columns(2)
    with col1:
        tmpl_article = st.file_uploader("📄 Seu artigo (.docx)", type=["docx"], key="tmpl_article")
    with col2:
        tmpl_template = st.file_uploader("📐 Template da revista (.docx)", type=["docx"], key="tmpl_template")

    if tmpl_article and tmpl_template:
        st.success(f"✓ Artigo: `{tmpl_article.name}` | Template: `{tmpl_template.name}`")

        if st.button("🔄 Aplicar Template", type="primary", use_container_width=True):
            start_time = time.time()
            progress = st.progress(0, text="Processando...")

            try:
                from integratese.assembler.article_assembler import ArticleAssembler, ArticleMetadata
                from integratese.assembler.template_loader import load_custom_template, validate_custom_template
                from docx import Document as DocxDocument

                # Save files
                progress.progress(15, text="Carregando arquivos...")
                tmp_dir = Path(tempfile.mkdtemp(prefix="integratese_tmpl_"))
                art_path = tmp_dir / tmpl_article.name
                art_path.write_bytes(tmpl_article.getvalue())
                tmpl_path = tmp_dir / tmpl_template.name
                tmpl_path.write_bytes(tmpl_template.getvalue())

                # Validate template
                progress.progress(30, text="Validando template...")
                errors = validate_custom_template(tmpl_path)
                if errors:
                    st.warning("⚠️ Template sem estilos Heading completos. Usando apenas margens e fontes.")

                # Load template config
                progress.progress(45, text="Extraindo formatação do template...")
                try:
                    template_config = load_custom_template(tmpl_path)
                except Exception:
                    # Fallback: at least extract margins from template
                    from integratese.models.config import TemplateConfig
                    tmpl_doc = DocxDocument(str(tmpl_path))
                    template_config = TemplateConfig()
                    if tmpl_doc.sections:
                        s = tmpl_doc.sections[0]
                        if s.top_margin: template_config.margin_top = s.top_margin.cm
                        if s.bottom_margin: template_config.margin_bottom = s.bottom_margin.cm
                        if s.left_margin: template_config.margin_left = s.left_margin.cm
                        if s.right_margin: template_config.margin_right = s.right_margin.cm
                    # Try to get font from Normal style
                    try:
                        normal = tmpl_doc.styles['Normal']
                        if normal.font.name:
                            template_config.body_font = normal.font.name
                            template_config.heading_font = normal.font.name
                            template_config.caption_font = normal.font.name
                        if normal.font.size:
                            template_config.body_size = normal.font.size.pt
                            template_config.heading_size = normal.font.size.pt
                    except (KeyError, AttributeError):
                        pass

                # Show detected config
                with st.expander("📊 Formatação detectada do template"):
                    st.write(f"- Fonte: {template_config.body_font} {template_config.body_size}pt")
                    st.write(f"- Margens: superior {template_config.margin_top}cm, inferior {template_config.margin_bottom}cm, esquerda {template_config.margin_left}cm, direita {template_config.margin_right}cm")
                    st.write(f"- Espaçamento corpo: {template_config.body_line_spacing}")
                    st.write(f"- Heading: {template_config.heading_font} {template_config.heading_size}pt")

                # Apply to article
                progress.progress(65, text="Aplicando formatação ao artigo...")
                source_doc = DocxDocument(str(art_path))
                assembler = ArticleAssembler(template=template_config)
                meta = ArticleMetadata(titulo="", autor="")
                formatted = assembler.assemble(meta, source_doc, skip_info_page=True)

                # Save
                progress.progress(90, text="Finalizando...")
                buf = io.BytesIO()
                formatted.save(buf)
                result_bytes = buf.getvalue()

                progress.progress(100, text="Concluído!")
                elapsed = time.time() - start_time

                record_history("template_revista", [tmpl_article.name], "success", elapsed)
                st.success(f"✅ Template aplicado com sucesso em {elapsed:.1f}s!")

                st.download_button(
                    "📥 Baixar Artigo Formatado (.docx)",
                    data=result_bytes,
                    file_name=f"formatado_{art_path.stem}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )

            except Exception as e:
                elapsed = time.time() - start_time
                record_history("template_revista", [tmpl_article.name], "failure", elapsed, str(e))
                st.error(f"❌ Erro: {e}")
                st.exception(e)

    elif tmpl_article:
        st.info("📐 Envie também o template da revista para aplicar a formatação.")
    else:
        st.info("📄 Envie seu artigo e o template da revista acima.")


# ===========================================================================
# PÁGINA: Preview
# ===========================================================================

elif page == "🔍 Preview":
    st.header("🔍 Preview — Estrutura dos Documentos")
    st.markdown("Visualize a hierarquia e tipos detectados nos seus documentos.")

    preview_files = st.file_uploader(
        "Envie arquivos .docx para preview",
        type=["docx"],
        accept_multiple_files=True,
        key="preview_uploader",
    )

    if preview_files:
        if st.button("🔍 Analisar Estrutura", type="primary"):
            with st.spinner("Analisando documentos..."):
                try:
                    paths = save_uploaded_files(preview_files)
                    parsed = parse_documents(paths)
                    structures = detect_structure(parsed)

                    for doc, structure in zip(parsed, structures):
                        with st.expander(f"📄 {doc.path.name}", expanded=True):
                            # Info do documento
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                type_emoji = {
                                    "article": "📑 Artigo",
                                    "introduction": "📖 Introdução",
                                    "conclusion": "📕 Conclusão",
                                    "unknown": "❓ Desconhecido",
                                }
                                st.metric("Tipo Detectado", type_emoji.get(structure.detected_type, "❓"))
                            with col2:
                                confidence_pct = f"{structure.confidence * 100:.0f}%"
                                st.metric("Confiança", confidence_pct)
                            with col3:
                                st.metric("Seções", len(structure.sections))

                            # Árvore hierárquica
                            if structure.sections:
                                st.markdown("**Estrutura Hierárquica:**")
                                for section in structure.sections:
                                    _render_section_tree(section, level=0)
                            else:
                                st.info("Nenhuma seção detectada via estilos de heading.")

                            # Estatísticas básicas
                            st.markdown("---")
                            scol1, scol2, scol3 = st.columns(3)
                            with scol1:
                                st.metric("Parágrafos", len(doc.paragraphs))
                            with scol2:
                                st.metric("Headings", len(doc.headings))
                            with scol3:
                                st.metric("Campos Zotero", len(doc.zotero_fields))

                except Exception as e:
                    st.error(f"❌ Erro na análise: {e}")
                    st.exception(e)
    else:
        st.info("📂 Envie arquivos .docx acima para visualizar a estrutura detectada.")


# ===========================================================================
# PÁGINA: Validação
# ===========================================================================

elif page == "✅ Validação":
    st.header("✅ Validação de Conformidade")
    st.markdown("Verifique se seus documentos atendem às normas FUCAPE.")

    val_files = st.file_uploader(
        "Envie arquivos .docx para validação",
        type=["docx"],
        accept_multiple_files=True,
        key="validation_uploader",
    )

    if val_files:
        if st.button("✅ Executar Validação", type="primary", use_container_width=True):
            with st.spinner("Validando documentos..."):
                try:
                    paths = save_uploaded_files(val_files)
                    parsed = parse_documents(paths)
                    reports = run_validation(parsed)

                    st.session_state.validation_report = reports

                    # Resumo geral
                    total_errors = sum(len(r.critical_errors()) for _, r in reports)
                    total_warnings = sum(len(r.warnings()) for _, r in reports)

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("📄 Documentos", len(reports))
                    with col2:
                        st.metric("❌ Erros", total_errors)
                    with col3:
                        st.metric("⚠️ Avisos", total_warnings)

                    if total_errors == 0 and total_warnings == 0:
                        st.success("🎉 Nenhum problema encontrado! Documentos em conformidade.")
                    elif total_errors == 0:
                        st.warning(f"⚠️ {total_warnings} aviso(s) encontrado(s), mas nenhum erro crítico.")
                    else:
                        st.error(f"❌ {total_errors} erro(s) crítico(s) encontrado(s).")

                    st.markdown("---")

                    # Detalhes por documento
                    for doc_name, report in reports:
                        with st.expander(
                            f"📄 {doc_name} — "
                            f"{len(report.critical_errors())} erros, "
                            f"{len(report.warnings())} avisos",
                            expanded=(len(report.critical_errors()) > 0),
                        ):
                            # Estatísticas do documento
                            stats = report.statistics
                            if stats.total_paragraphs > 0 or stats.total_zotero_fields > 0:
                                scol1, scol2, scol3, scol4 = st.columns(4)
                                with scol1:
                                    st.metric("Parágrafos", stats.total_paragraphs)
                                with scol2:
                                    st.metric("Zotero", stats.total_zotero_fields)
                                with scol3:
                                    st.metric("Imagens", stats.total_images)
                                with scol4:
                                    st.metric("Tabelas", stats.total_tables)

                            # Contagem de palavras
                            if stats.word_counts:
                                with st.expander("📊 Contagem de palavras por seção"):
                                    for section, count in stats.word_counts.items():
                                        st.markdown(f"- **{section}**: {count} palavras")

                            # Erros
                            if report.critical_errors():
                                st.markdown("**❌ Erros Críticos:**")
                                for issue in report.critical_errors():
                                    loc = f" — _{issue.location}_" if issue.location else ""
                                    suggestion = f"\n> 💡 {issue.suggestion}" if issue.suggestion else ""
                                    st.markdown(
                                        f'<div class="validation-card error">'
                                        f'<strong>[{issue.category}]</strong> {issue.message}{loc}'
                                        f'{suggestion}</div>',
                                        unsafe_allow_html=True,
                                    )

                            # Avisos
                            if report.warnings():
                                st.markdown("**⚠️ Avisos:**")
                                for issue in report.warnings():
                                    loc = f" — _{issue.location}_" if issue.location else ""
                                    suggestion = f"\n> 💡 {issue.suggestion}" if issue.suggestion else ""
                                    st.markdown(
                                        f'<div class="validation-card warning">'
                                        f'<strong>[{issue.category}]</strong> {issue.message}{loc}'
                                        f'{suggestion}</div>',
                                        unsafe_allow_html=True,
                                    )

                    # Botão para baixar relatório HTML
                    st.markdown("---")
                    if st.button("📄 Gerar Relatório HTML"):
                        from integratese.validator.report import generate_html_report
                        from integratese.models.validation import ValidationReport as VR, ValidationIssue as VI

                        # Combinar todas as issues em um único relatório
                        all_issues = []
                        for _, r in reports:
                            all_issues.extend(r.issues)
                        combined = VR(issues=all_issues)
                        html = generate_html_report(combined)
                        st.download_button(
                            "📥 Baixar Relatório HTML",
                            data=html.encode("utf-8"),
                            file_name=f"relatorio_validacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                            mime="text/html",
                        )

                except Exception as e:
                    st.error(f"❌ Erro na validação: {e}")
                    st.exception(e)
    else:
        st.info("📂 Envie arquivos .docx para executar a validação de conformidade.")


# ===========================================================================
# PÁGINA: Configurações
# ===========================================================================

elif page == "⚙️ Configurações":
    st.header("⚙️ Configurações")

    tab_ai, tab_template, tab_dict, tab_history = st.tabs(
        ["🤖 Provedor de IA", "📐 Template", "📖 Dicionário de Palavras Estrangeiras", "📜 Histórico"]
    )

    # --- Tab IA ---
    with tab_ai:
        st.subheader("Configurações de IA (opcional)")
        st.markdown("Configure um provedor de IA para detecção assistida de estrutura em documentos sem headings.")

        ai_provider = st.selectbox(
            "Provedor",
            ["Nenhum", "Gemini (Google)", "Groq"],
            key="cfg_ai_provider",
        )

        if ai_provider != "Nenhum":
            api_key = st.text_input(
                "API Key",
                type="password",
                key="cfg_api_key",
                help="Sua chave de API será usada apenas localmente durante a sessão.",
            )
            if api_key:
                st.session_state["ai_api_key"] = api_key
                st.session_state["ai_provider"] = "gemini" if "Gemini" in ai_provider else "groq"
                st.success("✓ API Key configurada para esta sessão.")
        else:
            st.session_state.pop("ai_api_key", None)
            st.session_state.pop("ai_provider", None)

    # --- Tab Template ---
    with tab_template:
        st.subheader("Template Customizado")
        st.markdown(
            "Envie um arquivo .docx para usar como template em vez do padrão FUCAPE. "
            "O template define margens, fontes e estilos."
        )

        custom_template = st.file_uploader(
            "Upload de template .docx",
            type=["docx"],
            key="cfg_template_uploader",
        )

        if custom_template:
            st.session_state["custom_template"] = custom_template.getvalue()
            st.success(f"✓ Template carregado: `{custom_template.name}`")
            st.info("Este template será usado na próxima geração de tese/artigo.")
        else:
            if st.session_state.get("custom_template"):
                if st.button("🗑️ Remover template customizado"):
                    st.session_state.pop("custom_template", None)
                    st.success("Template padrão FUCAPE restaurado.")


    # --- Tab Dicionário ---
    with tab_dict:
        st.subheader("Dicionário de Palavras Estrangeiras")
        st.markdown(
            "Gerencie termos estrangeiros que serão automaticamente italicizados. "
            "O dicionário padrão já inclui termos comuns em teses acadêmicas."
        )

        # Carregar dicionário
        from integratese.styles.foreign_words import ForeignWordDictionary

        custom_terms = st.session_state.get("foreign_terms", [])
        dictionary = ForeignWordDictionary(custom_terms=custom_terms)

        # Exibir termos atuais
        col_add, col_list = st.columns([1, 2])

        with col_add:
            st.markdown("**Adicionar termo:**")
            new_term = st.text_input("Novo termo", key="cfg_new_term", placeholder="ex: machine learning")
            if st.button("➕ Adicionar", key="cfg_add_term"):
                if new_term and new_term.strip():
                    term_clean = new_term.strip().lower()
                    if term_clean not in st.session_state.get("foreign_terms", []):
                        if "foreign_terms" not in st.session_state:
                            st.session_state.foreign_terms = []
                        st.session_state.foreign_terms.append(term_clean)
                        st.success(f"✓ Termo '{term_clean}' adicionado.")
                        st.rerun()
                    else:
                        st.warning("Termo já existe no dicionário.")
                else:
                    st.warning("Digite um termo para adicionar.")

        with col_list:
            st.markdown("**Termos customizados:**")
            if st.session_state.get("foreign_terms"):
                for i, term in enumerate(st.session_state.foreign_terms):
                    tcol1, tcol2 = st.columns([3, 1])
                    with tcol1:
                        st.text(f"• {term}")
                    with tcol2:
                        if st.button("🗑️", key=f"del_term_{i}"):
                            st.session_state.foreign_terms.pop(i)
                            st.rerun()
            else:
                st.info("Nenhum termo customizado adicionado.")

        with st.expander("📚 Ver termos do dicionário padrão"):
            default_terms = sorted(dictionary.all_terms - set(custom_terms))
            # Mostrar em colunas
            num_cols = 3
            cols = st.columns(num_cols)
            for i, term in enumerate(default_terms[:60]):  # Limitar exibição
                cols[i % num_cols].text(f"• {term}")
            if len(default_terms) > 60:
                st.caption(f"... e mais {len(default_terms) - 60} termos.")

    # --- Tab Histórico ---
    with tab_history:
        st.subheader("📜 Histórico de Execuções")
        st.markdown("Últimas execuções do IntegraTese (mais recentes primeiro).")

        try:
            from integratese.services.history import HistoryTracker
            tracker = HistoryTracker()
            records = tracker.get_history(limit=20)

            if records:
                import pandas as pd

                history_data = []
                for rec in records:
                    # Format timestamp
                    try:
                        dt = datetime.fromisoformat(rec.timestamp)
                        date_str = dt.strftime("%d/%m/%Y %H:%M")
                    except (ValueError, TypeError):
                        date_str = rec.timestamp

                    mode_labels = {
                        "tese": "🎓 Tese",
                        "artigo": "📝 Artigo",
                        "template_revista": "📐 Template",
                        "dry_run": "🔍 Preview",
                        "preview": "🔍 Preview",
                    }
                    mode_label = mode_labels.get(rec.mode, rec.mode)

                    result_label = "✅ Sucesso" if rec.result == "success" else "❌ Falha"

                    files_str = ", ".join(rec.sources[:3]) if rec.sources else "—"
                    if rec.sources and len(rec.sources) > 3:
                        files_str += f" (+{len(rec.sources) - 3})"

                    history_data.append({
                        "Data": date_str,
                        "Modo": mode_label,
                        "Resultado": result_label,
                        "Duração": f"{rec.duration_seconds:.1f}s",
                        "Arquivos": files_str,
                    })

                df = pd.DataFrame(history_data)
                st.dataframe(df, use_container_width=True, hide_index=True)

                # Mostrar erros detalhados se houver falhas
                failures = [r for r in records if r.result == "failure" and r.error_message]
                if failures:
                    with st.expander(f"❌ Detalhes de falhas ({len(failures)})"):
                        for rec in failures[:5]:
                            try:
                                dt = datetime.fromisoformat(rec.timestamp)
                                date_str = dt.strftime("%d/%m/%Y %H:%M")
                            except (ValueError, TypeError):
                                date_str = rec.timestamp
                            st.markdown(f"**{date_str}** — `{rec.mode}`")
                            st.code(rec.error_message, language="text")
            else:
                st.info("Nenhuma execução registrada ainda.")
        except Exception as e:
            st.warning(f"Não foi possível carregar o histórico: {e}")


# ===========================================================================
# Footer
# ===========================================================================

st.markdown("---")
st.markdown("""
<footer>
    <p><strong>IntegraTese</strong> — Sistema de Integração de Teses FUCAPE</p>
    <p>Desenvolvido por <a href="https://github.com/wcmendes" target="_blank">William Corrêa Mendes</a> · 
    <a href="https://github.com/wcmendes/IntegraTese" target="_blank">GitHub</a> · 
    <a href="https://fucape.br" target="_blank">FUCAPE</a></p>
    <p>Versão 0.1.0 · MIT License</p>
</footer>
""", unsafe_allow_html=True)
