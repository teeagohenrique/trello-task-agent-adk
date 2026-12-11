"""Serviço modular de integração com o Trello para o agente Google ADK."""

from __future__ import annotations

import os
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any

from dotenv import load_dotenv
from trello import TrelloClient

load_dotenv()

# Fuso padrão de Brasília (UTC-3). Evita dependência do pacote tzdata no Windows.
BRT = timezone(timedelta(hours=-3))

CONFIRMACAO_EXCLUSAO_CANONICA = "confirmar exclusao"

STATUS_ALIASES: dict[str, str] = {
    "a fazer": "a fazer",
    "afazer": "a fazer",
    "pendente": "a fazer",
    "todo": "a fazer",
    "to do": "a fazer",
    "em andamento": "em andamento",
    "andamento": "em andamento",
    "fazendo": "em andamento",
    "doing": "em andamento",
    "em progresso": "em andamento",
    "concluido": "concluido",
    "concluida": "concluido",
    "feito": "concluido",
    "feita": "concluido",
    "finalizado": "concluido",
    "finalizada": "concluido",
    "done": "concluido",
}


def normalizar_texto(texto: str) -> str:
    """Remove acentos, espaços extras e converte para minúsculas."""
    sem_acento = "".join(
        ch for ch in unicodedata.normalize("NFKD", texto.strip())
        if not unicodedata.combining(ch)
    )
    return " ".join(sem_acento.lower().split())


def normalizar_data_trello(data_str: str) -> str | None:
    """Converte 'YYYY-MM-DD' ou 'DD/MM/YYYY' para ISO-8601 às 12:00 BRT.

    Sem horário, a API do Trello interpreta como 00:00 UTC, que vira 21:00
    do dia anterior no fuso de Brasília (UTC-3). Fixar 12:00 BRT dá 12h
    de margem segura para ambos os lados.
    """
    if not data_str or data_str.strip().lower() in {"null", "none", ""}:
        return None

    bruto = data_str.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(bruto, fmt)
            dt_seguro = dt.replace(hour=12, minute=0, second=0, tzinfo=BRT)
            return dt_seguro.isoformat()
        except ValueError:
            continue

    raise ValueError(
        f"Formato de data inválido: '{data_str}'. "
        "Use YYYY-MM-DD (ex.: 2026-12-10) ou DD/MM/YYYY."
    )


def get_temporal_context() -> dict[str, str]:
    """Retorna data e hora atuais no fuso de Brasília (UTC-3)."""
    agora = datetime.now(BRT)
    return {
        "status": "ok",
        "data_iso": agora.strftime("%Y-%m-%d"),
        "data_br": agora.strftime("%d/%m/%Y"),
        "hora": agora.strftime("%H:%M:%S"),
        "completo": agora.strftime("%d/%m/%Y %H:%M:%S (UTC-3)"),
    }


def get_trello_client() -> TrelloClient:
    """Cria e valida uma instância única de TrelloClient usando variáveis do .env."""
    api_key = os.getenv("TRELLO_API_KEY")
    api_secret = os.getenv("TRELLO_API_SECRET")
    token = os.getenv("TRELLO_TOKEN")

    faltando = [
        nome
        for nome, val in [
            ("TRELLO_API_KEY", api_key),
            ("TRELLO_API_SECRET", api_secret),
            ("TRELLO_TOKEN", token),
        ]
        if not val
    ]
    if faltando:
        raise OSError(
            f"Credenciais do Trello ausentes no .env: {', '.join(faltando)}."
        )

    return TrelloClient(api_key=api_key, api_secret=api_secret, token=token)


def get_board(board_name: str = "") -> Any:
    """Localiza um quadro no Trello pelo nome (insensível a acentos e maiúsculas)."""
    alvo = board_name.strip() or os.getenv("TRELLO_DEFAULT_BOARD", "DIO")
    alvo_norm = normalizar_texto(alvo)
    client = get_trello_client()
    boards = client.list_boards()

    for board in boards:
        if normalizar_texto(board.name) == alvo_norm:
            return board

    nomes_disponiveis = [b.name for b in boards]
    raise LookupError(
        f"Quadro '{alvo}' não encontrado. Quadros disponíveis: {nomes_disponiveis}."
    )


