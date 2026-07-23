"""Modo interativo do IntegraTese com Rich prompts.

Implementa a interface interativa para:
- Mapeamento de documentos fonte para seções da tese
- Confirmação de sugestões de detecção automática
- Preview interativo da estrutura hierárquica do documento final

Requisitos: 10.1, 13.3, 18.1, 18.2, 18.3, 18.4, 30.1
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.tree import Tree

from integratese.detector.style_detector import DocumentStructure
from integratese.mapper.content_mapper import ContentMapper, SECTION_LABELS
from integratese.mapper.suggestions import (
    MappingSuggestion,
    SuggestionResult,
    VALID_SECTIONS,
)
from integratese.models.mapping import (
    ArticleMapping,
    DocumentRef,
    ThesisMapping,
)


# Ícones para tipos de documento
TYPE_ICONS: dict[str, str] = {
    "article": "📄",
    "introduction": "📖",
    "conclusion": "🎯",
    "unknown": "❓",
}

# Ícones para seções
SECTION_ICONS: dict[str, str] = {
    "introducao_geral": "📖",
    "artigo_1": "📄",
    "artigo_2": "📄",
    "artigo_3": "📄",
    "conclusao_geral": "🎯",
    "agradecimentos": "🙏",
    "resumo": "📝",
    "abstract": "🌐",
    "epigrafe": "✨",
}


class InteractiveMode:
    """Gerencia o modo interativo do IntegraTese usando Rich.

    Responsável por apresentar prompts formatados, exibir sugestões
    de detecção para confirmação e renderizar preview da estrutura
    hierárquica do documento final.
    """

    def __init__(self, console: Optional[Console] = None) -> None:
        """Inicializa o modo interativo.

        Args:
            console: Console Rich para output. Se None, cria um novo.
        """
        self.console = console or Console()
        self._mapper = ContentMapper()

    def run_mapping(
        self,
        structures: list[DocumentStructure],
    ) -> ThesisMapping:
        """Executa o fluxo interativo completo de mapeamento.

        Fluxo:
        1. Exibe documentos detectados
        2. Gera e apresenta sugestões de mapeamento
        3. Solicita confirmação ou ajuste de cada sugestão
        4. Solicita mapeamento manual para documentos sem sugestão
        5. Exibe preview da estrutura resultante
        6. Permite ajustes antes de confirmar

        Requisitos: 10.1, 13.3, 18.3

        Args:
            structures: Lista de DocumentStructure detectadas.

        Returns:
            ThesisMapping confirmado pelo usuário.
        """
        self._show_header()
        self._show_detected_documents(structures)

        # Gerar sugestões
        suggestion_result = self._mapper.suggest_mapping_detailed(structures)

        # Apresentar sugestões para confirmação
        mapping = self._confirm_suggestions(structures, suggestion_result)

        # Preview da estrutura
        self._show_structure_preview(mapping, structures)

        # Permitir ajustes
        mapping = self._allow_adjustments(mapping, structures)

        self.console.print()
        self.console.print(
            Panel(
                "[bold green]✓ Mapeamento finalizado com sucesso![/bold green]",
                border_style="green",
            )
        )

        return mapping

    def confirm_detection_suggestions(
        self,
        structures: list[DocumentStructure],
        suggestion_result: SuggestionResult,
    ) -> ThesisMapping:
        """Apresenta sugestões de detecção e solicita confirmação.

        Para cada documento com sugestão, exibe a sugestão e permite
        ao usuário confirmar, alterar ou rejeitar.

        Requisitos: 13.3

        Args:
            structures: Lista de DocumentStructure detectadas.
            suggestion_result: Resultado com sugestões geradas.

        Returns:
            ThesisMapping com mapeamento confirmado/ajustado.
        """
        return self._confirm_suggestions(structures, suggestion_result)

    def show_structure_preview(
        self,
        mapping: ThesisMapping,
        structures: list[DocumentStructure],
    ) -> None:
        """Exibe preview interativo da estrutura hierárquica do documento final.

        Mostra a estrutura completa com:
        - Seções e subseções organizadas hierarquicamente
        - Indicação do documento fonte de cada seção
        - Contagem de elementos (imagens, tabelas, campos Zotero, notas)

        Requisitos: 18.1, 18.2, 18.4

        Args:
            mapping: ThesisMapping com o mapeamento atual.
            structures: Lista de DocumentStructure para dados complementares.
        """
        self._show_structure_preview(mapping, structures)

    # ──────────────────────────────────────────────────────────────────────
    # Métodos privados
    # ──────────────────────────────────────────────────────────────────────

    def _show_header(self) -> None:
        """Exibe cabeçalho do modo interativo."""
        self.console.print()
        self.console.print(
            Panel(
                "[bold cyan]IntegraTese — Modo Interativo[/bold cyan]\n"
                "Mapeamento de documentos fonte para seções da tese FUCAPE",
                border_style="cyan",
                padding=(1, 2),
            )
        )
        self.console.print()

    def _show_detected_documents(self, structures: list[DocumentStructure]) -> None:
        """Exibe tabela com documentos detectados e seus tipos."""
        table = Table(
            title="📋 Documentos Detectados",
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("#", style="dim", width=4)
        table.add_column("Documento", style="cyan")
        table.add_column("Tipo Detectado", style="green")
        table.add_column("Confiança", justify="right")
        table.add_column("Seções", justify="right", style="yellow")

        for i, structure in enumerate(structures, 1):
            icon = TYPE_ICONS.get(structure.detected_type, "❓")
            doc_name = Path(structure.source_path).name
            confidence = f"{structure.confidence:.0%}"
            num_sections = str(len(structure.sections))

            table.add_row(
                str(i),
                doc_name,
                f"{icon} {structure.detected_type}",
                confidence,
                num_sections,
            )

        self.console.print(table)
        self.console.print()

    def _confirm_suggestions(
        self,
        structures: list[DocumentStructure],
        suggestion_result: SuggestionResult,
    ) -> ThesisMapping:
        """Apresenta sugestões ao usuário para confirmação ou ajuste.

        Args:
            structures: Estruturas detectadas.
            suggestion_result: Sugestões geradas pelo motor.

        Returns:
            ThesisMapping construído a partir das confirmações.
        """
        mapping = ThesisMapping()
        suggestion_map: dict[str, MappingSuggestion] = {
            s.source_path: s for s in suggestion_result.suggestions
        }

        self.console.print(
            Panel(
                "[bold]Mapeamento de Seções[/bold]\n"
                "Para cada documento, confirme ou altere a seção sugerida.",
                border_style="blue",
            )
        )
        self.console.print()

        # Exibir seções disponíveis
        self._show_available_sections()

        for structure in structures:
            source = structure.source_path
            doc_name = Path(source).name
            suggestion = suggestion_map.get(source)

            self.console.rule(f"[bold]{doc_name}[/bold]")

            # Exibir informações do documento
            icon = TYPE_ICONS.get(structure.detected_type, "❓")
            self.console.print(
                f"  Tipo detectado: {icon} [green]{structure.detected_type}[/green]"
            )
            self.console.print(
                f"  Confiança: [yellow]{structure.confidence:.0%}[/yellow]"
            )

            if structure.sections:
                sections_preview = ", ".join(
                    s.title for s in structure.sections[:5]
                )
                if len(structure.sections) > 5:
                    sections_preview += f" (+{len(structure.sections) - 5})"
                self.console.print(f"  Seções: [dim]{sections_preview}[/dim]")

            if suggestion:
                self.console.print(
                    f"  [bold cyan]Sugestão:[/bold cyan] "
                    f"{SECTION_LABELS.get(suggestion.suggested_section, suggestion.suggested_section)}"
                )
                self.console.print(f"  [dim]Razão: {suggestion.reason}[/dim]")
                self.console.print()

                # Confirmar a sugestão
                accepted = Confirm.ask(
                    f"  Aceitar sugestão ([bold]{suggestion.suggested_section}[/bold])?",
                    console=self.console,
                    default=True,
                )

                if accepted:
                    chosen_section = suggestion.suggested_section
                else:
                    chosen_section = self._prompt_section_choice(doc_name)
            else:
                self.console.print(
                    "  [yellow]Nenhuma sugestão automática disponível.[/yellow]"
                )
                self.console.print()
                chosen_section = self._prompt_section_choice(doc_name)

            if chosen_section:
                self._apply_section(mapping, chosen_section, source)
                label = SECTION_LABELS.get(chosen_section, chosen_section)
                icon = SECTION_ICONS.get(chosen_section, "📎")
                self.console.print(
                    f"  [bold green]✓[/bold green] Mapeado para: {icon} {label}"
                )
            else:
                self.console.print(
                    "  [bold yellow]⚠[/bold yellow] Documento não mapeado."
                )

            self.console.print()

        return mapping

    def _prompt_section_choice(self, doc_name: str) -> Optional[str]:
        """Solicita ao usuário a escolha de uma seção.

        Args:
            doc_name: Nome do documento (para contexto no prompt).

        Returns:
            Chave da seção escolhida ou None se o usuário pular.
        """
        choices = list(VALID_SECTIONS) + ["pular"]
        choice = Prompt.ask(
            "  Escolha a seção",
            choices=choices,
            console=self.console,
            default="pular",
        )

        if choice == "pular":
            return None
        return choice

    def _show_available_sections(self) -> None:
        """Exibe tabela com seções disponíveis para mapeamento."""
        table = Table(
            title="Seções Disponíveis",
            show_header=True,
            header_style="bold blue",
            show_lines=False,
        )
        table.add_column("Chave", style="cyan", width=20)
        table.add_column("Seção", style="white")

        for key, label in SECTION_LABELS.items():
            icon = SECTION_ICONS.get(key, "📎")
            table.add_row(key, f"{icon} {label}")

        self.console.print(table)
        self.console.print()

    def _show_structure_preview(
        self,
        mapping: ThesisMapping,
        structures: list[DocumentStructure],
    ) -> None:
        """Renderiza a árvore hierárquica da estrutura do documento final.

        Requisitos: 18.1, 18.2, 18.4
        """
        self.console.print()
        self.console.rule("[bold cyan]Preview da Estrutura Final[/bold cyan]")
        self.console.print()

        # Construir lookup de estruturas por source_path
        structure_map: dict[str, DocumentStructure] = {
            s.source_path: s for s in structures
        }

        # Árvore principal
        tree = Tree(
            "📚 [bold]Tese de Doutorado FUCAPE[/bold]",
            guide_style="bold bright_blue",
        )

        # Seções pré-textuais
        pre_textual = tree.add("📋 [bold]Elementos Pré-textuais[/bold]")
        pre_textual.add("Capa")
        pre_textual.add("Folha de Rosto")
        pre_textual.add("Ficha Catalográfica")
        pre_textual.add("Folha de Aprovação")

        if mapping.acknowledgments:
            source_name = Path(mapping.acknowledgments.path).name
            pre_textual.add(f"🙏 Agradecimentos [dim]← {source_name}[/dim]")

        if mapping.epigraph:
            source_name = Path(mapping.epigraph.path).name
            pre_textual.add(f"✨ Epígrafe [dim]← {source_name}[/dim]")

        if mapping.abstract_doc:
            source_name = Path(mapping.abstract_doc.path).name
            pre_textual.add(f"📝 Resumo [dim]← {source_name}[/dim]")
            pre_textual.add(f"🌐 Abstract [dim]← {source_name}[/dim]")
        else:
            pre_textual.add("📝 Resumo [dim](metadados)[/dim]")
            pre_textual.add("🌐 Abstract [dim](metadados)[/dim]")

        pre_textual.add("Lista de Ilustrações [dim](auto)[/dim]")
        pre_textual.add("Lista de Tabelas [dim](auto)[/dim]")
        pre_textual.add("Sumário [dim](auto)[/dim]")

        # Introdução geral
        textual = tree.add("📖 [bold]Elementos Textuais[/bold]")
        if mapping.introduction:
            source_name = Path(mapping.introduction.path).name
            intro_node = textual.add(
                f"📖 Introdução Geral [dim]← {source_name}[/dim]"
            )
            self._add_structure_details(
                intro_node,
                structure_map.get(str(mapping.introduction.path)),
            )
        else:
            textual.add("📖 Introdução Geral [dim yellow](não mapeada)[/dim yellow]")

        # Artigos
        for article_num in sorted(mapping.articles.keys()):
            article = mapping.articles[article_num]
            source_name = Path(article.source.path).name
            article_node = textual.add(
                f"📄 [bold]Artigo {article_num}[/bold] [dim]← {source_name}[/dim]"
            )

            structure = structure_map.get(str(article.source.path))
            self._add_article_preview(article_node, structure)

        # Conclusão geral
        if mapping.conclusion:
            source_name = Path(mapping.conclusion.path).name
            conclusion_node = textual.add(
                f"🎯 Conclusão Geral [dim]← {source_name}[/dim]"
            )
            self._add_structure_details(
                conclusion_node,
                structure_map.get(str(mapping.conclusion.path)),
            )
        else:
            textual.add("🎯 Conclusão Geral [dim yellow](não mapeada)[/dim yellow]")

        self.console.print(tree)
        self.console.print()

        # Tabela de estatísticas
        self._show_element_counts(mapping, structure_map)

    def _add_structure_details(
        self,
        node: Tree,
        structure: Optional[DocumentStructure],
    ) -> None:
        """Adiciona detalhes das seções detectadas a um nó da árvore.

        Args:
            node: Nó da árvore onde adicionar detalhes.
            structure: Estrutura detectada do documento (pode ser None).
        """
        if not structure or not structure.sections:
            return

        for section in structure.sections[:10]:
            section_node = node.add(f"[dim]{section.title}[/dim]")
            for sub in section.subsections[:5]:
                section_node.add(f"[dim italic]{sub.title}[/dim italic]")
            if len(section.subsections) > 5:
                section_node.add(
                    f"[dim]... (+{len(section.subsections) - 5} subseções)[/dim]"
                )

        if len(structure.sections) > 10:
            node.add(f"[dim]... (+{len(structure.sections) - 10} seções)[/dim]")

    def _add_article_preview(
        self,
        node: Tree,
        structure: Optional[DocumentStructure],
    ) -> None:
        """Adiciona preview de conteúdo de um artigo na árvore.

        Args:
            node: Nó do artigo na árvore.
            structure: Estrutura detectada do documento do artigo.
        """
        # Seções típicas de artigo (sempre presentes na estrutura)
        node.add("[dim]Resumo do Artigo[/dim]")
        node.add("[dim]Palavras-chave[/dim]")

        if structure and structure.sections:
            for section in structure.sections:
                section_label = section.title
                section_node = node.add(f"[dim]{section_label}[/dim]")
                for sub in section.subsections[:3]:
                    section_node.add(f"[dim italic]{sub.title}[/dim italic]")
                if len(section.subsections) > 3:
                    section_node.add(
                        f"[dim]... (+{len(section.subsections) - 3})[/dim]"
                    )
        else:
            node.add("[dim italic]Seções do artigo (detecção pendente)[/dim italic]")

        node.add("[dim]Referências[/dim]")
        node.add("[dim]Apêndices / Anexos[/dim]")

    def _show_element_counts(
        self,
        mapping: ThesisMapping,
        structure_map: dict[str, DocumentStructure],
    ) -> None:
        """Exibe tabela com contagem de elementos gráficos, notas e campos Zotero.

        Requisito: 18.4
        """
        table = Table(
            title="📊 Contagem de Elementos por Seção",
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Seção", style="cyan")
        table.add_column("Seções", justify="right")
        table.add_column("Imagens", justify="right", style="green")
        table.add_column("Tabelas", justify="right", style="yellow")
        table.add_column("Zotero", justify="right", style="blue")
        table.add_column("Notas", justify="right", style="red")

        # Coletar dados dos documentos mapeados
        sections_to_show: list[tuple[str, Optional[str]]] = []

        if mapping.introduction:
            sections_to_show.append(("Introdução Geral", str(mapping.introduction.path)))

        for num in sorted(mapping.articles.keys()):
            art = mapping.articles[num]
            sections_to_show.append((f"Artigo {num}", str(art.source.path)))

        if mapping.conclusion:
            sections_to_show.append(("Conclusão Geral", str(mapping.conclusion.path)))

        for section_label, source_path in sections_to_show:
            structure = structure_map.get(source_path) if source_path else None

            if structure:
                num_sections = str(len(structure.sections))
                # Note: full element counting would require ParsedDocument;
                # at this stage we show section-level data from detection
                table.add_row(
                    section_label,
                    num_sections,
                    "—",
                    "—",
                    "—",
                    "—",
                )
            else:
                table.add_row(section_label, "—", "—", "—", "—", "—")

        if sections_to_show:
            self.console.print(table)
            self.console.print(
                "[dim]Nota: Contagens detalhadas de imagens, tabelas, campos Zotero e notas "
                "de rodapé serão calculadas durante o processamento completo.[/dim]"
            )
        self.console.print()

    def _allow_adjustments(
        self,
        mapping: ThesisMapping,
        structures: list[DocumentStructure],
    ) -> ThesisMapping:
        """Permite ao usuário ajustar o mapeamento após o preview.

        Requisito: 18.3

        Args:
            mapping: Mapeamento atual.
            structures: Estruturas detectadas.

        Returns:
            ThesisMapping possivelmente ajustado.
        """
        while True:
            adjust = Confirm.ask(
                "\n[bold]Deseja alterar algum mapeamento?[/bold]",
                console=self.console,
                default=False,
            )

            if not adjust:
                break

            mapping = self._perform_adjustment(mapping, structures)
            self._show_structure_preview(mapping, structures)

        return mapping

    def _perform_adjustment(
        self,
        mapping: ThesisMapping,
        structures: list[DocumentStructure],
    ) -> ThesisMapping:
        """Executa um ajuste específico no mapeamento.

        Args:
            mapping: Mapeamento atual.
            structures: Estruturas para referência.

        Returns:
            Mapeamento atualizado.
        """
        # Listar documentos disponíveis
        self.console.print("\nDocumentos disponíveis:")
        doc_paths: list[str] = []
        for i, structure in enumerate(structures, 1):
            doc_name = Path(structure.source_path).name
            self.console.print(f"  {i}. {doc_name}")
            doc_paths.append(structure.source_path)

        # Solicitar qual documento alterar
        choice = Prompt.ask(
            "Número do documento a alterar",
            console=self.console,
        )

        try:
            idx = int(choice) - 1
            if idx < 0 or idx >= len(doc_paths):
                self.console.print("[red]Número inválido.[/red]")
                return mapping
        except ValueError:
            self.console.print("[red]Entrada inválida.[/red]")
            return mapping

        source_path = doc_paths[idx]
        doc_name = Path(source_path).name

        # Remover mapeamento existente deste documento
        mapping = self._remove_document_mapping(mapping, source_path)

        # Solicitar nova seção
        self.console.print(f"\nNovo mapeamento para [cyan]{doc_name}[/cyan]:")
        new_section = self._prompt_section_choice(doc_name)

        if new_section:
            self._apply_section(mapping, new_section, source_path)
            label = SECTION_LABELS.get(new_section, new_section)
            self.console.print(
                f"[bold green]✓[/bold green] {doc_name} → {label}"
            )
        else:
            self.console.print(f"[yellow]⚠[/yellow] {doc_name} não mapeado.")

        return mapping

    def _remove_document_mapping(
        self, mapping: ThesisMapping, source_path: str
    ) -> ThesisMapping:
        """Remove mapeamento existente de um documento.

        Args:
            mapping: Mapeamento atual.
            source_path: Caminho do documento a remover.

        Returns:
            Mapeamento sem o documento especificado.
        """
        path = Path(source_path)

        if mapping.introduction and mapping.introduction.path == path:
            mapping.introduction = None
        if mapping.conclusion and mapping.conclusion.path == path:
            mapping.conclusion = None
        if mapping.acknowledgments and mapping.acknowledgments.path == path:
            mapping.acknowledgments = None
        if mapping.abstract_doc and mapping.abstract_doc.path == path:
            mapping.abstract_doc = None
        if mapping.epigraph and mapping.epigraph.path == path:
            mapping.epigraph = None

        # Remover de artigos
        articles_to_remove = [
            num
            for num, art in mapping.articles.items()
            if art.source.path == path
        ]
        for num in articles_to_remove:
            del mapping.articles[num]

        return mapping

    def _apply_section(
        self,
        mapping: ThesisMapping,
        section: str,
        source_path: str,
    ) -> None:
        """Aplica mapeamento de uma seção ao ThesisMapping.

        Args:
            mapping: ThesisMapping a atualizar.
            section: Chave da seção.
            source_path: Caminho do documento fonte.
        """
        doc_ref = DocumentRef(path=Path(source_path))

        if section == "introducao_geral":
            mapping.introduction = doc_ref
        elif section == "conclusao_geral":
            mapping.conclusion = doc_ref
        elif section == "agradecimentos":
            mapping.acknowledgments = doc_ref
        elif section == "resumo":
            mapping.abstract_doc = doc_ref
        elif section == "abstract":
            mapping.abstract_doc = doc_ref
        elif section == "epigrafe":
            mapping.epigraph = doc_ref
        elif section.startswith("artigo_"):
            try:
                article_num = int(section.split("_")[1])
            except (ValueError, IndexError):
                return
            article_mapping = ArticleMapping(
                source=doc_ref,
                order=article_num,
            )
            mapping.articles[article_num] = article_mapping
