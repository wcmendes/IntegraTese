# Design Document — IntegraTese

## Overview

O IntegraTese é uma aplicação CLI em Python que integra múltiplos arquivos Word (.docx) em uma tese de doutorado formatada conforme o template FUCAPE. O sistema opera em dois modos principais — **tese completa** e **artigo isolado** — e oferece funcionalidades complementares como validação de conformidade, preservação de campos Zotero, exportação PDF e assistência opcional por IA.

### Decisões de Design

| Decisão | Racional |
|---------|----------|
| Python 3.10+ | Ecossistema maduro para manipulação de documentos, tipagem moderna com `match` statements |
| python-docx + lxml | Manipulação de alto nível com acesso ao XML subjacente para campos Zotero |
| Click (CLI framework) | Composição de comandos, validação de argumentos, suporte a help automático |
| YAML/JSON para metadados | Legibilidade (YAML) com compatibilidade estruturada (JSON) |
| LibreOffice headless para PDF | Ferramenta gratuita, cross-platform, preserva formatação Word fielmente |
| Arquitetura em pipeline | Processamento composicional: cada estágio transforma o estado do documento |
| IA opcional (Gemini Flash/Groq) | Mantém o sistema funcional sem dependências externas, LLM apenas auxilia |

---

## Architecture

### Diagrama de Alto Nível

```mermaid
graph TD
    subgraph Entrada
        A[Documentos Fonte .docx]
        B[Arquivo de Metadados YAML/JSON]
        C[Template .docx]
    end

    subgraph CLI Layer
        D[Click CLI Router]
    end

    subgraph Pipeline de Processamento
        E[Document Parser]
        F[Structure Detector]
        G[Content Mapper]
        H[Style Engine]
        I[Zotero Preservator]
        J[Cross-Reference Updater]
        K[Document Assembler]
    end

    subgraph Saída
        L[Documento Final .docx]
        M[Relatório de Validação]
        N[Exportação PDF]
        O[Log de Processamento]
    end

    subgraph Serviços Auxiliares
        P[Validator]
        Q[AI Assistant]
        R[Backup Manager]
        S[History Tracker]
    end

    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    K --> P
    P --> M
    L --> N
    D --> O
    D --> R
    D --> S
    Q -.->|opcional| F
    Q -.->|opcional| G
```

### Fluxo de Dados Principal

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Parser
    participant Detector
    participant Mapper
    participant Assembler
    participant Validator
    participant Exporter

    User->>CLI: integratese --metadata meta.yaml --sources *.docx
    CLI->>Parser: parse_documents(sources)
    Parser-->>CLI: List[ParsedDocument]
    CLI->>Detector: detect_structure(parsed_docs)
    Detector-->>CLI: List[DocumentStructure]
    CLI->>Mapper: map_to_template(structures, metadata)
    Mapper-->>CLI: ThesisMapping
    CLI->>Assembler: assemble(mapping, template)
    Assembler-->>CLI: FinalDocument
    CLI->>Validator: validate(final_doc)
    Validator-->>CLI: ValidationReport
    CLI->>Exporter: export(final_doc, format=pdf)
    Exporter-->>User: tese_final.docx + report + PDF
```

---

## Components and Interfaces

### 1. CLI Layer (`integratese/cli/`)

**Responsabilidade**: Ponto de entrada, roteamento de comandos, gerenciamento de modos de operação.

```python
# Interface pública
class CLIApp:
    def run_thesis_mode(sources: list[Path], metadata: Path, output: Path, **options) -> int
    def run_article_mode(source: Path, metadata: Path, output: Path, **options) -> int
    def run_preview(sources: list[Path], metadata: Path) -> None
    def run_dry_run(sources: list[Path], metadata: Path) -> ValidationReport
    def show_history(limit: int = 10) -> None
```

### 2. Document Parser (`integratese/parser/`)

**Responsabilidade**: Leitura e extração estruturada de arquivos .docx, incluindo parágrafos, estilos, campos OLE/XML, imagens e objetos embutidos.

```python
class DocumentParser:
    def parse(path: Path) -> ParsedDocument
    def extract_zotero_fields(doc: Document) -> list[ZoteroField]
    def extract_images(doc: Document) -> list[EmbeddedImage]
    def extract_equations(doc: Document) -> list[Equation]
    def extract_footnotes(doc: Document) -> list[Footnote]

class ParsedDocument:
    path: Path
    paragraphs: list[Paragraph]
    zotero_fields: list[ZoteroField]
    images: list[EmbeddedImage]
    equations: list[Equation]
    footnotes: list[Footnote]
    styles: dict[str, Style]
    headings: list[Heading]
```

### 3. Structure Detector (`integratese/detector/`)

**Responsabilidade**: Identificação da hierarquia de seções nos documentos fonte, com fallback opcional para IA.

```python
class StructureDetector:
    def detect(doc: ParsedDocument) -> DocumentStructure
    def detect_with_ai(doc: ParsedDocument, ai_client: AIClient) -> DocumentStructure

class DocumentStructure:
    sections: list[Section]
    detected_type: Literal["article", "introduction", "conclusion", "unknown"]
    confidence: float  # 0.0-1.0 (relevante quando IA é usada)
