# Requirements Document

## Introduction

Sistema para integração e mesclagem de múltiplos arquivos Word (.docx) em um template de tese de doutorado da FUCAPE. O sistema aceita artigos e seções individuais como entrada e os organiza conforme a estrutura obrigatória do template, preservando campos de citação do Zotero e respeitando toda a formatação acadêmica exigida. O sistema também oferece um modo de formatação de artigo isolado, aplicando as mesmas normas de formatação sem a estrutura completa da tese.

## Glossary

- **Integrador**: O sistema de integração de documentos que processa e mescla os arquivos Word
- **Documento_Fonte**: Arquivo Word (.docx) fornecido como entrada contendo artigo, seção ou elemento textual
- **Template_FUCAPE**: Estrutura de documento padrão da tese de doutorado da FUCAPE com formatação, margens, fontes e espaçamentos pré-definidos
- **Campo_Zotero**: Campo XML/OLE embutido no documento Word que representa uma citação gerenciada pelo Zotero
- **Documento_Final**: Arquivo Word (.docx) resultante da integração, seguindo o Template_FUCAPE
- **Artigo**: Produto acadêmico independente que compõe a tese, contendo suas próprias seções, referências e anexos
- **Artigo_Isolado**: Artigo formatado independentemente, fora da estrutura da tese completa, seguindo as normas FUCAPE
- **Sumário**: Tabela de conteúdos gerada automaticamente com base na hierarquia de seções do documento
- **Elemento_Gráfico**: Figura, tabela ou quadro inserido no documento com numeração independente por artigo
- **Seção_Primária**: Título de primeiro nível hierárquico — letras maiúsculas, negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e depois, entrelinhas simples
- **Seção_Secundária**: Título de segundo nível hierárquico — letras maiúsculas, sem negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e depois, entrelinhas simples
- **Seção_Terciária**: Título de terceiro nível hierárquico — letras minúsculas com inicial maiúscula, negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e depois, entrelinhas simples
- **Seção_Quaternária**: Título de quarto nível hierárquico — letras minúsculas com inicial maiúscula, sem negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e depois, entrelinhas simples
- **Legenda_Superior**: Título de tabela ou ilustração posicionado acima do elemento, com fonte Arial 10
- **Fonte_Inferior**: Indicação de fonte posicionada abaixo do elemento gráfico, com fonte Arial 10
- **Arquivo_Metadados**: Arquivo de configuração (JSON ou YAML) contendo dados do autor, título, orientador, banca e demais informações pré-textuais
- **Referência_Cruzada**: Link interno no documento que aponta para um Elemento_Gráfico pelo número (ex: "Tabela 2", "Figura 3")
- **Relatório_Validação**: Documento ou saída de console indicando problemas de conformidade encontrados no Documento_Final

## Requirements

### Requisito 1: Entrada de Múltiplos Arquivos

**User Story:** Como um doutorando, eu quero fornecer múltiplos arquivos Word como entrada, para que o sistema possa integrá-los em uma única tese.

#### Critérios de Aceitação

1. WHEN múltiplos arquivos .docx são fornecidos como entrada, THE Integrador SHALL aceitar e processar todos os Documentos_Fonte válidos
2. WHEN um arquivo fornecido não está no formato .docx, THE Integrador SHALL rejeitar o arquivo e retornar uma mensagem de erro descritiva indicando o formato esperado
3. WHEN um arquivo .docx está corrompido ou não pode ser lido, THE Integrador SHALL reportar o erro identificando o arquivo específico e continuar processando os demais Documentos_Fonte
4. THE Integrador SHALL aceitar no mínimo 1 e no máximo 10 Documentos_Fonte por execução

### Requisito 2: Estrutura do Template FUCAPE para Tese

**User Story:** Como um doutorando, eu quero que a tese final siga a estrutura obrigatória do template FUCAPE, para que o documento esteja em conformidade com as normas da universidade.

#### Critérios de Aceitação

1. THE Integrador SHALL gerar o Documento_Final com as seguintes seções na ordem especificada: capa, folha de rosto, ficha catalográfica (opcional), folha de aprovação, dedicatória (opcional), agradecimentos (opcional), epígrafe (opcional), resumo geral, abstract geral, lista de ilustrações (opcional), lista de tabelas (opcional), lista de abreviaturas e siglas (opcional), sumário, introdução geral, artigos (1 a 3), conclusão geral
2. WHEN o Documento_Final é gerado, THE Integrador SHALL incluir a capa com os campos: nome da instituição (centralizado, negrito, maiúsculas, Arial 12), nome do autor (centralizado, negrito, maiúsculas, Arial 12 — após 4 espaços simples da instituição), título e subtítulo (centralizado, negrito, título em maiúsculas, subtítulo em minúsculas, Arial 12 — após 11 espaços simples do autor), cidade (centralizado, negrito, maiúsculas, Arial 12 — após 21 espaços simples do título) e ano (centralizado, negrito, Arial 12)
3. WHEN o Documento_Final é gerado, THE Integrador SHALL incluir a folha de aprovação com: nome do autor, título, natureza do trabalho, data de aprovação e dados dos membros da banca examinadora
4. WHEN o Documento_Final é gerado, THE Integrador SHALL estruturar cada Artigo com as seções: resumo do artigo (limite 250 palavras), palavras-chave, introdução, referencial teórico, metodologia, resultados, conclusões, referências, apêndices e anexos

### Requisito 3: Preservação de Campos Zotero

**User Story:** Como um pesquisador que utiliza Zotero, eu quero que os campos de citação sejam preservados integralmente, para que eu possa continuar gerenciando as referências após a integração.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte contém Campos_Zotero, THE Integrador SHALL preservar a estrutura XML/OLE completa de cada campo de citação no Documento_Final
2. WHEN Campos_Zotero são transferidos para o Documento_Final, THE Integrador SHALL manter os metadados internos do Zotero (campo code, campo result, e referência à biblioteca)
3. WHEN o Documento_Final é aberto no Microsoft Word com o plugin Zotero ativo, THE Integrador SHALL garantir que os Campos_Zotero permaneçam editáveis e atualizáveis pelo Zotero
4. IF um Campo_Zotero não puder ser preservado durante a integração, THEN THE Integrador SHALL registrar um aviso identificando a citação afetada e sua localização no Documento_Fonte original

### Requisito 4: Formatação Geral do Documento

