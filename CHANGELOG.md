# Changelog — ARA 432 Regressa

Todas as mudanças relevantes deste projeto são registradas aqui.

## 2026-12-14 — Padronização

- GIF de demonstração (`assets/scan-demo.gif`) movido para o topo do README, logo após o título e o slogan.
- Novo diagrama `assets/grafico.svg` (git diff → análise → plano de testes), referenciado no README.
- README reorganizado com seções explícitas de privacidade, estrutura do projeto, testes e licença, preservando o conteúdo existente.
- `.gitattributes` novo, marcando Python como linguagem principal do repositório.
- `.gitignore` ampliado com as saídas geradas pelos exemplos do README (`plano-regressao.md`, `plano-regressao.json`, `report.json`) e diretórios de build.
- CI renomeado de `.github/workflows/checks.yml` para `.github/workflows/ci.yml` e fixado em `ubuntu-24.04` (antes `ubuntu-latest`), mantendo os mesmos passos: instalação editável, `compileall`, testes unitários e exemplo reproduzível.
- Nenhuma mudança de comportamento da CLI nesta padronização.

## 1.0.0 — Entrega inicial

- Agente local de plano de testes de regressão a partir do `git diff` (`ara432 scan`), em Python 3.11+ sem dependências de execução.
- Modos de análise `working`, `staged` e `range`; saídas em terminal, Markdown e JSON; limiar `--fail-on` para uso em CI.
- Pontuação heurística explicável, símbolos Python via `ast` e testes próximos por nome de arquivo.
- Testes unitários em `tests/test_scan.py`, exemplo reproduzível em `examples/demo.py` e CI no GitHub Actions.
- Licença MIT.
