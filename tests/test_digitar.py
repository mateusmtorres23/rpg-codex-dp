import sys
from asyncio import get_running_loop
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import Input
from prompt_toolkit.input.base import DummyInput
from prompt_toolkit.key_binding import KeyPress
from prompt_toolkit.keys import Keys
from prompt_toolkit.output import DummyOutput

import utills
from story.narrativa import Escolha, IrPara, Narracao, Sequencia


@pytest.fixture
def terminal(monkeypatch):
    stdin = SimpleNamespace(isatty=lambda: True)
    stdout = SimpleNamespace(
        isatty=lambda: True,
        write=lambda texto: sys.stdout.write(texto),
        flush=lambda: sys.stdout.flush(),
    )
    monkeypatch.setattr(utills, "sys", SimpleNamespace(stdin=stdin, stdout=stdout))
    monkeypatch.setattr(utills, "delay_digitar", 0.01)

    entrada = MagicMock(spec=Input)
    entrada.read_keys.return_value = []
    entrada.flush_keys.return_value = []
    sessao = Mock(return_value=SimpleNamespace(input=entrada))
    esperar = Mock()
    monkeypatch.setattr(utills, "get_app_session", sessao)
    monkeypatch.setattr(utills, "time", SimpleNamespace(sleep=esperar))
    return entrada, sessao, esperar


def test_enter_completa_texto_e_consome_repeticoes(terminal, capsys):
    entrada, _, esperar = terminal
    enter = KeyPress(Keys.Enter)
    entrada.read_keys.side_effect = [[], [enter], [enter, enter], []]

    utills.digitar("Diálogo", pulavel=True)

    assert capsys.readouterr().out == "Diálogo\n"
    esperar.assert_called_once_with(0.01)
    assert entrada.read_keys.call_count == 4
    entrada.flush_keys.assert_called_once()
    entrada.raw_mode.return_value.__exit__.assert_called_once_with(None, None, None)


def test_fim_da_animacao_consome_enter_pendente(terminal, capsys):
    entrada, _, esperar = terminal
    entrada.read_keys.side_effect = [[], [], [KeyPress(Keys.Enter)], []]

    utills.digitar("Oi", pulavel=True)

    assert capsys.readouterr().out == "Oi\n"
    assert esperar.call_count == 2
    assert entrada.read_keys.call_count == 4


def test_ctrl_c_restaura_o_terminal(terminal):
    entrada, _, _ = terminal
    entrada.read_keys.return_value = [KeyPress(Keys.ControlC)]

    with pytest.raises(KeyboardInterrupt):
        utills.digitar("Diálogo", pulavel=True)

    assert entrada.raw_mode.return_value.__exit__.call_args.args[0] is KeyboardInterrupt


@pytest.mark.parametrize(
    ("pulavel", "atraso", "entrada_interativa", "saida_interativa"),
    [
        (False, 0.01, True, True),
        (True, 0, True, True),
        (True, 0.01, False, True),
        (True, 0.01, True, False),
    ],
)
def test_digitar_sem_leitura_do_teclado(
    terminal, capsys, monkeypatch, pulavel, atraso, entrada_interativa, saida_interativa
):
    _, sessao, _ = terminal
    monkeypatch.setattr(utills, "delay_digitar", atraso)
    monkeypatch.setattr(utills.sys.stdin, "isatty", lambda: entrada_interativa)
    monkeypatch.setattr(utills.sys.stdout, "isatty", lambda: saida_interativa)

    utills.digitar("Oi", pulavel=pulavel)

    assert capsys.readouterr().out == "Oi\n"
    sessao.assert_not_called()


class EntradaDaCena(DummyInput):
    def __init__(self):
        self.teclas = []

    @property
    def closed(self):
        return False

    def read_keys(self):
        teclas, self.teclas = self.teclas, []
        return teclas

    def attach(self, input_ready_callback):
        def confirmar_segunda_opcao():
            self.teclas.extend([KeyPress(Keys.Down), KeyPress(Keys.Enter)])
            input_ready_callback()

        contexto = super().attach(input_ready_callback)
        get_running_loop().call_soon(confirmar_segunda_opcao)
        return contexto


@pytest.mark.parametrize("quantidade_enters", [0, 1, 3])
def test_dialogo_seguido_de_menu_aguarda_nova_confirmacao(
    terminal, monkeypatch, capsys, quantidade_enters
):
    entrada = EntradaDaCena()
    cena = Sequencia([
        Narracao("Olá, {nick}."),
        Escolha("Para onde ir?", {"Continuar": IrPara("andar"), "Voltar": IrPara("inicio")}),
    ])
    _, _, esperar = terminal

    def apertar_enter_durante_texto(_):
        entrada.teclas.extend([KeyPress(Keys.Enter)] * quantidade_enters)

    esperar.side_effect = apertar_enter_durante_texto
    with create_app_session(input=entrada, output=DummyOutput()) as sessao:
        monkeypatch.setattr(utills, "get_app_session", lambda: sessao)
        destino = cena.executar(SimpleNamespace(nick="Eco"))

    assert destino == "inicio"
    assert capsys.readouterr().out == "Olá, Eco.\n"
    assert esperar.call_count == (1 if quantidade_enters else len("Olá, Eco."))
