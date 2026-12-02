
import time
from collections.abc import Callable

from InquirerPy import inquirer
from rich import print

import gameplay.inventario as inventario
from catalogos import lista_inimigos, lista_itens
from gameplay.combate import combate
from gameplay.estrategias_combate import EstrategiaDefensiva
from gameplay.pilhas import adicionar_ou_incrementar_item, criar_pilha, encontrar_pilha
from models.inimigo import Inimigo
from models.item import Item
from models.personagem import Personagem
from story.narrativa import (
    Acao,
    Combate,
    Escolha,
    EtapaNarrativa,
    ExecutorNarrativa,
    IrPara,
    Narracao,
    Sequencia,
    Transicao,
)
from ui.ficha import mostrar_status
from utills import digitar, limpar_tela, tempo_digitar


def _conferir_status(personagem: Personagem) -> None:
    limpar_tela()
    mostrar_status(personagem)
    input("\nPressione ENTER para voltar...")


def _abrir_inventario(personagem: Personagem) -> None:
    limpar_tela()
    inventario.interface_inv(personagem)
    print()


def _garantir_item_inicial(
    personagem: Personagem,
    item_base: Item,
    quantidade: int | None = None,
) -> None:
    existente = encontrar_pilha(personagem, item_base)
    if existente is None:
        qtd_inicial = quantidade if quantidade is not None else item_base.qtd
        personagem.inventario.append(criar_pilha(item_base, qtd_inicial))
        return

    if quantidade is not None and existente.qtd < quantidade:
        existente.qtd = quantidade


def _preparar_introducao(personagem: Personagem) -> None:
    print()
    _garantir_item_inicial(personagem, lista_itens[0], quantidade=5)
    _garantir_item_inicial(personagem, lista_itens[1], quantidade=5)

    itens_por_raca = {
        "elfo": lista_itens[21],
        "humano": lista_itens[22],
        "draconiano": lista_itens[23],
    }
    item_inicial = itens_por_raca.get(personagem.raca)
    if item_inicial is not None:
        _garantir_item_inicial(personagem, item_inicial)


def _preparar_1_andar(personagem: Personagem) -> None:
    limpar_tela()
    if personagem.checkpoint >= 1:
        tempo_digitar(0)
    print()


def _preparar_pos_1_andar(personagem: Personagem) -> None:
    limpar_tela()
    if personagem.checkpoint >= 1:
        tempo_digitar(0)


def criar_cena_introducao() -> EtapaNarrativa:
    return Sequencia(
        [
            Acao(_preparar_introducao),
            Narracao(
                ' No silêncio absoluto de uma existência que não é mais carne nem alma, você desperta. Oque vê não é um mundo, mas um vasto espaço digital — uma planície infinita e vazia, onde o horizonte se dissolve em pixels azuis e violetas, iluminados por uma aurora elétrica que pulsa com o ritmo de um código ancestral. Acima, o céu é uma tela viva, uma tapeçaria de fragmentos de memória, dados e histórias esquecidas. O ar, ou o que resta dele, vibra comum zumbido constante, uma sinfonia mecânica e etérea, como o respirar sutil de uma inteligência que observa cada movimento. À distância, recortando o infinito, ergue-se o Labirinto de Etherion — uma torre monumental e impossivelmente alta, feita de açotranslúcido, luz pulsante e padrões de circuitos que se entrelaçam como raízes de umaárvore cibernética. Cada andar brilha com um espectro de cores e ecos de vozes perdidas,um convite e um aviso ao mesmo tempo. Uma mensagem fria e impessoal se materializa diante de você, uma sentença gravada notecido da realidade:\n'
            ),
            Narracao(
                "[bold purple][Sistema Etherion Iniciado.]\n"
                "[A única forma de liberdade é alcançar o último andar.]\n"
                "[Ao reabrir o jogo, você retoma do último checkpoint salvo.]\n"
                "[Boa sorte, {nick}.][/bold purple]\n",
                com_rich=True,
            ),
            Narracao(
                ' Você não é um ser físico, mas um Eco — uma consciência fragmentada, arrancada do mundo original pela Queda do Éter, um cataclismo que destruiu a linha entre a matéria e a energia, a vida e o código. Etherion é um santuário e uma prisão: aqui, a essência das raças ancestrais — humanos, elfos, draconianos — se fundiu e se perdeu, reciclada em uma tapeçaria digital onde magia e tecnologia são indistintas. Este não é um mundo de certezas, mas de possibilidades codificadas. Cada passo é um teste, cada sombra uma lembrança, cada inimigo um fragmento do passado e um desafio do presente. À sua frente, o Labirinto se estende como um abismo infinito, pulsando com segredos e armadilhas, guardando a verdade que pode libertá-lo — ou destruí-lo.'
            ),
            Escolha(
                mensagem="O que deseja fazer?\n",
                opcoes={
                    "🔍 Conferir status do personagem": Acao(_conferir_status),
                    "📖 Avançar para o primeiro andar do Labirinto, iniciando sua ascensão rumo à liberdade.": Sequencia(
                        [
                            Acao(lambda _: limpar_tela()),
                            IrPara("andar_1"),
                        ]
                    ),
                    "🎒 Investigar Inventário": Acao(_abrir_inventario),
                },
            ),
        ]
    )