**User Story:** Como um doutorando, eu quero que toda a formatação do template FUCAPE seja respeitada, para que eu não precise reformatar manualmente o documento.

#### Critérios de Aceitação

1. THE Integrador SHALL aplicar papel formato A4 (21 cm x 29,7 cm) com margens: superior 3 cm, inferior 2 cm, esquerda 3 cm, direita 2 cm
2. THE Integrador SHALL aplicar ao texto normal: fonte Arial, tamanho 12, espaçamento duplo entre linhas, parágrafo com recuo de 1,25 cm na primeira linha, espaçamento de 6pt antes e 6pt depois entre parágrafos, texto justificado
3. THE Integrador SHALL aplicar à Seção_Primária: letras maiúsculas, negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
4. THE Integrador SHALL aplicar à Seção_Secundária: letras maiúsculas, sem negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
5. THE Integrador SHALL aplicar à Seção_Terciária: letras minúsculas com inicial maiúscula, negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
6. THE Integrador SHALL aplicar à Seção_Quaternária: letras minúsculas com inicial maiúscula, sem negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
7. WHEN texto flui entre seções do artigo, THE Integrador SHALL manter continuidade sem quebras de página automáticas entre o título e o texto subsequente, exceto para Seções_Primárias que iniciam em nova página
8. THE Integrador SHALL aplicar paginação em algarismos arábicos no canto superior direito, iniciando a contagem a partir da folha de rosto mas exibindo o número somente a partir da primeira folha da parte textual

### Requisito 5: Formatação de Tabelas

**User Story:** Como um doutorando, eu quero que as tabelas sigam as normas de apresentação tabular do IBGE conforme exigido pela FUCAPE, para que estejam em conformidade com o padrão acadêmico.

#### Critérios de Aceitação

1. WHEN uma tabela é inserida no Documento_Final, THE Integrador SHALL posicionar o título na parte superior da tabela, centralizado, precedido da palavra "Tabela", número de ordem, travessão e título em letras minúsculas com inicial maiúscula, fonte Arial tamanho 10
2. WHEN uma tabela é inserida no Documento_Final, THE Integrador SHALL formatar o conteúdo da tabela com fonte Arial tamanho 10
3. WHEN uma tabela é inserida no Documento_Final, THE Integrador SHALL posicionar a fonte consultada no rodapé da tabela em fonte Arial tamanho 10
4. THE Integrador SHALL formatar tabelas sem bordas laterais, conforme normas de apresentação tabular do IBGE
5. WHEN notas ou legendas são necessárias na tabela, THE Integrador SHALL posicioná-las no rodapé da tabela, abaixo da indicação de fonte, em fonte Arial tamanho 10

### Requisito 6: Formatação de Ilustrações (Figuras, Quadros, Gráficos)

**User Story:** Como um doutorando, eu quero que figuras, quadros e gráficos sigam as normas de formatação da FUCAPE, para que estejam em conformidade com o padrão acadêmico.

#### Critérios de Aceitação

1. WHEN uma ilustração é inserida no Documento_Final, THE Integrador SHALL posicionar o título na parte superior, precedido do tipo de ilustração (Figura, Quadro, Gráfico), número de ordem, travessão e título com inicial maiúscula, fonte Arial tamanho 10, sem negrito
2. WHEN uma ilustração é inserida no Documento_Final, THE Integrador SHALL posicionar a fonte consultada na parte inferior da ilustração em fonte Arial tamanho 10
3. WHEN legendas ou notas são necessárias na ilustração, THE Integrador SHALL posicioná-las na parte inferior, abaixo da fonte, em fonte Arial tamanho 10
4. THE Integrador SHALL inserir cada ilustração o mais próximo possível do trecho de texto a que se refere

### Requisito 7: Numeração Independente de Elementos Gráficos por Artigo

**User Story:** Como um doutorando, eu quero que figuras, tabelas e quadros tenham numeração independente por artigo, para que cada artigo funcione como unidade autônoma.

#### Critérios de Aceitação

1. WHEN Elementos_Gráficos são inseridos em um Artigo, THE Integrador SHALL numerar figuras sequencialmente a partir de 1 dentro de cada Artigo
2. WHEN Elementos_Gráficos são inseridos em um Artigo, THE Integrador SHALL numerar tabelas sequencialmente a partir de 1 dentro de cada Artigo
3. WHEN Elementos_Gráficos são inseridos em um Artigo, THE Integrador SHALL numerar quadros sequencialmente a partir de 1 dentro de cada Artigo
4. WHEN um novo Artigo inicia no Documento_Final, THE Integrador SHALL reiniciar a contagem de todos os Elementos_Gráficos para 1

### Requisito 8: Geração Automática do Sumário

**User Story:** Como um doutorando, eu quero que o sumário seja gerado automaticamente, para que reflita corretamente a estrutura hierárquica da tese.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL criar um campo de sumário automático do Word que lista todas as Seções_Primárias, Seções_Secundárias e Seções_Terciárias com a mesma grafia em que aparecem no texto
2. THE Integrador SHALL associar os estilos de título (Heading 1, Heading 2, Heading 3) às seções correspondentes para permitir a atualização automática do Sumário
3. WHEN o Documento_Final é aberto no Microsoft Word, THE Integrador SHALL garantir que o Sumário possa ser atualizado pelo usuário via funcionalidade nativa de atualização de campo
4. THE Integrador SHALL incluir no Sumário a numeração de página correspondente a cada entrada, com espaçamento entre linhas de 1,5
5. THE Integrador SHALL formatar o título "SUMÁRIO" centralizado, em negrito, letras maiúsculas, Arial tamanho 12

### Requisito 9: Referências no Formato APA 7ª Edição

**User Story:** Como um pesquisador, eu quero que as referências sigam o formato APA 7ª edição, para que a tese esteja em conformidade com o padrão exigido pela FUCAPE.

#### Critérios de Aceitação

1. WHEN Campos_Zotero de citação são preservados, THE Integrador SHALL manter o estilo de citação APA 7ª edição configurado nos campos
2. WHEN cada Artigo possui uma seção de referências, THE Integrador SHALL posicionar a lista de referências após as conclusões e antes dos apêndices de cada Artigo
3. THE Integrador SHALL manter cada lista de referências independente por Artigo, sem consolidar referências entre artigos diferentes
4. THE Integrador SHALL formatar o título "REFERÊNCIAS" alinhado à esquerda, letras maiúsculas, negrito, Arial tamanho 12
5. THE Integrador SHALL formatar o texto das referências em ordem alfabética, sem numeração, Arial tamanho 12, espaçamento simples entre linhas, com recuo de 1,25 cm nas linhas subsequentes à primeira linha de cada referência (recuo pendente)