```

### 4. Content Mapper (`integratese/mapper/`)

**Responsabilidade**: Associação de conteúdo dos documentos fonte às seções do template.

```python
class ContentMapper:
    def map_interactive(structures: list[DocumentStructure]) -> ThesisMapping
    def map_from_metadata(structures: list[DocumentStructure], meta: Metadata) -> ThesisMapping
    def suggest_mapping(structures: list[DocumentStructure]) -> ThesisMapping

class ThesisMapping:
    articles: dict[int, ArticleMapping]
    introduction: Optional[DocumentRef]
    conclusion: Optional[DocumentRef]
    acknowledgments: Optional[DocumentRef]
    abstract: Optional[DocumentRef]
    epigraph: Optional[DocumentRef]
```

### 5. Style Engine (`integratese/styles/`)

**Responsabilidade**: Aplicação e correção de estilos conforme as normas FUCAPE/template customizado.

```python
class StyleEngine:
    def __init__(template: TemplateConfig)
    def apply_body_text(paragraph: Paragraph) -> None
    def apply_heading(paragraph: Paragraph, level: int) -> None
    def apply_table_format(table: Table) -> None
    def apply_figure_caption(paragraph: Paragraph) -> None
    def apply_block_quote(paragraph: Paragraph) -> None
    def correct_conflicting_styles(doc: ParsedDocument) -> list[StyleChange]
    def apply_foreign_word_italic(paragraph: Paragraph, dictionary: ForeignWordDict) -> list[str]
```

### 6. Zotero Preservator (`integratese/zotero/`)

**Responsabilidade**: Preservação integral dos campos Zotero no nível XML durante a transferência entre documentos.

```python
class ZoteroPreservator:
    def transfer_fields(source_doc: Document, target_doc: Document, paragraph_map: dict) -> TransferResult
    def verify_integrity(source_fields: list[ZoteroField], target_fields: list[ZoteroField]) -> IntegrityReport
    def extract_field_xml(field: ZoteroField) -> etree.Element
    def insert_field_xml(target_paragraph: Paragraph, field_xml: etree.Element) -> None

class TransferResult:
    transferred: int
    failed: int
    warnings: list[str]
```

### 7. Cross-Reference Updater (`integratese/references/`)

**Responsabilidade**: Renumeração de elementos gráficos por artigo e atualização de referências cruzadas no texto.

```python
class CrossReferenceUpdater:
    def renumber_elements(article: ArticleContent, article_index: int) -> NumberingMap
    def update_text_references(paragraphs: list[Paragraph], numbering_map: NumberingMap) -> list[UpdatedRef]
    def find_orphan_references(paragraphs: list[Paragraph], numbering_map: NumberingMap) -> list[OrphanRef]
```

### 8. Document Assembler (`integratese/assembler/`)

**Responsabilidade**: Montagem do documento final a partir do template e dos conteúdos mapeados.

```python
class DocumentAssembler:
    def assemble_thesis(mapping: ThesisMapping, template: Document, metadata: Metadata) -> Document
    def assemble_article(article: ParsedDocument, metadata: Metadata) -> Document
    def generate_toc(doc: Document) -> None
    def generate_lists(doc: Document, config: ListConfig) -> None
    def generate_cover_pages(doc: Document, metadata: Metadata) -> None
    def generate_catalog_card(doc: Document, metadata: Metadata) -> None
    def insert_pagination(doc: Document) -> None
```

### 9. Validator (`integratese/validator/`)

**Responsabilidade**: Verificação de conformidade do documento final e geração de relatórios.

```python
class Validator:
    def validate(doc: Document, metadata: Metadata) -> ValidationReport
    def check_word_counts(doc: Document) -> list[WordCountIssue]
    def check_element_sources(doc: Document) -> list[MissingSourceIssue]
    def check_heading_capitalization(doc: Document) -> list[CapitalizationIssue]
    def check_image_resolution(doc: Document) -> list[ResolutionIssue]
    def check_blank_pages(doc: Document) -> list[BlankPageIssue]
    def check_citation_consistency(doc: Document) -> list[CitationIssue]
    def check_duplicate_references(doc: Document) -> list[DuplicateRefIssue]
    def check_urls(doc: Document) -> list[URLIssue]
    def check_zotero_integrity(source_count: int, final_count: int) -> Optional[ZoteroIssue]

class ValidationReport:
    issues: list[ValidationIssue]
    statistics: DocumentStatistics
    def to_text() -> str
    def to_html() -> str
    def critical_errors() -> list[ValidationIssue]
    def warnings() -> list[ValidationIssue]
```

### 10. AI Assistant (`integratese/ai/`)

**Responsabilidade**: Integração opcional com LLMs para análise semântica de documentos.

```python
class AIClient(Protocol):
    def analyze_structure(text: str) -> StructureSuggestion
    def classify_citation(text: str) -> CitationType
    def suggest_mapping(doc_summary: str, available_sections: list[str]) -> MappingSuggestion

class GeminiFlashClient(AIClient): ...
class GroqClient(AIClient): ...