def criar_cena_1_andar(
    inimigo_gargula: Inimigo | None = None,
    etapa_recompensa: EtapaNarrativa | None = None,
) -> EtapaNarrativa:
    gargula = inimigo_gargula if inimigo_gargula is not None else lista_inimigos[0]
    recompensa = (
        etapa_recompensa
        if etapa_recompensa is not None
        else _criar_etapa_recompensa(1, lore_recompensa001)
    )
    retorno_inicio = IrPara("introducao")

    return Sequencia(
        [
            Acao(_preparar_1_andar),
            Narracao(
                'Você atravessa o portal que o leva do vazio da planície para dentro do Labirinto. A luz muda, tornando-se mais fria e metálica. O chão abaixo é um mosaico de placas metálicas e circuitos pulsantes, estendendo-se até onde a vista alcança. O ar é pesado com uma energia estática, e a sensação de estar sendo observado é constante. À distância, silhuetas se movem entre os pilares de luz — 3 Gárgulas de Dados, sentinelas programadas para detectar e eliminar intrusos. Suas asas de metal rangem, e seus olhos brilham com uma luz vermelha ameaçadora. Uma voz sintética, reconhecida do terminal, ecoa no ambiente:\n'
            ),
            Narracao(
                "[bold purple][Sistema: “{nick}, prepare-se. O primeiro teste começou.”][/bold purple]",
                com_rich=True,
            ),
            Escolha(
                mensagem="O que deseja fazer?\n",
                opcoes={
                    "🔍 Conferir status do personagem": Acao(_conferir_status),
                    "⚔️ Iniciar o Combate - Enfrentar as Gárgulas de Dados com as habilidades que possui, aprendendo a dominar o sistema de turnos e a usar sua força para progredir.": Sequencia(
                        [
                            Acao(lambda _: limpar_tela()),
                            Narracao("🦇Gargula 1 apareceu, enfrente!"),
                            Combate(inimigo=gargula, ao_perder=retorno_inicio),
                            Narracao("🦇Gargula 2 apareceu, enfrente!"),
                            Combate(inimigo=gargula, ao_perder=retorno_inicio),
                            Narracao("🦇Gargula 3 apareceu, enfrente!"),
                            Combate(
                                inimigo=gargula,
                                ao_perder=retorno_inicio,
                                estrategia_ia=EstrategiaDefensiva(),
                            ),
                            recompensa,
                            IrPara("pos_1_andar"),
                        ]
                    ),
                    "🎒 Investigar Inventário": Acao(_abrir_inventario),
                },
            ),
        ]
    )


def criar_cena_pos_1_andar() -> EtapaNarrativa:
    return Sequencia(
        [
            Acao(_preparar_pos_1_andar),
            Narracao(
                '\nCom o último golpe, a última Gárgula de Dados desmorona numa cascata de fragmentos de código, dissipando-se no ar frio do Labirinto. O silêncio retorna, pesado e cheio de expectativa. Sua ficha digital pulsa com uma luz verde, sinalizando o progresso — um novo degrau conquistado na escalada rumo ao último andar. Uma mensagem aparece diante de seus olhos:'
            ),
            Narracao(
                '[bold purple]\n[Sistema]: “Parabéns, {nick}. Andar 1 conquistado. '
                'Ao retomar a partida, você volta a este ponto.”[/bold purple]\n',
                com_rich=True,
            ),
            Narracao(
                'À frente, o caminho se abre para um corredor iluminado por fios de energia azul que serpenteiam pelas paredes metálicas. O ar vibra com uma tensão diferente — mais densa, como se algo mais antigo e complexo estivesse aguardando. Você dá um passo à frente, consciente de que cada andar é um passo mais perto da liberdade — ou do abismo.'
            ),
            Escolha(
                mensagem="O que deseja fazer?\n",
                opcoes={
                    "🔍 Conferir status do personagem": Acao(_conferir_status),
                    "⬆️ Avançar para o Andar 2": Sequencia(
                        [
                            Acao(lambda _: limpar_tela()),
                            IrPara("andar_2"),
                        ]
                    ),
                    "🎒 Investigar Inventário": Acao(_abrir_inventario),
                },
            ),
        ]
    )


_CENAS_DE_RETOMADA = {
    0: "introducao",
    1: "pos_1_andar",
    2: "pos_2_andar",
    3: "andar_3",
    4: "andar_4",
    5: "pos_4_andar",
    6: "fim_ato_1",
}


def _criar_etapa_checkpoint(
    numero: int, salvar_progresso: Callable[[Personagem], None] | None
) -> Acao:
    def registrar(personagem: Personagem) -> None:
        personagem.checkpoint = numero
        if salvar_progresso is not None:
            salvar_progresso(personagem)

    return Acao(registrar)


def _aguardar_recompensa(_: Personagem) -> None:
    digitar("\nPressione ENTER para prosseguir...")
    input("")


def _criar_etapa_recompensa(
    numero: int,
    recompensa: Callable[[Personagem], None],
    salvar_progresso: Callable[[Personagem], None] | None = None,
) -> Sequencia:
    return Sequencia([
        Acao(recompensa),
        _criar_etapa_checkpoint(numero, salvar_progresso),
        Acao(_aguardar_recompensa),
    ])


def criar_executor_ato1(
    salvar_progresso: Callable[[Personagem], None] | None = None,
) -> ExecutorNarrativa:
    recompensa_1 = _criar_etapa_recompensa(1, lore_recompensa001, salvar_progresso)
    recompensa_2 = _criar_etapa_recompensa(2, lore_recompensa002, salvar_progresso)
    recompensa_4 = _criar_etapa_recompensa(5, lore_recompensa003, salvar_progresso)
    recompensa_kairon = _criar_etapa_recompensa(6, lore_recompensa004, salvar_progresso)
    entrada_3 = _criar_etapa_checkpoint(3, salvar_progresso)
    entrada_4 = _criar_etapa_checkpoint(4, salvar_progresso)

    return ExecutorNarrativa(
        cenas={
            "introducao": criar_cena_introducao(),
            "andar_1": criar_cena_1_andar(etapa_recompensa=recompensa_1),
            "pos_1_andar": criar_cena_pos_1_andar(),
            "andar_2": Transicao(lore_2_andar),
            "recompensa_2": Sequencia([recompensa_2, IrPara("pos_2_andar")]),
            "pos_2_andar": Transicao(lore_pos_2andar),
            "entrada_3": Sequencia([entrada_3, IrPara("andar_3")]),
            "andar_3": Transicao(lore_3_andar),
            "entrada_4": Sequencia([entrada_4, IrPara("andar_4")]),
            "andar_4": Transicao(lore_4_andar),
            "recompensa_4": Sequencia([recompensa_4, IrPara("pos_4_andar")]),
            "pos_4_andar": Transicao(lore_pos_4andar),
            "andar_5": Transicao(lore_5_andar),
            "recompensa_kairon": Sequencia([recompensa_kairon, IrPara("fim_ato_1")]),
            "fim_ato_1": Acao(lore_F_andar),
        }
    )


