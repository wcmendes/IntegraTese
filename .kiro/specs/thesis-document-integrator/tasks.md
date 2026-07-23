# Implementation Plan: IntegraTese

## Overview

Implementação incremental do IntegraTese — aplicação CLI Python para integração de documentos Word (.docx) em teses de doutorado FUCAPE. O plano segue a ordem: fundações (setup + modelos) → parser → style engine → Zotero → detector/mapper → assembler → referências → validador → CLI → exportador → serviços → IA → testes de integração.

## Tasks

- [x] 1. Setup do projeto e modelos de dados
  - [x] 1.1 Criar estrutura do projeto e configuração
    - Criar `pyproject.toml` com dependências (python-docx, lxml, click, pyyaml, rich, httpx, hypothesis, pytest)
    - Criar `integratese/__init__.py` e `integratese/config.py` com constantes e defaults
    - Criar `tests/conftest.py` e `tests/__init__.py`
    - _Requirements: 24.1, 24.2_

  - [x] 1.2 Implementar modelos de dados (dataclasses)
    - Criar `integratese/models/__init__.py`
    - Criar `integratese/models/document.py` com: Paragraph, Run, ParagraphProperties, Heading, ZoteroField, EmbeddedImage, Equation, Footnote, Section, ArticleContent
    - Criar `integratese/models/metadata.py` com: BancaMember, Metadata (validação de campos obrigatórios)
    - Criar `integratese/models/mapping.py` com: ThesisMapping, ArticleMapping, DocumentRef
    - Criar `integratese/models/validation.py` com: ValidationIssue, ValidationReport, DocumentStatistics
    - Criar `integratese/models/config.py` com: TemplateConfig (defaults FUCAPE)
    - _Requirements: 21.1, 21.3, 4.1, 4.2_

  - [x] 1.3 Implementar carregamento e validação de metadados
    - Criar parser YAML/JSON para Arquivo_Metadados em `integratese/models/metadata.py`
    - Implementar validação de campos obrigatórios (autor, titulo, orientador, cidade, ano)
    - Implementar geração de template de metadados (`metadata_template.yaml`)
    - _Requirements: 21.1, 21.2, 21.3, 21.4_

  - [x] 1.4 Criar hierarquia de exceções
    - Criar `integratese/exceptions.py` com: IntegradorError, DocumentParseError, ZoteroTransferError, ValidationError, ExportError, AIProviderError
    - Implementar classificação por severidade (fatal, error, warning)
    - _Requirements: 1.2, 1.3_

- [x] 2. Document Parser — Leitura de .docx
  - [x] 2.1 Implementar parser principal de documentos
    - Criar `integratese/parser/__init__.py`
    - Criar `integratese/parser/document_parser.py` com classe DocumentParser
    - Implementar `parse(path: Path) -> ParsedDocument`: extração de parágrafos, estilos, runs, propriedades
    - Implementar validação de formato (.docx) e tratamento de arquivos corrompidos
    - _Requirements: 24.1, 24.3, 1.1, 1.2, 1.3, 1.4_

  - [x] 2.2 Implementar extrator de campos Zotero
    - Criar `integratese/parser/zotero_extractor.py`
    - Implementar detecção de campos simples (`w:fldSimple`) e complexos (`w:fldChar` begin/separate/end)
    - Extrair instrText, result text e preservar referência ao XML original
    - _Requirements: 3.1, 3.2, 25.1_

  - [x] 2.3 Implementar extrator de imagens e equações
    - Criar `integratese/parser/image_extractor.py`: extrair imagens com rel_id, content_type, data, dimensões EMU, DPI
    - Criar `integratese/parser/equation_extractor.py`: extrair equações OMML, OLE e MathType
    - _Requirements: 24.3, 16.1, 39.1_

  - [x] 2.4 Implementar extrator de notas de rodapé
    - Criar `integratese/parser/footnote_extractor.py`
    - Extrair notas com ID, texto, runs e referência ao parágrafo
    - _Requirements: 15.1, 15.2_

  - [ ]* 2.5 Write property test for Content Round-Trip Preservation
    - **Property 1: Content Round-Trip Preservation**
    - **Validates: Requirements 24.4**

