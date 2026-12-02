from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from gameplay import combate
from gameplay.comandos_combate import ResultadoAcao
from gameplay.estrategias_combate import EstrategiaDefensiva
from models.inimigo import Inimigo
from models.personagem import Personagem
from story import jogo1, narrativa


@pytest.fixture
def encontro():
    atributos = dict.fromkeys(
        ("força", "destreza", "inteligencia", "carisma", "constituicao"), 10
    )
    personagem = Personagem("Eco", "humano", "guerreiro", atributos, aplicar_bonus=False)
    return personagem, Inimigo("Gárgula", 12, 100, 10, [])


@pytest.mark.parametrize("desfecho", ["vitoria", "derrota", "simultaneo"])
def test_combate_delega_rodadas_e_devolve_vencedor(monkeypatch, encontro, desfecho):
    personagem, inimigo = encontro
    eventos = []

    def selecionar_jogador(jogador, alvo, mana_max):
        assert (jogador, alvo, mana_max) == (personagem, inimigo, 100)
        eventos.append("jogador")

        def executar():
            if eventos.count("jogador") == 2:
                if desfecho in ("vitoria", "simultaneo"):
                    alvo.vida_atual = 0
                if desfecho == "simultaneo":
                    jogador.vida_atual = 0
            return ResultadoAcao(True, True)

        return SimpleNamespace(executar=executar)

    def selecionar_ia(atacante, jogador, protegido):
        assert (atacante, jogador, protegido) == (inimigo, personagem, False)
        eventos.append("ia")

        def executar():
            if desfecho == "derrota" and eventos.count("ia") == 2:
                jogador.vida_atual = 0
            return ResultadoAcao(True, True)

        return SimpleNamespace(executar=executar)

    evoluir = Mock()
    monkeypatch.setattr(combate, "_preparar_rodada", lambda *_: eventos.append("preparar"))
    monkeypatch.setattr(combate, "_selecionar_comando", selecionar_jogador)
    monkeypatch.setattr(combate, "_selecionar_comando_ia", selecionar_ia)
    for nome in ("_exibir_resultado", "digitar", "limpar_tela", "sleep"):
        monkeypatch.setattr(combate, nome, Mock())
    monkeypatch.setattr(combate, "processar_evolucao", evoluir)

    vencedor = combate.combate(personagem, inimigo)

    assert vencedor is {"vitoria": personagem, "derrota": inimigo, "simultaneo": None}[desfecho]
    esperados = ["preparar", "jogador", "ia", "preparar", "jogador"]
    if desfecho == "derrota":
        esperados.append("ia")
    assert eventos == esperados
    if desfecho == "vitoria":
        assert personagem.xp == inimigo.xp
        evoluir.assert_called_once_with(personagem)
    else:
        assert personagem.xp == 0
        evoluir.assert_not_called()


def test_combate_executa_a_estrategia_informada(monkeypatch, encontro):
    personagem, inimigo = encontro
    inimigo.status["mana"] = 15
    vida_jogador = personagem.vida_atual
    vidas_inimigo = iter((30, 0))

    def selecionar_jogador(jogador, alvo, mana_max):
        def executar():
            alvo.vida_atual = next(vidas_inimigo)
            return ResultadoAcao(True, True)

        return SimpleNamespace(executar=executar)

    monkeypatch.setattr(combate, "_selecionar_comando", selecionar_jogador)
    for nome in (
        "_preparar_rodada", "_exibir_resultado", "digitar", "limpar_tela",
        "processar_evolucao", "sleep",
    ):
        monkeypatch.setattr(combate, nome, Mock())

    vencedor = combate.combate(personagem, inimigo, estrategia_ia=EstrategiaDefensiva())

    assert vencedor is personagem
    assert inimigo.status["mana"] == 25
    assert personagem.vida_atual == vida_jogador


@pytest.mark.parametrize("vence", [True, False])
def test_primeiro_andar_usa_desfecho_do_combate(monkeypatch, encontro, vence):
    personagem, inimigo = encontro
    recompensa = Mock()
    lutar = Mock(return_value=personagem if vence else inimigo)
    monkeypatch.setattr(narrativa, "combate", lutar)
    for modulo, nome in (
        (jogo1, "_preparar_1_andar"),
        (jogo1, "limpar_tela"),
        (narrativa, "digitar"),
        (narrativa, "rich_print"),
    ):
        monkeypatch.setattr(modulo, nome, Mock())
    monkeypatch.setattr(
        narrativa.inquirer,
        "select",
        lambda *, choices, **_: SimpleNamespace(execute=lambda: choices[1]),
    )
    cena = jogo1.criar_cena_1_andar(inimigo, narrativa.Acao(recompensa))

    destino = cena.executar(personagem)

    assert destino == ("pos_1_andar" if vence else "introducao")
    assert lutar.call_count == (3 if vence else 1)
    assert all(not chamada.kwargs for chamada in lutar.call_args_list[:2])
    if vence:
        estrategia = lutar.call_args_list[2].kwargs["estrategia_ia"]
        inimigo.vida_atual = 30
        inimigo.status["mana"] = 15
        resposta = estrategia.escolher(inimigo, personagem, False)
        resultado = resposta.executar()
        assert resultado.consome_turno
        assert inimigo.status["mana"] == 25
        recompensa.assert_called_once_with(personagem)
    else:
        recompensa.assert_not_called()
