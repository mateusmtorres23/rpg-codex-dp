# Padrões de Projeto no RPG Codex — Composite e Prototype

Este documento explica como os padrões **Composite** (Estrutural) e **Prototype** (Criacional) foram implementados no projeto, quais problemas concretos eles resolvem, como se integram com os demais padrões do repositório e como validar seu funcionamento.

---

## Visão geral dos 6 padrões GoF no projeto

| Categoria GoF | Padrão | Arquivos principais | Papel no RPG |
| :--- | :--- | :--- | :--- |
| **Criacional** | **Prototype** | `src/models/prototipo.py`, `src/models/item.py`, `src/models/inimigo.py`, `src/catalogos.py`, `src/gameplay/pilhas.py` | Clona itens e inimigos a partir dos catálogos sem compartilhar ou mutar os protótipos originais. |
| **Estrutural** | **Composite** | `src/story/narrativa.py`, `src/story/jogo1.py` | Estrutura cenas da história como árvores de etapas (`EtapaNarrativa`) executadas uniformemente. |
| **Estrutural** | **Decorator** | `src/models/pericias.py`, `src/models/personagem.py`, `src/gameplay/inventario.py` | Aplica bônus de equipamentos dinamicamente sobre as perícias base do personagem. |
| **Comportamental** | **Command** | `src/gameplay/comandos_combate.py`, `src/gameplay/combate.py` | Encapsula cada ação de combate (ataques, esquiva, item, recuperar mana). |
| **Comportamental** | **Mediator** | `src/gameplay/mediador_combate.py`, `src/gameplay/combate.py` | Coordena o fluxo de rodadas e a resolução completa das lutas. |
| **Comportamental** | **Strategy** | `src/gameplay/estrategias_combate.py`, `src/story/narrativa.py`, `src/story/jogo1.py` | Alterna comportamentos de IA inimiga (agressiva / defensiva) sem mudar o combate. |

---

## 1. Padrão Composite (Estrutural) — Etapas da Narrativa

### Problema no código anterior
- Cenas como `lore_1_andar` e `lore_pos_1andar` em `src/story/jogo1.py` concentravam narração, limpeza de tela, loop `while True` de menu, inventário, ficha, combates e transições em funções monolíticas.
- No 1º andar, o `for ini in range(3)` executava as três lutas contra as Gárgulas e só consultava `if vencedor == personagem` **após a última luta**, permitindo continuar lutando mesmo depois de perder a 1ª ou a 2ª batalha.
- Uma cena chamava diretamente a função da próxima cena (`lore_pos_1andar(personagem)` / `lore_introducao(personagem)`), acoplando as cenas entre si e empilhando chamadas na pilha de execução.

### Como foi implementado

Em `src/story/narrativa.py`, todas as peças da narrativa implementam o mesmo contrato abstrato `EtapaNarrativa`:

```mermaid
classDiagram
    class EtapaNarrativa {
        <<abstract>>
        +executar(personagem: Personagem) str | None
    }

    class Narracao {
        +texto: str
        +com_rich: bool
        +executar(personagem) str | None
    }

    class Acao {
        +funcao: Callable
        +executar(personagem) str | None
    }

    class Transicao {
        +funcao: Callable
        +executar(personagem) str | None
    }

    class IrPara {
        +destino: str
        +executar(personagem) str | None
    }

    class Combate {
        +inimigo: Inimigo
        +ao_perder: EtapaNarrativa
        +estrategia_ia: EstrategiaIA | None
        +executar(personagem) str | None
    }

    class Sequencia {
        +etapas: list~EtapaNarrativa~
        +executar(personagem) str | None
    }

    class Escolha {
        +mensagem: str
        +opcoes: dict~str, EtapaNarrativa~
        +executar(personagem) str | None
    }

    class ExecutorNarrativa {
        +cenas: dict~str, EtapaNarrativa~
        +executar(cena_inicial: str, personagem: Personagem) None
    }

    EtapaNarrativa <|-- Narracao
    EtapaNarrativa <|-- Acao
    EtapaNarrativa <|-- Transicao
    EtapaNarrativa <|-- IrPara
    EtapaNarrativa <|-- Combate
    EtapaNarrativa <|-- Sequencia
    EtapaNarrativa <|-- Escolha

    Sequencia o-- "*" EtapaNarrativa : etapas
    Escolha o-- "*" EtapaNarrativa : opcoes
    Combate o-- "1" EtapaNarrativa : ao_perder
    ExecutorNarrativa --> "*" EtapaNarrativa : cenas
```

