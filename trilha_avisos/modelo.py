"""Contrato mínimo de entrada. Os identificadores devem ser pseudônimos."""

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Self


class Tipo(StrEnum):
    EXIGENCIA = "exigencia"
    EM_ANALISE = "em_analise"
    PUBLICACAO = "publicacao"
    INTIMACAO = "intimacao"
    OUTRO = "outro"


_CHAVE = re.compile(r"[a-zA-Z0-9_-]{1,80}")
_INSTANTE = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)
_DATA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_OBRIGATORIOS = {"origem", "id_aviso", "instante", "tipo"}
_CAMPOS = _OBRIGATORIOS | {"referencia", "prazo_informado"}


def _validar_chave(valor: object) -> None:
    if not isinstance(valor, str) or not _CHAVE.fullmatch(valor):
        raise ValueError("Identificador inválido.")


@dataclass(frozen=True, slots=True)
class Aviso:
    """Um evento de origem identificável, com data explícita opcional."""

    origem: str = field(repr=False)
    id_aviso: str = field(repr=False)
    instante: datetime = field(repr=False)
    tipo: Tipo = field(repr=False)
    referencia: str | None = field(default=None, repr=False)
    prazo_informado: date | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        _validar_chave(self.origem)
        _validar_chave(self.id_aviso)
        if self.referencia is not None:
            _validar_chave(self.referencia)
        if not isinstance(self.tipo, Tipo):
            raise ValueError("Tipo de aviso inválido.")
        if self.prazo_informado is not None and type(self.prazo_informado) is not date:
            raise ValueError("Prazo deve ser uma data civil.")
        if not isinstance(self.instante, datetime) or self.instante.utcoffset() is None:
            raise ValueError("Instante com fuso obrigatório.")
        try:
            utc = self.instante.astimezone(UTC)
        except (OverflowError, ValueError):
            raise ValueError("Instante fora do intervalo.") from None
        object.__setattr__(self, "instante", utc)

    @classmethod
    def de_registro(cls, item: dict) -> Self:
        """Valida um objeto simplificado, sem aceitar campos livres."""
        if not isinstance(item, dict) or not _OBRIGATORIOS <= item.keys() <= _CAMPOS:
            raise ValueError("Campos ausentes ou inesperados.")
        hora = item["instante"]
        prazo = item.get("prazo_informado")
        if not isinstance(hora, str) or not _INSTANTE.fullmatch(hora) or hora.endswith("-00:00"):
            raise ValueError("Use data e hora ISO com fuso explícito.")
        if prazo is not None and (not isinstance(prazo, str) or not _DATA.fullmatch(prazo)):
            raise ValueError("Use uma data no formato AAAA-MM-DD.")
        try:
            return cls(
                origem=item["origem"],
                id_aviso=item["id_aviso"],
                instante=datetime.fromisoformat(hora),
                tipo=Tipo(item["tipo"]),
                referencia=item.get("referencia"),
                prazo_informado=date.fromisoformat(prazo) if prazo else None,
            )
        except (ValueError, TypeError, OverflowError):
            raise ValueError("Registro de aviso inválido.") from None


def _objeto(pares: list[tuple[str, object]]) -> dict:
    resultado = dict(pares)
    if len(resultado) != len(pares):
        raise ValueError("Campo duplicado.")
    return resultado


def ler_lote(texto: str) -> tuple[Aviso, ...]:
    """Lê uma lista JSON inteira ou falha sem devolver um resultado parcial."""
    try:
        itens = json.loads(texto, object_pairs_hook=_objeto)
    except (ValueError, TypeError, RecursionError):
        raise ValueError("JSON inválido ou com chaves duplicadas.") from None
    if not isinstance(itens, list):
        raise ValueError("O lote deve ser uma lista JSON.")
    avisos = []
    for numero, item in enumerate(itens, 1):
        try:
            avisos.append(Aviso.de_registro(item))
        except ValueError as erro:
            raise ValueError(f"Item {numero} inválido. {erro}") from None
    return tuple(avisos)
