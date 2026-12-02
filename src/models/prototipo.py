"""Contrato e registro para o padrão criacional Prototype."""

from typing import Protocol, Self


class Prototipo(Protocol):
    def clonar(self) -> Self:
        """Cria e retorna uma cópia independente deste objeto."""
        ...


class RegistroPrototipos[T: Prototipo]:
    """Armazena protótipos por chave e sempre devolve clones independentes."""

    def __init__(self) -> None:
        self._prototipos: dict[str, T] = {}

    def registrar(self, chave: str, prototipo: T) -> None:
        self._prototipos[chave] = prototipo

    def clonar(self, chave: str) -> T:
        if chave not in self._prototipos:
            raise KeyError(f"Protótipo '{chave}' não encontrado no registro.")
        return self._prototipos[chave].clonar()

    def listar(self) -> list[str]:
        return list(self._prototipos.keys())

    def limpar(self) -> None:
        self._prototipos.clear()