### Requisito 10: Mapeamento de Conteúdo dos Documentos Fonte

**User Story:** Como um doutorando, eu quero informar ao sistema qual conteúdo de cada arquivo corresponde a qual seção da tese, para que a integração seja precisa.

#### Critérios de Aceitação

1. WHEN Documentos_Fonte são fornecidos, THE Integrador SHALL solicitar ao usuário o mapeamento de cada arquivo para a seção correspondente no Template_FUCAPE
2. THE Integrador SHALL aceitar mapeamento para as seguintes seções: introdução geral, artigo 1, artigo 2, artigo 3, conclusão geral, agradecimentos, resumo, abstract e epígrafe
3. WHEN um Documento_Fonte é mapeado para um Artigo específico, THE Integrador SHALL inserir o conteúdo do arquivo na posição correta dentro da estrutura do Artigo
4. IF um Documento_Fonte não for mapeado para nenhuma seção, THEN THE Integrador SHALL notificar o usuário e solicitar o mapeamento antes de prosseguir

### Requisito 11: Modo Artigo Isolado

**User Story:** Como um doutorando, eu quero formatar um artigo isolado aplicando as normas FUCAPE, para que eu possa trabalhar em um artigo individual sem precisar montar a tese completa.

#### Critérios de Aceitação

1. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aceitar um único Documento_Fonte como entrada
2. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL gerar o Documento_Final com a estrutura: página de informações (título, autor, titulação, vínculo institucional, e-mail, ORCID, resumo, palavras-chave, abstract, keywords) seguida do texto do artigo
3. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar formatação de tabelas com título na parte superior (Arial 10), conteúdo (Arial 10), fonte na parte inferior (Arial 10) e sem bordas laterais
4. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar formatação de ilustrações com título na parte superior (tipo, número, travessão, título — Arial 10) e fonte na parte inferior (Arial 10)
5. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar legendas de imagens com fonte Arial tamanho 10, posicionadas abaixo da imagem junto à indicação de fonte
6. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar margens (superior 3 cm, inferior 2 cm, esquerda 3 cm, direita 2 cm), espaçamento simples entre linhas, sem espaço entre parágrafos e recuo de parágrafo de 1,25 cm
7. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL numerar figuras, tabelas e quadros sequencialmente a partir de 1 dentro do artigo

### Requisito 12: Formatação de Citações no Texto

**User Story:** Como um pesquisador, eu quero que as citações diretas e indiretas estejam formatadas corretamente, para que sigam o padrão APA e FUCAPE.

#### Critérios de Aceitação

1. WHEN uma citação direta com menos de 40 palavras é identificada no Documento_Fonte, THE Integrador SHALL mantê-la incorporada ao texto entre aspas duplas com a mesma formatação do texto normal (Arial 12, espaçamento duplo)
2. WHEN uma citação direta com 40 ou mais palavras é identificada no Documento_Fonte, THE Integrador SHALL formatá-la em bloco independente, sem aspas, com recuo de 1,25 cm da margem esquerda, espaçamento simples entre linhas, fonte Arial tamanho 12
3. THE Integrador SHALL preservar o formato de citação autor-data (sistema APA) nos Campos_Zotero transferidos para o Documento_Final

### Requisito 13: Detecção Automática de Estrutura do Documento Fonte

**User Story:** Como um doutorando, eu quero que o sistema detecte automaticamente a estrutura dos meus documentos, para que eu não precise mapear manualmente cada seção.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte é carregado, THE Integrador SHALL analisar os estilos de Heading (Heading 1, Heading 2, Heading 3) presentes no arquivo e identificar a hierarquia de seções
2. WHEN estilos de Heading são detectados no Documento_Fonte, THE Integrador SHALL sugerir automaticamente o mapeamento de cada seção para a posição correspondente no Template_FUCAPE
3. WHEN o Integrador sugere um mapeamento automático, THE Integrador SHALL apresentar a sugestão ao usuário para confirmação ou ajuste antes de prosseguir
4. IF o Documento_Fonte não contém estilos de Heading reconhecíveis, THEN THE Integrador SHALL solicitar ao usuário o mapeamento manual das seções

### Requisito 14: Validação de Conformidade

**User Story:** Como um doutorando, eu quero receber um relatório de conformidade após a geração do documento, para que eu possa corrigir problemas antes da entrega.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL produzir um Relatório_Validação indicando problemas de conformidade encontrados
2. THE Integrador SHALL verificar se o resumo geral contém entre 150 e 500 palavras e reportar se estiver fora do limite
3. THE Integrador SHALL verificar se o resumo de cada Artigo contém no máximo 250 palavras e reportar se exceder
4. THE Integrador SHALL verificar se cada tabela e ilustração possui indicação de fonte e reportar elementos sem fonte
5. THE Integrador SHALL verificar se cada tabela e ilustração possui título e reportar elementos sem título
6. THE Integrador SHALL verificar se palavras-chave estão presentes após o resumo e reportar se ausentes
7. WHEN problemas são encontrados, THE Integrador SHALL classificar cada problema por severidade (erro crítico, aviso) e indicar a localização exata no documento

### Requisito 15: Preservação de Notas de Rodapé

**User Story:** Como um pesquisador, eu quero que as notas de rodapé dos meus artigos sejam preservadas na integração, para que informações como publicações prévias e observações não se percam.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte contém notas de rodapé, THE Integrador SHALL transferir todas as notas de rodapé para o Documento_Final mantendo a associação com o texto de referência
2. WHEN notas de rodapé são transferidas, THE Integrador SHALL manter a numeração sequencial dentro de cada Artigo
3. THE Integrador SHALL formatar notas de rodapé com fonte Arial tamanho 10 e espaçamento simples, conforme normas FUCAPE

### Requisito 16: Tratamento de Equações e Fórmulas