def _resolver_lista(board: Any, status_informado: str) -> Any:
    """Encontra a lista do quadro correspondente ao status informado."""
    chave_norm = normalizar_texto(status_informado)
    canonico = STATUS_ALIASES.get(chave_norm, chave_norm)
    listas = board.list_lists()

    for lista in listas:
        if normalizar_texto(lista.name) == canonico:
            return lista

    disponiveis = [lista.name for lista in listas]
    raise LookupError(
        f"Status/lista '{status_informado}' não encontrada no quadro '{board.name}'. "
        f"Listas disponíveis: {disponiveis}."
    )


def _localizar_cards(
    board: Any, nome_da_task: str, card_id: str = ""
) -> list[tuple[Any, Any]]:
    """Localiza cards por ID exato (prioridade) ou por nome normalizado."""
    id_limpo = card_id.strip()
    alvo_norm = normalizar_texto(nome_da_task)
    encontrados: list[tuple[Any, Any]] = []

    for lista in board.list_lists():
        for card in lista.list_cards():
            if id_limpo:
                if str(card.id) == id_limpo:
                    return [(lista, card)]
            elif normalizar_texto(card.name) == alvo_norm:
                encontrados.append((lista, card))

    return encontrados


def listar_quadros() -> dict[str, Any]:
    """Lista os nomes dos quadros abertos disponíveis na conta do Trello."""
    try:
        client = get_trello_client()
        nomes = [
            b.name for b in client.list_boards() if not getattr(b, "closed", False)
        ]
        return {"status": "ok", "quadros": nomes, "total": len(nomes)}
    except Exception as exc:
        return {"status": "erro", "mensagem": f"Falha ao listar quadros: {exc}"}


def adicionar_tarefa(
    nome: str,
    descricao: str = "",
    data_vencimento: str = "",
    board_name: str = "",
) -> dict[str, Any]:
    """Cria um card na lista 'A fazer' do quadro informado (padrão: DIO).

    Args:
        nome: Título objetivo da tarefa.
        descricao: Detalhes adicionais da tarefa (opcional).
        data_vencimento: Data em YYYY-MM-DD ou DD/MM/YYYY (opcional).
        board_name: Nome do quadro no Trello (opcional; padrão 'DIO').
    """
    try:
        if not nome or not nome.strip():
            return {"status": "erro", "mensagem": "O nome da tarefa não pode ficar vazio."}

        board = get_board(board_name)
        lista_a_fazer = _resolver_lista(board, "a fazer")
        due_iso = normalizar_data_trello(data_vencimento)

        card = lista_a_fazer.add_card(
            name=nome.strip(),
            desc=descricao.strip(),
            due=due_iso if due_iso else "null",
        )
        return {
            "status": "ok",
            "mensagem": (
                f"Tarefa '{card.name}' criada em '{lista_a_fazer.name}' "
                f"no quadro '{board.name}'."
            ),
            "card_id": card.id,
            "vencimento_iso": due_iso,
        }
    except Exception as exc:
        return {"status": "erro", "mensagem": f"Falha ao adicionar tarefa: {exc}"}


def listar_tarefas(status: str = "todas", board_name: str = "") -> dict[str, Any]:
    """Lista todas as tarefas de um quadro ou filtra por status (aceita acentos e sinônimos).

    Args:
        status: 'todas', 'A fazer', 'Em andamento' ou 'Concluído' (e variações).
        board_name: Nome do quadro no Trello (opcional; padrão 'DIO').
    """
    try:
        board = get_board(board_name)
        status_norm = normalizar_texto(status)
        alvo_canonico = STATUS_ALIASES.get(status_norm, status_norm)

        tarefas: list[dict[str, Any]] = []
        for lista in board.list_lists():
            lista_norm = normalizar_texto(lista.name)
            if alvo_canonico == "todas" or lista_norm == alvo_canonico:
                for card in lista.list_cards():
                    tarefas.append({
                        "id": card.id,
                        "nome": card.name,
                        "descricao": card.desc,
                        "vencimento": card.due,
                        "status": lista.name,
                    })

        return {
            "status": "ok",
            "quadro": board.name,
            "filtro": status,
            "total": len(tarefas),
            "tarefas": tarefas,
        }
    except Exception as exc:
        return {"status": "erro", "mensagem": f"Falha ao listar tarefas: {exc}"}


