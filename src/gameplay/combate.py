
from time import sleep

from InquirerPy import inquirer
from InquirerPy.base.control import Choice

from catalogos import lista_inimigos, lista_itens
from gameplay import inventario
from gameplay.comandos_combate import (
    AtaqueBasico,
    AtaqueEspecial,
    ComandoCombate,
    Esquiva,
    ResultadoAcao,
    UsarItem,
    get_nome,
)
from models.inimigo import Inimigo
from models.personagem import Personagem
from ui.ficha import processar_evolucao
from utills import digitar, limpar_tela, tempo_digitar

# === UTILITÁRIOS ===

tempo_digitar(0.02)


def _exibir_resultado(resultado: ResultadoAcao) -> None:
    for mensagem in resultado.mensagens:
        digitar(mensagem)

    if resultado.aceita:
        print()
        sleep(2)
    else:
        sleep(1.5)


# === PARTE VISUAL ===

def barra(life: Personagem | Inimigo) -> str:
    hp_max = life.status.get("hp", 1)

    if hp_max == 0:
        hp_max = 1

    preenchido = int((life.vida_atual / hp_max) * 10)
    vazio = 10 - preenchido
    return ("#" * preenchido) + ("-" * vazio)


def tabelas(personagem: Personagem, inimigo: Inimigo) -> None:
    def write(info: str, info1: object, info2: object) -> None:
        print(
            "|"
            + f"{info} : {info1}".center(33)
            + "|"
            + " " * 25
            + "|"
            + f"{info} : {info2}".center(33)
            + "|"
        )

    def write2(
        info: str,
        info1: str,
        info2: object,
        info3: object,
    ) -> None:
        print(
            "|"
            + f"{info} : {info2}".center(33)
            + "|"
            + " " * 25
            + "|"
            + f"{info1} : {info3}".center(33)
            + "|"
        )

    def show_life(
        primeiro: Personagem | Inimigo,
        segundo: Personagem | Inimigo,
    ) -> None:
        barra_a = barra(primeiro)
        barra_b = barra(segundo)
        print(
            "|"
            + f"Vida : {barra_a}  {primeiro.vida_atual}/{primeiro.status['hp']}".center(33)
            + "|"
            + " " * 25
            + "|"
            + f"Vida : {barra_b}  {segundo.vida_atual}/{segundo.status['hp']}".center(33)
            + "|"
        )

    print("-" * 35 + " " * 25 + "-" * 35)
    write("Nome", get_nome(personagem), get_nome(inimigo))
    show_life(personagem, inimigo)
    write2("Mana", "Poder", personagem.status["mana"], inimigo.dano)
    print("-" * 35 + " " * 25 + "-" * 35)


def _selecionar_item(personagem: Personagem, mana_max: int) -> UsarItem | None:
    if not personagem.inventario:
        print("Não há itens no seu inventário!")
        return None

    opcoes = [
        Choice(value=indice, name=f"{indice + 1}. {item.nome} (x{item.qtd})")
        for indice, item in enumerate(personagem.inventario)
    ]
    escolha = inquirer.select(
        message="Itens no inventário:",
        choices=[*opcoes, Choice(value=None, name="Sair")],
    ).execute()
    if escolha is None or not inquirer.confirm(message="Você deseja usar o item?").execute():
        return None

    return UsarItem(personagem, personagem.inventario[escolha], mana_max)


# === FUNÇÕES COMPLEMENTARES ===

def xp(personagem: Personagem, inimigo: Inimigo) -> None:
    xp_ganho = inimigo.xp
    personagem.xp += xp_ganho
    digitar(f"Você ganhou {xp_ganho} de xp")


def adv_IA(
    inimigo: Inimigo, jogador: Personagem, *, alvo_protegido: bool = False
) -> None:
    comando = AtaqueBasico(inimigo, jogador, "mano a mano", alvo_protegido=alvo_protegido)
    _exibir_resultado(comando.executar())