**User Story:** Como um pesquisador, eu quero que equações e fórmulas sejam preservadas e numeradas corretamente, para que mantenham a formatação matemática adequada.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte contém objetos de equação (Microsoft Equation, MathType ou OMML), THE Integrador SHALL preservar os objetos de equação no Documento_Final sem convertê-los em imagem
2. WHEN equações são transferidas para o Documento_Final, THE Integrador SHALL posicionar a numeração em algarismos arábicos entre parênteses, alinhada à direita da linha
3. THE Integrador SHALL manter equações destacadas do texto de forma a facilitar sua leitura

### Requisito 17: Geração Automática de Listas de Ilustrações e Tabelas

**User Story:** Como um doutorando, eu quero que as listas de ilustrações e tabelas sejam geradas automaticamente quando houver 5 ou mais itens, para que o documento esteja completo conforme as normas.

#### Critérios de Aceitação

1. WHEN o Documento_Final contém 5 ou mais figuras, THE Integrador SHALL gerar automaticamente uma Lista de Ilustrações na seção pré-textual
2. WHEN o Documento_Final contém 5 ou mais tabelas, THE Integrador SHALL gerar automaticamente uma Lista de Tabelas na seção pré-textual
3. THE Integrador SHALL formatar cada lista com: título centralizado, negrito, maiúsculas, Arial 12; conteúdo com o tipo de elemento, número, descrição e número da página, em espaçamento 1,5
4. WHEN o Documento_Final contém menos de 5 ilustrações ou menos de 5 tabelas, THE Integrador SHALL omitir a lista correspondente

### Requisito 18: Modo Preview (Pré-visualização da Estrutura)

**User Story:** Como um doutorando, eu quero visualizar a estrutura final antes da geração do documento, para que eu possa validar a organização e corrigir o mapeamento se necessário.

#### Critérios de Aceitação

1. WHEN os Documentos_Fonte são mapeados e o usuário solicita preview, THE Integrador SHALL exibir a estrutura hierárquica completa do Documento_Final (seções, subseções, artigos) antes de gerar o arquivo
2. WHEN o preview é exibido, THE Integrador SHALL indicar qual Documento_Fonte alimenta cada seção da estrutura
3. WHEN o usuário identifica um problema no preview, THE Integrador SHALL permitir ao usuário alterar o mapeamento antes de prosseguir com a geração
4. THE Integrador SHALL exibir no preview a contagem de elementos gráficos, notas de rodapé e Campos_Zotero detectados por seção

### Requisito 19: Gestão de Estilos Conflitantes

**User Story:** Como um doutorando, eu quero que estilos de formatação incorretos dos meus documentos fonte sejam corrigidos automaticamente, para que o documento final esteja uniforme e conforme o template.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte utiliza fontes diferentes de Arial (ex: Times New Roman, Calibri), THE Integrador SHALL substituir automaticamente pela fonte Arial no tamanho apropriado ao contexto (12 para texto, 10 para legendas e tabelas)
2. WHEN um Documento_Fonte utiliza espaçamento diferente do padrão FUCAPE, THE Integrador SHALL aplicar automaticamente o espaçamento correto conforme o contexto (duplo para texto normal, simples para títulos e citações longas)
3. WHEN um Documento_Fonte utiliza margens diferentes do padrão FUCAPE, THE Integrador SHALL aplicar automaticamente as margens corretas (3/2/3/2 cm)
4. WHEN estilos são corrigidos durante a integração, THE Integrador SHALL registrar em log todas as alterações de formatação realizadas, indicando o Documento_Fonte original e o estilo anterior

### Requisito 20: Atualização Automática de Referências Cruzadas

**User Story:** Como um doutorando, eu quero que referências internas a figuras, tabelas e quadros sejam atualizadas automaticamente, para que a numeração no texto corresponda à numeração real dos elementos após a integração.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte contém Referências_Cruzadas a Elementos_Gráficos (ex: "conforme Tabela 2", "veja Figura 3"), THE Integrador SHALL atualizar os números das referências para corresponder à numeração final no Documento_Final
2. WHEN a numeração de Elementos_Gráficos é reiniciada por Artigo, THE Integrador SHALL atualizar todas as Referências_Cruzadas dentro do mesmo Artigo para refletir a nova numeração
3. IF uma Referência_Cruzada aponta para um Elemento_Gráfico que não foi encontrado no Documento_Final, THEN THE Integrador SHALL registrar um aviso no Relatório_Validação indicando a referência órfã e sua localização

### Requisito 21: Template de Metadados

**User Story:** Como um doutorando, eu quero preencher os dados da tese (autor, título, banca, etc.) em um arquivo de configuração, para que o sistema preencha automaticamente todas as páginas pré-textuais sem repetição manual.

#### Critérios de Aceitação

1. THE Integrador SHALL aceitar um Arquivo_Metadados em formato JSON ou YAML contendo: nome do autor, título da tese, subtítulo (opcional), nome do orientador, programa de pós-graduação, unidade FUCAPE, cidade, ano, membros da banca (nome, titulação, instituição), palavras-chave do resumo geral e keywords do abstract
2. WHEN um Arquivo_Metadados é fornecido, THE Integrador SHALL preencher automaticamente os campos da capa, folha de rosto e folha de aprovação com os dados do arquivo
3. IF o Arquivo_Metadados não contém um campo obrigatório (autor, título, orientador, cidade, ano), THEN THE Integrador SHALL reportar erro indicando o campo ausente e solicitar correção
4. THE Integrador SHALL fornecer um modelo de Arquivo_Metadados com todos os campos e descrições para facilitar o preenchimento pelo usuário

### Requisito 22: Backup Antes da Geração

**User Story:** Como um doutorando, eu quero que o sistema salve uma cópia de segurança antes de gerar um novo documento final, para que eu possa reverter caso algo saia errado.

#### Critérios de Aceitação

1. WHEN o Documento_Final já existe no destino e uma nova geração é solicitada, THE Integrador SHALL criar uma cópia de backup do arquivo existente antes de sobrescrevê-lo
2. THE Integrador SHALL nomear o backup com sufixo de timestamp (ex: tese_backup_20250115_143022.docx) para identificação clara
3. THE Integrador SHALL manter no máximo os 5 backups mais recentes e remover automaticamente os mais antigos

### Requisito 23: Formatação de Dedicatória e Epígrafe

**User Story:** Como um doutorando, eu quero que a dedicatória e a epígrafe sigam o posicionamento exato exigido pela FUCAPE, para que estejam em conformidade com as normas.

#### Critérios de Aceitação

