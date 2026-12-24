"""Reconstrução determinística do histórico a partir de um lote completo."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from itertools import groupby
from operator import attrgetter

from .modelo import Aviso


class Motivo(StrEnum):
    CONFLITO_DE_ID = "conflito_de_id"
    SEM_VINCULO = "sem_vinculo"
    POSSIVEL_DUPLICATA = "possivel_duplicata"
    SIMULTANEOS = "simultaneos"


@dataclass(frozen=True, slots=True)
class Revisao:
    motivo: Motivo
    avisos: tuple[Aviso, ...] = field(repr=False)


@dataclass(frozen=True, slots=True)
class Historico:
    origem: str = field(repr=False)
    referencia: str = field(repr=False)
    eventos: tuple[Aviso, ...] = field(repr=False)

    @property
    def ultimo(self) -> Aviso | None:
        """Último evento aceito, se houver um único no instante final."""
        if not self.eventos:
            return None
        if len(self.eventos) > 1 and self.eventos[-2].instante == self.eventos[-1].instante:
            return None
        return self.eventos[-1]


@dataclass(frozen=True, slots=True)
class Resultado:
    historicos: tuple[Historico, ...]
    revisoes: tuple[Revisao, ...]
    reenvios: int

    def resumo(self) -> dict:
        """Contagens sem identificadores, datas ou conteúdo dos avisos."""
        aceitos = sum(len(h.eventos) for h in self.historicos)
        retidos = sum(
            len(r.avisos) for r in self.revisoes
            if r.motivo in (Motivo.CONFLITO_DE_ID, Motivo.SEM_VINCULO)
        )
        return {
            "recebidos": aceitos + retidos + self.reenvios,
            "eventos_no_historico": aceitos,
            "historicos": len(self.historicos),
            "reenvios": self.reenvios,
            "retidos": retidos,
            "grupos_para_revisao": {
                m.value: sum(r.motivo == m for r in self.revisoes) for m in Motivo
            },
        }


def _ordem(a: Aviso) -> tuple:
    return (a.instante, a.id_aviso, a.referencia or "", a.tipo, a.prazo_informado or date.min,
            a.prazo_informado is not None)


def organizar(avisos: Iterable[Aviso]) -> Resultado:
    """Agrupa por origem e referência, sem inferir vínculos ou prazos."""
    identidades: dict[tuple[str, str], set[Aviso]] = defaultdict(set)
    reenvios = 0
    for aviso in avisos:
        if not isinstance(aviso, Aviso):
            raise TypeError("Esperado um objeto Aviso.")
        versoes = identidades[aviso.origem, aviso.id_aviso]
        if aviso in versoes:
            reenvios += 1
        else:
            versoes.add(aviso)

    # Nunca escolher a primeira versão de uma identidade em conflito.
    revisoes = []
    grupos: dict[tuple[str, str], list[Aviso]] = defaultdict(list)
    for chave in sorted(identidades):
        distintos = sorted(identidades[chave], key=_ordem)
        evento = distintos[0]
        if len(distintos) > 1:
            revisoes.append(Revisao(Motivo.CONFLITO_DE_ID, tuple(distintos)))
        elif evento.referencia is None:
            revisoes.append(Revisao(Motivo.SEM_VINCULO, (evento,)))
        else:
            grupos[evento.origem, evento.referencia].append(evento)

    historicos = []
    for (origem, referencia), itens in sorted(grupos.items()):
        eventos = tuple(sorted(itens, key=_ordem))
        historicos.append(Historico(origem, referencia, eventos))
        for _, simultaneos in groupby(eventos, key=attrgetter("instante")):
            bloco = tuple(simultaneos)
            if len(bloco) < 2:
                continue
            assinaturas: dict[tuple, list[Aviso]] = defaultdict(list)
            for item in bloco:
                assinaturas[item.tipo, item.prazo_informado].append(item)
            if len(assinaturas) > 1:
                revisoes.append(Revisao(Motivo.SIMULTANEOS, bloco))
            for iguais in assinaturas.values():
                if len(iguais) > 1:
                    revisoes.append(Revisao(Motivo.POSSIVEL_DUPLICATA, tuple(iguais)))
    return Resultado(tuple(historicos), tuple(revisoes), reenvios)
