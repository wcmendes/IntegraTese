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
- **Perfil_Formatação**: Conjunto de regras de formatação aplicáveis a um contexto (tese completa ou artigo isolado)
- **Checkpoint**: Estado intermediário salvo durante o processamento que permite retomada em caso de falha

## Requirements

### Requirement 1: Entrada de Múltiplos Arquivos

**User Story:** Como um doutorando, eu quero fornecer múltiplos arquivos Word como entrada, para que o sistema possa integrá-los em uma única tese.

#### Acceptance Criteria

1. WHEN múltiplos arquivos .docx são fornecidos como entrada, THE Integrador SHALL aceitar e processar todos os Documentos_Fonte válidos
2. WHEN um arquivo fornecido não está no formato .docx, THE Integrador SHALL rejeitar o arquivo e retornar uma mensagem de erro descritiva indicando o formato esperado
3. WHEN um arquivo .docx está corrompido ou não pode ser lido, THE Integrador SHALL reportar o erro identificando o arquivo específico e continuar processando os demais Documentos_Fonte
4. THE Integrador SHALL aceitar no mínimo 1 e no máximo 10 Documentos_Fonte por execução
5. WHEN um arquivo .docx contém proteção por senha, THE Integrador SHALL reportar erro indicando que o arquivo está protegido e não pode ser processado

### Requirement 2: Estrutura do Template FUCAPE para Tese

**User Story:** Como um doutorando, eu quero que a tese final siga a estrutura obrigatória do template FUCAPE, para que o documento esteja em conformidade com as normas da universidade.

#### Acceptance Criteria

1. THE Integrador SHALL gerar o Documento_Final com as seguintes seções na ordem especificada: capa, folha de rosto, ficha catalográfica (opcional), folha de aprovação, dedicatória (opcional), agradecimentos (opcional), epígrafe (opcional), resumo geral, abstract geral, lista de ilustrações (opcional), lista de tabelas (opcional), lista de abreviaturas e siglas (opcional), sumário, introdução geral, artigos (1 a 3), conclusão geral
2. WHEN o Documento_Final é gerado, THE Integrador SHALL incluir a capa com os campos: nome da instituição (centralizado, negrito, maiúsculas, Arial 12), nome do autor (centralizado, negrito, maiúsculas, Arial 12 — após 4 espaços simples da instituição), título e subtítulo (centralizado, negrito, título em maiúsculas, subtítulo em minúsculas, Arial 12 — após 11 espaços simples do autor), cidade (centralizado, negrito, maiúsculas, Arial 12 — após 21 espaços simples do título) e ano (centralizado, negrito, Arial 12)
3. WHEN o Documento_Final é gerado, THE Integrador SHALL incluir a folha de aprovação com: nome do autor, título, natureza do trabalho, data de aprovação e dados dos membros da banca examinadora
4. WHEN o Documento_Final é gerado, THE Integrador SHALL estruturar cada Artigo com as seções: resumo do artigo (limite 250 palavras), palavras-chave, introdução, referencial teórico, metodologia, resultados, conclusões, referências, apêndices e anexos

### Requirement 3: Preservação de Campos Zotero

**User Story:** Como um pesquisador que utiliza Zotero, eu quero que os campos de citação sejam preservados integralmente, para que eu possa continuar gerenciando as referências após a integração.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém Campos_Zotero, THE Integrador SHALL preservar a estrutura XML/OLE completa de cada campo de citação no Documento_Final
2. WHEN Campos_Zotero são transferidos para o Documento_Final, THE Integrador SHALL manter os metadados internos do Zotero (campo code, campo result, e referência à biblioteca)
3. WHEN o Documento_Final é aberto no Microsoft Word com o plugin Zotero ativo, THE Integrador SHALL garantir que os Campos_Zotero permaneçam editáveis e atualizáveis pelo Zotero
4. IF um Campo_Zotero não puder ser preservado durante a integração, THEN THE Integrador SHALL registrar um aviso identificando a citação afetada e sua localização no Documento_Fonte original
5. WHEN Campos_Zotero de diferentes Documentos_Fonte referenciam bibliotecas Zotero distintas, THE Integrador SHALL preservar ambas as referências de biblioteca sem conflito no Documento_Final

### Requirement 4: Formatação Geral do Documento

**User Story:** Como um doutorando, eu quero que toda a formatação do template FUCAPE seja respeitada, para que eu não precise reformatar manualmente o documento.

#### Acceptance Criteria

1. THE Integrador SHALL aplicar papel formato A4 (21 cm x 29,7 cm) com margens: superior 3 cm, inferior 2 cm, esquerda 3 cm, direita 2 cm
2. THE Integrador SHALL aplicar ao texto normal: fonte Arial, tamanho 12, espaçamento duplo entre linhas, parágrafo com recuo de 1,25 cm na primeira linha, espaçamento de 6pt antes e 6pt depois entre parágrafos, texto justificado
3. THE Integrador SHALL aplicar à Seção_Primária: letras maiúsculas, negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
4. THE Integrador SHALL aplicar à Seção_Secundária: letras maiúsculas, sem negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
5. THE Integrador SHALL aplicar à Seção_Terciária: letras minúsculas com inicial maiúscula, negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
6. THE Integrador SHALL aplicar à Seção_Quaternária: letras minúsculas com inicial maiúscula, sem negrito, Arial 12, alinhado à esquerda, espaçamento 24pt antes e 24pt depois, entrelinhas simples
7. WHEN texto flui entre seções do artigo, THE Integrador SHALL manter continuidade sem quebras de página automáticas entre o título e o texto subsequente, exceto para Seções_Primárias que iniciam em nova página
8. THE Integrador SHALL aplicar paginação em algarismos arábicos no canto superior direito, iniciando a contagem a partir da folha de rosto mas exibindo o número somente a partir da primeira folha da parte textual

### Requirement 5: Formatação de Tabelas

**User Story:** Como um doutorando, eu quero que as tabelas sigam as normas de apresentação tabular do IBGE conforme exigido pela FUCAPE, para que estejam em conformidade com o padrão acadêmico.

#### Acceptance Criteria