1. WHEN a dedicatória é inserida no Documento_Final, THE Integrador SHALL posicionar o texto a 15 cm da margem superior e recuado 10 cm da margem esquerda, com fonte Arial 12 e espaçamento 1,5 entre linhas, sem título na página
2. WHEN a epígrafe é inserida no Documento_Final, THE Integrador SHALL posicionar o texto a 2 cm da margem inferior e recuado 7 cm da margem esquerda, com fonte Arial 12 e espaçamento 1,5 entre linhas, com indicação de autoria
3. THE Integrador SHALL formatar a epígrafe sem título na página, apenas com o texto da citação e a indicação de autoria entre parênteses

### Requisito 24: Parsing e Impressão do Documento Word

**User Story:** Como um desenvolvedor, eu quero que o sistema parse corretamente a estrutura dos arquivos .docx e produza documentos válidos, para que não haja perda de dados.

#### Critérios de Aceitação

1. WHEN um Documento_Fonte é lido, THE Integrador SHALL extrair corretamente todos os parágrafos, estilos, campos e elementos embutidos do arquivo .docx
2. WHEN o Documento_Final é gerado, THE Integrador SHALL produzir um arquivo .docx válido que pode ser aberto sem erros no Microsoft Word
3. THE Integrador SHALL preservar imagens, gráficos e objetos embutidos dos Documentos_Fonte durante a transferência para o Documento_Final
4. FOR ALL Documentos_Fonte válidos, parsing seguido de inserção no template seguido de geração do Documento_Final SHALL preservar todo o conteúdo textual sem perda (propriedade round-trip de conteúdo)

### Requisito 25: Verificação de Integridade de Campos Zotero

**User Story:** Como um pesquisador, eu quero saber se algum campo Zotero foi perdido durante a integração, para que eu possa corrigir antes de atualizar a bibliografia.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL contar o número total de Campos_Zotero nos Documentos_Fonte e comparar com o número presente no Documento_Final
2. WHEN a contagem de Campos_Zotero no Documento_Final diverge da contagem nos Documentos_Fonte, THE Integrador SHALL alertar o usuário indicando o número de campos perdidos e os Documentos_Fonte afetados
3. THE Integrador SHALL incluir a contagem de Campos_Zotero (fonte vs. final) no Relatório_Validação

### Requisito 26: Suporte a Múltiplos Idiomas de Resumo

**User Story:** Como um doutorando em programa internacional, eu quero poder incluir resumos em mais de dois idiomas, para que a tese atenda às exigências do programa.

#### Critérios de Aceitação

1. THE Integrador SHALL aceitar resumos em pelo menos 2 idiomas (português e inglês) e opcionalmente em idiomas adicionais
2. WHEN resumos em idiomas adicionais são fornecidos no Arquivo_Metadados, THE Integrador SHALL posicioná-los após o Abstract na seção pré-textual, seguindo a mesma formatação (título centralizado, negrito, maiúsculas, Arial 12; texto em espaçamento 1,5, justificado)
3. THE Integrador SHALL incluir as palavras-chave correspondentes ao idioma abaixo de cada resumo adicional

### Requisito 27: Ordenação Configurável dos Artigos

**User Story:** Como um doutorando, eu quero poder definir e alterar a ordem dos artigos na tese facilmente, para que a apresentação siga a lógica que eu determinar.

#### Critérios de Aceitação

1. THE Integrador SHALL permitir ao usuário definir a ordem de apresentação dos artigos (1, 2, 3) no Arquivo_Metadados ou durante o mapeamento
2. WHEN o usuário altera a ordem dos artigos, THE Integrador SHALL reordenar as seções no Documento_Final sem necessidade de refazer o mapeamento dos conteúdos
3. WHEN a ordem dos artigos é alterada, THE Integrador SHALL manter a numeração de Elementos_Gráficos independente e correta dentro de cada artigo reposicionado

### Requisito 28: Nomenclatura de Apêndices e Anexos por Artigo

**User Story:** Como um doutorando, eu quero que apêndices e anexos de cada artigo mantenham a nomenclatura correta (A, B, C...), para que a identificação seja clara e conforme as normas.

#### Critérios de Aceitação

1. WHEN um Artigo contém apêndices, THE Integrador SHALL identificá-los com letras maiúsculas consecutivas (APÊNDICE A, APÊNDICE B, etc.) seguidas de travessão e título em negrito, Arial 12, alinhado à esquerda
2. WHEN um Artigo contém anexos, THE Integrador SHALL identificá-los com letras maiúsculas consecutivas (ANEXO A, ANEXO B, etc.) seguidas de travessão e título em negrito, Arial 12, alinhado à esquerda
3. WHEN um novo Artigo inicia, THE Integrador SHALL reiniciar a nomenclatura de apêndices e anexos a partir da letra A

### Requisito 29: Exportação para PDF

**User Story:** Como um doutorando, eu quero poder exportar o documento final diretamente para PDF, para que eu possa submeter a versão final sem depender de conversão manual.

#### Critérios de Aceitação

1. WHERE a opção de exportação PDF é selecionada, THE Integrador SHALL gerar um arquivo PDF a partir do Documento_Final preservando toda a formatação, imagens e layout de página
2. WHERE a opção de exportação PDF é selecionada, THE Integrador SHALL manter a paginação, margens e fontes do documento Word original no PDF gerado
3. WHERE a opção de exportação PDF é selecionada, THE Integrador SHALL gerar o PDF utilizando uma ferramenta de conversão disponível no ambiente (LibreOffice headless ou equivalente)

### Requisito 30: Interface de Linha de Comando (CLI)

**User Story:** Como um desenvolvedor/doutorando, eu quero usar o sistema via linha de comando tanto de forma interativa quanto em modo batch, para que eu possa automatizar o processo ou interagir passo a passo conforme minha necessidade.

#### Critérios de Aceitação

1. THE Integrador SHALL oferecer um modo interativo onde solicita ao usuário informações de mapeamento, confirmações e opções passo a passo via terminal
2. THE Integrador SHALL oferecer um modo batch onde todas as configurações são fornecidas via Arquivo_Metadados e argumentos de linha de comando, sem interação manual
3. WHEN o modo batch é utilizado, THE Integrador SHALL processar todos os Documentos_Fonte e gerar o Documento_Final sem pausas para input do usuário
4. THE Integrador SHALL aceitar argumentos de linha de comando para: modo de operação (tese ou artigo isolado), caminhos dos Documentos_Fonte, caminho do Arquivo_Metadados, caminho de saída e opções de exportação (docx, pdf)

