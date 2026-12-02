import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import gameplay.combate as combate
import interface
import utills
from catalogos import carregar_catalogos
from gameplay.inventario import equipando
from models.personagem import Personagem
from models.usuario import Usuario
from persistencia import salvar_personagens, salvar_usuarios
from story import jogo1, narrativa
from ui import ficha


def criar_ficha(nick):
    atributos = dict.fromkeys(("força", "destreza", "inteligencia", "carisma", "constituicao"), 6)
    return Personagem(nick, "humano", "guerreiro", atributos)


def test_salva_checkpoints_e_reabre_apos_kairon(monkeypatch, tmp_path):
    carregar_catalogos()
    monkeypatch.setattr(utills, "DATA_DIR", tmp_path)
    for nome in ("usuarios", "personagens", "personagens_usuario"):
        monkeypatch.setattr(interface, nome, [])
    monkeypatch.setattr(interface, "usuario_logado", None)
    monkeypatch.setattr(interface, "personagem_escolhido", None)
    monkeypatch.setattr(interface, "solicitar_login", lambda _: ("jogador", "senha"))
    monkeypatch.setattr(interface, "criar_personagem", lambda _: criar_ficha("Eco"))
    monkeypatch.setattr("builtins.input", lambda *_: "")

    lutas = []

    def vencer(_mediador, personagem, inimigo, _mana_max):
        lutas.append(inimigo.nome)
        return personagem

    for modulo, nome in (
        (combate, "digitar"),
        (combate, "limpar_tela"),
        (combate, "sleep"),
        (ficha, "digitar"),
        (ficha, "sleep"),
        (interface, "limpar_tela"),
        (jogo1, "limpar_tela"),
        (jogo1, "digitar"),
        (jogo1, "tempo_digitar"),
        (jogo1.time, "sleep"),
        (narrativa, "digitar"),
        (narrativa, "rich_print"),
    ):
        monkeypatch.setattr(modulo, nome, Mock())
    monkeypatch.setattr(combate.MediadorCombate, "executar", vencer)
    monkeypatch.setattr(ficha, "_distribuir_pontos", lambda *_args, **_kw: {"constituicao": 5})

    def equipar_item_inicial(personagem):
        equipando(personagem, personagem.inventario[-1], "Mãos")

    monkeypatch.setattr(jogo1.inventario, "interface_inv", equipar_item_inicial)

    def escolher(*opcoes):
        escolhas = iter(opcoes)

        def selecionar(*, choices, **_):
            def executar():
                prefixo = next(escolhas, None)
                if prefixo is None:
                    raise SystemExit
                return next(opcao for opcao in choices if opcao.startswith(prefixo))

            return SimpleNamespace(execute=executar)

        monkeypatch.setattr(interface.inquirer, "select", selecionar)

    outra_ficha = criar_ficha("Outra ficha")
    ficha_secundaria = criar_ficha("Ficha secundária")
    salvar_personagens([outra_ficha, ficha_secundaria])
    salvar_usuarios([
        Usuario("jogador", utills.cripto("senha"), [utills.cripto(ficha_secundaria.nick)]),
        Usuario("outra conta", utills.cripto("outra senha"), [utills.cripto(outra_ficha.nick)]),
    ])

    checkpoints = []

    def gravar(fichas):
        salvar_personagens(fichas)
        checkpoints.append(next(ficha.checkpoint for ficha in fichas if ficha.nick == "Eco"))

    monkeypatch.setattr(interface, "salvar_personagens", gravar)
    interface.load()
    escolher("Criar Ficha", "Jogar", "Eco", "🎒", "📖", "⚔️ Iniciar o Combate", "⚔️ Espada")
    with pytest.raises(SystemExit):
        interface.Interface.interface_login()

    *outras_gravadas, eco = utills.load_infos("personagem")
    assert outras_gravadas == [asdict(outra_ficha), asdict(ficha_secundaria)]
    assert eco["checkpoint"] == 1
    assert eco["nivel"] > 1
    assert eco["xp"] > 0
    assert eco["atributos"]["constituicao"] > 7
    assert eco["inventario"]
    assert eco["equipamento"]["Mãos"] in eco["inventario"]

    interface.load()
    escolher(
        "Jogar", "Eco", "⬆️ Avançar para o Andar 2", "⚔️ Enfrentar", "⬆️ Avançar",
        "🧩 Enfrentar", "O sopro invisível", "⚔️ Iniciar", "🏹 X-besta", "⚔️ Iniciar", "Finalizar",
    )
    assert interface.Interface.interface_login()
    assert checkpoints == [0, 1, 2, 3, 4, 5, 6]
    assert lutas == [inimigo.nome for inimigo in jogo1.lista_inimigos[:1]] * 3 + [
        inimigo.nome for inimigo in jogo1.lista_inimigos[1:4]
    ]

    *outras_gravadas, concluido = utills.load_infos("personagem")
    assert outras_gravadas == [asdict(outra_ficha), asdict(ficha_secundaria)]
    assert concluido["checkpoint"] == 6
    assert concluido["nivel"] == 9
    assert concluido["xp"] == 75
    assert concluido["andar_esfinge_completado"]
    assert concluido["equipamento"] == eco["equipamento"]
    assert concluido["inventario"] != eco["inventario"]

    processo = subprocess.run(
        [sys.executable, "-c", """
import json
import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import interface
import utills
from catalogos import carregar_catalogos

carregar_catalogos()
utills.DATA_DIR = Path(sys.argv[1])
interface.load()
opcoes = iter(("Jogar", "Eco", "Finalizar"))
interface.solicitar_login = lambda _: ("jogador", "senha")
interface.inquirer.select = lambda *, choices, **_: SimpleNamespace(execute=lambda: next(opcoes))
interface.Interface.interface_login()
print()
print(json.dumps(asdict(interface.personagens_usuario[-1])))
""", str(tmp_path)],
        cwd=Path(jogo1.__file__).resolve().parents[1],
        input="\n\n",
        capture_output=True,
        text=True,
        check=True,
        timeout=5,
    )
    mensagem, ficha_reaberta = processo.stdout.rstrip().rsplit("\n", maxsplit=1)
    assert "ATO 1 FINALIZADO" in mensagem
    assert json.loads(ficha_reaberta) == concluido
    assert utills.load_infos("personagem")[-1] == concluido


