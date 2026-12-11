# Política de Segurança

## Reportando Vulnerabilidades

Se você identificar alguma vulnerabilidade de segurança neste repositório, não abra uma Issue pública. Reporte de forma privada pela aba **Security -> Advisories -> Report a vulnerability** no GitHub ou entre em contato diretamente com o mantenedor do repositório.

Inclua na mensagem:
- Descrição clara do problema e impacto potencial;
- Passos mínimos para reprodução;
- Sugestão de mitigação, se aplicável.

## Práticas de Segurança Adotadas

- Credenciais do Google AI Studio e do Trello são mantidas exclusivamente em variáveis de ambiente locais (`agenttaskmanager/.env`), ignoradas pelo `.gitignore`.
- Entradas de usuário passam por guardrail determinístico (`before_model_callback`) antes de chegar ao modelo.
- Remoções de cards no Trello arquivam por padrão (`excluir_definitivo=False`), exigindo confirmação explícita para exclusão permanente.
- Dependências e workflows passam por varredura automatizada com CodeQL, OpenSSF Scorecard e Dependabot.
