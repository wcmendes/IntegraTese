"""Módulo de preservação de campos Zotero do IntegraTese.

Responsável pela transferência integral de campos de citação e bibliografia
do Zotero entre documentos Word (.docx), preservando a estrutura XML/OLE
completa e as referências internas (rIds) para garantir que os campos
permaneçam editáveis e atualizáveis pelo Zotero.
"""

from integratese.zotero.preservator import TransferResult, ZoteroPreservator

__all__ = [
    "ZoteroPreservator",
    "TransferResult",
]
