from dataclasses import dataclass


@dataclass(eq=False)
class Item:
    nome: str
    efeitos: list[list[str | int]]
    descricao: str
    qtd: int
    categoria: str

    def clonar(self, *, qtd: int | None = None) -> "Item":
        """Retorna uma cópia independente do item (padrão Prototype)."""
        return Item(
            nome=self.nome,
            efeitos=[efeito.copy() for efeito in self.efeitos],
            descricao=self.descricao,
            qtd=self.qtd if qtd is None else qtd,
            categoria=self.categoria,
        )
