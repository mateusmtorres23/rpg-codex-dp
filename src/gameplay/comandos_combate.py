"""Contratos para a execução de ações de combate."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ResultadoAcao:
    """Informe se a ação foi aceita e se ela passa a vez.

    Uma ação aceita pode consumir o turno mesmo quando seu efeito falha.
    As mensagens seguem a ordem de exibição no terminal. A proteção, quando
    presente, vale para a resposta inimiga da rodada atual.
    """

    aceita: bool
    consome_turno: bool
    mensagens: tuple[str, ...] = ()
    protege_turno_inimigo: bool = False


class ComandoCombate(Protocol):
    """Contrato para comandos que recebem seus dados na construção."""

    def executar(self) -> ResultadoAcao:
        """Execute a ação e devolva seu resultado."""
        ...