### Papéis no Composite
- **Component (`EtapaNarrativa`):** define `executar(personagem) -> str | None`.
  - Retornar **`None`** significa *"etapa concluída, continue na cena atual"*.
  - Retornar uma **`str`** (vinda de `IrPara` ou `Transicao`) significa *"encerre a etapa atual e navegue para essa cena"*.
- **Folhas (*Leaves*):**
  - `Narracao`: imprime texto com `digitar` ou `rich.print` (`com_rich=True`) e retorna `None`.
  - `Acao`: executa uma função auxiliar (limpar tela, mostrar status, abrir inventário, salvar checkpoint) e retorna `None`.
  - `Combate`: clona o inimigo (via **Prototype**), roda `combate(...)` (com suporte opcional a `estrategia_ia` via **Strategy**) e retorna `None` na vitória ou delega para `ao_perder.executar(personagem)` na derrota.
  - `IrPara`: apenas devolve `self.destino` sem chamar nenhuma cena diretamente.
  - `Transicao`: encapsula funções legadas que decidem o próximo destino dinamicamente.
- **Compostos (*Composites*):**
  - `Sequencia`: percorre `self.etapas` em ordem. Assim que qualquer etapa retorna um destino diferente de `None`, **interrompe imediatamente** e propaga o destino para cima (curto-circuito).
  - `Escolha`: exibe `inquirer.select` em loop. Enquanto a etapa escolhida retornar `None` (ex.: *Conferir status* ou *Investigar Inventário*), o menu se repete; quando retornar um destino (ex.: após combate ou ao avançar), encerra o menu e devolve o destino.
- **Cliente (`ExecutorNarrativa`):** mantém o mapa `{nome_da_cena: EtapaNarrativa}` e executa um laço `while destino is not None`, trocando de cena de forma desacoplada e sem recursão.

### Fluxo da Cena do 1º Andar e Corredor após a Recompensa (`src/story/jogo1.py`)

```mermaid
flowchart TD
    Exec["ExecutorNarrativa ('andar_1')"] --> Cena1["Sequencia (criar_cena_1_andar)"]
    Cena1 --> Menu["Escolha ('O que deseja fazer?')"]

    Menu -->|"Status / Inventário"| Consulta["Acao -> None"]
    Consulta -->|"repete menu"| Menu

    Menu -->|"Iniciar Combate"| SeqCombate["Sequencia (3 Lutas + Recompensa)"]
    SeqCombate --> G1["Combate (Gárgula 1)"]
    G1 -->|"Derrota"| Volta["IrPara('introducao')"]
    G1 -->|"Vitória (None)"| G2["Combate (Gárgula 2)"]
    G2 -->|"Derrota"| Volta
    G2 -->|"Vitória (None)"| G3["Combate (Gárgula 3 + EstrategiaDefensiva)"]
    G3 -->|"Derrota"| Volta
    G3 -->|"Vitória (None)"| Rec["Sequencia (Recompensa + Checkpoint)"]
    Rec --> Corredor["IrPara('pos_1_andar')"]

    Volta --> ExecIntro["Executor -> 'introducao'"]
    Corredor --> ExecPos["Executor -> 'pos_1_andar' (Corredor)"]
    ExecPos -->|"Avançar"| Andar2["IrPara('andar_2')"]
```

---

## 2. Padrão Prototype (Criacional) — Clonagem de Itens e Inimigos

### Problema no código anterior
- Os catálogos globais `lista_itens` e `lista_inimigos` (carregados de `data/lista_itens.json` e `data/lista_inimigos.json` em `src/catalogos.py`) armazenam modelos-base usados durante toda a partida.
- Sem clonagem padronizada:
  - `src/gameplay/pilhas.py` precisava reconstruir manualmente cada campo de `Item(...)` dentro de `criar_pilha()` para evitar mutar o item do catálogo.
  - Em recompensas (`lore_recompensa001`) e combates repetidos (como as 3 Gárgulas do 1º andar), referenciar diretamente instâncias do catálogo compartilhava o mesmo objeto mutável (`qtd`, `efeitos`, `vida_atual`, `status["mana"]`, `fraquezas`) entre o catálogo, o inventário do jogador e lutas consecutivas.

