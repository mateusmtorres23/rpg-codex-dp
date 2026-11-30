"""Gerencia pilhas de itens sem depender dos menus do inventário."""

from models.item import Item
from models.personagem import Personagem


def encontrar_pilha(personagem: Personagem, item_base: Item) -> Item | None:
    for item in personagem.inventario:
        if item is item_base or item.nome == item_base.nome:
            return item
    return None


def criar_pilha(item_base: Item, quantidade: int) -> Item:
    return Item(
        nome=item_base.nome,
        efeitos=[efeito.copy() for efeito in item_base.efeitos],
        descricao=item_base.descricao,
        qtd=quantidade,
        categoria=item_base.categoria,
    )


def adicionar_ou_incrementar_item(
    personagem: Personagem,
    item_base: Item,
    quantidade: int,
) -> None:
    existente = encontrar_pilha(personagem, item_base)
    if existente is not None:
        existente.qtd += quantidade
        return

    personagem.inventario.append(criar_pilha(item_base, quantidade))


def definir_quantidade_item(
    personagem: Personagem, item_base: Item, quantidade: int
) -> None:
    """Repõe uma pilha ausente ou ajusta a quantidade da pilha existente."""
    existente = encontrar_pilha(personagem, item_base)
    if existente is None:
        personagem.inventario.append(criar_pilha(item_base, quantidade))
    else:
        existente.qtd = quantidade