def iniciar_narrativa(
    personagem: Personagem,
    cena_inicial: str | None = None,
    *,
    salvar_progresso: Callable[[Personagem], None] | None = None,
) -> None:
    if cena_inicial is None:
        checkpoint = min(max(personagem.checkpoint, 0), max(_CENAS_DE_RETOMADA))
        cena_inicial = _CENAS_DE_RETOMADA[checkpoint]
    criar_executor_ato1(salvar_progresso).executar(cena_inicial, personagem)


def lore_introducao(personagem):
    iniciar_narrativa(personagem, cena_inicial="introducao")


def lore_1_andar(personagem):
    iniciar_narrativa(personagem, cena_inicial="andar_1")
            

def lore_recompensa001(personagem):
    limpar_tela()
    item_escolhido001 = ''
    if personagem.checkpoint >= 1:
        tempo_digitar(0)
    adicionar_ou_incrementar_item(personagem, lista_itens[0], 1)
    adicionar_ou_incrementar_item(personagem, lista_itens[1], 1)
    personagem.inventario.append(lista_itens[24].clonar())

    if personagem.raca == 'elfo':
        while True:
            print()
            opcao = inquirer.select(
            message="Qual destes 3 itens você deseja levar consigo?\n",
            choices=[
                "🏹 Arco Simples: Um arco leve, resistente, símbolo do treinamento élfico. Não mágico e um pouco velho, mas usável. (+1 mira)",
                "🍃 Broche da Folha: broche simples que pode ajudar em interações sociais. (+1 diplomacia)",
                "🧤 Luvas Élficas surradas: leves e confortáveis, oferecem vantagem em tarefas delicadas. (+1 mãos rápidas)"
            ]
            ).execute()

            if opcao == "🏹 Arco Simples: Um arco leve, resistente, símbolo do treinamento élfico. Não mágico e um pouco velho, mas usável. (+1 mira)":
                personagem.inventario.append(lista_itens[2].clonar())
                item_escolhido001 = '🏹 Arco Simples'
                print()

            elif opcao == "🍃 Broche da Folha: broche simples que pode ajudar em interações sociais. (+1 diplomacia)":
                personagem.inventario.append(lista_itens[3].clonar())
                item_escolhido001 = '🍃 Broche da Folha'
                print()

            elif opcao == "🧤 Luvas Élficas surradas: leves e confortáveis, oferecem vantagem em tarefas delicadas. (+1 mãos rápidas)":
                personagem.inventario.append(lista_itens[4].clonar())
                item_escolhido001 = '🧤 Luvas Élficas surradas'
                print()
            break
    
    elif personagem.raca == 'humano':
        while True:
            print()
            opcao = inquirer.select(
            message="Qual destes 3 itens você deseja levar consigo?\n",
            choices=[
                "⚔️ Espada de combate simples: confiável e robusta, a clássica espada de aventureiro iniciante. (+1 mano a mano)",
                "🍀 Medalhão da Sorte: um amuleto simples que ajuda a encontrar respostas por pura sorte. (+1 percepção)",
                "🥾 Botas de Couro: melhora a armadura e a resistência a terrenos difíceis (lama, neve, areia) fora de combate. (+1 resistência)"
            ]
            ).execute()

            if opcao == "⚔️ Espada de combate simples: confiável e robusta, a clássica espada de aventureiro iniciante. (+1 mano a mano)":
                personagem.inventario.append(lista_itens[5].clonar())
                item_escolhido001 = '⚔️ Espada de combate simples'
                print()

            elif opcao == "🍀 Medalhão da Sorte: um amuleto simples que ajuda a encontrar respostas por pura sorte. (+1 percepção)":
                personagem.inventario.append(lista_itens[6].clonar())
                item_escolhido001 = '🍀 Medalhão da Sorte'
                print()

            elif opcao == "🥾 Botas de Couro: melhora a armadura e a resistência a terrenos difíceis (lama, neve, areia) fora de combate. (+1 resistência)":
                personagem.inventario.append(lista_itens[7].clonar())
                item_escolhido001 = '🥾 Botas de Couro'
                print()
            break

    elif personagem.raca == 'draconiano':
        while True:
            print()
            opcao = inquirer.select(
            message="Qual destes 3 itens você deseja levar consigo?\n",
            choices=[
                "🗡️ Adaga de Escamas: pequena adaga com símbolos dracônicos entalhados, item comum entre guerreiros draconianos inexperientes. (+1 mano a mano)",
                "🧿 Talismã do caçador: alimenta o instinto de caça dos draconianos, os deixando mais ágeis. (+1 acrobacia)",
                "🪨 Colar quebrado de Pedra Dracônica: pequeno pingente com uma pedra rachada da cor do dragão ancestral do personagem; Acalma o coração dos draconianos e os deixam mais sociáveis. (+1 diplomacia)"
            ]
            ).execute()

            if opcao == "🗡️ Adaga de Escamas: pequena adaga com símbolos dracônicos entalhados, item comum entre guerreiros draconianos inexperientes. (+1 mano a mano)":
                personagem.inventario.append(lista_itens[8].clonar())
                item_escolhido001 = '🗡️ Adaga de Escamas'
                print()

            elif opcao == "🧿 Talismã do caçador: alimenta o instinto de caça dos draconianos, os deixando mais ágeis. (+1 acrobacia)":
                personagem.inventario.append(lista_itens[9].clonar())
                item_escolhido001 = '🧿 Talismã do caçador'
                print()

            elif opcao == "🪨 Colar quebrado de Pedra Dracônica: pequeno pingente com uma pedra rachada da cor do dragão ancestral do personagem; Acalma o coração dos draconianos e os deixam mais sociáveis. (+1 diplomacia)":
                personagem.inventario.append(lista_itens[10].clonar())
                item_escolhido001 = '🪨 Colar quebrado de Pedra Dracônica'
                print()
            break

    
    print(f"[bold purple][Sistema] 🪙   RECOMPENSAS: \nXp: [225] \nPoção de cura [1]\nPoção de mana [1]\nItens: 📒 Grimorio de Etherion, {item_escolhido001}[/bold purple]")

def lore_pos_1andar(personagem):
    iniciar_narrativa(personagem, cena_inicial="pos_1_andar")
    
