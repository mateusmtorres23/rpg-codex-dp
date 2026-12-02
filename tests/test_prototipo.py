import pytest

import catalogos
from gameplay.pilhas import criar_pilha
from models.inimigo import Inimigo
from models.item import Item
from models.personagem import Personagem
from models.prototipo import RegistroPrototipos
from story import narrativa


def _criar_personagem() -> Personagem:
    atributos = dict.fromkeys(
        ("força", "destreza", "inteligencia", "carisma", "constituicao"), 10
    )
    return Personagem("Eco", "humano", "guerreiro", atributos, aplicar_bonus=False)


def test_item_clonar_cria_copia_independente():
    original = Item("Poção de Cura", [["vida_atual", 50]], "Cura 50 HP", 5, "Utilizaveis")

    clone = original.clonar(qtd=2)
    clone.efeitos[0][1] = 999
    clone.qtd = 1

    assert clone is not original
    assert original.qtd == 5
    assert original.efeitos == [["vida_atual", 50]]
    assert clone.efeitos == [["vida_atual", 999]]


def test_inimigo_clonar_reinicia_estado_e_isola_fraquezas():
    original = Inimigo("Gárgula de Dados", 12, 40, 50, ["mira"])
    original.vida_atual = 5
    original.status["mana"] = 10

    clone = original.clonar()
    clone.fraquezas.append("blefar")
    clone.vida_atual = 0

    assert clone is not original
    assert original.vida_atual == 5
    assert original.fraquezas == ["mira"]
    assert clone.vida == 40
    assert clone.status["mana"] == 100


def test_registro_prototipos_clona_e_valida_chave():
    registro: RegistroPrototipos[Inimigo] = RegistroPrototipos()
    base = Inimigo("Anomalian", 15, 60, 100, ["diplomacia"])
    registro.registrar(base.nome, base)

    primeiro = registro.clonar("Anomalian")
    segundo = registro.clonar("Anomalian")

    assert primeiro is not base
    assert segundo is not base
    assert primeiro is not segundo
    assert registro.listar() == ["Anomalian"]

    with pytest.raises(KeyError, match="Desconhecido"):
        registro.clonar("Desconhecido")


def test_catalogos_registram_e_clonam_itens_e_inimigos():
    catalogos.carregar_catalogos()

    pocao_base = catalogos.lista_itens[0]
    pocao_por_indice = catalogos.clonar_item(0, qtd=3)
    pocao_por_nome = catalogos.clonar_item(pocao_base.nome, qtd=2)

    assert pocao_por_indice is not pocao_base
    assert pocao_por_nome is not pocao_base
    assert pocao_por_indice.qtd == 3
    assert pocao_por_nome.qtd == 2

    inimigo_base = catalogos.lista_inimigos[0]
    inimigo_por_indice = catalogos.clonar_inimigo(0)
    inimigo_por_nome = catalogos.clonar_inimigo(inimigo_base.nome)

    assert inimigo_por_indice is not inimigo_base
    assert inimigo_por_nome is not inimigo_base
    assert inimigo_por_indice is not inimigo_por_nome


def test_criar_pilha_delega_ao_prototipo_do_item():
    base = Item("Poção de Mana", [["mana", 25]], "Recupera mana", 1, "Utilizaveis")

    pilha = criar_pilha(base, 4)
    pilha.qtd -= 1

    assert pilha is not base
    assert pilha.qtd == 3
    assert base.qtd == 1


def test_etapa_combate_clona_prototipo_de_inimigo_em_cada_luta(monkeypatch):
    personagem = _criar_personagem()
    prototipo_gargula = Inimigo("Gárgula de Dados", 10, 30, 50, ["mira"])
    alvos_recebidos: list[Inimigo] = []

    def combate_falso(jogador: Personagem, alvo: Inimigo, **_kwargs) -> Personagem:
        alvos_recebidos.append(alvo)
        alvo.vida_atual = 0
        alvo.status["mana"] = 0
        return jogador

    monkeypatch.setattr(narrativa, "combate", combate_falso)

    etapa = narrativa.Combate(inimigo=prototipo_gargula, ao_perder=narrativa.IrPara("introducao"))
    assert etapa.executar(personagem) is None
    assert etapa.executar(personagem) is None

    assert len(alvos_recebidos) == 2
    assert alvos_recebidos[0] is not prototipo_gargula
    assert alvos_recebidos[1] is not prototipo_gargula
    assert alvos_recebidos[0] is not alvos_recebidos[1]
    assert prototipo_gargula.vida_atual == 30
    assert prototipo_gargula.status["mana"] == 100