def mudar_status_tarefa(
    nome_da_task: str,
    novo_status: str,
    board_name: str = "",
    card_id: str = "",
) -> dict[str, Any]:
    """Move um card para outra lista (A fazer, Em andamento, Concluído) aceitando acentos.

    Args:
        nome_da_task: Nome do card (insensível a acento/maiúsculas).
        novo_status: Novo status desejado (ex.: 'Em andamento', 'Concluído', 'feito').
        board_name: Nome do quadro no Trello (opcional; padrão 'DIO').
        card_id: ID único do card para desambiguar tarefas com o mesmo nome (opcional).
    """
    try:
        board = get_board(board_name)
        lista_destino = _resolver_lista(board, novo_status)
        encontrados = _localizar_cards(board, nome_da_task, card_id=card_id)

        if not encontrados:
            alvo_desc = f"ID '{card_id}'" if card_id.strip() else f"'{nome_da_task}'"
            return {
                "status": "erro",
                "mensagem": f"Tarefa {alvo_desc} não encontrada no quadro '{board.name}'.",
            }

        if len(encontrados) > 1:
            return {
                "status": "ambiguo",
                "mensagem": (
                    f"Mais de uma tarefa encontrada com o nome '{nome_da_task}' no quadro "
                    f"'{board.name}'. Informe o card_id desejado."
                ),
                "opcoes": [
                    {"id": card.id, "nome": card.name, "status": lista.name}
                    for lista, card in encontrados
                ],
            }

        lista_origem, card = encontrados[0]
        card.change_list(lista_destino.id)
        return {
            "status": "ok",
            "card_id": card.id,
            "mensagem": (
                f"'{card.name}' movida de '{lista_origem.name}' para "
                f"'{lista_destino.name}' no quadro '{board.name}'."
            ),
        }
    except Exception as exc:
        return {"status": "erro", "mensagem": f"Falha ao mudar status da tarefa: {exc}"}


def remover_tarefa(
    nome_da_task: str,
    excluir_definitivo: bool = False,
    board_name: str = "",
    card_id: str = "",
    confirmacao_exclusao: str = "",
) -> dict[str, Any]:
    """Remove uma tarefa do quadro (arquiva por padrão; exclusão exige confirmação explícita).

    Args:
        nome_da_task: Nome do card a ser arquivado ou excluído.
        excluir_definitivo: Se False (padrão), arquiva o card. Se True, exige confirmacao_exclusao.
        board_name: Nome do quadro no Trello (opcional; padrão 'DIO').
        card_id: ID único do card para desambiguar tarefas com o mesmo nome (opcional).
        confirmacao_exclusao: Deve ser 'CONFIRMAR EXCLUSAO' quando excluir_definitivo=True.
    """
    try:
        if excluir_definitivo and (
            normalizar_texto(confirmacao_exclusao) != CONFIRMACAO_EXCLUSAO_CANONICA
        ):
            return {
                "status": "confirmacao_necessaria",
                "mensagem": (
                    "Exclusão permanente bloqueada pela camada de execução: "
                    "informe confirmacao_exclusao='CONFIRMAR EXCLUSAO' após confirmação "
                    "explícita do usuário."
                ),
            }

        board = get_board(board_name)
        encontrados = _localizar_cards(board, nome_da_task, card_id=card_id)

        if not encontrados:
            alvo_desc = f"ID '{card_id}'" if card_id.strip() else f"'{nome_da_task}'"
            return {
                "status": "erro",
                "mensagem": f"Tarefa {alvo_desc} não encontrada no quadro '{board.name}'.",
            }

        if len(encontrados) > 1:
            return {
                "status": "ambiguo",
                "mensagem": (
                    f"Mais de uma tarefa encontrada com o nome '{nome_da_task}' no quadro "
                    f"'{board.name}'. Informe o card_id desejado."
                ),
                "opcoes": [
                    {"id": card.id, "nome": card.name, "status": lista.name}
                    for lista, card in encontrados
                ],
            }

        _, card = encontrados[0]
        if excluir_definitivo:
            card.delete()
            acao = "excluída permanentemente"
        else:
            card.set_closed(True)
            acao = "arquivada com segurança"

        return {
            "status": "ok",
            "card_id": card.id,
            "mensagem": f"Tarefa '{card.name}' {acao} do quadro '{board.name}'.",
        }
    except Exception as exc:
        return {"status": "erro", "mensagem": f"Falha ao remover tarefa: {exc}"}