def lore_2_andar(personagem: Personagem) -> str | None:
    limpar_tela()
    if personagem.checkpoint >= 2:
        tempo_digitar(0)
    texto10 = ('\nAo cruzar o limiar do primeiro andar, a estrutura muda. A luz branca e fria cede espaço a um ambiente opaco, repleto de tons azul-escuros e verdes foscos. O chão agora parece instável — como vidro rachado — refletindo sua imagem distorcida a cada passo. Fragmentos de memória flutuam ao seu redor como pedaços de dados corrompidos: rostos sem nome, vozes sem origem, sentimentos desconectados. Este é o Mar de Fragmentos — um andar onde os resíduos de antigas consciências e dados quebrados se acumulam, gerando distorções no espaço e criando ameaças imprevisíveis. Você caminha entre os escombros flutuantes quando uma nova mensagem se sobrepõe à sua visão:')
    digitar(texto10, pulavel=True)

    texto11 = ('Do meio da névoa de dados, surge uma nova entidade: o Anomalian, um espectro digital formado por memórias colapsadas e linhas de código expostas. Seus braços se alongam como fios rompidos, os olhos brilham com um azul pulsante e irregular. Ele não ruge... ele chia, como um arquivo corrompido tentando se reproduzir. A criatura se aproxima. Sua presença distorce os arredores. O chão treme. Sua ficha emite um alerta:')
    digitar(texto11, pulavel=True)

    print('\n[bold purple][Sistema: “Este andar não testa sua força, mas sua estabilidade. Fragmentos instáveis detectados. Hostilidade: Alta.”]:[/bold purple]\n')

    texto11 = ('Do meio da névoa de dados, surge uma nova entidade: o Anomalian, um espectro digital formado por memórias colapsadas e linhas de código expostas. Seus braços se alongam como fios rompidos, os olhos brilham com um azul pulsante e irregular. Ele não ruge... ele chia, como um arquivo corrompido tentando se reproduzir. A criatura se aproxima. Sua presença distorce os arredores. O chão treme. Sua ficha emite um alerta:')
    digitar(texto11, pulavel=True)

    print('\n[bold purple][Alerta: Corrupção emocional detectada. Combate iniciado.]:[/bold purple]\n')

########### ATE AQUI TAMO CANDENCIADO
    while True:
        print()
        opcao = inquirer.select(
        message="O que deseja fazer?\n",
        choices=[
            "🔍 Conferir status do personagem",
            "⚔️ Enfrentar o Anomalian — Confrontar a distorção com foco e resistência, dominando o combate contra uma entidade instável.",
            "⚡ Tentar Estabilizar o ambiente — Usar parte da sua energia para reconfigurar o campo ao seu redor, reduzindo a agressividade do inimigo. [Pontos de diplomacia necessários: 12]",
            "🎒 Investigar Inventário"
        ]
        ).execute()
        if opcao == "🔍 Conferir status do personagem":
            limpar_tela()
            mostrar_status(personagem)
            input("\nPressione ENTER para voltar...")

        elif opcao == "⚔️ Enfrentar o Anomalian — Confrontar a distorção com foco e resistência, dominando o combate contra uma entidade instável.":
            limpar_tela()
            vencedor = combate(personagem, lista_inimigos[1])
            if vencedor == personagem:
                return "recompensa_2"
            return None


        elif opcao == "⚡ Tentar Estabilizar o ambiente — Usar parte da sua energia para reconfigurar o campo ao seu redor, reduzindo a agressividade do inimigo. [Pontos de diplomacia necessários: 12]" and personagem.pericias['diplomacia'] >= 12:
            #vantagem para o personagem
            print()

        elif opcao == "🎒 Investigar Inventário":
            limpar_tela()
            inventario.interface_inv(personagem)
            print()

def lore_recompensa002(personagem):
    limpar_tela()
    adicionar_ou_incrementar_item(personagem, lista_itens[0], 1)
    adicionar_ou_incrementar_item(personagem, lista_itens[1], 1)
    if personagem.checkpoint >= 1:
        tempo_digitar(0)

    print("[bold purple][Sistema] 🪙   RECOMPENSAS: \nXp: [150] \nPoção de cura [1]\nPoção de mana [1]")


def lore_pos_2andar(personagem: Personagem) -> str:
    limpar_tela()
    if personagem.checkpoint >= 2:
        tempo_digitar(0)
    texto13 = ('\nO corpo disforme do Anomalian se retorce uma última vez antes de desintegrar em uma explosão silenciosa de luz azulada e linhas quebradas. Os fragmentos de memória que flutuavam ao redor cessam seu giro caótico e, por um breve instante, o Mar de Fragmentos parece calmo. As distorções cessam. A corrupção regride. Você respira — ou simula respirar. A sensação de alívio é estranhamente real. Uma nova linha de código começa a se desenhar no chão à sua frente, como uma serpente de luz, guiando-o até um anel flutuante de dados, que pulsa lentamente.')
    digitar(texto13, pulavel=True)

    print('\n[bold purple][Sistema: Instabilidade contida.”] \n[Sistema: Setor de Memória Intermediária desbloqueado. Andar 3 liberado.][/bold purple]')

    while True:
        print()
        opcao = inquirer.select(
        message="O que deseja fazer?\n",
        choices=[
            "🔍 Conferir status do personagem",
            "⬆️ Avançar para o Andar 3",
            "🎒 Investigar Inventário"
        ]
        ).execute()
        if opcao == "🔍 Conferir status do personagem":
            limpar_tela()
            mostrar_status(personagem)
            input("\nPressione ENTER para voltar...")

        elif opcao == "⬆️ Avançar para o Andar 3":
            texto13 = ('\nConforme você atravessa o anel, tudo ao redor se desfaz como uma tela sendo reinicializada. Por instantes, existe apenas escuridão e um sussurro distante — a mesma voz misteriosa de antes, ainda fragmentada, mas um pouco mais clara:')
            digitar(texto13, pulavel=True)

            print('"[bold blue]...Eles nos dividem por camadas... mas somos inteiros... ainda somos inteiros..."[/bold blue]')

            texto15 = ('Você não tem tempo para responder.\nA escuridão dá lugar a uma nova paisagem: O Andar 3.')
            digitar(texto15, pulavel=True)
            time.sleep(1)
            return "entrada_3"

        elif opcao == "🎒 Investigar Inventário":
            limpar_tela()
            inventario.interface_inv(personagem)
            print()

