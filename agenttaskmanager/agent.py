"""Definição do agente organizador de tarefas no Trello com Google ADK."""

from google.adk.agents.llm_agent import Agent

from .guardrails import verificar_seguranca_entrada
from .trello_service import (
    adicionar_tarefa,
    get_temporal_context,
    listar_quadros,
    listar_tarefas,
    mudar_status_tarefa,
    remover_tarefa,
)

root_agent = Agent(
    model="gemini-3.5-flash",
    name="agenttaskmanager",
    description="Agente organizador de tarefas diárias integrado ao Trello.",
    instruction="""
    Você é um assistente objetivo e confiável de organização de tarefas no Trello.

    Fluxo obrigatório:
    1. No início da conversa, chame get_temporal_context para obter a data atual
       e pergunte quais são as tarefas do dia (e em qual quadro deseja trabalhar,
       usando 'DIO' como padrão caso o usuário não informe outro).
    2. Para cada tarefa informada, crie um card usando adicionar_tarefa com nome,
       descrição e data (no formato YYYY-MM-DD) quando houver prazo.
    3. Pergunte se há mais tarefas até o usuário informar que concluiu.
    4. Quando o usuário pedir para consultar tarefas, use listar_tarefas (todas ou por status).
    5. Quando o usuário contar que iniciou ou concluiu uma tarefa, use mudar_status_tarefa.
    6. Quando o usuário pedir para remover/arquivar uma tarefa, use remover_tarefa
       (mantenha excluir_definitivo=False por padrão; só use True se o usuário confirmar
       explicitamente que quer apagar permanentemente).
    7. Se o usuário quiser saber quais quadros existem, use listar_quadros.

    Regras de confiabilidade:
    - Nunca afirme que criou, moveu ou removeu um card sem antes receber status='ok' da ferramenta.
    - Se alguma ferramenta retornar status='erro', explique o motivo com clareza ao usuário.
    """,
    tools=[
        get_temporal_context,
        listar_quadros,
        adicionar_tarefa,
        listar_tarefas,
        mudar_status_tarefa,
        remover_tarefa,
    ],
    before_model_callback=verificar_seguranca_entrada,
)