1. WHEN uma tabela é inserida no Documento_Final, THE Integrador SHALL posicionar o título na parte superior da tabela, centralizado, precedido da palavra "Tabela", número de ordem, travessão e título em letras minúsculas com inicial maiúscula, fonte Arial tamanho 10
2. WHEN uma tabela é inserida no Documento_Final, THE Integrador SHALL formatar o conteúdo da tabela com fonte Arial tamanho 10
3. WHEN uma tabela é inserida no Documento_Final, THE Integrador SHALL posicionar a fonte consultada no rodapé da tabela em fonte Arial tamanho 10
4. THE Integrador SHALL formatar tabelas sem bordas laterais, conforme normas de apresentação tabular do IBGE
5. WHEN notas ou legendas são necessárias na tabela, THE Integrador SHALL posicioná-las no rodapé da tabela, abaixo da indicação de fonte, em fonte Arial tamanho 10

### Requirement 6: Formatação de Ilustrações (Figuras, Quadros, Gráficos)

**User Story:** Como um doutorando, eu quero que figuras, quadros e gráficos sigam as normas de formatação da FUCAPE, para que estejam em conformidade com o padrão acadêmico.

#### Acceptance Criteria

1. WHEN uma ilustração é inserida no Documento_Final, THE Integrador SHALL posicionar o título na parte superior, precedido do tipo de ilustração (Figura, Quadro, Gráfico), número de ordem, travessão e título com inicial maiúscula, fonte Arial tamanho 10, sem negrito
2. WHEN uma ilustração é inserida no Documento_Final, THE Integrador SHALL posicionar a fonte consultada na parte inferior da ilustração em fonte Arial tamanho 10
3. WHEN legendas ou notas são necessárias na ilustração, THE Integrador SHALL posicioná-las na parte inferior, abaixo da fonte, em fonte Arial tamanho 10
4. THE Integrador SHALL inserir cada ilustração o mais próximo possível do trecho de texto a que se refere

### Requirement 7: Numeração Independente de Elementos Gráficos por Artigo

**User Story:** Como um doutorando, eu quero que figuras, tabelas e quadros tenham numeração independente por artigo, para que cada artigo funcione como unidade autônoma.

#### Acceptance Criteria

1. WHEN Elementos_Gráficos são inseridos em um Artigo, THE Integrador SHALL numerar figuras sequencialmente a partir de 1 dentro de cada Artigo
2. WHEN Elementos_Gráficos são inseridos em um Artigo, THE Integrador SHALL numerar tabelas sequencialmente a partir de 1 dentro de cada Artigo
3. WHEN Elementos_Gráficos são inseridos em um Artigo, THE Integrador SHALL numerar quadros sequencialmente a partir de 1 dentro de cada Artigo
4. WHEN um novo Artigo inicia no Documento_Final, THE Integrador SHALL reiniciar a contagem de todos os Elementos_Gráficos para 1

### Requirement 8: Geração Automática do Sumário

**User Story:** Como um doutorando, eu quero que o sumário seja gerado automaticamente, para que reflita corretamente a estrutura hierárquica da tese.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL criar um campo de sumário automático do Word que lista todas as Seções_Primárias, Seções_Secundárias e Seções_Terciárias com a mesma grafia em que aparecem no texto
2. THE Integrador SHALL associar os estilos de título (Heading 1, Heading 2, Heading 3) às seções correspondentes para permitir a atualização automática do Sumário
3. WHEN o Documento_Final é aberto no Microsoft Word, THE Integrador SHALL garantir que o Sumário possa ser atualizado pelo usuário via funcionalidade nativa de atualização de campo
4. THE Integrador SHALL incluir no Sumário a numeração de página correspondente a cada entrada, com espaçamento entre linhas de 1,5
5. THE Integrador SHALL formatar o título "SUMÁRIO" centralizado, em negrito, letras maiúsculas, Arial tamanho 12

### Requirement 9: Referências no Formato APA 7ª Edição

**User Story:** Como um pesquisador, eu quero que as referências sigam o formato APA 7ª edição, para que a tese esteja em conformidade com o padrão exigido pela FUCAPE.

#### Acceptance Criteria

1. WHEN Campos_Zotero de citação são preservados, THE Integrador SHALL manter o estilo de citação APA 7ª edição configurado nos campos
2. WHEN cada Artigo possui uma seção de referências, THE Integrador SHALL posicionar a lista de referências após as conclusões e antes dos apêndices de cada Artigo
3. THE Integrador SHALL manter cada lista de referências independente por Artigo, sem consolidar referências entre artigos diferentes
4. THE Integrador SHALL formatar o título "REFERÊNCIAS" alinhado à esquerda, letras maiúsculas, negrito, Arial tamanho 12
5. THE Integrador SHALL formatar o texto das referências em ordem alfabética, sem numeração, Arial tamanho 12, espaçamento simples entre linhas, com recuo de 1,25 cm nas linhas subsequentes à primeira linha de cada referência (recuo pendente)

### Requirement 10: Mapeamento de Conteúdo dos Documentos Fonte

**User Story:** Como um doutorando, eu quero informar ao sistema qual conteúdo de cada arquivo corresponde a qual seção da tese, para que a integração seja precisa.

#### Acceptance Criteria

1. WHEN Documentos_Fonte são fornecidos, THE Integrador SHALL solicitar ao usuário o mapeamento de cada arquivo para a seção correspondente no Template_FUCAPE
2. THE Integrador SHALL aceitar mapeamento para as seguintes seções: introdução geral, artigo 1, artigo 2, artigo 3, conclusão geral, agradecimentos, resumo, abstract e epígrafe
3. WHEN um Documento_Fonte é mapeado para um Artigo específico, THE Integrador SHALL inserir o conteúdo do arquivo na posição correta dentro da estrutura do Artigo
4. IF um Documento_Fonte não for mapeado para nenhuma seção, THEN THE Integrador SHALL notificar o usuário e solicitar o mapeamento antes de prosseguir

### Requirement 11: Modo Artigo Isolado

**User Story:** Como um doutorando, eu quero formatar um artigo isolado aplicando as normas FUCAPE, para que eu possa trabalhar em um artigo individual sem precisar montar a tese completa.