def lore_3_andar(personagem: Personagem) -> str | None:
    limpar_tela()
    if personagem.checkpoint >= 3:
        tempo_digitar(0)
    
    texto16 = ('\nVocê atravessa o portal do Andar 3 e se encontra em uma cúpula colossal. As paredes circulares são revestidas por inúmeros cristais de dados, cada um pulsando com uma luz tênue em diferentes frequências, como batimentos digitais. O chão, liso e polido, reflete sua imagem como um espelho de mercúrio, distorcendo levemente a realidade. Não há sinal de inimigos, nem som que quebre o silêncio, exceto por um sutil zumbido de ruído branco. Contudo, uma sensação incômoda de que algo está fundamentalmente errado paira no ar. No centro da cúpula, uma estrutura imponente se ergue: uma esfinge negra, etérea e flutuante, sua forma absorvendo a pouca luz do ambiente.Uma mensagem espectral se materializa à sua frente: ')
    digitar(texto16, pulavel=True)

    print(f'\n[bold purple][Sistema] "Desafio de Integridade Perceptiva iniciado."\n[Sistema] Qualquer erro lógico nesta sala desencadeará uma reinicialização forçada do {personagem.nick}.]\n[Sistema] Recompensa única detectada [/bold purple]\n')

    texto17 = ('A voz da esfinge ecoa pela cúpula, grave e ressonante, parecendo vir de todos os lugares e de lugar nenhum ao mesmo tempo:')
    digitar(texto17, pulavel=True)

    print('[bold blue]"Viajante... Você sente a anomalia? O véu da realidade tremula aqui.\nPara avançar, seus olhos devem ver além do óbvio, sua mente deve discernir a desarmonia."[/bold blue]\n')

    texto18 = ('Ela se inclina ligeiramente, como se o observasse com atenção.')
    digitar(texto18, pulavel=True)

    print('[bold blue]"Um único erro.\nUma falha em perceber o que se esconde à plena vista... e esta existência será reescrita.\nMas para aquele que enxerga a verdade, uma recompensa aguarda." [/bold blue]\n')

    texto19 = ('Para superar este desafio, você precisará ser perspicaz o suficiente. É um teste de acuidade, um confronto direto com a ilusão.')
    digitar(texto19, pulavel=True)

    while True:
        print()
        opcao = inquirer.select(
        message="O que deseja fazer?\n",
        choices=[
            "🔍 Conferir status do personagem",
            "🧩 Enfrentar o Enigma, no qual sua capacidade de percepção determinará a dificuldade do desafio. Quanto mais aguçada sua percepção, mais claro será o caminho para a solução.",
            "⬆️ Seguir em frente e Desistir, abandonando o enigma sem tentar, perdendo a chance de obter uma recompensa única, mas avança para o próximo andar sem sofrer penalidades.",
            "🎒 Investigar Inventário"
        ]
        ).execute()
        if opcao == "🔍 Conferir status do personagem":
            limpar_tela()
            mostrar_status(personagem)
            input("\nPressione ENTER para voltar...")

        elif opcao == "🧩 Enfrentar o Enigma, no qual sua capacidade de percepção determinará a dificuldade do desafio. Quanto mais aguçada sua percepção, mais claro será o caminho para a solução.":
            return lore_1_enigma(personagem)
            
        elif opcao == "⬆️ Seguir em frente e Desistir, abandonando o enigma sem tentar, perdendo a chance de obter uma recompensa única, mas avança para o próximo andar sem sofrer penalidades.":
            return "entrada_4"

        elif opcao == "🎒 Investigar Inventário":
            limpar_tela()
            inventario.interface_inv(personagem)
            print()
        