class AIAssistant:
    def __init__(client: Optional[AIClient])
    def is_available() -> bool
    def infer_sections(text: str) -> list[InferredSection]
    def classify_quote(text: str, word_count: int) -> QuoteType
```

### 11. Exporter (`integratese/exporter/`)

**Responsabilidade**: Conversão do documento final para outros formatos (PDF).

```python
class PDFExporter:
    def export(docx_path: Path, output_path: Path) -> ExportResult
    def check_libreoffice_available() -> bool
```

### 12. Serviços Auxiliares (`integratese/services/`)

```python
class BackupManager:
    def create_backup(target: Path) -> Path
    def cleanup_old_backups(directory: Path, max_keep: int = 5) -> list[Path]

class HistoryTracker:
    def record_execution(execution: ExecutionRecord) -> None
    def get_history(limit: int = 50) -> list[ExecutionRecord]
    def cleanup(max_entries: int = 50) -> None

class ProcessingLogger:
    def log_extraction(doc: str, stats: ExtractionStats) -> None
    def log_style_change(change: StyleChange) -> None
    def log_summary(duration: float, operations: dict) -> None
    def save(output_dir: Path) -> Path
```

---

## Data Models

### Arquivo de Metadados (Schema)

```python
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Literal

@dataclass
class BancaMember:
    nome: str
    titulacao: str
    instituicao: str

@dataclass
class Metadata:
    # Campos obrigatórios
    autor: str
    titulo: str
    orientador: str
    programa: str
    unidade: str
    cidade: str
    ano: int
    banca: list[BancaMember]
    resumo: str
    palavras_chave: list[str]
    abstract: str
    keywords: list[str]

    # Campos opcionais
    subtitulo: Optional[str] = None
    perfil: Literal["defesa", "qualificacao"] = "defesa"
    num_artigos: int = 3
    ordem_artigos: Optional[list[int]] = None
    template_customizado: Optional[Path] = None
    idiomas_adicionais: Optional[list[dict]] = None  # [{"idioma": "es", "resumo": "...", "palavras_chave": [...]}]
    termos_estrangeiros_adicionais: Optional[list[str]] = None
    ai_provider: Optional[Literal["gemini", "groq"]] = None
    ai_api_key: Optional[str] = None  # Pode vir de env var

    # Mapeamento direto (modo batch)
    mapeamento: Optional[dict[str, str]] = None  # {"artigo_1": "caminho.docx", ...}
```

### Representações Internas

```python
@dataclass
class Paragraph:
    text: str
    style_name: str
    runs: list[Run]
    xml_element: etree.Element  # Referência ao XML original
    properties: ParagraphProperties

@dataclass
class Run:
    text: str
    bold: bool
    italic: bool
    font_name: Optional[str]
    font_size: Optional[float]  # em pt
    xml_element: etree.Element

@dataclass
class ParagraphProperties:
    alignment: Literal["left", "center", "right", "justify"]
    spacing_before: float  # em pt
    spacing_after: float
    line_spacing: float
    first_line_indent: Optional[float]  # em cm
    left_indent: Optional[float]

@dataclass
class Heading:
    text: str
    level: int  # 1-4
    paragraph_index: int
    style_name: str

@dataclass
class ZoteroField:
    field_type: Literal["citation", "bibliography"]
    code: str  # Conteúdo do campo 'instrText'
    result: str  # Texto visível da citação
    xml_element: etree.Element  # Elemento <w:fldSimple> ou complexo <w:fldChar>
    paragraph_index: int
    source_document: Path

@dataclass
class EmbeddedImage:
    rel_id: str
    content_type: str  # image/png, image/jpeg, etc.
    data: bytes
    width_emu: int  # English Metric Units
    height_emu: int
    dpi_x: Optional[int]
    dpi_y: Optional[int]
    paragraph_index: int
    description: Optional[str]

@dataclass
class Equation:
    equation_type: Literal["omml", "ole", "mathtype"]
    xml_element: etree.Element
    paragraph_index: int
    number: Optional[str]  # Numeração "(1)", "(2)", etc.

@dataclass
class Footnote:
    footnote_id: int
    text: str
    runs: list[Run]
    reference_paragraph_index: int

@dataclass
class Section:
    title: str
    level: int
    paragraphs: list[Paragraph]
    subsections: list['Section']
    start_index: int
    end_index: int

@dataclass
class ArticleContent:
    title: str
    resumo: Optional[str]
    palavras_chave: Optional[list[str]]
    sections: list[Section]
    references: list[Paragraph]
    appendices: list[Section]
    annexes: list[Section]
    figures: list[EmbeddedImage]
    tables: list[Table]
    equations: list[Equation]
    footnotes: list[Footnote]
    zotero_fields: list[ZoteroField]

@dataclass
class ValidationIssue:
    severity: Literal["error", "warning"]
    category: str  # "word_count", "missing_source", "heading_case", etc.
    message: str
    location: Optional[str]  # "Artigo 2, parágrafo 15" ou similar
    suggestion: Optional[str]