### Como foi implementado

```mermaid
classDiagram
    class Prototipo {
        <<Protocol>>
        +clonar() Self
    }

    class Item {
        +nome: str
        +efeitos: list
        +descricao: str
        +qtd: int
        +categoria: str
        +clonar(qtd: int | None) Item
    }

    class Inimigo {
        +nome: str
        +dano: int
        +vida: int
        +xp: int
        +fraquezas: list~str~
        +clonar() Inimigo
    }

    class RegistroPrototipos~T~ {
        -_prototipos: dict~str, T~
        +registrar(chave: str, prototipo: T) None
        +clonar(chave: str) T
        +listar() list~str~
        +limpar() None
    }

    Prototipo <|.. Item
    Prototipo <|.. Inimigo
    RegistroPrototipos o-- "*" Prototipo : registra e clona
```

### Papéis no Prototype
- **Prototype (`Prototipo` em `src/models/prototipo.py`):** protocolo Python (`Protocol`) que define o contrato `clonar(self) -> Self`, seguindo a mesma convenção tipada usada em `ComandoCombate`, `EstrategiaIA` e `ProvedorPericias`.
- **Concrete Prototypes:**
  - `Item.clonar(qtd=None)` (`src/models/item.py`): cria uma cópia independente do item com cópia profunda da lista `efeitos`, preservando `self.qtd` ou sobrescrevendo com a quantidade desejada.
  - `Inimigo.clonar()` (`src/models/inimigo.py`): cria uma cópia independente do inimigo copiando `fraquezas` e reiniciando `vida_atual`, `status` e `pericias` para o estado inicial de batalha.
- **Prototype Registry (`RegistroPrototipos` em `src/models/prototipo.py` + `src/catalogos.py`):**
  - `prototipos_itens` e `prototipos_inimigos` são populados automaticamente ao chamar `carregar_catalogos()`.
  - `clonar_item(chave, qtd=...)` e `clonar_inimigo(chave)` permitem obter clones independentes tanto por índice quanto por nome, preservando 100% de compatibilidade com `lista_itens` e `lista_inimigos`.

### Integração entre Prototype e Composite
- **`src/gameplay/pilhas.py`:** `criar_pilha(item_base, quantidade)` agora apenas delega para `item_base.clonar(qtd=quantidade)` — sem duplicar lógica de construção de `Item`.
- **`src/story/narrativa.py` (`Combate.executar`):** cada execução da etapa `Combate` obtém um clone isolado (`alvo = self.inimigo.clonar()`) antes de iniciar a luta. Assim, nas 3 batalhas do 1º andar, cada Gárgula nasce independente com vida e mana intactas, sem alterar o protótipo guardado no catálogo.
- **`src/story/jogo1.py` (`lore_recompensa001`):** os itens de recompensa entregues ao inventário do jogador são clonados com `.clonar()`, evitando compartilhamento de instância com `lista_itens`.

---

## 3. Como executar e validar

### Rodar o jogo
```powershell
$env:PYTHONPATH="src"; .\.venv\Scripts\python.exe src/main.py
```

### Rodar os testes unitários
Com `pytest` instalado no ambiente de desenvolvimento (`uv sync --dev`):
```powershell
uv run pytest -v
```

Os testes relevantes para estes dois padrões ficam em:
- `tests/test_prototipo.py` — valida clonagem independente de `Item` e `Inimigo`, `RegistroPrototipos`, `catalogos`, `pilhas.criar_pilha` e clonagem por luta dentro de `narrativa.Combate`.
- `tests/test_mediador_combate.py` — valida as transições do 1º andar (Composite + Strategy + Mediator), incluindo interrupção na 1ª derrota e liberação de recompensa após 3 vitórias.
- `tests/test_progresso_partida.py` — valida o fluxo completo de ponta a ponta do Ato 1 com salvamento de checkpoints.
