# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| 1.0.x | Yes |
| < 1.0 | No |

## Reporting a Vulnerability

Please do not open public GitHub issues for security vulnerabilities.

Report vulnerabilities privately through GitHub Security Advisories:
- https://github.com/teeagohenrique/trello-task-agent-adk/security/advisories/new

Include in your report:
- A clear description of the vulnerability and potential impact;
- Minimal steps to reproduce the issue;
- Suggested remediation, if available.

## Disclosure Policy

- Initial acknowledgement will be provided within **72 hours** of receiving the report.
- Confirmed vulnerabilities will be fixed privately and disclosed in a coordinated release once a patch is available.
- No public disclosure should occur before a fix is published.

## Security Practices

- Google AI Studio and Trello credentials are stored exclusively in local environment variables (`agenttaskmanager/.env`), ignored by `.gitignore`.
- User inputs are inspected by a deterministic `before_model_callback` guardrail before reaching the model.
- Trello card removal defaults to reversible archiving (`excluir_definitivo=False`) and requires explicit confirmation for permanent deletion.
- Automated scanning runs continuously via CodeQL, OpenSSF Scorecard, and Dependabot.