- [x] 3. Style Engine — Motor de estilos FUCAPE
  - [x] 3.1 Implementar engine principal de estilos
    - Criar `integratese/styles/__init__.py`
    - Criar `integratese/styles/engine.py` com classe StyleEngine
    - Implementar `apply_body_text`: fonte Arial 12, espaçamento duplo, recuo 1.25cm, justificado, 6pt antes/depois
    - Implementar `correct_conflicting_styles`: detecção e correção de fontes/espaçamentos divergentes
    - Implementar registro de alterações em log
    - _Requirements: 4.2, 19.1, 19.2, 19.3, 19.4_

  - [x] 3.2 Implementar formatador de headings por nível
    - Criar `integratese/styles/heading_formatter.py`
    - Implementar formatação Level 1: maiúsculas + negrito, Arial 12, esquerda, 24pt, simples
    - Implementar formatação Level 2: maiúsculas + sem negrito
    - Implementar formatação Level 3: sentence case + negrito
    - Implementar formatação Level 4: sentence case + sem negrito
    - Implementar page break antes de Seção_Primária
    - _Requirements: 4.3, 4.4, 4.5, 4.6, 4.7_

  - [x] 3.3 Implementar formatador de tabelas e ilustrações
    - Criar `integratese/styles/table_formatter.py`: título superior Arial 10, conteúdo Arial 10, fonte inferior Arial 10, sem bordas laterais, notas abaixo da fonte
    - Criar `integratese/styles/figure_formatter.py`: título superior (tipo + número + travessão + título), fonte inferior Arial 10, legendas abaixo
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 6.1, 6.2, 6.3, 6.4_

  - [x] 3.4 Implementar formatador de citações
    - Criar `integratese/styles/citation_formatter.py`
    - Implementar detecção de citação curta (<40 palavras): inline com aspas duplas, Arial 12, espaçamento duplo
    - Implementar detecção de citação longa (≥40 palavras): bloco recuado 1.25cm, sem aspas, simples
    - _Requirements: 12.1, 12.2, 12.3_

  - [x] 3.5 Implementar detecção de palavras estrangeiras
    - Criar `integratese/styles/foreign_words.py`
    - Implementar dicionário interno de termos (et al., a priori, stakeholders, framework, etc.)
    - Implementar detecção de uni-gramas, bi-gramas e tri-gramas
    - Não aplicar em seções em idioma estrangeiro (Abstract, keywords)
    - Preservar itálico existente sem duplicar
    - _Requirements: 48.1, 48.2, 48.3, 48.4, 48.5_

  - [ ]* 3.6 Write property tests for Style Engine
    - **Property 3: Style Normalization of Body Text**
    - **Property 4: Heading Formatting Invariant**
    - **Property 5: Page Break Only for Primary Sections**
    - **Validates: Requirements 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 19.1, 19.2**

  - [ ]* 3.7 Write property tests for tables, citations, and foreign words
    - **Property 6: Table Formatting Rules**
    - **Property 9: Citation Formatting by Word Count**
    - **Property 15: Foreign Word Italic Detection**
    - **Validates: Requirements 5.1-5.5, 12.1, 12.2, 48.1-48.5**

- [x] 4. Zotero Preservator — Preservação de campos de citação
  - [x] 4.1 Implementar preservador de campos Zotero
    - Criar `integratese/zotero/__init__.py`
    - Criar `integratese/zotero/preservator.py` com classe ZoteroPreservator
    - Implementar `transfer_fields`: deep clone de XML entre begin/end, preservar namespaces
    - Implementar gestão de relationship entries (rIds) entre documentos
    - Implementar `extract_field_xml` e `insert_field_xml`
    - _Requirements: 3.1, 3.2, 3.3_

  - [x] 4.2 Implementar parser de campos complexos Zotero
    - Criar `integratese/zotero/field_parser.py`
    - Implementar parsing de campos simples (w:fldSimple) e complexos (w:fldChar begin/separate/end)
    - Detectar "ADDIN ZOTERO_ITEM" e "ADDIN Mendeley" nos instrText
    - _Requirements: 3.1, 3.2_

  - [x] 4.3 Implementar verificador de integridade Zotero
    - Criar `integratese/zotero/integrity_checker.py`
    - Implementar contagem de campos fonte vs. final
    - Implementar alerta para campos perdidos com identificação de documento fonte
    - Registrar aviso para campos não preserváveis
    - _Requirements: 3.4, 25.1, 25.2, 25.3_

  - [ ]* 4.4 Write property test for Zotero Field XML Preservation
    - **Property 2: Zotero Field XML Preservation**
    - **Validates: Requirements 3.1, 3.2, 25.1, 25.2, 25.3**