#### Acceptance Criteria

1. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aceitar um único Documento_Fonte como entrada
2. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL gerar o Documento_Final com a estrutura: página de informações (título, autor, titulação, vínculo institucional, e-mail, ORCID, resumo, palavras-chave, abstract, keywords) seguida do texto do artigo
3. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar formatação de tabelas com título na parte superior (Arial 10), conteúdo (Arial 10), fonte na parte inferior (Arial 10) e sem bordas laterais
4. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar formatação de ilustrações com título na parte superior (tipo, número, travessão, título — Arial 10) e fonte na parte inferior (Arial 10)
5. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar legendas de imagens com fonte Arial tamanho 10, posicionadas abaixo da imagem junto à indicação de fonte
6. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL aplicar margens (superior 3 cm, inferior 2 cm, esquerda 3 cm, direita 2 cm), espaçamento simples entre linhas, sem espaço entre parágrafos e recuo de parágrafo de 1,25 cm
7. WHEN o modo Artigo_Isolado é selecionado, THE Integrador SHALL numerar figuras, tabelas e quadros sequencialmente a partir de 1 dentro do artigo

### Requirement 12: Formatação de Citações no Texto

**User Story:** Como um pesquisador, eu quero que as citações diretas e indiretas estejam formatadas corretamente, para que sigam o padrão APA e FUCAPE.

#### Acceptance Criteria

1. WHEN uma citação direta com menos de 40 palavras é identificada no Documento_Fonte, THE Integrador SHALL mantê-la incorporada ao texto entre aspas duplas com a mesma formatação do texto normal (Arial 12, espaçamento duplo)
2. WHEN uma citação direta com 40 ou mais palavras é identificada no Documento_Fonte, THE Integrador SHALL formatá-la em bloco independente, sem aspas, com recuo de 1,25 cm da margem esquerda, espaçamento simples entre linhas, fonte Arial tamanho 12
3. THE Integrador SHALL preservar o formato de citação autor-data (sistema APA) nos Campos_Zotero transferidos para o Documento_Final

### Requirement 13: Detecção Automática de Estrutura do Documento Fonte

**User Story:** Como um doutorando, eu quero que o sistema detecte automaticamente a estrutura dos meus documentos, para que eu não precise mapear manualmente cada seção.

#### Acceptance Criteria

1. WHEN um Documento_Fonte é carregado, THE Integrador SHALL analisar os estilos de Heading (Heading 1, Heading 2, Heading 3) presentes no arquivo e identificar a hierarquia de seções
2. WHEN estilos de Heading são detectados no Documento_Fonte, THE Integrador SHALL sugerir automaticamente o mapeamento de cada seção para a posição correspondente no Template_FUCAPE
3. WHEN o Integrador sugere um mapeamento automático, THE Integrador SHALL apresentar a sugestão ao usuário para confirmação ou ajuste antes de prosseguir
4. IF o Documento_Fonte não contém estilos de Heading reconhecíveis, THEN THE Integrador SHALL solicitar ao usuário o mapeamento manual das seções
5. WHEN um Documento_Fonte utiliza estilos personalizados (não-padrão) como títulos, THE Integrador SHALL tentar identificar títulos por padrões de formatação (negrito, tamanho de fonte maior, caixa alta) e sugerir mapeamento

### Requirement 14: Validação de Conformidade

**User Story:** Como um doutorando, eu quero receber um relatório de conformidade após a geração do documento, para que eu possa corrigir problemas antes da entrega.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL produzir um Relatório_Validação indicando problemas de conformidade encontrados
2. THE Integrador SHALL verificar se o resumo geral contém entre 150 e 500 palavras e reportar se estiver fora do limite
3. THE Integrador SHALL verificar se o resumo de cada Artigo contém no máximo 250 palavras e reportar se exceder
4. THE Integrador SHALL verificar se cada tabela e ilustração possui indicação de fonte e reportar elementos sem fonte
5. THE Integrador SHALL verificar se cada tabela e ilustração possui título e reportar elementos sem título
6. THE Integrador SHALL verificar se palavras-chave estão presentes após o resumo e reportar se ausentes
7. WHEN problemas são encontrados, THE Integrador SHALL classificar cada problema por severidade (erro crítico, aviso) e indicar a localização exata no documento

### Requirement 15: Preservação de Notas de Rodapé

**User Story:** Como um pesquisador, eu quero que as notas de rodapé dos meus artigos sejam preservadas na integração, para que informações como publicações prévias e observações não se percam.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém notas de rodapé, THE Integrador SHALL transferir todas as notas de rodapé para o Documento_Final mantendo a associação com o texto de referência
2. WHEN notas de rodapé são transferidas, THE Integrador SHALL manter a numeração sequencial dentro de cada Artigo
3. THE Integrador SHALL formatar notas de rodapé com fonte Arial tamanho 10 e espaçamento simples, conforme normas FUCAPE

### Requirement 16: Tratamento de Equações e Fórmulas

**User Story:** Como um pesquisador, eu quero que equações e fórmulas sejam preservadas e numeradas corretamente, para que mantenham a formatação matemática adequada.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém objetos de equação (Microsoft Equation, MathType ou OMML), THE Integrador SHALL preservar os objetos de equação no Documento_Final sem convertê-los em imagem
2. WHEN equações são transferidas para o Documento_Final, THE Integrador SHALL posicionar a numeração em algarismos arábicos entre parênteses, alinhada à direita da linha
3. THE Integrador SHALL manter equações destacadas do texto de forma a facilitar sua leitura

### Requirement 17: Geração Automática de Listas de Ilustrações e Tabelas

**User Story:** Como um doutorando, eu quero que as listas de ilustrações e tabelas sejam geradas automaticamente quando houver 5 ou mais itens, para que o documento esteja completo conforme as normas.

#### Acceptance Criteria

