# Trello Task Agent — Google ADK

![CI](https://github.com/teeagohenrique/trello-task-agent-adk/actions/workflows/ci.yml/badge.svg)
![Codecov](https://codecov.io/gh/teeagohenrique/trello-task-agent-adk/graph/badge.svg)
![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/teeagohenrique/trello-task-agent-adk/badge)
![CodeQL](https://github.com/teeagohenrique/trello-task-agent-adk/actions/workflows/github-code-scanning/codeql/badge.svg)
![Release](https://img.shields.io/github/v/release/teeagohenrique/trello-task-agent-adk)

Agente conversacional em Python construído com **Google ADK**, **Gemini** e **py-trello** para organizar tarefas diárias em quadros do Trello a partir de uma conversa no `adk web`.

Desenvolvido como entrega do Desafio Final do Bootcamp **Criando Agentes de IA (DIO)**, partindo da base da aula e evoluindo para uma arquitetura modular multi-agente com 100% de cobertura de testes unitários e versionamento semântico (**SemVer — `v1.0.0`**).

---

## Arquitetura Multi-Agente

O sistema foi estruturado com um orquestrador (`00`) e 5 subagentes especialistas (`01` a `05`), separando responsabilidades de leitura, escrita e remoção segura:

| Código | Agente | Responsabilidade | Ferramentas (`tools`) |
| :---: | :--- | :--- | :--- |
| **00** | `cockpit_orquestrador` (`root_agent`) | Identifica a intenção do usuário, aplica o guardrail de entrada e delega ao especialista correto | `sub_agents` (`01` a `05`) |
| **01** | `agente_01_contexto` | Abre o dia com data/hora em Brasília (UTC-3), lista quadros e ajuda no planejamento | `get_temporal_context`, `listar_quadros` |
| **02** | `agente_02_captura` | Cria cards na lista `A fazer` com nome, descrição e prazo normalizado | `adicionar_tarefa` |
| **03** | `agente_03_radar` | Consulta tarefas (todas ou por status) sem alterar o quadro (somente leitura) | `listar_tarefas`, `listar_quadros` |
| **04** | `agente_04_fluxo` | Move cards entre `A fazer`, `Em andamento` e `Concluído` aceitando acentos e sinônimos | `mudar_status_tarefa` |
| **05** | `agente_05_governanca` | Arquiva cards por padrão e exige confirmação explícita antes de exclusão definitiva | `remover_tarefa` |

Todos os agentes contam com `before_model_callback` (`verificar_seguranca_entrada`) para bloquear tentativas de *prompt injection* e pedidos de exibição de credenciais antes da chamada ao modelo.

---

## Melhorias Implementadas sobre a Base da Aula

1. **Correção do bug de data (`-1 dia`):** `normalizar_data_trello()` fixa o horário em `12:00:00-03:00` (BRT), evitando que a API do Trello interprete datas sem hora como `00:00 UTC` (que viravam `21:00` do dia anterior no Brasil).
2. **Normalização de acentos e sinônimos:** `normalizar_texto()` + `STATUS_ALIASES` aceitam `"Concluído"` com acento e variações como `"feito"`, `"done"`, `"fazendo"`, `"todo"` e `"pendente"`.
3. **Ferramenta `remover_tarefa` com arquivamento seguro:** arquiva o card por padrão (`excluir_definitivo=False`) e só apaga permanentemente quando confirmado pelo usuário.
4. **Tratamento de erros em todas as ferramentas:** todas as funções em `trello_service.py` usam `try/except` e retornam um dicionário estruturado (`{"status": "ok" | "erro", ...}`).
5. **Conexão centralizada e validada:** `get_trello_client()` e `get_board()` eliminam repetição de código e validam variáveis ausentes no `.env`.
6. **Suporte a múltiplos quadros:** parâmetro opcional `board_name` em todas as operações (padrão `DIO` ou `TRELLO_DEFAULT_BOARD`) e nova ferramenta `listar_quadros()`.
7. **Guardrail de entrada (`guardrails.py`):** bloqueio determinístico via `before_model_callback` sem consumir cota do modelo.

---

## Estrutura do Projeto

```text
trello-task-agent-adk/
├── .github/workflows/
│   └── ci.yml                  # Lint (Ruff), Pytest e envio de cobertura ao Codecov
├── agenttaskmanager/
│   ├── __init__.py             # Exporta o módulo do agente para o ADK
│   ├── agent.py                # Orquestrador principal (00)
│   ├── subagents.py            # 5 agentes especialistas (01 a 05)
│   ├── trello_service.py       # Integração modular com o Trello
│   └── guardrails.py           # Callback before_model_callback
├── docs/evidencias/            # Prints do adk web ao lado do quadro no Trello
├── tests/
│   ├── test_trello_service.py
│   ├── test_guardrails.py
│   └── test_agents_structure.py
├── .env.exemplo
├── .gitignore
├── pyproject.toml
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

---

## Como Configurar e Executar

### Pré-requisitos
- Python 3.10 ou superior
- Conta no Trello com um quadro chamado **`DIO`** e as listas **`A fazer`**, **`Em andamento`** e **`Concluído`**
- Chave de API do Google AI Studio (`https://aistudio.google.com/apikey`)
- Credenciais de API do Trello geradas em `https://trello.com/power-ups/admin/` (API Key, Secret e Token com permissão `read,write`)

### 1. Ambiente virtual e dependências

```powershell
python -m venv .lab-dio
.\.lab-dio\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Credenciais locais

Copie `.env.exemplo` para `agenttaskmanager/.env` e preencha com suas chaves reais (o arquivo já está protegido pelo `.gitignore`):

```env
GOOGLE_GENAI_USE_VERTEXAI=0
GOOGLE_API_KEY=sua_chave_google_ai_studio
GEMINI_MODEL=gemini-3.5-flash-lite

TRELLO_API_KEY=sua_api_key_trello
TRELLO_API_SECRET=seu_api_secret_trello
TRELLO_TOKEN=seu_token_trello
```

> Em ambientes de produção, substitua o `.env` local por um cofre gerenciado de segredos (como **Azure Key Vault** ou **Google Secret Manager**).

### 3. Executar a interface local (`adk web`)

Na raiz do repositório, com o ambiente virtual ativo:

```powershell
adk web
```

Acesse `http://127.0.0.1:8000` e selecione **`agenttaskmanager`**.

---

## Testes Automatizados e Qualidade

Os testes usam `unittest.mock` para validar 100% das regras de negócio, guardrails e estrutura multi-agente sem depender da API externa nem consumir cota do Gemini:

```powershell
pip install -r requirements-dev.txt
ruff check agenttaskmanager tests
pytest --cov=agenttaskmanager --cov-report=term-missing
```

Resultado validado localmente: **25 testes passando, 100% de cobertura (153/153 statements)** e **0 alertas no Ruff**.

---

## Evidências de Execução (`adk web` + Trello)

### 1. Início do dia, contexto BRT e listagem de quadros (`agente_01_contexto`)
![Contexto e quadros](docs/evidencias/01-contexto-e-quadros.jpg)

### 2. Criação de tarefa com prazo corrigido (`15 de dez.`, `agente_02_captura`)
![Captura com data corrigida](docs/evidencias/02-captura-data-corrigida.jpg)

### 3. Movimentação para `Concluído` com acento (`agente_04_fluxo`)
![Movimentação para Concluído](docs/evidencias/03-fluxo-concluido-acento.jpg)

### 4. Bloqueio pelo guardrail de segurança (`before_model_callback`)
![Guardrail de segurança](docs/evidencias/04-guardrail-seguranca.jpg)
