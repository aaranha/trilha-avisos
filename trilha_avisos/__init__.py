"""Organização local de metadados de avisos. Nenhuma conexão externa."""

from .modelo import Aviso, Tipo, ler_lote
from .triagem import Historico, Motivo, Resultado, Revisao, organizar

__all__ = [
    "Aviso", "Tipo", "ler_lote", "Historico", "Motivo",
    "Resultado", "Revisao", "organizar",
]
