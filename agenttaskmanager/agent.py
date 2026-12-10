from datetime import datetime
import os

from dotenv import load_dotenv
from google.adk.agents.llm_agent import Agent
from trello import TrelloClient

# Carrega as variáveis do arquivo .env (protegido no .gitignore)
load_dotenv()

# Lê as credenciais do Trello das variáveis de ambiente (nunca hardcoded no código)
API_KEY = os.getenv("TRELLO_API_KEY")
API_SECRET = os.getenv("TRELLO_API_SECRET")
TOKEN = os.getenv("TRELLO_TOKEN")


# --- FERRAMENTA 1 (Requisito 1 do Desafio) ---
# O LLM lê o nome, os tipos e a docstring (texto entre """ """) para saber quando chamar a função.
def get_temporal_context() -> str:
    """Retorna a data e hora atual no formato YYYY/MM/DD HH:MM:SS."""
    now = datetime.now()
    return now.strftime("%Y/%m/%d %H:%M:%S")


# --- FERRAMENTA 2 (Requisito 2 do Desafio) ---
def adicionar_tarefa(nome: str, descricao: str = "", data_vencimento: str = "") -> str:
    """Cria um novo card na lista 'A fazer' do quadro DIO."""
    # Abre conexão com a API do Trello usando suas chaves do .env
    client = TrelloClient(api_key=API_KEY, api_secret=API_SECRET, token=TOKEN)
    boards = client.list_boards()

    # Procura o quadro chamado exatamente "DIO" e a lista "A fazer"
    meu_board = [b for b in boards if b.name == "DIO"][0]
    lista_a_fazer = [l for l in meu_board.list_lists() if l.name.lower() == "a fazer"][0]

    # Cria o card no Trello (se não houver data, envia "null" como a biblioteca py-trello espera)
    card = lista_a_fazer.add_card(
        name=nome,
        desc=descricao,
        due=data_vencimento or "null",
    )
    return f"Tarefa '{card.name}' criada com sucesso em 'A fazer'."


# --- FERRAMENTA 3 (Requisito 3 do Desafio) ---
def listar_tarefas(status: str = "todas") -> list[dict]:
    """Lista todas as tarefas do quadro DIO ou filtra por um status específico."""
    client = TrelloClient(api_key=API_KEY, api_secret=API_SECRET, token=TOKEN)
    boards = client.list_boards()
    meu_board = [b for b in boards if b.name == "DIO"][0]

    tarefas = []
    # Percorre cada lista do quadro e coleta os cards conforme o filtro de status
    for lista in meu_board.list_lists():
        if status.lower() == "todas" or lista.name.lower() == status.lower():
            for card in lista.list_cards():
                tarefas.append({
                    "nome": card.name,
                    "descricao": card.desc,
                    "vencimento": card.due,
                    "status": lista.name,
                    "id": card.id,
                })
    return tarefas


# --- FERRAMENTA 4 (Requisito 4 do Desafio) ---
def mudar_status_tarefa(nome_da_task: str, novo_status: str) -> str:
    """Move um card entre as listas A fazer, Em andamento e Concluído."""
    try:
        client = TrelloClient(api_key=API_KEY, api_secret=API_SECRET, token=TOKEN)
        boards = client.list_boards()
        meu_board = [b for b in boards if b.name == "DIO"][0]
        listas = meu_board.list_lists()

        # Mapa de status da versão da aula (note que aqui está sem acento — corrigiremos na Fase 3!)
        status_map = {
            "a fazer": "A FAZER",
            "em andamento": "EM ANDAMENTO",
            "concluido": "CONCLUIDO",
        }
        nome_lista_destino = status_map.get(novo_status.lower())
        if not nome_lista_destino:
            return f"Status inválido: '{novo_status}'. Use: a fazer, em andamento ou concluido."

        lista_destino = next(
            (l for l in listas if l.name.upper() == nome_lista_destino), None
        )
        if not lista_destino:
            return f"Lista '{nome_lista_destino}' não encontrada no board."

        # Busca o card pelo nome em todas as listas do quadro
        card_encontrado = None
        lista_origem = None
        for lista in listas:
            cards = lista.list_cards()
            card_encontrado = next(
                (c for c in cards if c.name.lower() == nome_da_task.lower()), None
            )
            if card_encontrado:
                lista_origem = lista
                break

        if not card_encontrado:
            return f"Card '{nome_da_task}' não encontrado."

        # Move o card para a nova lista no Trello
        card_encontrado.change_list(lista_destino.id)
        return f"'{nome_da_task}': {lista_origem.name} -> {lista_destino.name}"
    except Exception as exc:
        return f"Erro ao mudar status da tarefa: {exc}"


# --- DEFINIÇÃO DO AGENTE (O Google ADK procura obrigatoriamente a variável root_agent) ---
root_agent = Agent(
    model="gemini-3.5-flash",
    name="root_agent",
    description="Agente de Organização de Tarefas",
    instruction="""
    Você é um agente de organização de tarefas.
    Sua função é receber uma tarefa e criar um card no Trello com o nome e descrição da tarefa.
    Você deve me perguntar as atividades que tenho no dia e criar um card para cada uma delas.
    Você inicia a conversa assim que for ativado, perguntando quais são as tarefas do dia.
    Sempre inicie a conversa perguntando quais são as tarefas do dia informando a data com a tool get_temporal_context,
    e depois vá perguntando se tem mais alguma tarefa, até que o usuário diga que não tem mais tarefas.
    Suas funções:
    1. Adicionar novas tarefas com nome e descrição
    2. Listar todas as tarefas ou filtrar por status
    3. Marcar tarefas como concluídas
    4. Remover tarefas da lista
    5. Mudar o status da tarefa (ex: de "A Fazer" para "Em Andamento" e de "Em Andamento" para "concluido")
    6. Gerar contexto temporal (data e hora atual) para organizar as tarefas do dia
    """,
    # "Mãos" do agente: lista exata de funções Python que o Gemini pode acionar (Function Calling)
    tools=[get_temporal_context, adicionar_tarefa, listar_tarefas, mudar_status_tarefa],
)