### Requisito 31: Log Detalhado de Processamento

**User Story:** Como um usuário técnico, eu quero um log detalhado de tudo que o sistema processou, para que eu possa diagnosticar problemas e entender exatamente o que foi feito em cada arquivo.

#### Critérios de Aceitação

1. WHEN o processamento é executado, THE Integrador SHALL gerar um log detalhado contendo: número de parágrafos extraídos por Documento_Fonte, número de Campos_Zotero encontrados, número de Elementos_Gráficos detectados, número de notas de rodapé e número de equações
2. WHEN estilos são corrigidos, THE Integrador SHALL registrar no log cada alteração de formatação realizada (fonte original, fonte aplicada, parágrafo afetado)
3. WHEN o processamento é concluído, THE Integrador SHALL registrar no log o tempo total de processamento e um resumo das operações realizadas
4. THE Integrador SHALL salvar o log em arquivo texto com timestamp no nome, no mesmo diretório do Documento_Final

### Requisito 32: Revisão Incremental (Atualização Parcial)

**User Story:** Como um doutorando, eu quero poder atualizar apenas um artigo específico na tese já gerada, para que eu não precise reprocessar tudo quando fizer correções pontuais.

#### Critérios de Aceitação

1. WHEN o Documento_Final já existe e o usuário indica atualização de um Artigo específico, THE Integrador SHALL substituir apenas o conteúdo do Artigo indicado mantendo o restante do Documento_Final intacto
2. WHEN um Artigo é atualizado incrementalmente, THE Integrador SHALL renumerar os Elementos_Gráficos do Artigo atualizado e atualizar as Referências_Cruzadas correspondentes
3. WHEN um Artigo é atualizado incrementalmente, THE Integrador SHALL preservar os Campos_Zotero dos demais Artigos sem alteração
4. WHEN um Artigo é atualizado incrementalmente, THE Integrador SHALL atualizar o Sumário para refletir eventuais mudanças na estrutura de seções do Artigo substituído

### Requisito 33: Verificação de Consistência de Citações e Referências

**User Story:** Como um pesquisador, eu quero saber se há citações no texto sem referência correspondente ou referências na lista que não são citadas, para que eu possa corrigir inconsistências antes da entrega.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL comparar todas as citações encontradas no texto de cada Artigo (padrão autor-data) com as entradas da lista de referências do mesmo Artigo
2. WHEN uma citação no texto não possui entrada correspondente na lista de referências do Artigo, THE Integrador SHALL reportar no Relatório_Validação indicando a citação órfã, sua localização e o Artigo afetado
3. WHEN uma entrada na lista de referências não é citada em nenhum ponto do texto do Artigo, THE Integrador SHALL reportar no Relatório_Validação indicando a referência não utilizada e o Artigo afetado
4. THE Integrador SHALL realizar esta verificação considerando variações válidas do formato APA (com e sem parênteses, et al., múltiplos autores)

### Requisito 34: Detecção de Referências Duplicadas entre Artigos

**User Story:** Como um pesquisador, eu quero ser alertado quando a mesma obra aparece nas referências de artigos diferentes, para que eu possa revisar se é intencional e garantir consistência.

#### Critérios de Aceitação

1. WHEN o Documento_Final contém múltiplos Artigos com listas de referências independentes, THE Integrador SHALL comparar as entradas de referências entre todos os Artigos e identificar duplicatas
2. WHEN referências duplicadas são detectadas entre Artigos, THE Integrador SHALL incluir no Relatório_Validação um aviso listando a referência duplicada e os Artigos em que aparece
3. THE Integrador SHALL considerar como duplicata referências com mesmo autor e mesmo ano, mesmo que haja pequenas diferenças de formatação entre os Artigos


### Requisito 35: Assistência por IA para Análise de Documentos Fonte

**User Story:** Como um doutorando com documentos desorganizados, eu quero que o sistema use inteligência artificial para inferir a estrutura e sugerir mapeamentos, para que eu não precise reformatar manualmente antes de integrar.

#### Critérios de Aceitação

1. WHERE a funcionalidade de IA está habilitada, THE Integrador SHALL analisar o conteúdo textual de cada Documento_Fonte e inferir a estrutura de seções (introdução, referencial teórico, metodologia, resultados, conclusões) quando estilos de Heading não estão presentes
2. WHERE a funcionalidade de IA está habilitada, THE Integrador SHALL sugerir automaticamente o mapeamento de cada Documento_Fonte para a seção correspondente no Template_FUCAPE com base na análise semântica do conteúdo
3. WHERE a funcionalidade de IA está habilitada, THE Integrador SHALL classificar trechos ambíguos de citação direta (curta vs. longa) quando a formatação do Documento_Fonte não diferencia claramente os tipos
4. THE Integrador SHALL funcionar integralmente sem a funcionalidade de IA habilitada, utilizando apenas regras determinísticas de detecção de estrutura baseadas em estilos de documento
5. THE Integrador SHALL suportar provedores de LLM gratuitos ou de baixo custo (Gemini Flash, Groq) configuráveis via Arquivo_Metadados ou variável de ambiente
6. WHEN a IA gera uma sugestão de mapeamento ou estrutura, THE Integrador SHALL apresentar a sugestão ao usuário para confirmação antes de aplicar qualquer alteração
7. IF o provedor de IA não estiver disponível ou retornar erro, THEN THE Integrador SHALL registrar um aviso e continuar o processamento utilizando apenas regras determinísticas


### Requisito 36: Geração Automática de Ficha Catalográfica

**User Story:** Como um doutorando, eu quero que a ficha catalográfica seja preenchida automaticamente com base nos metadados da tese, para que eu não precise formatar manualmente esse elemento obrigatório.

#### Critérios de Aceitação

