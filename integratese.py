#!/usr/bin/env python3
"""Entry point do IntegraTese — Integrador de documentos Word para teses FUCAPE.

Este módulo permite executar o IntegraTese diretamente via:
    python integratese.py [comando] [opções]

Para uso instalado via pip, use:
    integratese [comando] [opções]
"""

from integratese.cli.app import main

if __name__ == "__main__":
    main()
