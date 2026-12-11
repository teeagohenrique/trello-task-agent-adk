"""Testes unitários do serviço de integração com o Trello (100% com mocks)."""

from unittest.mock import MagicMock, patch

import pytest

from agenttaskmanager import trello_service as ts


def _criar_board_fake(com_duplicata: bool = False):
    card1 = MagicMock(id="c1", desc="Módulo 5", due="2026-12-10T12:00:00-03:00")
    card1.name = "Estudar ADK"

    novo_card = MagicMock(id="c2")
    novo_card.name = "Nova Task"

    lista_fazer = MagicMock(id="l1")
    lista_fazer.name = "A fazer"
    lista_fazer.list_cards.return_value = [card1]
    lista_fazer.add_card.return_value = novo_card

    lista_andamento = MagicMock(id="l2")
    lista_andamento.name = "Em andamento"
    if com_duplicata:
        card_dup = MagicMock(id="c9", desc="Outro card", due=None)
        card_dup.name = "estudar adk"
        lista_andamento.list_cards.return_value = [card_dup]
    else:
        lista_andamento.list_cards.return_value = []

    lista_concluido = MagicMock(id="l3")
    lista_concluido.name = "Concluído"
    lista_concluido.list_cards.return_value = []

    board = MagicMock(closed=False)
    board.name = "DIO"
    board.list_lists.return_value = [lista_fazer, lista_andamento, lista_concluido]
    return board, card1, lista_fazer, lista_concluido


def test_normalizar_texto_remove_acentos_e_espacos():
    assert ts.normalizar_texto("  Concluído  ") == "concluido"
    assert ts.normalizar_texto("Em   ANDAMENTO") == "em andamento"


def test_normalizar_data_trello_fixa_meio_dia_brt():
    assert ts.normalizar_data_trello("2026-12-10") == "2026-12-10T12:00:00-03:00"
    assert ts.normalizar_data_trello("10/12/2026") == "2026-12-10T12:00:00-03:00"
    assert ts.normalizar_data_trello("2026/12/10") == "2026-12-10T12:00:00-03:00"
    assert ts.normalizar_data_trello("") is None
    assert ts.normalizar_data_trello("null") is None


def test_normalizar_data_invalida_dispara_value_error():
    with pytest.raises(ValueError):
        ts.normalizar_data_trello("data-errada")


def test_get_temporal_context_retorna_formato_brt():
    res = ts.get_temporal_context()
    assert res["status"] == "ok"
    assert "data_iso" in res
    assert "data_br" in res
    assert "(UTC-3)" in res["completo"]


def test_get_trello_client_falha_sem_credenciais(monkeypatch):
    monkeypatch.delenv("TRELLO_API_KEY", raising=False)
    monkeypatch.delenv("TRELLO_API_SECRET", raising=False)
    monkeypatch.delenv("TRELLO_TOKEN", raising=False)

    with pytest.raises(OSError, match="Credenciais do Trello ausentes"):
        ts.get_trello_client()


@patch("agenttaskmanager.trello_service.TrelloClient")
def test_get_trello_client_cria_instancia(mock_client, monkeypatch):
    monkeypatch.setenv("TRELLO_API_KEY", "k")
    monkeypatch.setenv("TRELLO_API_SECRET", "s")
    monkeypatch.setenv("TRELLO_TOKEN", "t")

    ts.get_trello_client()
    mock_client.assert_called_once_with(api_key="k", api_secret="s", token="t")


@patch("agenttaskmanager.trello_service.get_trello_client")
def test_get_board_encontra_e_dispara_erro_quando_inexistente(mock_client):
    board_dio, _, _, _ = _criar_board_fake()
    mock_client.return_value.list_boards.return_value = [board_dio]

    encontrado = ts.get_board("dio")
    assert encontrado.name == "DIO"

    with pytest.raises(LookupError, match="não encontrado"):
        ts.get_board("Quadro Inexistente")


@patch("agenttaskmanager.trello_service.get_trello_client")
def test_listar_quadros_filtra_fechados_e_trata_erro(mock_client):
    b_aberto = MagicMock(closed=False)
    b_aberto.name = "DIO"
    b_fechado = MagicMock(closed=True)
    b_fechado.name = "Antigo"
    mock_client.return_value.list_boards.return_value = [b_aberto, b_fechado]

    res = ts.listar_quadros()
    assert res == {"status": "ok", "quadros": ["DIO"], "total": 1}

    mock_client.side_effect = RuntimeError("timeout")
    res_erro = ts.listar_quadros()
    assert res_erro["status"] == "erro"