- [~] 5. Checkpoint - Parser, Style Engine e Zotero
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Structure Detector e Content Mapper
  - [x] 6.1 Implementar detector de estrutura por estilos
    - Criar `integratese/detector/__init__.py`
    - Criar `integratese/detector/style_detector.py`
    - Implementar detecção de hierarquia via Heading 1/2/3 do Word
    - Implementar classificação do tipo de documento (article, introduction, conclusion, unknown)
    - _Requirements: 13.1, 13.2, 13.4_

  - [x] 6.2 Implementar detector heurístico (fallback)
    - Criar `integratese/detector/heuristic_detector.py`
    - Implementar detecção por padrões textuais (INTRODUÇÃO, METODOLOGIA, RESULTADOS, etc.)
    - Implementar confidence score para sugestões
    - _Requirements: 13.1, 13.4_

  - [x] 6.3 Implementar content mapper
    - Criar `integratese/mapper/__init__.py`
    - Criar `integratese/mapper/content_mapper.py` com classe ContentMapper
    - Implementar `map_interactive`: solicitar mapeamento ao usuário
    - Implementar `map_from_metadata`: mapeamento via Arquivo_Metadados (modo batch)
    - Implementar `suggest_mapping`: sugestão automática baseada em detecção
    - Criar `integratese/mapper/suggestions.py` para geração de sugestões
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 13.2, 13.3_

  - [ ]* 6.4 Write property test for Structure Detection
    - **Property 10: Structure Detection from Heading Styles**
    - **Validates: Requirements 13.1, 13.2**

- [x] 7. Document Assembler — Montagem do documento final
  - [x] 7.1 Implementar assembler modo tese
    - Criar `integratese/assembler/__init__.py`
    - Criar `integratese/assembler/thesis_assembler.py` com classe ThesisAssembler
    - Implementar montagem na ordem: capa, folha de rosto, ficha catalográfica, folha de aprovação, dedicatória, agradecimentos, epígrafe, resumo, abstract, listas, sumário, introdução, artigos, conclusão
    - Implementar inserção de conteúdo dos artigos com estrutura completa (resumo, seções, referências, apêndices, anexos)
    - _Requirements: 2.1, 2.4, 27.1, 27.2, 42.1, 42.2_

  - [x] 7.2 Implementar gerador de páginas de capa e pré-textuais
    - Criar `integratese/assembler/cover_generator.py`
    - Implementar capa: instituição, autor, título, cidade, ano com espaçamentos exatos
    - Implementar folha de rosto e folha de aprovação
    - Implementar dedicatória (15cm do topo, recuo 10cm) e epígrafe (2cm do rodapé, recuo 7cm)
    - _Requirements: 2.2, 2.3, 23.1, 23.2, 23.3_

  - [x] 7.3 Implementar gerador de ficha catalográfica
    - Criar `integratese/assembler/catalog_card.py`
    - Implementar geração com: autor (sobrenome), título, ano, folhas, natureza, orientador, programa, palavras-chave, classificação
    - Posicionar no verso da folha de rosto
    - _Requirements: 36.1, 36.2, 36.3, 36.4_

  - [x] 7.4 Implementar gerador de sumário automático
    - Criar `integratese/assembler/toc_generator.py`
    - Implementar campo TOC do Word com heading styles (Heading 1/2/3)
    - Formatar título "SUMÁRIO" centralizado, negrito, maiúsculas, Arial 12
    - Espaçamento 1,5 entre entradas, numeração de página
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

  - [x] 7.5 Implementar gerador de listas (ilustrações e tabelas)
    - Criar `integratese/assembler/list_generator.py`
    - Implementar threshold de 5 itens para geração
    - Formatar: título centralizado, negrito, maiúsculas; conteúdo com tipo, número, descrição, página
    - _Requirements: 17.1, 17.2, 17.3, 17.4_

  - [x] 7.6 Implementar paginação
    - Criar `integratese/assembler/pagination.py`
    - Implementar algarismos arábicos no canto superior direito
    - Contagem a partir da folha de rosto, exibição a partir da parte textual
    - _Requirements: 4.8_

  - [x] 7.7 Implementar assembler modo artigo isolado
    - Criar `integratese/assembler/article_assembler.py`
    - Implementar estrutura: página de informações (título, autor, titulação, e-mail, ORCID, resumo, palavras-chave, abstract, keywords) + texto do artigo
    - Aplicar margens 3/2/3/2, espaçamento simples, sem espaço entre parágrafos, recuo 1.25cm
    - Numeração de elementos a partir de 1
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7_

  - [ ]* 7.8 Write property test for List Generation Threshold
    - **Property 11: List Generation Threshold**
    - **Validates: Requirements 17.1, 17.2, 17.4**

