from typing import Protocol

from gameplay.comandos_combate import AtaqueBasico, ComandoCombate, RecuperarMana
from models.inimigo import Inimigo
from models.personagem import Personagem


class EstrategiaIA(Protocol):
    def escolher(
        self, inimigo: Inimigo, jogador: Personagem, alvo_protegido: bool,
    ) -> ComandoCombate: ...


class EstrategiaAgressiva:
    def escolher(
        self, inimigo: Inimigo, jogador: Personagem, alvo_protegido: bool,
    ) -> AtaqueBasico:
        return AtaqueBasico(
            inimigo, jogador, "mano a mano", alvo_protegido=alvo_protegido
        )


class EstrategiaDefensiva:
    def escolher(
        self, inimigo: Inimigo, jogador: Personagem, alvo_protegido: bool,
    ) -> ComandoCombate:
        mana = inimigo.status["mana"]
        pouca_vida = inimigo.vida_atual * 3 <= inimigo.vida
        if mana < 5 or (pouca_vida and mana < 20):
            return RecuperarMana(inimigo)
        return EstrategiaAgressiva().escolher(inimigo, jogador, alvo_protegido)
