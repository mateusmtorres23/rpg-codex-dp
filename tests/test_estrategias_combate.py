import pytest

from gameplay.comandos_combate import AtaqueBasico, RecuperarMana
from gameplay.estrategias_combate import EstrategiaAgressiva, EstrategiaDefensiva
from models.inimigo import Inimigo
from models.personagem import Personagem


@pytest.fixture
def encontro():
    atributos = dict.fromkeys(
        ("força", "destreza", "inteligencia", "carisma", "constituicao"), 10
    )
    jogador = Personagem("Eco", "humano", "guerreiro", atributos, aplicar_bonus=False)
    return jogador, Inimigo("Gárgula", 12, 30, 10, [])


def test_perfis_escolhem_acoes_distintas_no_mesmo_estado(encontro):
    jogador, inimigo = encontro
    inimigo.vida_atual = 10
    inimigo.status["mana"] = 15
    vida_jogador = jogador.vida_atual

    ataque = EstrategiaAgressiva().escolher(inimigo, jogador, False)
    recuperar = EstrategiaDefensiva().escolher(inimigo, jogador, False)

    assert isinstance(ataque, AtaqueBasico)
    assert isinstance(recuperar, RecuperarMana)
    assert inimigo.status["mana"] == 15
    assert jogador.vida_atual == vida_jogador

    resultado = recuperar.executar()

    assert resultado.aceita and resultado.consome_turno
    assert inimigo.status["mana"] == 25
    assert jogador.vida_atual == vida_jogador


@pytest.mark.parametrize(
    ("vida", "mana", "comando_esperado"),
    [
        (30, 4, RecuperarMana),
        (30, 5, AtaqueBasico),
        (10, 20, AtaqueBasico),
        (11, 19, AtaqueBasico),
    ],
)
def test_estrategia_defensiva_respeita_os_limites(encontro, vida, mana, comando_esperado):
    jogador, inimigo = encontro
    inimigo.vida_atual = vida
    inimigo.status["mana"] = mana

    comando = EstrategiaDefensiva().escolher(inimigo, jogador, False)

    assert isinstance(comando, comando_esperado)


def test_recuperar_mana_respeita_o_teto(encontro):
    _, inimigo = encontro
    inimigo.status["mana"] = 99

    RecuperarMana(inimigo).executar()

    assert inimigo.status["mana"] == 100


@pytest.mark.parametrize("estrategia", [EstrategiaAgressiva(), EstrategiaDefensiva()])
def test_ataque_basico_da_ia_respeita_esquiva_do_jogador(encontro, estrategia):
    jogador, inimigo = encontro
    vida_jogador = jogador.vida_atual

    comando = estrategia.escolher(inimigo, jogador, True)
    resultado = comando.executar()

    assert isinstance(comando, AtaqueBasico)
    assert resultado.aceita and resultado.consome_turno
    assert jogador.vida_atual == vida_jogador
    assert inimigo.status["mana"] == 95