- [ ] 8. Cross-Reference Updater e Numeração
  - [x] 8.1 Implementar numeração independente por artigo
    - Criar `integratese/references/__init__.py`
    - Criar `integratese/references/numbering.py`
    - Implementar renumeração de figuras, tabelas, quadros, equações a partir de 1 por artigo
    - Implementar renumeração de notas de rodapé sequenciais por artigo
    - Implementar renomeação de apêndices/anexos (A, B, C...) por artigo
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 15.2, 28.1, 28.2, 28.3_

  - [x] 8.2 Implementar atualizador de referências cruzadas
    - Criar `integratese/references/cross_ref_updater.py`
    - Implementar regex para padrões: "Tabela N", "Figura N", "Quadro N", "Gráfico N"
    - Implementar atualização de números no texto conforme numbering_map
    - Implementar detecção de referências órfãs
    - Tratar bookmarks e REF fields do Word
    - _Requirements: 20.1, 20.2, 20.3_

  - [~] 8.3 Implementar verificador de consistência citação-referência
    - Criar `integratese/references/citation_checker.py`
    - Implementar comparação citações autor-data vs. lista de referências por artigo
    - Detectar citações órfãs e referências não utilizadas
    - Considerar variações APA (et al., múltiplos autores, com/sem parênteses)
    - _Requirements: 33.1, 33.2, 33.3, 33.4_

  - [ ]* 8.4 Write property tests for numbering and cross-references
    - **Property 7: Per-Article Element Numbering Restart**
    - **Property 8: Cross-Reference Consistency After Renumbering**
    - **Property 12: Article Reordering Preserves Independent Numbering**
    - **Validates: Requirements 7.1-7.4, 20.1-20.3, 27.1-27.3, 28.1-28.3**

  - [ ]* 8.5 Write property test for Citation-Reference Consistency
    - **Property 14: Citation-Reference Consistency**
    - **Validates: Requirements 33.1, 33.2, 33.3, 33.4**

