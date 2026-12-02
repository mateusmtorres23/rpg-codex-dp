from dataclasses import dataclass
from typing import Protocol

from models.item import Item

ATRIBUTO_POR_PERICIA = {
    "acrobacia": "destreza",
    "blefar": "carisma",
    "mira": "destreza",
    "diplomacia": "carisma",
    "furtividade": "inteligencia",
    "percepcao": "inteligencia",
    "maos rapidas": "destreza",
    "mano a mano": "força",
    "resistencia": "força",
}

ALIASES_PERICIAS = {
    "blefe": "blefar",
    "mãos rápidas": "maos rapidas",
    "percepção": "percepcao",
    "resistência": "resistencia",
}


def normalizar_pericia(nome: str) -> str:
    nome = nome.strip().casefold()
    return ALIASES_PERICIAS.get(nome, nome)


class ProvedorPericias(Protocol):
    def calcular(self) -> dict[str, int]: ...


@dataclass(frozen=True)
class PericiasBase:
    atributos: dict[str, int]

    def calcular(self) -> dict[str, int]:
        return {
            pericia: self.atributos[atributo]
            for pericia, atributo in ATRIBUTO_POR_PERICIA.items()
        }


@dataclass(frozen=True)
class ComBonusEquipamento:
    base: ProvedorPericias
    equipamento: dict[str, Item]

    def calcular(self) -> dict[str, int]:
        pericias = self.base.calcular().copy()
        for item in self.equipamento.values():
            for efeito in item.efeitos:
                if len(efeito) != 2:
                    continue
                nome, valor = efeito
                if isinstance(nome, str) and type(valor) is int:
                    pericia = normalizar_pericia(nome)
                    if pericia in pericias:
                        pericias[pericia] += valor
        return pericias
