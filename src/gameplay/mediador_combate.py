"""Coordena os comandos do jogador e da IA durante uma rodada."""

from collections.abc import Callable

from gameplay.comandos_combate import ComandoCombate, ResultadoAcao
from models.inimigo import Inimigo
from models.personagem import Personagem


class MediadorCombate:
    """Executa as escolhas fornecidas e encaminha seus resultados para exibição."""

    def __init__(
        self,
        selecionar_jogador: Callable[[Personagem, Inimigo, int], ComandoCombate | None],
        selecionar_ia: Callable[[Inimigo, Personagem, bool], ComandoCombate],
        exibir_resultado: Callable[[ResultadoAcao], None],
    ) -> None:
        self.selecionar_jogador = selecionar_jogador
        self.selecionar_ia = selecionar_ia
        self.exibir_resultado = exibir_resultado

    def executar_rodada(self, personagem: Personagem, inimigo: Inimigo, mana_max: int) -> None:
        """Solicita ações até o fim da vez e permite uma única resposta inimiga."""
        while personagem.vida_atual > 0 and inimigo.vida_atual > 0:
            comando = self.selecionar_jogador(personagem, inimigo, mana_max)
            if comando is None:
                continue

            resultado = comando.executar()
            self.exibir_resultado(resultado)
            if resultado.consome_turno:
                if personagem.vida_atual > 0 and inimigo.vida_atual > 0:
                    resposta = self.selecionar_ia(
                        inimigo, personagem, resultado.protege_turno_inimigo
                    )
                    self.exibir_resultado(resposta.executar())
                return