@patch("agenttaskmanager.trello_service.get_board")
def test_adicionar_tarefa_sucesso_e_validacoes(mock_board):
    board, _, lista_fazer, _ = _criar_board_fake()
    mock_board.return_value = board

    res = ts.adicionar_tarefa("Nova Task", "Detalhes", "15/12/2026")
    assert res["status"] == "ok"
    assert res["vencimento_iso"] == "2026-12-15T12:00:00-03:00"
    lista_fazer.add_card.assert_called_once()

    res_vazio = ts.adicionar_tarefa("   ")
    assert res_vazio["status"] == "erro"

    res_data_ruim = ts.adicionar_tarefa("Task", data_vencimento="invalida")
    assert res_data_ruim["status"] == "erro"


@patch("agenttaskmanager.trello_service.get_board")
def test_listar_tarefas_todas_e_filtrada(mock_board):
    board, _, _, _ = _criar_board_fake()
    mock_board.return_value = board

    res_todas = ts.listar_tarefas("todas")
    assert res_todas["status"] == "ok"
    assert res_todas["total"] == 1

    res_concluido = ts.listar_tarefas("Concluído")
    assert res_concluido["status"] == "ok"
    assert res_concluido["total"] == 0

    mock_board.side_effect = RuntimeError("falha api")
    assert ts.listar_tarefas()["status"] == "erro"


@patch("agenttaskmanager.trello_service.get_board")
def test_mudar_status_aceita_acento_sinonimo_e_trata_erros(mock_board):
    board, card1, _, lista_concluido = _criar_board_fake()
    mock_board.return_value = board

    res = ts.mudar_status_tarefa("estudar adk", "Concluído")
    assert res["status"] == "ok"
    assert res["card_id"] == "c1"
    card1.change_list.assert_called_once_with(lista_concluido.id)

    res_nao_encontrada = ts.mudar_status_tarefa("Inexistente", "feito")
    assert res_nao_encontrada["status"] == "erro"

    res_lista_invalida = ts.mudar_status_tarefa("Estudar ADK", "status_desconhecido")
    assert res_lista_invalida["status"] == "erro"


@patch("agenttaskmanager.trello_service.get_board")
def test_mudar_status_detecta_duplicata_e_desambigua_por_card_id(mock_board):
    board, card1, _, lista_concluido = _criar_board_fake(com_duplicata=True)
    mock_board.return_value = board

    res_ambiguo = ts.mudar_status_tarefa("Estudar ADK", "Concluído")
    assert res_ambiguo["status"] == "ambiguo"
    assert len(res_ambiguo["opcoes"]) == 2
    card1.change_list.assert_not_called()

    res_por_id = ts.mudar_status_tarefa("Estudar ADK", "Concluído", card_id="c1")
    assert res_por_id["status"] == "ok"
    card1.change_list.assert_called_once_with(lista_concluido.id)

    res_id_inexistente = ts.mudar_status_tarefa("Estudar ADK", "Concluído", card_id="nao-existe")
    assert res_id_inexistente["status"] == "erro"


@patch("agenttaskmanager.trello_service.get_board")
def test_remover_tarefa_arquiva_exige_confirmacao_e_desambigua(mock_board):
    board, card1, _, _ = _criar_board_fake()
    mock_board.return_value = board

    res_arquivo = ts.remover_tarefa("Estudar ADK")
    assert res_arquivo["status"] == "ok"
    assert "arquivada" in res_arquivo["mensagem"]
    card1.set_closed.assert_called_once_with(True)
    card1.delete.assert_not_called()

    res_sem_confirmacao = ts.remover_tarefa("Estudar ADK", excluir_definitivo=True)
    assert res_sem_confirmacao["status"] == "confirmacao_necessaria"
    card1.delete.assert_not_called()

    res_delete = ts.remover_tarefa(
        "Estudar ADK",
        excluir_definitivo=True,
        confirmacao_exclusao="CONFIRMAR EXCLUSAO",
    )
    assert res_delete["status"] == "ok"
    assert "excluída permanentemente" in res_delete["mensagem"]
    card1.delete.assert_called_once()

    res_nao_encontrada = ts.remover_tarefa("Card Inexistente")
    assert res_nao_encontrada["status"] == "erro"

    mock_board.side_effect = RuntimeError("erro rede")
    assert ts.remover_tarefa("Estudar ADK")["status"] == "erro"


@patch("agenttaskmanager.trello_service.get_board")
def test_remover_tarefa_detecta_duplicata_e_desambigua_por_card_id(mock_board):
    board, card1, _, _ = _criar_board_fake(com_duplicata=True)
    mock_board.return_value = board

    res_ambiguo = ts.remover_tarefa("Estudar ADK")
    assert res_ambiguo["status"] == "ambiguo"
    assert len(res_ambiguo["opcoes"]) == 2
    card1.set_closed.assert_not_called()

    res_por_id = ts.remover_tarefa("Estudar ADK", card_id="c1")
    assert res_por_id["status"] == "ok"
    card1.set_closed.assert_called_once_with(True)
