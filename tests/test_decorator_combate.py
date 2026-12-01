import pytest

import utills
from gameplay.comandos_combate import equip
from gameplay.inventario import desequipando, equipando
from models.inimigo import Inimigo
from models.item import Item
from models.personagem import Personagem
from persistencia import carregar_personagens, salvar_personagens


def criar_jogador():
    atributos = dict.fromkeys(
        ("força", "destreza", "inteligencia", "carisma", "constituicao"), 10
    )
    return Personagem("Eco", "humano", "guerreiro", atributos, xp=100, aplicar_bonus=False)


@pytest.fixture
def arco():
    return Item("Arco Simples", [["mira", 1]], "", 1, "Mãos")


def test_bonus_do_arco_permanece_apos_evoluir(arco):
    jogador = criar_jogador()
    assert jogador.pericias["mira"] == 10

    equipando(jogador, arco, "Mãos")
    assert jogador.pericias["mira"] == 11

    assert jogador.evoluir_nivel({"carisma": 5})
    assert jogador.pericias["mira"] == 11

    desequipando(jogador, arco, "Mãos")
    assert jogador.pericias["mira"] == 10


def test_equipamento_pertence_a_cada_personagem(arco):
    primeiro = criar_jogador()
    segundo = criar_jogador()

    equipando(primeiro, arco, "Mãos")

    assert primeiro.equipamento == {"Mãos": arco}
    assert segundo.equipamento == {}
    assert segundo.pericias["mira"] == 10


def test_bonus_reconhece_alias_de_pericia_e_ignora_efeito_desconhecido():
    jogador = criar_jogador()
    botas = Item("Botas", [["resistência", 2], ["efeito narrativo", 9]], "", 1, "Pés")

    equipando(jogador, botas, "Pés")

    assert jogador.pericias["resistencia"] == 12
    assert "efeito narrativo" not in jogador.pericias


def test_salvar_e_recarregar_arco_aplica_bonus_uma_vez(monkeypatch, tmp_path, arco):
    monkeypatch.setattr(utills, "DATA_DIR", tmp_path)
    jogador = criar_jogador()
    jogador.inventario.append(arco)
    equipando(jogador, arco, "Mãos")

    salvar_personagens([jogador])
    carregado, = carregar_personagens()

    arco_carregado = carregado.equipamento["Mãos"]
    assert isinstance(arco_carregado, Item)
    assert arco_carregado.nome == "Arco Simples"
    assert carregado.pericias["mira"] == 11
    desequipando(carregado, arco_carregado, "Mãos")
    assert carregado.pericias["mira"] == 10


@pytest.mark.parametrize("formato", ["sem_campo", "maos_vazias", "itens_aninhados"])
def test_carrega_equipamento_legado(monkeypatch, tmp_path, formato):
    monkeypatch.setattr(utills, "DATA_DIR", tmp_path)
    salvar_personagens([criar_jogador()])
    registros = utills.load_infos("personagem")
    registro = registros[0]
    registro["pericias"]["mira"] = 8
    if formato == "sem_campo":
        del registro["equipamento"]
    elif formato == "maos_vazias":
        registro["equipamento"] = {"maos": None}
    else:
        arco = {
            "nome": "Arco Simples", "efeitos": [["mira", 1]],
            "descricao": "", "qtd": 1, "categoria": "Mãos",
        }
        registro["equipamento"] = {"itens": {"Mãos": {"item": arco, "equipado": True}}}
    utills.salvar_infos("personagem", registros)

    carregado, = carregar_personagens()

    if formato == "itens_aninhados":
        assert carregado.equipamento["Mãos"].nome == "Arco Simples"
        assert carregado.pericias["mira"] == 11
    else:
        assert carregado.equipamento == {}
        assert carregado.pericias["mira"] == 8


@pytest.mark.parametrize(
    ("equipar_arco", "pericia", "multiplicador"),
    [(True, "mira", 1), (True, "mano a mano", 0.5), (False, "mira", 0.5)],
)
def test_multiplicador_usa_a_arma_do_jogador(arco, equipar_arco, pericia, multiplicador):
    jogador = criar_jogador()
    if equipar_arco:
        equipando(jogador, arco, "Mãos")

    assert equip(jogador, pericia, []) == multiplicador


def test_inimigo_nao_precisa_de_arma():
    inimigo = Inimigo("Gárgula", 12, 30, 10, [])

    assert equip(inimigo, "mano a mano", []) == 1