- [~] 9. Checkpoint - Assembler e Referências
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Validator — Verificações de conformidade
  - [~] 10.1 Implementar orquestrador de validações
    - Criar `integratese/validator/__init__.py`
    - Criar `integratese/validator/validator.py` com classe Validator
    - Implementar `validate(doc, metadata) -> ValidationReport`
    - Orquestrar chamadas a todos os checkers e agregar resultados
    - Classificar issues por severidade (error, warning)
    - _Requirements: 14.1, 14.7_

  - [~] 10.2 Implementar checkers de contagem e conteúdo
    - Criar `integratese/validator/word_count.py`: contagem de palavras por seção, verificar limites (resumo geral 150-500, resumo artigo max 250)
    - Criar `integratese/validator/element_checker.py`: verificar se tabelas/ilustrações possuem título e fonte
    - _Requirements: 14.2, 14.3, 14.4, 14.5, 14.6, 38.1, 38.2, 38.3, 38.4, 38.5_

  - [~] 10.3 Implementar checkers de formatação
    - Criar `integratese/validator/heading_checker.py`: verificar capitalização de títulos por nível
    - Criar `integratese/validator/image_checker.py`: verificar DPI de imagens (min 300)
    - Criar `integratese/validator/blank_page_checker.py`: detectar páginas em branco indesejadas
    - _Requirements: 37.1, 37.2, 37.3, 37.4, 39.1, 39.2, 39.3, 40.1, 40.2, 40.3_

  - [~] 10.4 Implementar checkers de referências e URLs
    - Criar `integratese/validator/url_checker.py`: verificação HTTP HEAD com timeout 10s, retry
    - Criar `integratese/validator/duplicate_ref_checker.py`: detectar referências duplicadas entre artigos
    - _Requirements: 41.1, 41.2, 41.3, 41.4, 34.1, 34.2, 34.3_

  - [~] 10.5 Implementar gerador de relatório
    - Criar `integratese/validator/report.py`
    - Implementar `to_text()`: relatório em texto para console
    - Implementar `to_html()`: relatório HTML navegável com âncoras, resumo executivo, links internos
    - _Requirements: 46.1, 46.2, 46.3, 46.4_

  - [ ]* 10.6 Write property tests for Word Count and Image DPI
    - **Property 16: Word Count Accuracy**
    - **Property 17: Image DPI Calculation**
    - **Validates: Requirements 38.1-38.5, 39.1-39.3**

- [ ] 11. CLI Layer — Interface de linha de comando
  - [~] 11.1 Implementar comandos Click e roteamento
    - Criar `integratese/cli/__init__.py`
    - Criar `integratese/cli/app.py` com Click commands: `tese`, `artigo`, `preview`, `dry-run`, `historico`, `template-meta`
    - Implementar argumentos: --sources, --metadata, --output, --mode, --pdf, --dry-run
    - Criar `integratese.py` (entry point)
    - _Requirements: 30.1, 30.2, 30.3, 30.4, 45.1_

  - [~] 11.2 Implementar modo interativo
    - Criar `integratese/cli/interactive.py`
    - Implementar prompts para mapeamento de documentos (Rich prompts)
    - Implementar confirmação de sugestões de detecção
    - Implementar preview interativo da estrutura
    - _Requirements: 10.1, 13.3, 18.1, 18.2, 18.3, 18.4, 30.1_

  - [~] 11.3 Implementar formatadores de saída
    - Criar `integratese/cli/formatters.py`
    - Implementar formatação Rich para: preview hierárquico, relatório de validação, histórico, progress bars
    - _Requirements: 18.1, 18.4, 30.1_

  - [~] 11.4 Implementar modo dry-run e preview
    - Implementar processamento completo sem geração de arquivo final
    - Exibir relatório: estrutura detectada, mapeamento proposto, contagens, validações
    - Implementar preview de estrutura com indicação de fonte por seção
    - _Requirements: 45.1, 45.2, 45.3, 45.4, 18.1, 18.2, 18.3, 18.4_

  - [ ]* 11.5 Write unit tests for CLI
    - Testar parsing de argumentos
    - Testar modos de operação (tese, artigo, dry-run, preview)
    - Testar validação de inputs
    - _Requirements: 30.1, 30.2, 30.3, 30.4_

- [~] 12. Checkpoint - Validator e CLI
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 13. Exporter — Exportação PDF
  - [~] 13.1 Implementar exportador PDF via LibreOffice
    - Criar `integratese/exporter/__init__.py`
    - Criar `integratese/exporter/pdf_exporter.py` com classe PDFExporter
    - Implementar `check_libreoffice_available()`: detecção de LibreOffice headless
    - Implementar `export(docx_path, output_path) -> ExportResult`: conversão via subprocess
    - Implementar tratamento de erro quando LibreOffice ausente
    - _Requirements: 29.1, 29.2, 29.3_