#FAZER A PARTE DE SAIR DO INVENTARIO COLOCAR PRA VOLTAR PRA ESCOLHA
#ATRIBUTOS
#ADICIONAR POÇOES NO INV
#FAZER O CHECKPOINT
def lore_1_enigma(personagem: Personagem) -> str | None:

    if personagem.checkpoint >= 3:
        tempo_digitar(0)
    time.sleep(1)
    limpar_tela()
    if personagem.andar_esfinge_completado:
        print("[bold purple]⚠️ O Andar da Esfinge foi destruído por corrompimento dimensional. Você avança direto para o próximo andar...[/bold purple]")
        return "entrada_4"
    
    else:
        if personagem.pericias['percepcao'] >= 18:
            while True:
                print('[bold purple][italic]"Sempre sigo você, \nMas não tenho vida,\n Só apareço quando a luz me permite."[/italic][/bold purple]\n')
                opcao = inquirer.select(
                message="Qual a sua resposta?\n",
                choices=[
                    "Um animal domesticado 🐕",
                    "Sua sombra 🌑",
                    "Um reflexo no espelho 🪞"
                ]
                ).execute()
                if opcao == "Um animal domesticado 🐕":
                    morte_esfinge(personagem)
                    return None

                elif opcao == "Sua sombra 🌑":
                    texto23 = ('O silêncio na Cúpula da Percepção se quebra quando o Eco profere a resposta correta. Um zumbido suave preenche o ar, e a Esfinge Negra se inclina.')
                    digitar(texto23, pulavel=True)

                    print(f'[bold blue]"{personagem.nick}... Você sim vê a verdade "[/bold blue]')

                    texto24 = ('Sua voz ecoa, sem surpresa, mas com reconhecimento. A Esfinge então se dissolve em partículas douradas, revelando a "🎭 Máscara da inverdade". O caminho para o próximo andar se abre, e Etherion aceita sua acuidade. A jornada continua, e você carrega a máscara da inverdade.')
                    digitar(texto24, pulavel=True)
                    personagem.inventario.append(lista_itens[11])
                    personagem.xp += 300
                    time.sleep(3)
                    personagem.andar_esfinge_completado = True
                    return "entrada_4"
                    
                elif opcao == "Um reflexo no espelho 🪞":
                    morte_esfinge(personagem)
                    return None
        
        elif 12 <= personagem.pericias['percepcao'] < 18:
            while True:
                print('[bold purple][italic]"Não sou vivo, mas cresço, \nNão tenho pulmões, mas respiro,\n Não tenho boca, mas devoro tudo."[/italic][/bold purple]\n')
                opcao = inquirer.select(
                message="Qual a sua resposta?\n",
                choices=[
                    "O fogo 🔥",
                    "A sombra 🌑",
                    "O tempo ⏳"
                ]
                ).execute()
                if opcao == "O fogo 🔥":
                    texto23 = ('O silêncio na Cúpula da Percepção se quebra quando o Eco profere a resposta correta. Um zumbido suave preenche o ar, e a Esfinge Negra se inclina.')
                    digitar(texto23, pulavel=True)

                    print(f'[bold blue]"{personagem.nick}... Você sim vê a verdade "[/bold blue]')

                    texto24 = ('Sua voz ecoa, sem surpresa, mas com reconhecimento. A Esfinge então se dissolve em partículas douradas, revelando a "🎭 Máscara da inverdade". O caminho para o próximo andar se abre, e Etherion aceita sua acuidade. A jornada continua, e você carrega a máscara da inverdade.')
                    digitar(texto24, pulavel=True)
                    personagem.inventario.append(lista_itens[11])
                    personagem.xp += 300
                    time.sleep(3)
                    personagem.andar_esfinge_completado = True
                    return "entrada_4"

                elif opcao == "A sombra 🌑":
                    morte_esfinge(personagem)
                    return None
                    
                elif opcao == "O tempo ⏳":
                    morte_esfinge(personagem)
                    return None

        elif personagem.pericias['percepcao'] < 12:
            while True:
                print('[bold purple][italic]"Não tenho forma, nem sombra que me prenda,\n Sou a força que molda e que desvenda, \nEm silêncio corro, sem deixar vestígio, \nTransformo o sólido em poeira, \nE ainda que eu jamais seja tocado, \nSem mim, nada se move, nada existe."[/italic][/bold purple]\n')
                opcao = inquirer.select(
                message="Qual a sua resposta?\n",
                choices=[
                    "A essência do tempo ⏳",
                    "O sopro invisível do vento 🌬️",
                    "O pensamento eterno 🧠"
                ]
                ).execute()
                if opcao == "A essência do tempo ⏳":
                    morte_esfinge(personagem)
                    return None

                elif opcao == "O sopro invisível do vento 🌬️":
                    texto23 = ('O silêncio na Cúpula da Percepção se quebra quando o Eco profere a resposta correta. Um zumbido suave preenche o ar, e a Esfinge Negra se inclina.')
                    digitar(texto23, pulavel=True)

                    print(f'[bold blue]"{personagem.nick}... Você sim vê a verdade "[/bold blue]')

                    texto24 = ('Sua voz ecoa, sem surpresa, mas com reconhecimento. A Esfinge então se dissolve em partículas douradas, revelando a "🎭 Máscara da inverdade". O caminho para o próximo andar se abre, e Etherion aceita sua acuidade. A jornada continua, e você carrega a máscara da inverdade.')
                    digitar(texto24, pulavel=True)
                    personagem.inventario.append(lista_itens[11])
                    personagem.xp += 300
                    time.sleep(3)
                    personagem.andar_esfinge_completado = True
                    return "entrada_4"
                    
                elif opcao == "O pensamento eterno 🧠":
                    morte_esfinge(personagem)
                    return None

def morte_esfinge(personagem):
    limpar_tela()
    
    texto22 = ('O silêncio na Cúpula da Percepção a resposta é proferida. Um instante de suspense se estende, pesado com a expectativa da Esfinge Negra de Aethelgard. Mas a calma é logo rompida por um zumbido agudo, quase um chiado furioso. A Esfinge, antes imóvel, contorce sua forma etérea, e um brilho vermelho intenso pulsa em seus olhos. Não há mais perguntas. A indignação da entidade por ter recebido a alternativa incorreta é palpável, reverberando pelas paredes de cristal. Em um instante brutal, a cúpula se torna um vórtice de dados colapsados, e você é consumido pela fúria de uma verdade distorcida. A percepção falha selou seu destino: você se desintegra em um véu de ruído branco, e a escuridão o engole. Ao despertar, o Ponto de Início o aguarda, o vazio da planície se estendendo à sua frente, e a Torre de Etherion, indiferente, erguendo-se à distância. A lição é brutal: a falha na percepção não é um tropeço, é uma sentença de retorno forçado, uma repetição eterna até que a verdade seja finalmente alcançada.')
    digitar(texto22, pulavel=True)
    print(f'\n[bold red]🩸 {personagem.nick} MORREU [/bold red]\n')
    text_inf = ('\nPressione ENTER para prosseguir...')
    digitar(text_inf)
    time.sleep(3)
    input('')


def lore_4_andar(personagem: Personagem) -> str | None:
    limpar_tela()
    if personagem.checkpoint >= 4:
        tempo_digitar(0)
    texto25 = ('Você atravessa o portal e adentra uma vasta câmara mergulhada em sombras oscilantes, onde a luz parece hesitar antes de preencher o espaço. As paredes se distorcem como se fossem feitas de líquido escuro e espelhado, refletindo imagens fragmentadas de você mesmo — rostos que sorriem, que choram, que gritam, mas que não são você. O ar pulsa com um murmúrio baixo, um coro de vozes apagadas e risadas abafadas, ecos perdidos de consciências presas que se contorcem tentando manipular a realidade ao redor. No centro da sala, três figuras espectrais surgem como sombras vivas, seus rostos mudando e se rearranjando numa dança inquietante de feições falsas e distorcidas. São os Três ceifadores da Ilusão — entidades que personificam suas dúvidas, medos e inseguranças, prontas para testar a sua mente e espírito. O silêncio é cortado por um sussurro sintético, reverberando em sua mente:')
    digitar(texto25, pulavel=True)

    print(f'[bold purple][Sistema] {personagem.nick}, neste salão, a verdade é uma arma maleável. Use sua perícia de blefar para virar o jogo, pois nem tudo aqui pode ser enfrentado pela força bruta.[/bold purple]')
    
    while True:
        print()
        opcao = inquirer.select(
        message="O que deseja fazer?\n",
        choices=[
            "🔍 Conferir status do personagem",
            "⚔️ Iniciar combate - Enfrentar os Três Ceifadores da Ilusão, onde sua perícia de blefar será crucial para desmascarar as ilusões e vencer as entidades.",
            "🎒 Investigar Inventário"
        ]
        ).execute()
        if opcao == "🔍 Conferir status do personagem":
            limpar_tela()
            mostrar_status(personagem)
            input("\nPressione ENTER para voltar...")
        elif opcao == "⚔️ Iniciar combate - Enfrentar os Três Ceifadores da Ilusão, onde sua perícia de blefar será crucial para desmascarar as ilusões e vencer as entidades.":
            vencedor = combate(personagem, lista_inimigos[2])
            if vencedor == personagem:
                return "recompensa_4"
            return None

        elif opcao == "🎒 Investigar Inventário":
            limpar_tela()
            inventario.interface_inv(personagem)
            print()

