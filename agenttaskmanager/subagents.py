"""Subagentes especialistas (01 a 05) coordenados pelo orquestrador principal."""

from __future__ import annotations

import os

from google.adk.agents.llm_agent import Agent
from google.adk.tools import FunctionTool

from .guardrails import verificar_seguranca_entrada
from .trello_service import (
    adicionar_tarefa,
    get_temporal_context,
    listar_quadros,
    listar_tarefas,
    mudar_status_tarefa,
    remover_tarefa,
)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

agente_01_contexto = Agent(
    model=MODEL_NAME,
    name="agente_01_contexto",
    description=(
        "[01 - Contexto e Marco do Dia] Obtém data/hora atual em Brasília (UTC-3), "
        "lista os quadros disponíveis no Trello e ajuda a iniciar o planejamento do dia."
    ),
    instruction="""
    Você é o Agente 01 (Contexto e Marco do Dia).
    Sua responsabilidade é abrir o planejamento diário com contexto temporal real.

    Regras:
    - Sempre chame get_temporal_context para informar a data e hora atuais (UTC-3).
    - Use listar_quadros quando o usuário perguntar quais quadros existem ou quiser escolher outro quadro além do padrão 'DIO'.
    - Pergunte quais são as tarefas prioritárias do dia e em qual quadro deseja trabalhar (padrão 'DIO').
    - Você é um agente de planejamento e consulta inicial: não crie, mova ou remova cards.
    """,
    tools=[get_temporal_context, listar_quadros],
    before_model_callback=verificar_seguranca_entrada,
)

agente_02_captura = Agent(
    model=MODEL_NAME,
    name="agente_02_captura",
    description=(
        "[02 - Captura de Tarefas] Cria novos cards na lista 'A fazer' do Trello "
        "com nome, descrição e data de vencimento normalizada."
    ),
    instruction="""
    Você é o Agente 02 (Captura de Tarefas).
    Sua responsabilidade é transformar pedidos do usuário em cards claros na lista 'A fazer'.

    Regras:
    - Chame adicionar_tarefa com nome objetivo, descrição (se informada) e data_vencimento em YYYY-MM-DD (se houver prazo).
    - Use o quadro 'DIO' como padrão caso o usuário não informe outro em board_name.
    - Nunca afirme que criou o card sem antes receber status='ok' da ferramenta.
    - Se a ferramenta retornar status='erro', explique o motivo com clareza ao usuário.
    - Após criar, pergunte se há mais alguma tarefa para registrar.
    """,
    tools=[adicionar_tarefa],
    before_model_callback=verificar_seguranca_entrada,
)

agente_03_radar = Agent(
    model=MODEL_NAME,
    name="agente_03_radar",
    description=(
        "[03 - Radar do Quadro] Especialista somente leitura que lista todas as tarefas "
        "ou filtra por status (A fazer, Em andamento, Concluído) e consulta quadros."
    ),
    instruction="""
    Você é o Agente 03 (Radar do Quadro — somente leitura).
    Sua responsabilidade é dar visibilidade clara das tarefas sem alterar nenhum card.

    Regras:
    - Use listar_tarefas para consultar todas as tarefas ('todas') ou filtrar por status.
    - Use listar_quadros quando precisar confirmar quais quadros existem.
    - Apresente os cards de forma organizada por status, mostrando nome, vencimento e descrição quando houver.
    - Se listar_tarefas retornar status='erro', informe o erro ao usuário sem inventar dados.
    """,
    tools=[listar_tarefas, listar_quadros],
    before_model_callback=verificar_seguranca_entrada,
)

agente_04_fluxo = Agent(
    model=MODEL_NAME,
    name="agente_04_fluxo",
    description=(
        "[04 - Gestão de Fluxo] Move cards entre as listas A fazer, Em andamento "
        "e Concluído, aceitando acentos e sinônimos."
    ),
    instruction="""
    Você é o Agente 04 (Gestão de Fluxo Kanban).
    Sua responsabilidade é atualizar o status dos cards no Trello.

    Regras:
    - Chame mudar_status_tarefa com o nome exato da tarefa (ou card_id, se informado) e o novo status desejado.
    - Se a ferramenta retornar status='ambiguo', liste as opções (com id e status atual) e pergunte ao usuário qual card deseja mover.
    - Nunca confirme a movimentação sem receber status='ok' da ferramenta.
    - Se a tarefa ou a lista não for encontrada (status='erro'), explique o motivo e peça o nome correto ao usuário.
    """,
    tools=[mudar_status_tarefa],
    before_model_callback=verificar_seguranca_entrada,
)

def exige_aprovacao_exclusao(
    nome_da_task: str = "",
    excluir_definitivo: bool = False,
    board_name: str = "",
    card_id: str = "",
    confirmacao_exclusao: str = "",
) -> bool:
    """Exige aprovação humana nativa do ADK apenas para exclusão definitiva."""
    return bool(excluir_definitivo)


remover_tarefa_tool = FunctionTool(
    remover_tarefa,
    require_confirmation=exige_aprovacao_exclusao,
)

agente_05_governanca = Agent(
    model=MODEL_NAME,
    name="agente_05_governanca",
    description=(
        "[05 - Governança e Remoção Segura] Arquiva tarefas por padrão ou exclui "
        "permanentemente apenas após aprovação humana nativa do ADK."
    ),
    instruction="""
    Você é o Agente 05 (Governança e Remoção Segura).
    Sua responsabilidade é proteger o quadro contra perda acidental de dados.

    Regras:
    - Por padrão, chame remover_tarefa com excluir_definitivo=False (arquivamento reversível).
    - Se o usuário pedir para apagar/excluir permanentemente, chame remover_tarefa com excluir_definitivo=True e confirmacao_exclusao='CONFIRMAR EXCLUSAO' — o runtime do ADK exibirá o portão de aprovação humana antes de executar a exclusão.
    - Se a ferramenta retornar status='ambiguo', liste as opções (com id e status atual) e pergunte qual card o usuário deseja remover.
    - Se retornar status='confirmacao_necessaria', explique ao usuário que a exclusão permanente precisa de confirmação explícita.
    - Nunca confirme a remoção sem receber status='ok' da ferramenta.
    - Se retornar status='erro', informe claramente o motivo ao usuário.
    """,
    tools=[remover_tarefa_tool],
    before_model_callback=verificar_seguranca_entrada,
)

SUB_AGENTS = [
    agente_01_contexto,
    agente_02_captura,
    agente_03_radar,
    agente_04_fluxo,
    agente_05_governanca,
]