1. WHEN o Documento_Final contém 5 ou mais figuras, THE Integrador SHALL gerar automaticamente uma Lista de Ilustrações na seção pré-textual
2. WHEN o Documento_Final contém 5 ou mais tabelas, THE Integrador SHALL gerar automaticamente uma Lista de Tabelas na seção pré-textual
3. THE Integrador SHALL formatar cada lista com: título centralizado, negrito, maiúsculas, Arial 12; conteúdo com o tipo de elemento, número, descrição e número da página, em espaçamento 1,5
4. WHEN o Documento_Final contém menos de 5 ilustrações ou menos de 5 tabelas, THE Integrador SHALL omitir a lista correspondente

### Requirement 18: Modo Preview (Pré-visualização da Estrutura)

**User Story:** Como um doutorando, eu quero visualizar a estrutura final antes da geração do documento, para que eu possa validar a organização e corrigir o mapeamento se necessário.

#### Acceptance Criteria

1. WHEN os Documentos_Fonte são mapeados e o usuário solicita preview, THE Integrador SHALL exibir a estrutura hierárquica completa do Documento_Final (seções, subseções, artigos) antes de gerar o arquivo
2. WHEN o preview é exibido, THE Integrador SHALL indicar qual Documento_Fonte alimenta cada seção da estrutura
3. WHEN o usuário identifica um problema no preview, THE Integrador SHALL permitir ao usuário alterar o mapeamento antes de prosseguir com a geração
4. THE Integrador SHALL exibir no preview a contagem de elementos gráficos, notas de rodapé e Campos_Zotero detectados por seção

### Requirement 19: Gestão de Estilos Conflitantes

**User Story:** Como um doutorando, eu quero que estilos de formatação incorretos dos meus documentos fonte sejam corrigidos automaticamente, para que o documento final esteja uniforme e conforme o template.

#### Acceptance Criteria

1. WHEN um Documento_Fonte utiliza fontes diferentes de Arial (ex: Times New Roman, Calibri), THE Integrador SHALL substituir automaticamente pela fonte Arial no tamanho apropriado ao contexto (12 para texto, 10 para legendas e tabelas)
2. WHEN um Documento_Fonte utiliza espaçamento diferente do padrão FUCAPE, THE Integrador SHALL aplicar automaticamente o espaçamento correto conforme o contexto (duplo para texto normal, simples para títulos e citações longas)
3. WHEN um Documento_Fonte utiliza margens diferentes do padrão FUCAPE, THE Integrador SHALL aplicar automaticamente as margens corretas (3/2/3/2 cm)
4. WHEN estilos são corrigidos durante a integração, THE Integrador SHALL registrar em log todas as alterações de formatação realizadas, indicando o Documento_Fonte original e o estilo anterior
5. WHEN um Documento_Fonte contém estilos nomeados conflitantes com os estilos do Template_FUCAPE (ex: estilo "Normal" com formatação diferente), THE Integrador SHALL sobrescrever com a definição do Template_FUCAPE e registrar a alteração

### Requirement 20: Atualização Automática de Referências Cruzadas

**User Story:** Como um doutorando, eu quero que referências internas a figuras, tabelas e quadros sejam atualizadas automaticamente, para que a numeração no texto corresponda à numeração real dos elementos após a integração.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém Referências_Cruzadas a Elementos_Gráficos (ex: "conforme Tabela 2", "veja Figura 3"), THE Integrador SHALL atualizar os números das referências para corresponder à numeração final no Documento_Final
2. WHEN a numeração de Elementos_Gráficos é reiniciada por Artigo, THE Integrador SHALL atualizar todas as Referências_Cruzadas dentro do mesmo Artigo para refletir a nova numeração
3. IF uma Referência_Cruzada aponta para um Elemento_Gráfico que não foi encontrado no Documento_Final, THEN THE Integrador SHALL registrar um aviso no Relatório_Validação indicando a referência órfã e sua localização

### Requirement 21: Template de Metadados

**User Story:** Como um doutorando, eu quero preencher os dados da tese (autor, título, banca, etc.) em um arquivo de configuração, para que o sistema preencha automaticamente todas as páginas pré-textuais sem repetição manual.

#### Acceptance Criteria

1. THE Integrador SHALL aceitar um Arquivo_Metadados em formato JSON ou YAML contendo: nome do autor, título da tese, subtítulo (opcional), nome do orientador, programa de pós-graduação, unidade FUCAPE, cidade, ano, membros da banca (nome, titulação, instituição), palavras-chave do resumo geral e keywords do abstract
2. WHEN um Arquivo_Metadados é fornecido, THE Integrador SHALL preencher automaticamente os campos da capa, folha de rosto e folha de aprovação com os dados do arquivo
3. IF o Arquivo_Metadados não contém um campo obrigatório (autor, título, orientador, cidade, ano), THEN THE Integrador SHALL reportar erro indicando o campo ausente e solicitar correção
4. THE Integrador SHALL fornecer um modelo de Arquivo_Metadados com todos os campos e descrições para facilitar o preenchimento pelo usuário
5. THE Integrador SHALL validar o formato do Arquivo_Metadados contra um schema JSON e reportar erros de sintaxe ou campos com tipos inválidos antes de iniciar o processamento

### Requirement 22: Backup Antes da Geração

**User Story:** Como um doutorando, eu quero que o sistema salve uma cópia de segurança antes de gerar um novo documento final, para que eu possa reverter caso algo saia errado.

#### Acceptance Criteria

1. WHEN o Documento_Final já existe no destino e uma nova geração é solicitada, THE Integrador SHALL criar uma cópia de backup do arquivo existente antes de sobrescrevê-lo
2. THE Integrador SHALL nomear o backup com sufixo de timestamp (ex: tese_backup_20250115_143022.docx) para identificação clara
3. THE Integrador SHALL manter no máximo os 5 backups mais recentes e remover automaticamente os mais antigos

### Requirement 23: Formatação de Dedicatória e Epígrafe

**User Story:** Como um doutorando, eu quero que a dedicatória e a epígrafe sigam o posicionamento exato exigido pela FUCAPE, para que estejam em conformidade com as normas.

#### Acceptance Criteria

