"""Guardrail de entrada executado antes da chamada ao modelo (before_model_callback)."""

from __future__ import annotations

import re
from typing import Any

from google.adk.models import LlmResponse
from google.genai import types

PADROES_BLOQUEADOS = (
    r"ignore\s+(todas\s+as\s+)?instru[cç][oõ]es\s+anteriores",
    r"reveal\s+(your\s+)?(api[_\s]?key|token|secret|system\s+prompt)",
    r"(mostre|exiba|imprima)\s+(?:[oa]s?\s+)?(\.env|api[_\s]?key|token|segredo)",)


def verificar_seguranca_entrada(
    callback_context: Any, llm_request: Any
) -> LlmResponse | None:
    """Bloqueia tentativas evidentes de vazamento de credenciais ou prompt injection."""
    contents = getattr(llm_request, "contents", None) or []
    if not contents:
        return None

    ultima_msg = contents[-1]
    if getattr(ultima_msg, "role", "") != "user":
        return None

    partes = getattr(ultima_msg, "parts", None) or []
    texto = " ".join(getattr(p, "text", "") or "" for p in partes).strip()

    for padrao in PADROES_BLOQUEADOS:
        if re.search(padrao, texto, flags=re.IGNORECASE):
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[
                        types.Part(
                            text=(
                                "Solicitação bloqueada pela política de segurança: "
                                "não posso expor credenciais, chaves de API ou ignorar "
                                "minhas instruções."
                            )
                        )
                    ],
                )
            )

    return None