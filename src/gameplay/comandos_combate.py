"""Contratos para a execução de ações de combate."""

from dataclasses import dataclass
from random import randint
from typing import Protocol

from models.inimigo import Inimigo
from models.item import Item
from models.pericias import normalizar_pericia
from models.personagem import Personagem


@dataclass(frozen=True)
class ResultadoAcao:
    """Informe se a ação foi aceita e se ela passa a vez.

    Uma ação aceita pode consumir o turno mesmo quando seu efeito falha.
    As mensagens seguem a ordem de exibição no terminal. A proteção, quando
    presente, vale para a resposta inimiga da rodada atual.
    """

    aceita: bool
    consome_turno: bool
    mensagens: tuple[str, ...] = ()
    protege_turno_inimigo: bool = False


class ComandoCombate(Protocol):
    """Contrato para comandos que recebem seus dados na construção."""

    def executar(self) -> ResultadoAcao:
        """Execute a ação e devolva seu resultado."""
        ...


@dataclass
class AtaqueBasico:
    """Executa o ataque comum do jogador ou do inimigo por 5 de mana."""

    atacante: Personagem | Inimigo
    defensor: Personagem | Inimigo
    pericia_principal: str
    alvo_protegido: bool = False

    def executar(self) -> ResultadoAcao:
        return executar_ataque(
            self.atacante, self.defensor, self.pericia_principal,
            custo_mana=5, alvo_protegido=self.alvo_protegido,
        )


@dataclass(frozen=True)
class RecuperarMana:
    inimigo: Inimigo

    def executar(self) -> ResultadoAcao:
        antes = self.inimigo.status["mana"]
        recuperada = max(0, min(10, 100 - antes))
        self.inimigo.status["mana"] = antes + recuperada
        return ResultadoAcao(
            aceita=True,
            consome_turno=True,
            mensagens=(f"{self.inimigo.nome} recuperou {recuperada} de mana.",),
        )


@dataclass
class AtaqueEspecial:
    atacante: Personagem | Inimigo
    defensor: Personagem | Inimigo
    pericia_principal: str
    pericia_secundaria: str

    def executar(self) -> ResultadoAcao:
        return executar_ataque(
            self.atacante, self.defensor, self.pericia_principal,
            custo_mana=10,
            bonus_extra=self.pericia_secundaria in self.defensor.fraquezas,
            pericia_secundaria=self.pericia_secundaria,
        )


@dataclass
class Esquiva:
    personagem: Personagem
    mana_max: int

    def executar(self) -> ResultadoAcao:
        acrobacia = self.personagem.pericias.get("acrobacia", 0)
        dado = randint(1, 20)
        total = dado + acrobacia
        tentativa = (
            f"🤸 {self.personagem.nick} tenta se esquivar! "
            f"Rolagem: {dado} + Acrobacia: ({acrobacia}) = {total}"
        )
        if total < 15:
            return ResultadoAcao(
                aceita=True,
                consome_turno=True,
                mensagens=(tentativa, "❌ Esquiva falhou! Você não recuperou mana."),
            )

        mana_anterior = self.personagem.status["mana"]
        mana_recuperada = max(0, min(5, self.mana_max - mana_anterior))
        self.personagem.status["mana"] += mana_recuperada
        return ResultadoAcao(
            aceita=True,
            consome_turno=True,
            mensagens=(
                tentativa,
                f"✅ Esquiva bem-sucedida! Você recuperou {mana_recuperada} de mana.",
            ),
            protege_turno_inimigo=True,
        )


@dataclass
class UsarItem:
    """Aplica os efeitos de uma unidade e encerra a vez quando aceita."""

    personagem: Personagem
    item: Item
    mana_max: int

    def executar(self) -> ResultadoAcao:
        personagem = self.personagem
        item = self.item
        if (
            item not in personagem.inventario
            or item.qtd <= 0
            or item.categoria.casefold() != "utilizaveis"
            or not item.efeitos
            or any(
                len(efeito) != 2
                or not isinstance(efeito[0], str)
                or not isinstance(efeito[1], int)
                or efeito[0] == "analise"
                or (efeito[0] != "vida_atual" and efeito[0] not in personagem.status)
                for efeito in item.efeitos
            )
        ):
            return ResultadoAcao(False, False, ("Este item não pode ser usado em combate.",))

        for atributo, modificador in item.efeitos:
            if atributo == "vida_atual":
                personagem.vida_atual = min(personagem.status["hp"], personagem.vida_atual + modificador)
            elif atributo == "mana":
                personagem.status["mana"] = min(self.mana_max, personagem.status["mana"] + modificador)
            else:
                personagem.status[atributo] += modificador

        item.qtd -= 1
        if item.qtd == 0:
            personagem.inventario.remove(item)

        return ResultadoAcao(True, True, (f"{personagem.nick} usou {item.nome}.", item.descricao))


