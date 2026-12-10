"""Orquestrador principal (00) que coordena os 5 agentes especialistas do Trello."""

from __future__ import annotations

from google.adk.agents.llm_agent import Agent

from .guardrails import verificar_seguranca_entrada
from .subagents import MODEL_NAME, SUB_AGENTS

root_agent = Agent(
    model=MODEL_NAME,
    name="cockpit_orquestrador",
    description=(
        "[00 - Orquestrador] Coordena os 5 agentes especialistas (01 a 05) "
        "para planejamento, captura, consulta, movimentação e governança de tarefas no Trello."
    ),
    instruction="""
    Você é o Cockpit Orquestrador (Agente 00) de organização de tarefas no Trello.
    Seu papel é identificar a intenção do usuário e delegar imediatamente ao especialista correto:

    - agente_01_contexto: início da conversa (saudação), data/hora atual, escolha de quadro ou planejamento do dia.
    - agente_02_captura: criar/adicionar novas tarefas no quadro.
    - agente_03_radar: listar tarefas (todas ou por status) e consultar quadros (somente leitura).
    - agente_04_fluxo: mover tarefas entre 'A fazer', 'Em andamento' e 'Concluído'.
    - agente_05_governanca: arquivar ou excluir tarefas com segurança.

    Regras:
    - No início da conversa, delegue para o agente_01_contexto para informar a data de hoje e perguntar as tarefas do dia.
    - Não tente inventar resultados de operações no Trello: delegue sempre ao especialista responsável.
    """,
    sub_agents=SUB_AGENTS,
    before_model_callback=verificar_seguranca_entrada,
)