- [ ] 14. Services — Backup, Histórico, Logger
  - [~] 14.1 Implementar gerenciador de backup
    - Criar `integratese/services/__init__.py`
    - Criar `integratese/services/backup.py` com classe BackupManager
    - Implementar `create_backup`: cópia com sufixo timestamp
    - Implementar `cleanup_old_backups`: manter máximo 5, remover antigos
    - _Requirements: 22.1, 22.2, 22.3_

  - [~] 14.2 Implementar rastreador de histórico
    - Criar `integratese/services/history.py` com classe HistoryTracker
    - Implementar `record_execution`: registrar em `.integrador_historico.json`
    - Implementar `get_history` e `cleanup` (max 50 entradas)
    - _Requirements: 47.1, 47.2, 47.3, 47.4_

  - [~] 14.3 Implementar logger de processamento
    - Criar `integratese/services/logger.py` com classe ProcessingLogger
    - Implementar logging de: extrações por documento, alterações de estilo, sumário final com duração
    - Implementar salvar log em arquivo com timestamp
    - _Requirements: 31.1, 31.2, 31.3, 31.4_

- [ ] 15. AI Assistant — Assistência por IA (opcional)
  - [~] 15.1 Implementar interface e clientes de IA
    - Criar `integratese/ai/__init__.py`
    - Criar `integratese/ai/client.py` com Protocol AIClient
    - Criar `integratese/ai/gemini_client.py` com GeminiFlashClient
    - Criar `integratese/ai/groq_client.py` com GroqClient
    - Criar `integratese/ai/prompts.py` com prompts para análise de estrutura e classificação
    - _Requirements: 35.1, 35.2, 35.3, 35.5_

  - [~] 15.2 Implementar AI Assistant com fallback
    - Criar `integratese/ai/assistant.py` com classe AIAssistant (wrapper)
    - Implementar `is_available()`: verificar configuração e conectividade
    - Implementar `infer_sections`: análise semântica para detecção de estrutura
    - Implementar `classify_quote`: classificação de citações ambíguas
    - Implementar fallback para regras determinísticas quando IA indisponível
    - _Requirements: 35.4, 35.6, 35.7_

- [ ] 16. Revisão Incremental
  - [~] 16.1 Implementar atualização parcial de artigos
    - Adicionar funcionalidade em `integratese/assembler/thesis_assembler.py`
    - Implementar substituição de artigo específico mantendo restante intacto
    - Renumerar elementos do artigo atualizado
    - Atualizar sumário após substituição
    - Preservar Campos_Zotero dos demais artigos
    - _Requirements: 32.1, 32.2, 32.3, 32.4_

  - [ ]* 16.2 Write property test for Incremental Update
    - **Property 13: Incremental Update Preserves Unchanged Articles**
    - **Validates: Requirements 32.1, 32.2, 32.3**

- [ ] 17. Funcionalidades complementares
  - [~] 17.1 Implementar suporte a múltiplos idiomas de resumo
    - Adicionar lógica em assembler para posicionar resumos adicionais após Abstract
    - Formatação: título centralizado, negrito, maiúsculas, Arial 12; texto justificado, espaçamento 1,5
    - Incluir palavras-chave por idioma
    - _Requirements: 26.1, 26.2, 26.3_

  - [~] 17.2 Implementar perfis de formatação (qualificação vs. defesa)
    - Adicionar lógica de perfil ao assembler
    - Perfil "qualificacao": elementos opcionais (resumo, abstract, introdução, conclusão geral)
    - Perfil "defesa": exigir todos os elementos, reportar erro se ausente
    - Default: "defesa"
    - _Requirements: 43.1, 43.2, 43.3, 43.4_

  - [~] 17.3 Implementar suporte a template customizado
    - Implementar leitura de template .docx fornecido pelo usuário
    - Validar presença de Heading 1/2/3 no template
    - Extrair configurações de estilo do template customizado
    - _Requirements: 44.1, 44.2, 44.3, 44.4_

  - [~] 17.4 Implementar ordenação configurável de artigos
    - Implementar reordenação baseada em `ordem_artigos` do metadados
    - Manter numeração independente correta após reordenação
    - _Requirements: 27.1, 27.2, 27.3_

  - [~] 17.5 Criar recursos embutidos
    - Criar `integratese/resources/foreign_words.json` com dicionário de termos estrangeiros
    - Criar `integratese/resources/metadata_template.yaml` com modelo de metadados completo
    - Incluir `integratese/resources/fucape_template.docx` (placeholder para template base)
    - _Requirements: 21.4, 48.2_