1. WHEN a dedicatória é inserida no Documento_Final, THE Integrador SHALL posicionar o texto a 15 cm da margem superior e recuado 10 cm da margem esquerda, com fonte Arial 12 e espaçamento 1,5 entre linhas, sem título na página
2. WHEN a epígrafe é inserida no Documento_Final, THE Integrador SHALL posicionar o texto a 2 cm da margem inferior e recuado 7 cm da margem esquerda, com fonte Arial 12 e espaçamento 1,5 entre linhas, com indicação de autoria
3. THE Integrador SHALL formatar a epígrafe sem título na página, apenas com o texto da citação e a indicação de autoria entre parênteses

### Requirement 24: Parsing e Impressão do Documento Word

**User Story:** Como um desenvolvedor, eu quero que o sistema parse corretamente a estrutura dos arquivos .docx e produza documentos válidos, para que não haja perda de dados.

#### Acceptance Criteria

1. WHEN um Documento_Fonte é lido, THE Integrador SHALL extrair corretamente todos os parágrafos, estilos, campos e elementos embutidos do arquivo .docx
2. WHEN o Documento_Final é gerado, THE Integrador SHALL produzir um arquivo .docx válido que pode ser aberto sem erros no Microsoft Word
3. THE Integrador SHALL preservar imagens, gráficos e objetos embutidos dos Documentos_Fonte durante a transferência para o Documento_Final
4. FOR ALL Documentos_Fonte válidos, parsing seguido de inserção no template seguido de geração do Documento_Final SHALL preservar todo o conteúdo textual sem perda (propriedade round-trip de conteúdo)

### Requirement 25: Verificação de Integridade de Campos Zotero

**User Story:** Como um pesquisador, eu quero saber se algum campo Zotero foi perdido durante a integração, para que eu possa corrigir antes de atualizar a bibliografia.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL contar o número total de Campos_Zotero nos Documentos_Fonte e comparar com o número presente no Documento_Final
2. WHEN a contagem de Campos_Zotero no Documento_Final diverge da contagem nos Documentos_Fonte, THE Integrador SHALL alertar o usuário indicando o número de campos perdidos e os Documentos_Fonte afetados
3. THE Integrador SHALL incluir a contagem de Campos_Zotero (fonte vs. final) no Relatório_Validação

### Requirement 26: Suporte a Múltiplos Idiomas de Resumo

**User Story:** Como um doutorando em programa internacional, eu quero poder incluir resumos em mais de dois idiomas, para que a tese atenda às exigências do programa.

#### Acceptance Criteria

1. THE Integrador SHALL aceitar resumos em pelo menos 2 idiomas (português e inglês) e opcionalmente em idiomas adicionais
2. WHEN resumos em idiomas adicionais são fornecidos no Arquivo_Metadados, THE Integrador SHALL posicioná-los após o Abstract na seção pré-textual, seguindo a mesma formatação (título centralizado, negrito, maiúsculas, Arial 12; texto em espaçamento 1,5, justificado)
3. THE Integrador SHALL incluir as palavras-chave correspondentes ao idioma abaixo de cada resumo adicional

### Requirement 27: Ordenação Configurável dos Artigos

**User Story:** Como um doutorando, eu quero poder definir e alterar a ordem dos artigos na tese facilmente, para que a apresentação siga a lógica que eu determinar.

#### Acceptance Criteria

1. THE Integrador SHALL permitir ao usuário definir a ordem de apresentação dos artigos (1, 2, 3) no Arquivo_Metadados ou durante o mapeamento
2. WHEN o usuário altera a ordem dos artigos, THE Integrador SHALL reordenar as seções no Documento_Final sem necessidade de refazer o mapeamento dos conteúdos
3. WHEN a ordem dos artigos é alterada, THE Integrador SHALL manter a numeração de Elementos_Gráficos independente e correta dentro de cada artigo reposicionado

### Requirement 28: Nomenclatura de Apêndices e Anexos por Artigo

**User Story:** Como um doutorando, eu quero que apêndices e anexos de cada artigo mantenham a nomenclatura correta (A, B, C...), para que a identificação seja clara e conforme as normas.

#### Acceptance Criteria

1. WHEN um Artigo contém apêndices, THE Integrador SHALL identificá-los com letras maiúsculas consecutivas (APÊNDICE A, APÊNDICE B, etc.) seguidas de travessão e título em negrito, Arial 12, alinhado à esquerda
2. WHEN um Artigo contém anexos, THE Integrador SHALL identificá-los com letras maiúsculas consecutivas (ANEXO A, ANEXO B, etc.) seguidas de travessão e título em negrito, Arial 12, alinhado à esquerda
3. WHEN um novo Artigo inicia, THE Integrador SHALL reiniciar a nomenclatura de apêndices e anexos a partir da letra A

### Requirement 29: Exportação para PDF

**User Story:** Como um doutorando, eu quero poder exportar o documento final diretamente para PDF, para que eu possa submeter a versão final sem depender de conversão manual.

#### Acceptance Criteria

1. WHERE a opção de exportação PDF é selecionada, THE Integrador SHALL gerar um arquivo PDF a partir do Documento_Final preservando toda a formatação, imagens e layout de página
2. WHERE a opção de exportação PDF é selecionada, THE Integrador SHALL manter a paginação, margens e fontes do documento Word original no PDF gerado
3. WHERE a opção de exportação PDF é selecionada, THE Integrador SHALL gerar o PDF utilizando uma ferramenta de conversão disponível no ambiente (LibreOffice headless ou equivalente)

### Requirement 30: Interface de Linha de Comando (CLI)

**User Story:** Como um desenvolvedor/doutorando, eu quero usar o sistema via linha de comando tanto de forma interativa quanto em modo batch, para que eu possa automatizar o processo ou interagir passo a passo conforme minha necessidade.

#### Acceptance Criteria

1. THE Integrador SHALL oferecer um modo interativo onde solicita ao usuário informações de mapeamento, confirmações e opções passo a passo via terminal
2. THE Integrador SHALL oferecer um modo batch onde todas as configurações são fornecidas via Arquivo_Metadados e argumentos de linha de comando, sem interação manual
3. WHEN o modo batch é utilizado, THE Integrador SHALL processar todos os Documentos_Fonte e gerar o Documento_Final sem pausas para input do usuário
4. THE Integrador SHALL aceitar argumentos de linha de comando para: modo de operação (tese ou artigo isolado), caminhos dos Documentos_Fonte, caminho do Arquivo_Metadados, caminho de saída e opções de exportação (docx, pdf)