def lore_recompensa003(personagem):
    limpar_tela()
    adicionar_ou_incrementar_item(personagem, lista_itens[0], 2)
    adicionar_ou_incrementar_item(personagem, lista_itens[1], 2)
    if personagem.checkpoint >= 3:
        tempo_digitar(0)
    item_escolhido002 = ''

    if personagem.raca == 'elfo':
        while True:
            print()
            opcao = inquirer.select(
            message="Qual destes 3 itens você deseja levar consigo?\n",
            choices=[
                "🏹 Arco Longo Élfico: Um arco elegante feito de madeira de altíssima qualidade, imbuído com encantamentos que melhoram a precisão da flechada. (+2 mira)",
                "⚔️ Espada fio da lua: Espada forjada sob a lua cheia de Ilirien com corte preciso e detalhes em prata.(+2 mano a mano)",
                "👑 Tiara da sabedoria: Tiara perdida de antigos filósofos e pensadores elfos. Garante um aumento do raciocínio do usuário. (+2 percepção)"
            ]
            ).execute()

            if opcao == "🏹 Arco Longo Élfico: Um arco elegante feito de madeira de altíssima qualidade, imbuído com encantamentos que melhoram a precisão da flechada. (+2 mira)":
                personagem.inventario.append(lista_itens[12])
                item_escolhido002 = '🏹 Arco Longo Élfico'
                print()

            elif opcao == "⚔️ Espada fio da lua: Espada forjada sob a lua cheia de Ilirien com corte preciso e detalhes em prata.(+2 mano a mano)":
                personagem.inventario.append(lista_itens[13])
                item_escolhido002 = '⚔️ Espada fio da lua'
                print()

            elif opcao == "👑 Tiara da sabedoria: Tiara perdida de antigos filósofos e pensadores elfos. Garante um aumento do raciocínio do usuário. (+2 percepção)":
                personagem.inventario.append(lista_itens[15])
                item_escolhido002 = '👑 Tiara da sabedoria'
                print()
            break
    
    elif personagem.raca == 'humano':
        while True:
            print()
            opcao = inquirer.select(
            message="Qual destes 3 itens você deseja levar consigo?\n",
            choices=[
                "🏹 X-besta: Ferramenta humana criada para competir com os arcos encantados dos elfos. (+2 mira)",
                "🩴 Sandálias de Hermes: Sandálias que dizem ser do próprio deus grego, mas na verdade é apenas uma sandália boa para se movimentar. (+2 acrobacia)",
                "🥷 Capa de ladrão: capa que ajuda o personagem a passar despercebido e aumenta o saque. (+2 mãos rápidas)"
            ]
            ).execute()

            if opcao == "🏹 X-besta: Ferramenta humana criada para competir com os arcos encantados dos elfos. (+2 mira)":
                personagem.inventario.append(lista_itens[14])
                item_escolhido002 = '🏹 X-besta'
                print()

            elif opcao == "🩴 Sandálias de Hermes: Sandálias que dizem ser do próprio deus grego, mas na verdade é apenas uma sandália boa para se movimentar. (+2 acrobacia)":
                personagem.inventario.append(lista_itens[16])
                item_escolhido002 = '🩴 Sandálias de Hermes'
                print()

            elif opcao == "🥷 Capa de ladrão: capa que ajuda o personagem a passar despercebido e aumenta o saque. (+2 mãos rápidas)":
                personagem.inventario.append(lista_itens[17])
                item_escolhido002 = '🥷 Capa de ladrão'
                print()
            break

    elif personagem.raca == 'draconiano':
        while True:
            print()
            opcao = inquirer.select(
            message="Qual destes 3 itens você deseja levar consigo?\n",
            choices=[
                "🗡️ Lança de caça: Uma lança feita pelos draconianos para arremessar. (+1 mira)",
                "🧿 Talismã da Fúria: Um talismã que deixa o personagem extremamente suscetível a raiva. Aumenta a força mas diminui a razão. (+1 mano a mano), (+1 resistência), (-2 percepção)",
                "🥾 Botas de Couro: melhora a armadura e a resistência a terrenos difíceis (lama, neve, areia) fora de combate. (+2 resistência)"
            ]
            ).execute()

            if opcao == "🗡️ Lança de caça: Uma lança feita pelos draconianos para arremessar. (+1 mira)":
                personagem.inventario.append(lista_itens[18])
                item_escolhido002 = '🗡️ Lança de caça'
                print()

            elif opcao == "🧿 Talismã da Fúria: Um talismã que deixa o personagem extremamente suscetível a raiva. Aumenta a força mas diminui a razão. (+1 mano a mano), (+1 resistência), (-2 percepção)":
                personagem.inventario.append(lista_itens[19])
                item_escolhido002 = '🧿 Talismã da Fúria'
                print()

            elif opcao == "🥾 Botas de Couro: melhora a armadura e a resistência a terrenos difíceis (lama, neve, areia) fora de combate. (+2 resistência)":
                personagem.inventario.append(lista_itens[7])
                item_escolhido002 = '🥾 Botas de Couro'
                print()
            break
            

    print(f"[bold purple][Sistema] 🪙   RECOMPENSAS: \nXp: [280] \nPoção de cura [1]\nPoção de mana [1]\nItem: {item_escolhido002}[/bold purple]")