@dataclass
class DocumentStatistics:
    total_paragraphs: int
    total_zotero_fields: int
    total_images: int
    total_tables: int
    total_equations: int
    total_footnotes: int
    word_counts: dict[str, int]  # seção -> contagem
    processing_time_seconds: float

@dataclass
class ExecutionRecord:
    timestamp: str  # ISO 8601
    mode: Literal["tese", "artigo", "dry_run", "preview"]
    sources: list[str]
    metadata_path: Optional[str]
    output_path: Optional[str]
    config: dict  # configurações principais
    result: Literal["success", "failure"]
    error_message: Optional[str]
    duration_seconds: float
```

### Configuração do Template

```python
@dataclass
class TemplateConfig:
    """Configuração extraída do template .docx ou definida por padrão (FUCAPE)."""
    # Margens (cm)
    margin_top: float = 3.0
    margin_bottom: float = 2.0
    margin_left: float = 3.0
    margin_right: float = 2.0

    # Corpo do texto
    body_font: str = "Arial"
    body_size: float = 12.0
    body_line_spacing: float = 2.0  # duplo
    body_paragraph_indent: float = 1.25  # cm
    body_spacing_before: float = 6.0  # pt
    body_spacing_after: float = 6.0  # pt
    body_alignment: str = "justify"

    # Títulos por nível
    heading_font: str = "Arial"
    heading_size: float = 12.0
    heading_spacing_before: float = 24.0  # pt
    heading_spacing_after: float = 24.0  # pt
    heading_line_spacing: float = 1.0  # simples

    # Elementos gráficos
    caption_font: str = "Arial"
    caption_size: float = 10.0

    # Citação em bloco
    block_quote_indent: float = 1.25  # cm
    block_quote_line_spacing: float = 1.0  # simples

    # Notas de rodapé
    footnote_font: str = "Arial"
    footnote_size: float = 10.0
    footnote_line_spacing: float = 1.0

    # Referências
    reference_line_spacing: float = 1.0
    reference_hanging_indent: float = 1.25  # cm
```

---

## Algoritmos Chave

### 1. Preservação de Campos Zotero

O Zotero armazena citações como campos complexos no XML do .docx (`w:fldChar` begin/separate/end ou `w:fldSimple`). O algoritmo opera no nível lxml:

```python
def transfer_zotero_field(source_paragraph_xml, target_paragraph_xml):
    """
    1. Localizar todos os elementos <w:fldChar w:fldCharType="begin"/> no parágrafo fonte
    2. Para cada campo:
       a. Coletar todos os elementos XML entre begin e end (inclusive)
       b. Verificar se o instrText contém "ADDIN ZOTERO_ITEM" ou "ADDIN Mendeley"
       c. Copiar deep clone de todos os elementos (preservando namespaces)
       d. Inserir no parágrafo alvo na posição correspondente
    3. Copiar relationship entries (rId) para imagens/objetos referenciados
    4. Validar que o campo reconstrói corretamente verificando instrText
    """
```

**Complexidade**: O principal desafio é manter as referências internas (rIds) válidas ao mover entre documentos diferentes. Cada documento .docx possui seu próprio `_rels/document.xml.rels`.

### 2. Mapeamento de Estilos (Style Mapping)

```python
def correct_paragraph_style(paragraph, target_config: TemplateConfig, context: str):
    """
    context: "body" | "heading_1" | "heading_2" | "caption" | "block_quote" | ...
    
    1. Determinar configuração alvo baseada no contexto
    2. Para cada run no parágrafo:
       a. Se font_name != target_font: substituir
       b. Se font_size != target_size: substituir
    3. Ajustar propriedades do parágrafo:
       a. spacing_before, spacing_after
       b. line_spacing (rule: single, double, 1.5)
       c. first_line_indent
       d. alignment
    4. Registrar cada alteração no log de mudanças
    """
```

### 3. Atualização de Referências Cruzadas

```python
def update_cross_references(article_paragraphs, numbering_map: dict):
    """
    numbering_map: {"Tabela": {old_num: new_num, ...}, "Figura": {...}, "Quadro": {...}}
    
    1. Compilar regex para padrões de referência:
       pattern = r'(Tabela|Figura|Quadro|Gráfico)\s+(\d+)'
    2. Para cada parágrafo no artigo:
       a. Buscar todas as ocorrências do pattern
       b. Para cada match:
          - Consultar numbering_map[tipo][old_num]
          - Se encontrado: substituir pelo new_num
          - Se não encontrado: registrar como referência órfã
    3. Tratar referências em campos (bookmarks e REF fields):
       a. Atualizar bookmark names
       b. Atualizar REF field codes
    4. Retornar lista de atualizações e lista de órfãos
    """
```

### 4. Detecção de Palavras Estrangeiras

```python
def detect_foreign_words(paragraph, dictionary: set, section_language: str):
    """
    1. Se section_language != "pt": retornar (não aplicar em seções estrangeiras)
    2. Para cada run no parágrafo:
       a. Tokenizar o texto do run por espaços e pontuação
       b. Para cada token:
          - Normalizar (lowercase, remover pontuação)
          - Se token está no dictionary E run.italic == False:
            * Dividir o run em 3 partes: antes, token, depois
            * Aplicar italic=True ao run do token
    3. Tratar expressões multi-palavra (e.g., "a priori", "in vitro"):
       a. Verificar bi-gramas e tri-gramas contra o dicionário
       b. Se match: aplicar italic ao conjunto de runs abrangidos
    """