### Requirement 31: Log Detalhado de Processamento

**User Story:** Como um usuário técnico, eu quero um log detalhado de tudo que o sistema processou, para que eu possa diagnosticar problemas e entender exatamente o que foi feito em cada arquivo.

#### Acceptance Criteria

1. WHEN o processamento é executado, THE Integrador SHALL gerar um log detalhado contendo: número de parágrafos extraídos por Documento_Fonte, número de Campos_Zotero encontrados, número de Elementos_Gráficos detectados, número de notas de rodapé e número de equações
2. WHEN estilos são corrigidos, THE Integrador SHALL registrar no log cada alteração de formatação realizada (fonte original, fonte aplicada, parágrafo afetado)
3. WHEN o processamento é concluído, THE Integrador SHALL registrar no log o tempo total de processamento e um resumo das operações realizadas
4. THE Integrador SHALL salvar o log em arquivo texto com timestamp no nome, no mesmo diretório do Documento_Final

### Requirement 32: Revisão Incremental (Atualização Parcial)

**User Story:** Como um doutorando, eu quero poder atualizar apenas um artigo específico na tese já gerada, para que eu não precise reprocessar tudo quando fizer correções pontuais.

#### Acceptance Criteria

1. WHEN o Documento_Final já existe e o usuário indica atualização de um Artigo específico, THE Integrador SHALL substituir apenas o conteúdo do Artigo indicado mantendo o restante do Documento_Final intacto
2. WHEN um Artigo é atualizado incrementalmente, THE Integrador SHALL renumerar os Elementos_Gráficos do Artigo atualizado e atualizar as Referências_Cruzadas correspondentes
3. WHEN um Artigo é atualizado incrementalmente, THE Integrador SHALL preservar os Campos_Zotero dos demais Artigos sem alteração
4. WHEN um Artigo é atualizado incrementalmente, THE Integrador SHALL atualizar o Sumário para refletir eventuais mudanças na estrutura de seções do Artigo substituído

### Requirement 33: Verificação de Consistência de Citações e Referências

**User Story:** Como um pesquisador, eu quero saber se há citações no texto sem referência correspondente ou referências na lista que não são citadas, para que eu possa corrigir inconsistências antes da entrega.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL comparar todas as citações encontradas no texto de cada Artigo (padrão autor-data) com as entradas da lista de referências do mesmo Artigo
2. WHEN uma citação no texto não possui entrada correspondente na lista de referências do Artigo, THE Integrador SHALL reportar no Relatório_Validação indicando a citação órfã, sua localização e o Artigo afetado
3. WHEN uma entrada na lista de referências não é citada em nenhum ponto do texto do Artigo, THE Integrador SHALL reportar no Relatório_Validação indicando a referência não utilizada e o Artigo afetado
4. THE Integrador SHALL realizar esta verificação considerando variações válidas do formato APA (com e sem parênteses, et al., múltiplos autores)

### Requirement 34: Detecção de Referências Duplicadas entre Artigos

**User Story:** Como um pesquisador, eu quero ser alertado quando a mesma obra aparece nas referências de artigos diferentes, para que eu possa revisar se é intencional e garantir consistência.

#### Acceptance Criteria

1. WHEN o Documento_Final contém múltiplos Artigos com listas de referências independentes, THE Integrador SHALL comparar as entradas de referências entre todos os Artigos e identificar duplicatas
2. WHEN referências duplicadas são detectadas entre Artigos, THE Integrador SHALL incluir no Relatório_Validação um aviso listando a referência duplicada e os Artigos em que aparece
3. THE Integrador SHALL considerar como duplicata referências com mesmo autor e mesmo ano, mesmo que haja pequenas diferenças de formatação entre os Artigos

### Requirement 35: Tratamento de Imagens de Alta Resolução e Compressão

**User Story:** Como um doutorando, eu quero que imagens de alta resolução sejam gerenciadas adequadamente, para que o arquivo final não fique excessivamente grande e as imagens mantenham qualidade adequada para impressão.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém imagens com resolução superior a 300 DPI, THE Integrador SHALL preservar a resolução original sem compressão automática
2. WHERE a opção de otimização de tamanho é selecionada, THE Integrador SHALL oferecer compressão opcional de imagens para reduzir o tamanho do Documento_Final, mantendo resolução mínima de 150 DPI
3. WHEN o Documento_Final é gerado, THE Integrador SHALL reportar no log o tamanho total de imagens embutidas e o tamanho final do arquivo
4. IF o tamanho do Documento_Final excede 50 MB, THEN THE Integrador SHALL emitir um aviso sugerindo otimização de imagens

### Requirement 36: Tratamento de Track Changes e Comentários

**User Story:** Como um doutorando que recebe revisões do orientador, eu quero decidir se marcações de revisão e comentários dos documentos fonte serão preservados ou removidos, para que o documento final esteja limpo ou mantenha o histórico conforme minha necessidade.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém marcações de Track Changes (inserções, exclusões, formatação), THE Integrador SHALL aceitar apenas as alterações marcadas como aceitas e ignorar alterações pendentes por padrão
2. WHERE a opção de preservar comentários é selecionada, THE Integrador SHALL transferir os comentários do Documento_Fonte para o Documento_Final mantendo a associação com o trecho de texto comentado
3. WHERE a opção de remover comentários é selecionada (padrão), THE Integrador SHALL remover todos os comentários dos Documentos_Fonte durante a integração
4. WHEN um Documento_Fonte contém alterações pendentes de Track Changes, THE Integrador SHALL emitir um aviso no Relatório_Validação indicando que há revisões não aceitas no arquivo

### Requirement 37: Validação de Numeração de Seções