def lore_pos_4andar(personagem: Personagem) -> str:
    limpar_tela()
    if personagem.checkpoint >= 4:
        tempo_digitar(0)
    texto27 = ('\nAs últimas sombras dos Três Juízes da Ilusão se desfazem em fragmentos cintilantes de luz distorcida, evaporando-se no ar pesado da câmara. O silêncio que se instala é profundo, quase palpável, como se o próprio tempo respirasse de forma suspensa. Sua respiração — ou o que a simula — parece o único som que permanece, um ritmo débil em meio ao vazio. O chão, antes espelhado e instável, começa a mudar lentamente. Os reflexos se apagam e, em seu lugar, surge um mosaico complexo de códigos fluindo, luzes pulsando e circuitos vibrando com uma energia ancestral. Cada fragmento conta uma história — pedaços de dados, memórias e realidades codificadas que se entrelaçam numa dança eterna. À sua frente, uma enorme porta translúcida se materializa, feita de vidro etéreo e linhas de código trançadas como veias de energia pura. Ela pulsa com uma luz vermelha profunda, quase viva, e em sua superfície, uma silhueta começa a emergir — uma forma colossal, uma fusão de carne, circuitos e magia. Uma voz ecoa no salão, reverberando dentro de sua mente como um trovão distante, fria e cheia de autoridade:')
    digitar(texto27, pulavel=True)

    print('\n[bold blue]"Eu sou Kairon, o Guardião do Abismo — o elo perdido entre a essência e o código.\nVocês, ecos fragmentados, se atrevem a escalar até meu domínio, desafiando a ordem que sustenta este Labirinto.\nNão é apenas sua força que será testada, mas sua própria realidade.\nProve que sua existência é mais do que ruído corrompido.\nEnfrente-me... ou seja apagado para sempre."[/bold blue]\n')

    texto28 = ('A porta se abre lentamente, revelando uma arena circular gigantesca, onde os dados fluem como rios de energia vermelha e negra, turbulenta e imprevisível. No centro, Kairon espera, seus olhos de um azul profundo perfurando sua consciência.')
    digitar(texto28, pulavel=True)

    print('[bold purple][Sistema] não será apenas um combate — será um teste decisivo de sua vontade, astúcia e da síntese entre sua essência e a tecnologia que o mantém vivo.[/bold purple]')

    time.sleep(3)
    return "andar_5"

def lore_5_andar(personagem: Personagem) -> str | None:
    limpar_tela()
    if personagem.checkpoint >= 5:
        tempo_digitar(0)
    texto29 = ('Você adentra o quinto andar do Labirinto Etherion, conhecido como o Abismo de Kairon — uma vastidão desolada onde a realidade se funde ao código em um cenário traiçoeiro e instável. O chão sob seus pés é uma malha vibrante de fragmentos digitais que se entrelaçam e se desfazem sem aviso, formando plataformas suspensas sobre abismos infinitos, pontes feitas de linhas de código cintilante que podem desaparecer a qualquer momento e superfícies com distorções magnéticas que interferem na sua movimentação. O ar é denso e pesado, comprimido por forças invisíveis que sugam sua energia e testam sua resistência, enquanto feixes vermelhos e negros cortam o ambiente, e ecos distorcidos de dados corrompidos zumbem em sua mente, aumentando a tensão a cada passo.')
    digitar(texto29, pulavel=True)

    texto30 = ('O terreno exige agilidade, atenção e equilíbrio extremo, onde um deslize pode significar queda no vazio. Nesse momento, uma mensagem surge diante de você, uma advertência do sistema:')
    digitar(texto30, pulavel=True)

    print('[bold purple][Sistema] — Aviso! Este andar apresenta terreno altamente instável e perigoso. \nEquipamentos que aumentem sua estabilidade e mobilidade, como botas magnéticas ou escudos estabilizadores, podem facilitar sua travessia e reduzir os riscos de queda.[/bold purple]')

    texto31 = ('Ciente do desafio iminente, você avança com cautela, sabendo que à frente o Guardião do Abismo, Kairon, espera para testar sua força, astúcia e capacidade de sobreviver ao caos pulsante deste labirinto fragmentado.')
    digitar(texto31, pulavel=True)

    while True:
        print()
        opcao = inquirer.select(
            message="O que deseja fazer?\n",
            choices=[
                "🔍 Conferir status do personagem",
                "⚔️ Iniciar combate - Enfrentar Kairon, o Guardião do Abismo, na arena digital.",
                "🎒 Investigar Inventário"
            ]
        ).execute()
        if opcao == "🔍 Conferir status do personagem":
            limpar_tela()
            mostrar_status(personagem)
            input("\nPressione ENTER para voltar...")
        elif opcao == "⚔️ Iniciar combate - Enfrentar Kairon, o Guardião do Abismo, na arena digital.":
            vencedor = combate(personagem, lista_inimigos[3])
            if vencedor == personagem:
                return "recompensa_kairon"
            return None

        elif opcao == "🎒 Investigar Inventário":
            limpar_tela()
            inventario.interface_inv(personagem)
            print()

def lore_recompensa004(personagem):
    limpar_tela()
    if personagem.checkpoint >= 5:
        tempo_digitar(0)
    adicionar_ou_incrementar_item(personagem, lista_itens[0], 5)
    adicionar_ou_incrementar_item(personagem, lista_itens[1], 5)

    item_escolhido003 = ''
    
    if personagem.raca == 'elfo':
        item_escolhido003 = '🧥 Manto do caído'
        personagem.inventario.append(lista_itens[1])
            
    
    elif personagem.raca == 'humano':
        item_escolhido003 = '👹 Colar da maldade'
        personagem.inventario.append(lista_itens[1])

    elif personagem.raca == 'draconiano':
        item_escolhido003 = '🛡️ Armadura Negra Abissal:'
        personagem.inventario.append(lista_itens[1])

    print(f"[bold purple][Sistema] 🪙   RECOMPENSAS: \nXp: [700] \nPoção de cura [5]\nPoção de mana [5]\nItem: {item_escolhido003}[/bold purple]")

def lore_F_andar(personagem):
    limpar_tela()
    print('[bold red]ATO 1 FINALIZADO - PARA SER UM DOS PRIMEIROS A TER ACESSO AO JOGO ENVIE UM PIX DE R$50 PARA ESTE NÚMERO:[/bold red]')
    print('[bold purple]87981726381[/bold purple]')
    input("Pressione Enter para voltar ao menu...")


if __name__ == "__main__":
    p = Personagem()
    lore_introducao(p)