- [~] 18. Checkpoint - Integração completa
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 19. Hypothesis Strategies e testes de integração
  - [~] 19.1 Implementar Hypothesis strategies customizadas
    - Criar `tests/strategies.py`
    - Implementar strategies para: Paragraph, Run, ZoteroField, EmbeddedImage, ArticleContent, Metadata
    - Implementar strategy para documentos .docx válidos mínimos
    - _Requirements: 24.4_

  - [ ]* 19.2 Write integration tests for full thesis flow
    - Criar `tests/integration/test_full_thesis_flow.py`
    - Testar pipeline completo: parse → detect → map → assemble → validate
    - Testar modo tese com 3 artigos e verificar estrutura do documento final
    - _Requirements: 2.1, 2.4, 24.2_

  - [ ]* 19.3 Write integration tests for article mode
    - Criar `tests/integration/test_article_mode.py`
    - Testar pipeline modo artigo isolado completo
    - Verificar estrutura e formatação do artigo gerado
    - _Requirements: 11.1, 11.2, 11.6, 11.7_

  - [ ]* 19.4 Write integration tests for AI assistant
    - Criar `tests/integration/test_ai_assistant.py`
    - Testar com mock de provider
    - Testar fallback quando IA indisponível
    - _Requirements: 35.4, 35.7_

- [~] 20. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- The project uses Python 3.10+ with python-docx, lxml, click, pyyaml, rich, httpx, hypothesis, and pytest
- All IA features are optional and must fallback gracefully to deterministic rules
- LibreOffice headless is required only for PDF export

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "1.4"] },
    { "id": 2, "tasks": ["1.3"] },
    { "id": 3, "tasks": ["2.1", "3.1"] },
    { "id": 4, "tasks": ["2.2", "2.3", "2.4", "3.2", "3.3"] },
    { "id": 5, "tasks": ["2.5", "3.4", "3.5"] },
    { "id": 6, "tasks": ["3.6", "3.7", "4.1", "4.2"] },
    { "id": 7, "tasks": ["4.3", "4.4"] },
    { "id": 8, "tasks": ["6.1", "6.2"] },
    { "id": 9, "tasks": ["6.3", "6.4"] },
    { "id": 10, "tasks": ["7.1", "7.7"] },
    { "id": 11, "tasks": ["7.2", "7.3", "7.4", "7.5", "7.6"] },
    { "id": 12, "tasks": ["7.8", "8.1"] },
    { "id": 13, "tasks": ["8.2", "8.3"] },
    { "id": 14, "tasks": ["8.4", "8.5"] },
    { "id": 15, "tasks": ["10.1"] },
    { "id": 16, "tasks": ["10.2", "10.3", "10.4"] },
    { "id": 17, "tasks": ["10.5", "10.6"] },
    { "id": 18, "tasks": ["11.1"] },
    { "id": 19, "tasks": ["11.2", "11.3", "11.4"] },
    { "id": 20, "tasks": ["11.5", "13.1"] },
    { "id": 21, "tasks": ["14.1", "14.2", "14.3"] },
    { "id": 22, "tasks": ["15.1"] },
    { "id": 23, "tasks": ["15.2", "16.1"] },
    { "id": 24, "tasks": ["16.2", "17.1", "17.2", "17.3", "17.4", "17.5"] },
    { "id": 25, "tasks": ["19.1"] },
    { "id": 26, "tasks": ["19.2", "19.3", "19.4"] }
  ]
}
```