**User Story:** Como um doutorando, eu quero que a numeração das seções (1, 1.1, 1.1.1) seja gerada e validada automaticamente, para que não haja saltos ou inconsistências na hierarquia.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL numerar automaticamente todas as seções hierárquicas seguindo o padrão: Seção_Primária (1, 2, 3...), Seção_Secundária (1.1, 1.2...), Seção_Terciária (1.1.1, 1.1.2...), Seção_Quaternária (1.1.1.1, 1.1.1.2...)
2. WHEN a numeração é gerada, THE Integrador SHALL garantir sequencialidade sem saltos (não pode haver 1.1 seguido de 1.3 sem 1.2)
3. WHEN um Artigo inicia, THE Integrador SHALL reiniciar a numeração de seções a partir de 1 para cada Artigo
4. THE Integrador SHALL reportar no Relatório_Validação qualquer inconsistência de numeração detectada nos Documentos_Fonte originais

### Requirement 38: Tratamento de Hyperlinks e Bookmarks

**User Story:** Como um pesquisador, eu quero que hyperlinks (URLs, DOIs) e bookmarks internos dos meus documentos sejam preservados, para que referências a recursos online e navegação interna funcionem no documento final.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém hyperlinks (URLs, DOIs, links para e-mail), THE Integrador SHALL preservar todos os hyperlinks no Documento_Final mantendo o texto âncora e o destino
2. WHEN um Documento_Fonte contém bookmarks internos, THE Integrador SHALL preservar os bookmarks e atualizar referências internas que apontem para eles
3. IF um hyperlink aponta para um bookmark interno que não existe no Documento_Final, THEN THE Integrador SHALL registrar um aviso no Relatório_Validação indicando o link quebrado

### Requirement 39: Tratamento de Caracteres Especiais e Encoding

**User Story:** Como um pesquisador, eu quero que caracteres especiais (acentos, símbolos matemáticos, caracteres gregos, caracteres de outros idiomas) sejam preservados corretamente, para que o conteúdo técnico e multilíngue não seja corrompido.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém caracteres Unicode especiais (símbolos matemáticos, caracteres gregos, caracteres CJK), THE Integrador SHALL preservar todos os caracteres no Documento_Final sem substituição ou corrupção
2. WHEN um Documento_Fonte contém caracteres acentuados em português (ç, ã, é, ô, etc.), THE Integrador SHALL preservar a codificação correta em todas as seções do Documento_Final
3. IF um caractere não puder ser representado na fonte Arial, THEN THE Integrador SHALL registrar um aviso indicando o caractere e sua localização, mantendo-o com a fonte original

### Requirement 40: Modo Dry-Run (Simulação sem Geração)

**User Story:** Como um doutorando, eu quero poder executar o sistema em modo de simulação sem gerar o documento final, para que eu possa verificar se todos os inputs estão corretos e antecipar problemas antes de comprometer a geração.

#### Acceptance Criteria

1. WHERE o modo dry-run é selecionado, THE Integrador SHALL executar todas as etapas de validação, detecção de estrutura e verificação de Campos_Zotero sem gerar o Documento_Final
2. WHERE o modo dry-run é selecionado, THE Integrador SHALL produzir o Relatório_Validação completo com todas as verificações como se a geração fosse real
3. WHERE o modo dry-run é selecionado, THE Integrador SHALL reportar o tempo estimado de processamento para a geração real
4. WHERE o modo dry-run é selecionado, THE Integrador SHALL listar todas as transformações de estilo que seriam aplicadas, sem efetivamente aplicá-las

### Requirement 41: Tratamento de Tabelas com Quebra de Página

**User Story:** Como um doutorando, eu quero que tabelas longas que ultrapassam uma página sejam tratadas corretamente, para que mantenham cabeçalho repetido e indicação de continuação conforme as normas.

#### Acceptance Criteria

1. WHEN uma tabela no Documento_Final excede o espaço disponível na página, THE Integrador SHALL permitir a quebra da tabela para a página seguinte
2. WHEN uma tabela é quebrada entre páginas, THE Integrador SHALL repetir o cabeçalho da tabela no início da continuação na página seguinte
3. WHEN uma tabela é quebrada entre páginas, THE Integrador SHALL adicionar indicação "(continua)" no rodapé da página anterior e "(continuação)" no topo da página seguinte, conforme normas FUCAPE
4. THE Integrador SHALL manter a indicação de fonte apenas na última parte da tabela quebrada

### Requirement 42: Proteção contra Perda de Dados em Falha

**User Story:** Como um doutorando, eu quero que o sistema seja resiliente a falhas durante o processamento, para que eu não perca dados se ocorrer um erro no meio da geração.

#### Acceptance Criteria

1. WHEN um erro fatal ocorre durante o processamento de um Documento_Fonte, THE Integrador SHALL salvar o estado parcial do processamento em um Checkpoint antes de encerrar
2. WHEN um Checkpoint existe de uma execução anterior interrompida, THE Integrador SHALL oferecer ao usuário a opção de retomar o processamento a partir do Checkpoint
3. THE Integrador SHALL garantir que os Documentos_Fonte originais permaneçam inalterados durante todo o processamento (operação somente-leitura sobre os inputs)
4. WHEN o processamento é interrompido pelo usuário (Ctrl+C), THE Integrador SHALL realizar limpeza adequada de arquivos temporários antes de encerrar

### Requirement 43: Geração de Lista de Abreviaturas e Siglas

**User Story:** Como um doutorando, eu quero que o sistema detecte e compile automaticamente as abreviaturas e siglas usadas nos artigos, para que a lista pré-textual seja gerada sem esforço manual.

#### Acceptance Criteria

1. WHEN Documentos_Fonte contêm siglas no padrão "Termo por Extenso (SIGLA)", THE Integrador SHALL detectar automaticamente as siglas e seus significados
2. WHEN siglas são detectadas nos Documentos_Fonte, THE Integrador SHALL compilar uma lista única de abreviaturas e siglas em ordem alfabética para a seção pré-textual
3. THE Integrador SHALL formatar a lista com: título "LISTA DE ABREVIATURAS E SIGLAS" centralizado, negrito, maiúsculas, Arial 12; conteúdo com sigla seguida de travessão e significado, espaçamento 1,5
4. WHERE o Arquivo_Metadados contém uma lista manual de abreviaturas, THE Integrador SHALL mesclar a lista manual com as siglas detectadas automaticamente, priorizando a definição manual em caso de conflito

### Requirement 44: Validação de Conformidade de Fontes Tipográficas