1. WHEN o Arquivo_Metadados contém título, nome do autor, palavras-chave e nome do orientador, THE Integrador SHALL gerar automaticamente a ficha catalográfica no Documento_Final no formato padrão de bibliotecas universitárias brasileiras
2. WHEN a ficha catalográfica é gerada, THE Integrador SHALL posicioná-la no verso da folha de rosto conforme a estrutura do Template_FUCAPE
3. WHEN a ficha catalográfica é gerada, THE Integrador SHALL incluir os campos: nome do autor (entrada por sobrenome), título, subtítulo (se houver), ano, número de folhas, natureza do trabalho, nome do orientador, programa de pós-graduação, palavras-chave numeradas e classificação temática
4. IF o Arquivo_Metadados não contém um ou mais campos obrigatórios para a ficha catalográfica (título, autor, orientador, palavras-chave), THEN THE Integrador SHALL reportar erro indicando os campos ausentes e omitir a geração da ficha até que sejam fornecidos

### Requisito 37: Verificação Ortográfica de Títulos de Seções

**User Story:** Como um doutorando, eu quero que o sistema verifique se os títulos de seção estão grafados corretamente quanto a maiúsculas e minúsculas, para que estejam conforme o nível hierárquico exigido pela FUCAPE.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL verificar se cada Seção_Primária está integralmente em letras maiúsculas e reportar no Relatório_Validação títulos que não estejam
2. WHEN o Documento_Final é gerado, THE Integrador SHALL verificar se cada Seção_Secundária está integralmente em letras maiúsculas sem negrito e reportar no Relatório_Validação títulos que não estejam
3. WHEN o Documento_Final é gerado, THE Integrador SHALL verificar se cada Seção_Terciária está com inicial maiúscula e demais letras minúsculas, em negrito, e reportar no Relatório_Validação títulos que não estejam
4. WHEN o Documento_Final é gerado, THE Integrador SHALL verificar se cada Seção_Quaternária está com inicial maiúscula e demais letras minúsculas, sem negrito, e reportar no Relatório_Validação títulos que não estejam

### Requisito 38: Contador de Palavras por Seção

**User Story:** Como um doutorando, eu quero visualizar a contagem de palavras de seções específicas, para que eu possa ajustar o tamanho do texto conforme os limites exigidos.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL calcular e exibir no Relatório_Validação a contagem de palavras do resumo geral
2. WHEN o Documento_Final é gerado, THE Integrador SHALL calcular e exibir no Relatório_Validação a contagem de palavras do abstract geral
3. WHEN o Documento_Final é gerado, THE Integrador SHALL calcular e exibir no Relatório_Validação a contagem de palavras do resumo de cada Artigo
4. WHEN o Documento_Final é gerado, THE Integrador SHALL calcular e exibir no Relatório_Validação a contagem de palavras da introdução geral e da conclusão geral
5. WHEN a contagem de palavras excede o limite definido para a seção (250 palavras para resumos de artigo, 500 palavras para resumo geral), THE Integrador SHALL destacar a contagem como aviso no Relatório_Validação

### Requisito 39: Verificação de Imagens de Baixa Resolução

**User Story:** Como um doutorando, eu quero ser alertado quando uma figura tem resolução insuficiente para impressão, para que eu possa substituí-la antes da entrega final.

#### Critérios de Aceitação

1. WHEN o Documento_Final contém figuras inseridas como imagem, THE Integrador SHALL verificar a resolução de cada imagem em DPI (pontos por polegada)
2. WHEN uma figura possui resolução inferior a 300 DPI considerando o tamanho de impressão no documento, THE Integrador SHALL registrar um aviso no Relatório_Validação indicando o nome ou identificador da figura, sua resolução atual e a resolução mínima recomendada
3. THE Integrador SHALL verificar a resolução de imagens nos formatos PNG, JPEG e TIFF embutidas no Documento_Final

### Requisito 40: Detecção de Páginas em Branco Indesejadas

**User Story:** Como um doutorando, eu quero ser alertado sobre páginas em branco não intencionais no documento gerado, para que eu possa revisar e corrigir a diagramação.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL analisar o documento em busca de páginas em branco entre seções que não são exigidas pela estrutura do Template_FUCAPE
2. WHEN uma página em branco não intencional é detectada, THE Integrador SHALL registrar um aviso no Relatório_Validação indicando a posição da página (número aproximado) e as seções adjacentes
3. THE Integrador SHALL considerar como intencionais apenas páginas em branco exigidas pelo Template_FUCAPE (verso de folha de rosto para ficha catalográfica, separações obrigatórias entre elementos pré-textuais)

### Requisito 41: Validação de Links e URLs nas Referências

**User Story:** Como um pesquisador, eu quero que o sistema verifique se as URLs citadas nas referências estão acessíveis, para que eu possa corrigir links quebrados antes da entrega.

#### Critérios de Aceitação

1. WHEN o Documento_Final contém URLs nas listas de referências dos Artigos, THE Integrador SHALL realizar uma verificação HTTP (HEAD request) para cada URL encontrada
2. WHEN uma URL retorna código de status HTTP indicando indisponibilidade (4xx ou 5xx) ou não responde dentro de 10 segundos, THE Integrador SHALL registrar um aviso no Relatório_Validação indicando a URL, o Artigo e a referência afetada
3. WHEN a verificação de URLs é executada, THE Integrador SHALL reportar no Relatório_Validação um resumo com o total de URLs verificadas, acessíveis e inacessíveis
4. IF a conectividade de rede não está disponível durante a execução, THEN THE Integrador SHALL registrar um aviso informando que a verificação de URLs foi ignorada e continuar o processamento

### Requisito 42: Suporte a Teses com Mais de 3 Artigos

**User Story:** Como um doutorando em programa que exige quantidade variável de artigos, eu quero configurar o número de artigos da tese, para que o sistema suporte diferentes exigências de programas de pós-graduação.

#### Critérios de Aceitação

1. THE Integrador SHALL aceitar no Arquivo_Metadados a configuração do número de artigos da tese, permitindo valores entre 1 e 10
2. WHEN o número de artigos é configurado, THE Integrador SHALL ajustar a estrutura do Documento_Final para incluir exatamente o número de artigos especificado, cada um com sua estrutura completa (resumo, seções, referências, apêndices)
3. WHEN o mapeamento é solicitado, THE Integrador SHALL apresentar ao usuário opções de mapeamento para cada artigo conforme o número configurado
4. IF o número de artigos não é especificado no Arquivo_Metadados, THEN THE Integrador SHALL assumir o valor padrão de 3 artigos

### Requisito 43: Perfis de Formatação (Qualificação vs. Defesa)

**User Story:** Como um doutorando, eu quero selecionar perfis diferentes para qualificação e defesa, para que elementos opcionais na qualificação sejam tratados corretamente conforme a etapa do programa.

