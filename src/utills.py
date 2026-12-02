
import hashlib
import json
import os
import subprocess
import sys
import time
from contextlib import nullcontext
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from prompt_toolkit.application import get_app_session
from prompt_toolkit.key_binding import KeyPress
from prompt_toolkit.keys import Keys

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

delay_digitar = 0.01


def limpar_tela() -> None:
    comando = "cls" if os.name == "nt" else "clear"
    subprocess.run(comando, shell=True, check=False)


def _caminho_arquivo(nome: str) -> Path:
    return DATA_DIR / f"{nome}.json"


def salvar_infos(nome: str, dados: object) -> None:
    arquivo = _caminho_arquivo(nome)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    destino = NamedTemporaryFile(mode="w", encoding="utf-8", dir=arquivo.parent, delete=False)
    temporario = Path(destino.name)
    try:
        with destino:
            json.dump(dados, destino, ensure_ascii=False, indent=4)
        temporario.replace(arquivo)
    finally:
        temporario.unlink(missing_ok=True)


def load_infos(nome: str) -> Any | None:
    arquivo = _caminho_arquivo(nome)

    if not arquivo.is_file():
        return None

    try:
        with arquivo.open("r", encoding="utf-8") as origem:
            return json.load(origem)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Erro ao carregar {arquivo.name}: {exc}")
        return None


def cripto(texto: str) -> str:
    return hashlib.md5(texto.encode()).hexdigest()


def _pressionou_enter(teclas: list[KeyPress]) -> bool:
    if any(tecla.key == Keys.ControlC for tecla in teclas):
        raise KeyboardInterrupt
    return any(tecla.key in (Keys.Enter, Keys.ControlJ) for tecla in teclas)


def digitar(texto: str, *, pulavel: bool = False) -> None:
    """Exibe o texto gradualmente e, se habilitado, permite completá-lo com Enter."""
    entrada = None
    if pulavel and texto and delay_digitar > 0 and sys.stdin.isatty() and sys.stdout.isatty():
        entrada = get_app_session().input

    with entrada.raw_mode() if entrada is not None else nullcontext():
        for indice, caractere in enumerate(texto):
            if entrada is not None and _pressionou_enter(entrada.read_keys()):
                sys.stdout.write(texto[indice:])
                break

            sys.stdout.write(caractere)
            sys.stdout.flush()
            time.sleep(delay_digitar)

        if entrada is not None:
            while teclas_pendentes := entrada.read_keys():
                _pressionou_enter(teclas_pendentes)
            _pressionou_enter(entrada.flush_keys())

    print()


def tempo_digitar(novo_delay: float) -> None:
    global delay_digitar
    delay_digitar = novo_delay
