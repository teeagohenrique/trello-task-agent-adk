"""Testes estruturais da arquitetura multi-agente (orquestrador 00 + especialistas 01-05)."""

from agenttaskmanager.agent import root_agent
from agenttaskmanager.guardrails import verificar_seguranca_entrada
from agenttaskmanager.subagents import (
    SUB_AGENTS,
    agente_01_contexto,
    agente_02_captura,
    agente_03_radar,
    agente_04_fluxo,
    agente_05_governanca,
)
from agenttaskmanager.trello_service import (
    adicionar_tarefa,
    get_temporal_context,
    listar_quadros,
    listar_tarefas,
    mudar_status_tarefa,
    remover_tarefa,
)


def test_orquestrador_configurado_com_cinco_especialistas_e_guardrail():
    assert root_agent.name == "cockpit_orquestrador"
    assert root_agent.before_model_callback is verificar_seguranca_entrada
    assert len(root_agent.sub_agents) == 5
    assert [a.name for a in root_agent.sub_agents] == [
        "agente_01_contexto",
        "agente_02_captura",
        "agente_03_radar",
        "agente_04_fluxo",
        "agente_05_governanca",
    ]


def test_todos_os_subagentes_possuem_guardrail():
    for subagent in SUB_AGENTS:
        assert subagent.before_model_callback is verificar_seguranca_entrada


def test_allowlist_de_ferramentas_por_especialista():
    assert agente_01_contexto.tools == [get_temporal_context, listar_quadros]
    assert agente_02_captura.tools == [adicionar_tarefa]
    assert agente_03_radar.tools == [listar_tarefas, listar_quadros]
    assert agente_04_fluxo.tools == [mudar_status_tarefa]
    assert agente_05_governanca.tools == [remover_tarefa]