#### Critérios de Aceitação

1. THE Integrador SHALL aceitar no Arquivo_Metadados a configuração do perfil de formatação com os valores "qualificacao" ou "defesa"
2. WHEN o perfil "qualificacao" é selecionado, THE Integrador SHALL tratar como opcionais os seguintes elementos: resumo geral, abstract geral, introdução geral e conclusão geral, gerando o Documento_Final sem esses elementos caso não sejam fornecidos
3. WHEN o perfil "defesa" é selecionado, THE Integrador SHALL exigir todos os elementos obrigatórios do Template_FUCAPE (resumo, abstract, introdução geral, conclusão geral) e reportar erro se algum estiver ausente
4. IF o perfil de formatação não é especificado no Arquivo_Metadados, THEN THE Integrador SHALL assumir o perfil "defesa" como padrão

### Requisito 44: Template Customizável

**User Story:** Como um doutorando de outra instituição ou em caso de atualização do template FUCAPE, eu quero poder fornecer meu próprio arquivo .docx de template base, para que o sistema se adapte a diferentes formatos institucionais.

#### Critérios de Aceitação

1. THE Integrador SHALL aceitar opcionalmente um caminho para um arquivo .docx de template base customizado via Arquivo_Metadados ou argumento de linha de comando
2. WHEN um template customizado é fornecido, THE Integrador SHALL utilizar os estilos, margens, fontes e estrutura de seções definidos no template customizado em vez do Template_FUCAPE padrão
3. WHEN um template customizado é fornecido, THE Integrador SHALL validar que o arquivo .docx contém ao menos os estilos de Heading 1, Heading 2 e Heading 3 definidos, e reportar erro caso estejam ausentes
4. IF nenhum template customizado é fornecido, THEN THE Integrador SHALL utilizar o Template_FUCAPE embutido como padrão

### Requisito 45: Modo Dry-Run

**User Story:** Como um doutorando, eu quero executar todo o processo de integração sem gerar o arquivo final, para que eu possa verificar previamente o que seria feito e identificar problemas antes da geração real.

#### Critérios de Aceitação

1. THE Integrador SHALL aceitar uma opção de modo dry-run via argumento de linha de comando ou Arquivo_Metadados
2. WHEN o modo dry-run é ativado, THE Integrador SHALL executar todas as etapas de processamento (leitura de Documentos_Fonte, detecção de estrutura, mapeamento, validações) sem gerar o Documento_Final
3. WHEN o modo dry-run é ativado, THE Integrador SHALL exibir um relatório detalhado contendo: estrutura detectada em cada Documento_Fonte, mapeamento proposto, contagem de elementos (Campos_Zotero, Elementos_Gráficos, notas de rodapé), resultados de todas as validações e lista de problemas encontrados
4. WHEN o modo dry-run é ativado, THE Integrador SHALL indicar claramente que nenhum arquivo de saída foi gerado

### Requisito 46: Relatório de Validação em HTML

**User Story:** Como um doutorando, eu quero receber o relatório de validação em formato HTML navegável, para que eu possa localizar e corrigir problemas de forma mais eficiente.

#### Critérios de Aceitação

1. WHERE a opção de relatório HTML é selecionada, THE Integrador SHALL gerar o Relatório_Validação em formato HTML com estrutura navegável por links internos (âncoras) para cada categoria de problema
2. WHERE a opção de relatório HTML é selecionada, THE Integrador SHALL organizar o relatório em seções: resumo executivo (total de erros e avisos), erros críticos, avisos, contagens de elementos e estatísticas de conformidade
3. WHERE a opção de relatório HTML é selecionada, THE Integrador SHALL incluir links de navegação no topo do relatório permitindo saltar diretamente para cada seção de problemas
4. WHERE a opção de relatório HTML é selecionada, THE Integrador SHALL salvar o arquivo HTML no mesmo diretório do Documento_Final com o nome relatorio_validacao_[timestamp].html

### Requisito 47: Histórico de Execuções

**User Story:** Como um doutorando, eu quero que o sistema mantenha um registro de cada execução, para que eu possa consultar o histórico de processamentos anteriores e rastrear mudanças ao longo do tempo.

#### Critérios de Aceitação

1. WHEN uma execução é concluída (com sucesso ou falha), THE Integrador SHALL registrar no histórico: data e hora, modo de operação utilizado, caminhos dos Documentos_Fonte processados, caminho do Arquivo_Metadados, configurações principais utilizadas e resultado (sucesso ou falha com descrição do erro)
2. THE Integrador SHALL armazenar o histórico de execuções em um arquivo JSON no diretório de trabalho do projeto com o nome .integrador_historico.json
3. THE Integrador SHALL manter no histórico as últimas 50 execuções, removendo automaticamente as mais antigas quando o limite é atingido
4. WHEN o usuário solicita a consulta do histórico via linha de comando, THE Integrador SHALL exibir as execuções mais recentes em formato legível com data, resultado e resumo dos arquivos processados

### Requisito 48: Formatação em Itálico de Palavras Estrangeiras

**User Story:** Como um doutorando, eu quero que palavras estrangeiras no corpo do texto sejam automaticamente formatadas em itálico, para que o documento siga as normas de destaque de termos em língua estrangeira.

#### Critérios de Aceitação

1. WHEN o Documento_Final é gerado, THE Integrador SHALL detectar palavras estrangeiras (não-portuguesas) no corpo do texto e aplicar formatação em itálico a cada ocorrência
2. THE Integrador SHALL manter um dicionário interno de termos estrangeiros comuns em teses acadêmicas (incluindo: et al., in loco, a priori, a posteriori, ad hoc, in vitro, in vivo, stakeholders, benchmarking, feedback, know-how, trade-off, e-mail, software, hardware, framework, entre outros)
3. WHEN o texto pertence a seções em idioma estrangeiro (Abstract, keywords em inglês, resumos em outros idiomas), THE Integrador SHALL não aplicar itálico às palavras dessas seções
4. THE Integrador SHALL aceitar no Arquivo_Metadados uma lista adicional de termos estrangeiros fornecidos pelo usuário para serem incluídos no dicionário de detecção
5. IF uma palavra estrangeira já está formatada em itálico no Documento_Fonte, THEN THE Integrador SHALL preservar a formatação existente sem duplicar a aplicação de itálico