```

### 5. Numeração Independente por Artigo

```python
def renumber_elements_per_article(articles: list[ArticleContent]):
    """
    Para cada artigo (independentemente):
    1. Inicializar contadores: fig=1, tab=1, quadro=1, eq=1, footnote=1
    2. Percorrer parágrafos em ordem:
       a. Se é legenda de figura: atribuir fig_counter, incrementar
       b. Se é legenda de tabela: atribuir tab_counter, incrementar
       c. Se é equação numerada: atribuir eq_counter, incrementar
    3. Construir numbering_map com {old_number: new_number}
    4. Chamar update_cross_references(article.paragraphs, numbering_map)
    5. Renumerar notas de rodapé sequencialmente
    6. Renomear apêndices/anexos: A, B, C... reiniciando por artigo
    """
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Content Round-Trip Preservation

*For any* valid .docx source document, parsing the document and then writing its textual content into the final document SHALL preserve all textual content without loss — the set of text strings extracted from the source must be a subset of the text strings present in the output.

**Validates: Requirements 24.4**

### Property 2: Zotero Field XML Preservation

*For any* Zotero citation field (represented as an XML element tree) present in a source document, after transfer to the final document the field's XML structure SHALL be byte-equivalent to the original — including instrText content, result text, and all child elements.

**Validates: Requirements 3.1, 3.2, 25.1, 25.2, 25.3**

### Property 3: Style Normalization of Body Text

*For any* paragraph classified as body text in the final document, the paragraph SHALL have font=Arial, size=12pt, line_spacing=double, first_line_indent=1.25cm, alignment=justify, spacing_before=6pt, spacing_after=6pt — regardless of the original formatting in the source document.

**Validates: Requirements 4.2, 19.1, 19.2**

### Property 4: Heading Formatting Invariant

*For any* heading in the final document at level N (1-4), the formatting SHALL match the FUCAPE specification for that level: Level 1 = all uppercase + bold; Level 2 = all uppercase + no bold; Level 3 = sentence case + bold; Level 4 = sentence case + no bold. All levels share Arial 12, left-aligned, 24pt spacing before/after, single line spacing.

**Validates: Requirements 4.3, 4.4, 4.5, 4.6, 37.1, 37.2, 37.3, 37.4**

### Property 5: Page Break Only for Primary Sections

*For any* heading in the final document, a page break before the heading SHALL be present if and only if the heading is a Seção_Primária (level 1).

**Validates: Requirements 4.7**

### Property 6: Table Formatting Rules

*For any* table in the final document, the table SHALL have: title positioned above (Arial 10), content formatted in Arial 10, source indication below (Arial 10), and no lateral borders. If notes exist, they appear below the source.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5**

### Property 7: Per-Article Element Numbering Restart

*For any* document with multiple articles, each article's figures SHALL be numbered starting from 1, each article's tables SHALL be numbered starting from 1, each article's charts SHALL be numbered starting from 1, and each article's appendices/annexes SHALL be lettered starting from A — independently of other articles.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 28.1, 28.2, 28.3**

### Property 8: Cross-Reference Consistency After Renumbering

*For any* text reference to a figure, table, or chart within an article (matching pattern "Tipo N"), the number N SHALL correspond to an existing element of that type within the same article. No orphan references shall exist without a corresponding element.

**Validates: Requirements 20.1, 20.2, 20.3**

### Property 9: Citation Formatting by Word Count

*For any* direct citation identified in the text, if the citation contains fewer than 40 words it SHALL be formatted inline with double quotes (Arial 12, double spacing), and if it contains 40 or more words it SHALL be formatted as an indented block (1.25cm left indent, no quotes, single spacing, Arial 12).

**Validates: Requirements 12.1, 12.2**

### Property 10: Structure Detection from Heading Styles

*For any* document containing paragraphs with standard Word heading styles (Heading 1, Heading 2, Heading 3), the structure detector SHALL correctly identify the hierarchical relationship — every Heading 2 is a child of its preceding Heading 1, and every Heading 3 is a child of its preceding Heading 2.

**Validates: Requirements 13.1, 13.2**

### Property 11: List Generation Threshold

*For any* final document, a List of Illustrations SHALL be generated if and only if the document contains 5 or more figures, and a List of Tables SHALL be generated if and only if the document contains 5 or more tables.

**Validates: Requirements 17.1, 17.2, 17.4**

### Property 12: Article Reordering Preserves Independent Numbering

*For any* permutation of article order specified by the user, the final document SHALL contain the articles in that exact order, and each article's internal element numbering SHALL remain independent (starting from 1) regardless of position.

**Validates: Requirements 27.1, 27.2, 27.3**

### Property 13: Incremental Update Preserves Unchanged Articles

