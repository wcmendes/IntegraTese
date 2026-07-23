"""Modelos de metadados da tese.

Contém as dataclasses para representar os dados do autor, banca,
e demais informações pré-textuais fornecidas via arquivo de
configuração YAML/JSON.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional


# Campos obrigatórios que devem estar presentes no arquivo de metadados
REQUIRED_FIELDS: list[str] = [
    "autor",
    "titulo",
    "orientador",
    "programa",
    "unidade",
    "cidade",
    "ano",
]


@dataclass
class BancaMember:
    """Representa um membro da banca examinadora.

    Armazena nome completo, titulação acadêmica e instituição de vínculo.
    """

    nome: str
    titulacao: str
    instituicao: str


@dataclass
class Metadata:
    """Metadados completos da tese de doutorado.

    Inclui campos obrigatórios (autor, título, orientador, etc.) e
    campos opcionais (subtítulo, perfil, configurações de IA, etc.).
    A validação de campos obrigatórios é feita pelo método `validate()`.
    """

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
    idiomas_adicionais: Optional[list[dict]] = None
    termos_estrangeiros_adicionais: Optional[list[str]] = None
    ai_provider: Optional[Literal["gemini", "groq"]] = None
    ai_api_key: Optional[str] = None
    mapeamento: Optional[dict[str, str]] = None

    def validate(self) -> list[str]:
        """Valida campos obrigatórios e retorna lista de erros encontrados.

        Returns:
            Lista de mensagens de erro. Vazia se todos os campos são válidos.
        """
        errors: list[str] = []

        for field_name in REQUIRED_FIELDS:
            value = getattr(self, field_name, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(
                    f"Campo obrigatório ausente ou vazio: '{field_name}'"
                )

        # Validação de tipo para 'ano'
        if not isinstance(self.ano, int) or self.ano < 1900:
            errors.append(
                f"Campo 'ano' deve ser um inteiro válido (>= 1900), recebido: {self.ano}"
            )

        # Validação de banca (ao menos 2 membros para defesa)
        if self.perfil == "defesa" and len(self.banca) < 2:
            errors.append(
                "Banca deve conter ao menos 2 membros para perfil 'defesa'"
            )

        # Validação de palavras-chave
        if not self.palavras_chave:
            errors.append("Campo 'palavras_chave' não pode ser vazio")

        if not self.keywords:
            errors.append("Campo 'keywords' não pode ser vazio")

        return errors

    @classmethod
    def from_dict(cls, data: dict) -> Metadata:
        """Cria uma instância de Metadata a partir de um dicionário.

        Converte membros da banca de dicts para BancaMember e
        trata campos opcionais com valores padrão.

        Args:
            data: Dicionário com os dados de metadados (tipicamente de YAML/JSON).

        Returns:
            Instância de Metadata preenchida.

        Raises:
            KeyError: Se um campo obrigatório não está presente no dict.
            TypeError: Se tipos de dados são incompatíveis.
        """
        # Converter membros da banca
        banca_data = data.get("banca", [])
        banca = [
            BancaMember(
                nome=m["nome"],
                titulacao=m["titulacao"],
                instituicao=m["instituicao"],
            )
            for m in banca_data
        ]

        # Converter template_customizado para Path se fornecido
        template_path = data.get("template_customizado")
        if template_path is not None:
            template_path = Path(template_path)

        return cls(
            autor=data["autor"],
            titulo=data["titulo"],
            orientador=data["orientador"],
            programa=data["programa"],
            unidade=data["unidade"],
            cidade=data["cidade"],
            ano=data["ano"],
            banca=banca,
            resumo=data["resumo"],
            palavras_chave=data["palavras_chave"],
            abstract=data["abstract"],
            keywords=data["keywords"],
            subtitulo=data.get("subtitulo"),
            perfil=data.get("perfil", "defesa"),
            num_artigos=data.get("num_artigos", 3),
            ordem_artigos=data.get("ordem_artigos"),
            template_customizado=template_path,
            idiomas_adicionais=data.get("idiomas_adicionais"),
            termos_estrangeiros_adicionais=data.get("termos_estrangeiros_adicionais"),
            ai_provider=data.get("ai_provider"),
            ai_api_key=data.get("ai_api_key"),
            mapeamento=data.get("mapeamento"),
        )