**User Story:** Como um doutorando, eu quero ser alertado se algum trecho do documento final utiliza fonte não-Arial, para que eu possa corrigir antes da submissão.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL verificar todos os parágrafos e reportar no Relatório_Validação qualquer trecho que utilize fonte diferente de Arial (exceto objetos embutidos como equações)
2. WHEN o Documento_Final é gerado, THE Integrador SHALL verificar que o tamanho da fonte está correto para cada contexto (12pt para texto, 10pt para legendas/tabelas/notas) e reportar desvios
3. THE Integrador SHALL categorizar desvios de fonte como "aviso" quando em elementos embutidos (equações, imagens com texto) e como "erro" quando em texto editável

### Requirement 45: Suporte a Documentos Fonte Já Formatados no Padrão FUCAPE

**User Story:** Como um doutorando, eu quero que o sistema identifique documentos que já estão no padrão FUCAPE e evite reformatação desnecessária, para que formatação manual prévia não seja perdida.

#### Acceptance Criteria

1. WHEN um Documento_Fonte já utiliza estilos compatíveis com o Template_FUCAPE (fonte Arial, tamanhos corretos, espaçamentos corretos), THE Integrador SHALL preservar a formatação existente sem aplicar transformações redundantes
2. WHEN o Integrador detecta um Documento_Fonte já formatado, THE Integrador SHALL indicar no log que o arquivo foi identificado como pré-formatado e listar apenas as correções mínimas aplicadas
3. THE Integrador SHALL comparar os estilos do Documento_Fonte com o Template_FUCAPE usando tolerâncias (ex: espaçamento entre 1,9 e 2,1 é considerado "duplo") para evitar micro-reformatações

### Requirement 46: Numeração de Páginas por Seção

**User Story:** Como um doutorando, eu quero que a paginação siga exatamente as regras FUCAPE (contando desde a folha de rosto, mas exibindo apenas a partir da parte textual), para que a tese esteja em conformidade.

#### Acceptance Criteria

1. THE Integrador SHALL contar páginas a partir da folha de rosto como página 1, mas suprimir a exibição do número nas páginas pré-textuais
2. THE Integrador SHALL exibir o número de página a partir da primeira página da parte textual (introdução geral) no canto superior direito em Arial tamanho 10
3. THE Integrador SHALL utilizar quebras de seção do Word para controlar cabeçalhos e rodapés independentes entre as partes pré-textual e textual
4. WHEN seções pré-textuais opcionais (dedicatória, agradecimentos, epígrafe) estão presentes, THE Integrador SHALL incluí-las na contagem de páginas sem exibir o número

### Requirement 47: Tratamento de Conteúdo Multilíngue dentro de Artigos

**User Story:** Como um pesquisador que cita fontes em outros idiomas, eu quero que trechos em idioma estrangeiro dentro dos artigos sejam preservados corretamente (incluindo itálico para termos estrangeiros), para que a formatação siga as convenções acadêmicas.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém trechos em itálico representando termos em idioma estrangeiro, THE Integrador SHALL preservar a formatação itálica no Documento_Final
2. WHEN um Documento_Fonte contém parágrafos inteiros em idioma estrangeiro (ex: citações diretas em inglês), THE Integrador SHALL preservar o conteúdo e formatação sem alteração de caixa (maiúsculas/minúsculas)
3. THE Integrador SHALL preservar formatação em negrito, itálico e sublinhado dos Documentos_Fonte quando utilizadas para fins semânticos (ênfase, termos técnicos, palavras estrangeiras)

### Requirement 48: Configuração de Perfil de Formatação Customizável

**User Story:** Como um doutorando, eu quero poder ajustar parâmetros de formatação caso as normas FUCAPE mudem levemente, para que o sistema não fique obsoleto com atualizações do manual de normas.

#### Acceptance Criteria

1. THE Integrador SHALL carregar regras de formatação (fontes, tamanhos, espaçamentos, margens) a partir de um Perfil_Formatação configurável em arquivo JSON ou YAML
2. THE Integrador SHALL fornecer um Perfil_Formatação padrão correspondente às normas FUCAPE 2025
3. WHEN um Perfil_Formatação customizado é fornecido, THE Integrador SHALL aplicar as regras do perfil customizado em vez das regras padrão
4. IF um Perfil_Formatação contém valores inválidos (ex: margem negativa, fonte inexistente), THEN THE Integrador SHALL reportar erro de validação indicando o campo problemático e usar o valor padrão

### Requirement 49: Detecção de Plágio Acidental de Formatação (Seções Duplicadas)

**User Story:** Como um doutorando, eu quero ser alertado se o mesmo conteúdo textual aparece duplicado em seções diferentes da tese, para que eu possa identificar cópias acidentais antes da entrega.

#### Acceptance Criteria

1. WHEN o Documento_Final é gerado, THE Integrador SHALL detectar blocos de texto com mais de 50 palavras consecutivas idênticas em seções diferentes do documento
2. WHEN conteúdo duplicado é detectado, THE Integrador SHALL reportar no Relatório_Validação indicando as duas localizações e o percentual de similaridade
3. THE Integrador SHALL excluir da detecção de duplicação: referências bibliográficas, títulos de seção e textos padrão do template (capa, folha de rosto)

### Requirement 50: Tratamento de Campos Customizados do Word (Custom Properties)

**User Story:** Como um pesquisador, eu quero que propriedades personalizadas do documento (campos customizados, variáveis de documento) sejam preservadas, para que metadados importantes não se percam na integração.

#### Acceptance Criteria

1. WHEN um Documento_Fonte contém campos personalizados do Word (Document Properties, Custom XML Parts não-Zotero), THE Integrador SHALL preservar esses campos no Documento_Final quando relevantes para o conteúdo
2. WHEN campos personalizados de diferentes Documentos_Fonte possuem o mesmo nome mas valores diferentes, THE Integrador SHALL manter o valor do Documento_Fonte com maior prioridade (artigo > seções auxiliares) e registrar o conflito no log
3. THE Integrador SHALL preservar o campo "Zotero_Pref" (preferências globais do Zotero armazenadas como Custom XML Part) no Documento_Final para manter a configuração de estilo de citação