*For any* incremental update that replaces article K in an existing thesis document, all other articles (not K) SHALL have their content, Zotero fields, and formatting remain byte-identical to before the update.

**Validates: Requirements 32.1, 32.2, 32.3**

### Property 14: Citation-Reference Consistency

*For any* article in the final document, every author-date citation found in the article's body text SHALL have a corresponding entry in that article's reference list (matching author surname and year), and conversely, orphan citations and unused references SHALL be detected and reported.

**Validates: Requirements 33.1, 33.2, 33.3, 33.4**

### Property 15: Foreign Word Italic Detection

*For any* paragraph in a Portuguese-language section of the final document, every occurrence of a word present in the foreign word dictionary SHALL be formatted in italic. Conversely, *for any* paragraph in a foreign-language section (Abstract, keywords in English), no automatic italic formatting SHALL be applied to words from the dictionary.

**Validates: Requirements 48.1, 48.2, 48.3, 48.4, 48.5**

### Property 16: Word Count Accuracy

*For any* text string, the word counter function SHALL return a count equal to the number of whitespace-separated tokens in the text (excluding empty tokens from multiple spaces).

**Validates: Requirements 38.1, 38.2, 38.3, 38.4, 38.5**

### Property 17: Image DPI Calculation

*For any* embedded image with known pixel dimensions (width_px, height_px) and known print dimensions in the document (width_cm, height_cm), the calculated DPI SHALL equal pixels / (cm / 2.54), and images with DPI < 300 SHALL be flagged in the validation report.

**Validates: Requirements 39.1, 39.2, 39.3**

---

## Error Handling

### Estratégia Geral

O sistema adota uma filosofia de **falha graceful com continuidade** — erros em um arquivo ou etapa não devem interromper o processamento dos demais. Todos os erros são classificados e reportados.

### Classificação de Erros

| Severidade | Comportamento | Exemplos |
|-----------|--------------|----------|
| **FATAL** | Interrompe execução, exibe mensagem clara | Nenhum arquivo fonte válido, metadados ausentes, template corrompido |
| **ERROR** | Registra no relatório, continua processamento | Arquivo fonte corrompido, campo Zotero não preservável, referência órfã |
| **WARNING** | Registra no relatório, não impede geração | Imagem baixa resolução, URL inacessível, referência duplicada, estilo corrigido |
| **INFO** | Apenas no log detalhado | Estatísticas, contagens, durações |

### Padrão de Tratamento

```python
class IntegradorError(Exception):
    """Base exception para erros do Integrador."""
    severity: Literal["fatal", "error", "warning"]
    location: Optional[str]
    suggestion: Optional[str]

class DocumentParseError(IntegradorError): ...
class ZoteroTransferError(IntegradorError): ...
class ValidationError(IntegradorError): ...
class ExportError(IntegradorError): ...
class AIProviderError(IntegradorError): ...
```

### Tratamento por Componente

| Componente | Erro | Ação |
|-----------|------|------|
| Parser | Arquivo corrompido | Pular arquivo, reportar, continuar com demais |
| Parser | Formato inválido (.pdf, .txt) | Rejeitar imediatamente com mensagem descritiva |
| Zotero | Campo não transferível | Preservar texto visível, registrar warning |
| Style Engine | Fonte não disponível | Usar Arial como fallback, registrar |
| AI Assistant | Provider indisponível | Fallback para detecção por regras, registrar warning |
| Exporter | LibreOffice ausente | Reportar erro, sugerir instalação, pular PDF |
| Validator | URL inacessível | Registrar warning, continuar verificação |
| Validator | Rede indisponível | Pular verificação de URLs, registrar info |
| Backup | Disco cheio | Reportar erro, não sobrescrever arquivo existente |
| History | Arquivo corrompido | Recriar histórico vazio, registrar warning |

### Retry Strategy

- **HTTP requests (URLs)**: 1 retry com backoff de 2s, timeout de 10s
- **AI Provider**: 2 retries com backoff exponencial (1s, 3s), fallback para regras
- **File I/O**: Sem retry (falha é geralmente definitiva)

---

## Testing Strategy

### Abordagem Dual: Unit Tests + Property-Based Tests

O IntegraTese utiliza uma estratégia de teste em duas camadas complementares:

1. **Property-Based Tests (PBT)** — Validam propriedades universais (17 properties definidas acima)
2. **Unit Tests (Example-Based)** — Validam cenários específicos, edge cases e integrações

### Ferramentas

| Ferramenta | Uso |
|-----------|-----|
| **pytest** | Framework principal de testes |
| **hypothesis** | Property-based testing para Python |
| **pytest-cov** | Cobertura de código |
| **responses** / **httpx-mock** | Mock de requisições HTTP (URLs) |

### Configuração de Property Tests

- Mínimo **100 iterações** por property test (`@settings(max_examples=100)`)
- Cada property test referencia o design property via tag no docstring:
  ```python
  @given(...)
  def test_content_round_trip(source_doc):
      """Feature: thesis-document-integrator, Property 1: Content Round-Trip Preservation"""
      ...
  ```

### Generators (Hypothesis Strategies)

