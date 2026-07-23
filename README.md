# 📄 IntegraTese

Integre múltiplos artigos Word em uma tese de doutorado formatada — preservando Zotero, normas FUCAPE e APA 7ª edição.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![License](https://img.shields.io/badge/license-MIT-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

English | [Português](#português)

## About

IntegraTese is a document integration system that takes multiple Word (.docx) files — articles, sections, metadata — and assembles them into a complete doctoral thesis following the FUCAPE template. It preserves Zotero citation fields, applies academic formatting rules automatically, and validates the final document for compliance.

### Key Capabilities

- **Zotero preservation**: Citation fields (XML/OLE) remain fully editable after integration
- **Automatic formatting**: Fonts, margins, spacing, headings — all applied per FUCAPE norms
- **Independent numbering**: Figures, tables, and charts restart per article
- **Smart detection**: Auto-detects document structure from heading styles
- **Validation report**: Checks compliance, missing elements, broken references, and image resolution
- **AI-assisted** (optional): Uses LLMs to infer structure when headings are missing

## Features

| Feature | Description |
|---------|-------------|
| **Merge** | Combine multiple .docx files into a single thesis document |
| **Zotero fields** | Preserve all citation fields intact and editable |
| **Auto-format** | Apply FUCAPE template formatting (Arial, margins, spacing, headings) |
| **Table of Contents** | Generate Word TOC field with correct hierarchy |
| **Validation** | Produce compliance report (word counts, missing sources, orphan refs) |
| **Preview** | Show assembled structure before generating the final file |
| **Standalone article** | Format a single article without full thesis structure |
| **Cross-references** | Update figure/table numbers and their in-text references |
| **Incremental update** | Replace only one article without reprocessing the entire thesis |
| **PDF export** | Convert final document to PDF via LibreOffice headless |
| **Foreign words** | Auto-italicize non-Portuguese terms (except in Abstract sections) |
| **URL check** | Verify accessibility of URLs in reference lists |
| **Custom template** | Bring your own .docx template for other institutions |

## How it works

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Word articles  │────▶│   IntegraTese    │────▶│  Thesis .docx   │
│  (.docx files)  │     │                  │     │  (formatted)    │
└─────────────────┘     └──────────────────┘     └─────────────────┘
        +                        │
┌─────────────────┐              ▼
│  metadata.yaml  │     ┌──────────────────┐
│  (author, banca)│     │  Validation &    │
└─────────────────┘     │  Report (HTML)   │
                        └──────────────────┘
```

## Installation

```bash
# Clone the repository
git clone https://github.com/wcmendes/IntegraTese.git
cd IntegraTese

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

## Web Interface

IntegraTese includes a graphical web interface built with Streamlit for users who prefer a visual workflow.

```bash
# Start the web interface
streamlit run app.py
```

The interface provides:
- **Modo Tese**: Upload multiple .docx files, fill metadata, and generate your thesis
- **Modo Artigo**: Format a single article with FUCAPE styles
- **Preview**: Visualize document structure and detection confidence
- **Validação**: Run compliance checks with interactive colored reports
- **Configurações**: Manage AI providers, custom templates, and foreign word dictionary

The app opens in your browser at `http://localhost:8501`.

## Usage

### Interactive mode

```bash
python integratese.py --interactive
```

### Batch mode

```bash
python integratese.py \
  --metadata metadata.yaml \
  --sources artigo1.docx artigo2.docx artigo3.docx \
  --output tese_final.docx
```

### Standalone article mode

```bash
python integratese.py \
  --mode artigo \
  --metadata metadata.yaml \
  --sources meu_artigo.docx \
  --output artigo_formatado.docx
```

### Dry-run (no output file)

```bash
python integratese.py \
  --metadata metadata.yaml \
  --sources artigo1.docx artigo2.docx artigo3.docx \
  --dry-run
```

### Workflow example

```bash
# 1. Prepare your metadata file
cp metadata_template.yaml metadata.yaml
# Edit metadata.yaml with your thesis info (author, title, banca, etc.)

# 2. Preview the structure
python integratese.py --metadata metadata.yaml --sources *.docx --preview

# 3. Generate the thesis
python integratese.py --metadata metadata.yaml --sources *.docx --output tese.docx

# 4. Check the validation report
# → relatorio_validacao_20250722_143022.html (opens in browser)
```

## Metadata template

```yaml
# metadata.yaml
perfil: defesa  # or "qualificacao"
num_artigos: 3

autor: "Nome Completo do Autor"
titulo: "Título da Tese"
subtitulo: "Subtítulo (opcional)"
orientador: "Prof. Dr. Nome do Orientador"
programa: "Ciências Contábeis e Administração"
unidade: "FUCAPE VIX"
cidade: "Vitória"
ano: 2025

banca:
  - nome: "Prof. Dr. Fulano"
    instituicao: "FUCAPE"
  - nome: "Prof.ª Dra. Ciclana"
    instituicao: "USP"

resumo: "Texto do resumo geral (150-500 palavras)..."
palavras_chave: ["palavra1", "palavra2", "palavra3"]
abstract: "English abstract text (150-500 words)..."
keywords: ["keyword1", "keyword2", "keyword3"]

ordem_artigos: [1, 2, 3]
```

## Profiles

| Profile | Optional elements |
|---------|-------------------|
| `defesa` | All elements required |
| `qualificacao` | Resumo, Abstract, Introdução Geral, Conclusão Geral are optional |

## Validation checks

IntegraTese validates your thesis for:

- ✅ Word count limits (resumo: 150–500, resumo artigo: ≤250)
- ✅ Missing table/figure sources
- ✅ Missing keywords after abstracts
- ✅ Heading capitalization per hierarchy level
- ✅ Zotero field integrity (source vs. final count)
- ✅ Orphan cross-references
- ✅ Image resolution (≥300 DPI)
- ✅ Unintentional blank pages
- ✅ Broken URLs in references
- ✅ Citation–reference consistency
- ✅ Duplicate references across articles

## Related Projects

| Project | Description |
|---------|-------------|
| [MdBundle for Zotero](https://github.com/wcmendes/MdBundle-for-Zotero) | Bundle, analyze & export PDF/MD attachments from Zotero |
| [pdftollm](https://github.com/wcmendes/pdftollm) | High-quality PDF→MD conversion with OCR support |

## Compatibility

| Requirement | Version |
|-------------|---------|
| Python | 3.10+ |
| Microsoft Word | 2016+ (for opening output) |
| Zotero | 6.x / 7.x (for citation fields) |

---

## Português

### Sobre

IntegraTese é um sistema de integração de documentos que recebe múltiplos arquivos Word (.docx) — artigos, seções, metadados — e os monta em uma tese de doutorado completa seguindo o template FUCAPE. Preserva campos de citação do Zotero, aplica regras de formatação acadêmica automaticamente e valida o documento final quanto à conformidade.

### Funcionalidades

| Funcionalidade | Descrição |
|---------------|-----------|
| **Merge** | Combina múltiplos .docx em um único documento de tese |
| **Campos Zotero** | Preserva todos os campos de citação intactos e editáveis |
| **Auto-formatação** | Aplica formatação FUCAPE (Arial, margens, espaçamento, títulos) |
| **Sumário** | Gera campo de sumário do Word com hierarquia correta |
| **Validação** | Produz relatório de conformidade (contagens, fontes faltantes, refs órfãs) |
| **Preview** | Mostra estrutura montada antes de gerar o arquivo final |
| **Artigo isolado** | Formata um artigo individual sem estrutura de tese |
| **Referências cruzadas** | Atualiza numeração de figuras/tabelas e suas menções no texto |
| **Atualização incremental** | Substitui apenas um artigo sem reprocessar a tese inteira |
| **Exportar PDF** | Converte documento final para PDF via LibreOffice headless |
| **Palavras estrangeiras** | Italiza automaticamente termos não-portugueses (exceto no Abstract) |
| **Verificação de URLs** | Verifica acessibilidade de URLs nas listas de referências |
| **Template customizável** | Aceita seu próprio .docx de template para outras instituições |

### Instalação

```bash
git clone https://github.com/wcmendes/IntegraTese.git
cd IntegraTese
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Interface Web

IntegraTese inclui uma interface web gráfica construída com Streamlit.

```bash
# Iniciar a interface web
streamlit run app.py
```

A interface oferece:
- **Modo Tese**: Upload de múltiplos .docx, formulário de metadados e geração da tese
- **Modo Artigo**: Formatar um artigo individual no padrão FUCAPE
- **Preview**: Visualizar estrutura e confiança da detecção
- **Validação**: Executar verificações de conformidade com relatório interativo
- **Configurações**: Gerenciar provedores de IA, templates e dicionário de termos estrangeiros

### Uso rápido

```bash
# Modo interativo
python integratese.py --interactive

# Modo batch
python integratese.py --metadata metadata.yaml --sources artigo1.docx artigo2.docx artigo3.docx --output tese.docx
```

---

## Author

**William Corrêa Mendes**

Diretor de Gestão de TI — [IFMA](http://www.ifma.edu.br/) · Coordenador do Observatório de Egressos (SETEC/MEC)
MSc. Engenharia Elétrica / Ciência da Computação — UFMA · Doutorando — Fucape Business School

[Lattes](http://lattes.cnpq.br/7726054867638395) | [LinkedIn](https://www.linkedin.com/in/williamcmendes/) | [GitHub](https://github.com/wcmendes) | [ORCID](https://orcid.org/0009-0006-8272-8549)

## Support the Project

If IntegraTese is useful for your research, consider supporting its development:

- ⭐ Star this repository
- 🐛 [Report bugs or suggest features](https://github.com/wcmendes/IntegraTese/issues)
- 🔀 [Submit a Pull Request](https://github.com/wcmendes/IntegraTese/pulls)
- 💜 [GitHub Sponsors](https://github.com/sponsors/wcmendes)
- ☕ [Buy Me a Coffee](https://buymeacoffee.com/wcmendes)
- 🇧🇷 PIX: `2ddcbe7b-e3f3-4502-ae29-c735beee9ed6`

## License

MIT