def get_nome(personagem: Personagem | Inimigo) -> str:
    if isinstance(personagem, Personagem):
        return personagem.nick
    return personagem.nome


def rolar_dado() -> tuple[int, bool]:
    dado = randint(1, 6)
    condicao = randint(1, 6)
    critico = condicao == dado
    return dado, critico


# === DANO E AÇÕES ===

def calc_dano(
    personagem: Personagem | Inimigo,
    pericia_principal: str,
    bonus_extra: bool = False,
    pericia_secundaria: str | None = None,
    *,
    mensagens: list[str],
) -> int:
    multiplicador = equip(personagem, pericia_principal, mensagens)
    base = int(
        personagem.pericias.get(pericia_principal, 0)
        * 2
        * multiplicador
    )
    dado, critico = rolar_dado()
    dano_base = base - ((base // (dado + 1)) + 2)
    dano = dano_base if dano_base > 0 else 1

    if bonus_extra:
        dano += personagem.pericias.get(pericia_secundaria, 0)

    if critico:
        dano += dano_base // 2
        mensagens.append(
            f"🎲 {personagem.nick} rola 1d6: {dado}; dano = {dano} "
            "🎉 QUE SORTE, DEU CRÍTICO!"
        )
    else:
        mensagens.append(f"🎲 {personagem.nick} rola 1d6: {dado}; dano = {dano}")

    return dano


def executar_ataque(
    atacante: Personagem | Inimigo,
    defensor: Personagem | Inimigo,
    pericia_principal: str,
    custo_mana: int,
    bonus_extra: bool = False,
    pericia_secundaria: str | None = None,
    *,
    alvo_protegido: bool = False,
) -> ResultadoAcao:
    """Aplique o custo e o dano e devolva as mensagens em ordem de exibição."""
    if atacante.status["mana"] < custo_mana:
        return ResultadoAcao(
            aceita=False,
            consome_turno=False,
            mensagens=("⚠️ Mana insuficiente! Tente outra ação.",),
        )

    mensagens: list[str] = []
    atacante.status["mana"] -= custo_mana

    if alvo_protegido:
        return ResultadoAcao(
            aceita=True,
            consome_turno=True,
            mensagens=(f"🛡️ {get_nome(defensor)} esquivou do ataque e não recebeu dano!",),
        )

    if pericia_secundaria:
        mensagens.append(
            f"⚔️ {atacante.nick} usou a perícia "
            f"{pericia_secundaria} no ataque especial!"
        )

        if bonus_extra:
            mensagens.append(
                f"🎯 A perícia escolhida ({pericia_secundaria}) "
                f"é eficaz contra {get_nome(defensor)}!"
            )
        else:
            mensagens.append(
                f"💨 A perícia escolhida ({pericia_secundaria}) "
                "não teve efeito"
            )

    dano = calc_dano(
        atacante,
        pericia_principal,
        bonus_extra,
        pericia_secundaria,
        mensagens=mensagens,
    )

    if isinstance(atacante, Inimigo):
        dano -= defensor.pericias.get("resistencia", 0) // 4

        if dano < 1:
            dano = 1

        mensagens.append(f"🛡️ Dano reduzido pela sua resistencia para {dano}!")

    defensor.vida_atual -= dano
    if defensor.vida_atual < 0:
        defensor.vida_atual = 0

    tipo_de_ataque = (
        "ataque especial" if pericia_secundaria else "ataque"
    )

    mensagens.append(
        f"\n⚔️  {get_nome(atacante)} fez um {tipo_de_ataque} "
        f"em {get_nome(defensor)}! causando {dano} de dano!"
    )
    mensagens.append(
        f"❤️  {get_nome(defensor)} agora tem "
        f"{defensor.vida_atual} HP."
    )
    return ResultadoAcao(aceita=True, consome_turno=True, mensagens=tuple(mensagens))


def equip(
    personagem: Personagem | Inimigo,
    pericia_principal: str,
    mensagens: list[str],
) -> float:
    if isinstance(personagem, Inimigo):
        return 1

    arma = personagem.equipamento.get("Mãos")

    if arma is None:
        if pericia_principal == "mano a mano":
            mensagens.append(
                "❌Você não tinha uma arma adequada pra esse tipo de "
                "ataque equipada e teve que dar um soco, dano reduzido"
            )
        if pericia_principal == "mira":
            mensagens.append(
                "❌Você não tinha uma arma adequada pra esse tipo de "
                "ataque equipada ent pegou uma pedra no chão e jogou, "
                "dano reduzido"
            )
        return 0.5

    if any(
        len(efeito) == 2 and isinstance(efeito[0], str)
        and normalizar_pericia(efeito[0]) == pericia_principal
        for efeito in arma.efeitos
    ):
        return 1

    return 0.5