def _selecionar_comando(
    personagem: Personagem, inimigo: Inimigo, mana_max: int
) -> ComandoCombate | None:
    escolha = inquirer.select(
        message="Qual a sua próxima ação:",
        choices=["Ataque", "Ataque Especial", "Inventário", "Esquivar"],
    ).execute()

    if escolha == "Esquivar":
        return Esquiva(personagem, mana_max)
    if escolha == "Inventário":
        return _selecionar_item(personagem, mana_max)

    alcance = inquirer.select(
        message="Qual a sua próxima ação:",
        choices=["Corpo a Corpo", "Longo Alcance", "Voltar"],
    ).execute()
    if alcance == "Voltar":
        return None

    pericia_principal = {"Corpo a Corpo": "mano a mano", "Longo Alcance": "mira"}[alcance]
    if escolha == "Ataque":
        return AtaqueBasico(personagem, inimigo, pericia_principal)

    pericia = inquirer.select(
        message=(
            "Escolha qual perícia vc quer usar "
            "para melhorar o ataque:"
        ),
        choices=[
            "acrobacia",
            "blefar",
            "mira",
            "diplomacia",
            "furtividade",
            "percepção",
            "maos rapidas",
            "mano a mano",
            "resistencia",
            "Voltar",
        ],
    ).execute()

    if pericia == "Voltar":
        return None

    return AtaqueEspecial(personagem, inimigo, pericia_principal, pericia)


def loop_principal(
    personagem: Personagem,
    inimigo: Inimigo,
    mana_max: int,
) -> None:
    limpar_tela()
    tabelas(personagem, inimigo)
    print()

    while personagem.vida_atual > 0 and inimigo.vida_atual > 0:
        comando = _selecionar_comando(personagem, inimigo, mana_max)
        if comando is None:
            continue

        resultado = comando.executar()
        _exibir_resultado(resultado)
        if resultado.consome_turno:
            if personagem.vida_atual > 0 and inimigo.vida_atual > 0:
                adv_IA(inimigo, personagem, alvo_protegido=resultado.protege_turno_inimigo)
            return


# === FUNÇÃO DO COMBATE ===

def combate(
    personagem: Personagem,
    inimigo: Inimigo,
) -> Personagem | Inimigo | None:
    personagem.vida_atual = (
        personagem.vida_atual
        if personagem.vida_atual > 0
        else personagem.status.get("hp", 100)
    )

    personagem.status["mana"] = (
        personagem.status.get("mana", 100)
        if personagem.status.get("mana", None) is not None
        else 100
    )

    inimigo.vida_atual = inimigo.vida

    inimigo.status["mana"] = (
        inimigo.status.get("mana", 100)
        if inimigo.status.get("mana", None) is not None
        else 100
    )

    print(
        f"\n⚔️ Começando combate: "
        f"{get_nome(personagem)} VS {get_nome(inimigo)}!\n"
    )
    sleep(2)

    while personagem.vida_atual > 0 and inimigo.vida_atual > 0:
        loop_principal(personagem, inimigo, 100)

    if personagem.vida_atual > 0:
        digitar(f"\n🏆 {personagem.nick} venceu o combate!")
        xp(personagem, inimigo)
        processar_evolucao(personagem)
        sleep(3)
        limpar_tela()
        return personagem

    if inimigo.vida_atual > 0:
        digitar(f"\n💀 {personagem.nick} foi derrotado na torre...")
        sleep(3)
        limpar_tela()
        return inimigo

    return None


# === EXEMPLO DE EXECUÇÃO ===

if __name__ == "__main__":
    from catalogos import carregar_catalogos

    carregar_catalogos()

    pocao_cura = lista_itens[0]
    pocao_mana = lista_itens[1]

    pocao_cura.qtd = 2
    pocao_mana.qtd = 2

    p1 = Personagem(
        nick="Artemis",
        raca="humano",
        classe="guerreiro",
        atributos={
            "força": 6,
            "destreza": 6,
            "constituicao": 6,
            "carisma": 6,
            "inteligencia": 6,
        },
    )

    p1.atributos["força"] = 6
    p1.status["hp"] = 100
    p1.status["mana"] = 100
    p1.pericias["mano a mano"] = 20
    p1.pericias["mira"] = 8
    p1.pericias["acrobacia"] = 5
    p1.pericias["resistencia"] = 8
    p1.vida_atual = 100
    p1.xp = 99
    p1.xp_para_proximo_nivel = 100

    p1.inventario.append(pocao_cura)
    p1.inventario.append(pocao_mana)
    p1.inventario.append(lista_itens[5])
    p1.is_player = True

    inventario.equipando(p1, lista_itens[5], "Mãos")

    inimigo = lista_inimigos[0]

    vencedor = combate(p1, inimigo)