```python
# Estratégias customizadas para geração de dados de teste
from hypothesis import strategies as st

# Parágrafos com texto arbitrário e estilos válidos
paragraphs = st.builds(Paragraph, text=st.text(min_size=1, max_size=500), ...)

# Campos Zotero com estrutura XML válida
zotero_fields = st.builds(ZoteroField, code=st.from_regex(r'ADDIN ZOTERO_ITEM CSL_CITATION.*'), ...)

# Artigos com número variável de elementos
articles = st.builds(ArticleContent, figures=st.lists(images, min_size=0, max_size=20), ...)

# Metadados válidos
metadata = st.builds(Metadata, autor=st.text(min_size=3), titulo=st.text(min_size=5), ...)

# Dicionário de palavras estrangeiras
foreign_dict = st.frozensets(st.sampled_from(KNOWN_FOREIGN_WORDS + user_words))
```

### Unit Tests (Example-Based)

Focam em:
- Estrutura do documento final (seções na ordem correta)
- Formatação de capa, folha de rosto, folha de aprovação
- Modo artigo isolado (estrutura específica)
- Exportação PDF (integração com LibreOffice)
- CLI argument parsing
- Modo preview e dry-run
- Backup management (max 5, naming)
- Perfis qualificação vs. defesa
- Template customizado (validação de estilos)
- Dedicatória e epígrafe (posicionamento)

### Estrutura de Testes

```
tests/
├── conftest.py                    # Fixtures compartilhadas
├── strategies.py                  # Hypothesis strategies customizadas
├── unit/
│   ├── test_cli.py
│   ├── test_parser.py
│   ├── test_assembler.py
│   ├── test_exporter.py
│   ├── test_backup.py
│   ├── test_history.py
│   └── test_metadata.py
├── properties/
│   ├── test_content_roundtrip.py       # Property 1
│   ├── test_zotero_preservation.py     # Property 2
│   ├── test_style_normalization.py     # Property 3
│   ├── test_heading_formatting.py      # Property 4, 5
│   ├── test_table_formatting.py        # Property 6
│   ├── test_numbering_restart.py       # Property 7, 12
│   ├── test_cross_references.py        # Property 8
│   ├── test_citation_formatting.py     # Property 9
│   ├── test_structure_detection.py     # Property 10
│   ├── test_list_generation.py         # Property 11
│   ├── test_incremental_update.py      # Property 13
│   ├── test_citation_consistency.py    # Property 14
│   ├── test_foreign_words.py           # Property 15
│   ├── test_word_count.py              # Property 16
│   └── test_image_dpi.py              # Property 17
├── integration/
│   ├── test_full_thesis_flow.py
│   ├── test_ai_assistant.py
│   ├── test_pdf_export.py
│   └── test_url_validation.py
└── fixtures/
    ├── sample_article.docx
    ├── sample_with_zotero.docx
    ├── sample_metadata.yaml
    └── fucape_template.docx
```

---

## Estrutura de Arquivos do Projeto