def test_interface_avisa_e_mantem_ficha_quando_save_falha(monkeypatch, capsys):
    personagem = criar_ficha("Eco")
    monkeypatch.setattr(interface, "personagens", [personagem])
    monkeypatch.setattr(interface, "personagens_usuario", [personagem])
    monkeypatch.setattr(interface, "personagem_escolhido", None)
    monkeypatch.setattr(interface, "limpar_tela", Mock())
    monkeypatch.setattr("builtins.input", lambda *_: "")
    monkeypatch.setattr(
        interface.inquirer, "select", lambda **_: SimpleNamespace(execute=lambda: "Eco")
    )
    falhar = Mock(side_effect=OSError("Disco cheio"))
    monkeypatch.setattr(interface, "salvar_personagens", falhar)

    def jogar(ficha, *, salvar_progresso):
        ficha.checkpoint = 1
        salvar_progresso(ficha)

    monkeypatch.setattr(jogo1, "iniciar_narrativa", jogar)
    interface.Interface.jogar()

    assert "Não foi possível salvar o progresso" in capsys.readouterr().out
    assert falhar.call_args.args[0][0].checkpoint == 1
    assert interface.personagens[0].checkpoint == 0
    assert interface.personagens_usuario[0].checkpoint == 0


def test_falha_ao_gravar_preserva_save_anterior(monkeypatch, tmp_path):
    monkeypatch.setattr(utills, "DATA_DIR", tmp_path)
    personagem = criar_ficha("Eco")
    salvar_personagens([personagem])
    anterior = utills.load_infos("personagem")
    personagem.checkpoint = 1

    def falhar_durante_escrita(dados, destino, **_):
        destino.write("[")
        raise OSError("Disco cheio")

    monkeypatch.setattr(utills.json, "dump", falhar_durante_escrita)
    with pytest.raises(OSError, match="Disco cheio"):
        salvar_personagens([personagem])

    assert utills.load_infos("personagem") == anterior
    assert list(tmp_path.iterdir()) == [tmp_path / "personagem.json"]