```
IntegraTese/
├── integratese.py                     # Entry point (Click CLI)
├── pyproject.toml                     # Project config, dependencies
├── requirements.txt                   # Pinned dependencies
├── README.md
├── LICENSE
│
├── integratese/                       # Pacote principal
│   ├── __init__.py
│   ├── config.py                      # Constantes, caminhos, defaults
│   │
│   ├── cli/                           # Camada CLI
│   │   ├── __init__.py
│   │   ├── app.py                     # Click commands e groups
│   │   ├── interactive.py             # Modo interativo (prompts)
│   │   └── formatters.py             # Output formatters (terminal)
│   │
│   ├── parser/                        # Leitura de .docx
│   │   ├── __init__.py
│   │   ├── document_parser.py         # Parser principal
│   │   ├── zotero_extractor.py        # Extração de campos Zotero
│   │   ├── image_extractor.py         # Extração de imagens
│   │   ├── equation_extractor.py      # Extração de equações
│   │   └── footnote_extractor.py      # Extração de notas de rodapé
│   │
│   ├── detector/                      # Detecção de estrutura
│   │   ├── __init__.py
│   │   ├── style_detector.py          # Detecção via estilos de Heading
│   │   └── heuristic_detector.py      # Detecção via heurísticas textuais
│   │
│   ├── mapper/                        # Mapeamento de conteúdo
│   │   ├── __init__.py
│   │   ├── content_mapper.py          # Lógica de mapeamento
│   │   └── suggestions.py            # Geração de sugestões automáticas
│   │
│   ├── styles/                        # Motor de estilos
│   │   ├── __init__.py
│   │   ├── engine.py                  # StyleEngine principal
│   │   ├── heading_formatter.py       # Formatação de títulos por nível
│   │   ├── table_formatter.py         # Formatação de tabelas IBGE
│   │   ├── figure_formatter.py        # Formatação de ilustrações
│   │   ├── citation_formatter.py      # Formatação de citações
│   │   └── foreign_words.py           # Detecção e italicização
│   │
│   ├── zotero/                        # Preservação Zotero
│   │   ├── __init__.py
│   │   ├── preservator.py             # Transferência de campos
│   │   ├── field_parser.py            # Parsing de campos complexos
│   │   └── integrity_checker.py       # Verificação de integridade
│   │
│   ├── references/                    # Referências cruzadas
│   │   ├── __init__.py
│   │   ├── numbering.py              # Numeração de elementos por artigo
│   │   ├── cross_ref_updater.py       # Atualização de referências no texto
│   │   └── citation_checker.py        # Consistência citação-referência
│   │
│   ├── assembler/                     # Montagem do documento final
│   │   ├── __init__.py
│   │   ├── thesis_assembler.py        # Montagem modo tese
│   │   ├── article_assembler.py       # Montagem modo artigo isolado
│   │   ├── toc_generator.py           # Geração de sumário
│   │   ├── list_generator.py          # Geração de listas (ilustrações, tabelas)
│   │   ├── cover_generator.py         # Capa, folha de rosto, aprovação
│   │   ├── catalog_card.py            # Ficha catalográfica
│   │   └── pagination.py             # Paginação
│   │
│   ├── validator/                     # Validação de conformidade
│   │   ├── __init__.py
│   │   ├── validator.py               # Orchestrador de validações
│   │   ├── word_count.py              # Contagem de palavras
│   │   ├── element_checker.py         # Fontes de tabelas/figuras
│   │   ├── heading_checker.py         # Capitalização de títulos
│   │   ├── image_checker.py           # Resolução de imagens (DPI)
│   │   ├── blank_page_checker.py      # Páginas em branco
│   │   ├── url_checker.py             # Verificação de URLs
│   │   ├── duplicate_ref_checker.py   # Referências duplicadas
│   │   └── report.py                 # Geração de relatório (text/HTML)
│   │
│   ├── ai/                            # Assistência por IA (opcional)
│   │   ├── __init__.py
│   │   ├── client.py                  # Interface/Protocol para LLM
│   │   ├── gemini_client.py           # Implementação Gemini Flash
│   │   ├── groq_client.py             # Implementação Groq
│   │   └── prompts.py                # Prompts para análise de estrutura
│   │
│   ├── exporter/                      # Exportação
│   │   ├── __init__.py
│   │   └── pdf_exporter.py           # Conversão via LibreOffice
│   │
│   ├── services/                      # Serviços auxiliares
│   │   ├── __init__.py
│   │   ├── backup.py                  # Gestão de backups
│   │   ├── history.py                 # Histórico de execuções
│   │   └── logger.py                 # Log de processamento
│   │
│   ├── models/                        # Data models (dataclasses)
│   │   ├── __init__.py
│   │   ├── document.py                # ParsedDocument, Paragraph, Run, etc.
│   │   ├── metadata.py                # Metadata, BancaMember
│   │   ├── mapping.py                 # ThesisMapping, ArticleMapping
│   │   ├── validation.py             # ValidationIssue, ValidationReport
│   │   └── config.py                 # TemplateConfig
│   │
│   └── resources/                     # Recursos embutidos
│       ├── fucape_template.docx       # Template FUCAPE padrão
│       ├── foreign_words.json         # Dicionário de palavras estrangeiras
│       └── metadata_template.yaml     # Modelo de metadados
│
├── tests/                             # Testes (ver Testing Strategy)
│   ├── conftest.py
│   ├── strategies.py
│   ├── unit/
│   ├── properties/
│   ├── integration/
│   └── fixtures/
│
└── docs/                              # Documentação adicional
    └── metadata_schema.md
```

---

## Dependências Principais

| Pacote | Versão | Uso |
|--------|--------|-----|
| python-docx | ≥1.1.0 | Manipulação de .docx (alto nível) |
| lxml | ≥4.9.0 | Manipulação XML direta (campos Zotero, elementos complexos) |
| click | ≥8.1.0 | CLI framework |
| pyyaml | ≥6.0 | Parsing de arquivos YAML |
| rich | ≥13.0 | Output formatado no terminal (tabelas, progress bars) |
| httpx | ≥0.25.0 | Verificação de URLs (async-capable) |
| hypothesis | ≥6.80.0 | Property-based testing |
| pytest | ≥7.4.0 | Test runner |
| google-generativeai | ≥0.5.0 | Client Gemini Flash (opcional) |
| groq | ≥0.5.0 | Client Groq (opcional) |

---

## Considerações de Design

### Extensibilidade

- **Novos validadores**: Implementar interface `BaseChecker` e registrar no `Validator`
- **Novos provedores de IA**: Implementar `AIClient` Protocol
- **Novos formatos de exportação**: Implementar interface `Exporter`
- **Templates de outras instituições**: Fornecer .docx com estilos Heading 1/2/3

### Performance

- Documentos .docx típicos de tese: 50-200 páginas, processamento < 30s
- Verificação de URLs: paralela com `httpx` async, timeout individual de 10s
- IA: chamadas sob demanda, sem batch — latência aceitável para uso interativo

### Segurança

- API keys de IA lidas de variáveis de ambiente (nunca hardcoded)
- Validação de paths para evitar path traversal em argumentos CLI
- Arquivos de metadados validados com schema antes do processamento
