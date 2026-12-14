<div align="center">
  <img src="assets/logo.svg" alt="ARA 432 Regressa" width="590" />
  <br /><br />
  <strong>Uma mudança no código. Um plano de testes para acompanhá-la.</strong>
  <p>O ARA 432 lê seu <code>git diff</code>, prioriza riscos de regressão e sugere cenários concretos para revisar.</p>
  <p><a href="#primeiros-passos">Primeiros passos</a> · <a href="#como-ele-pensa">Como funciona</a> · <a href="#saídas-e-ci">Relatórios e CI</a></p>
</div>

<div align="center">
  <img src="assets/scan-demo.gif" alt="Animação ilustrativa do plano de regressão sendo exibido" width="960" />
  <br /><sub>Animação ilustrativa baseada no relatório do exemplo reproduzível.</sub>
</div>

---

## O que é o Regressa?

**ARA 432 — Regressa** é um agente local de apoio a testes. Ele cruza o tamanho e o tipo da mudança com indícios no diff, símbolos Python alterados e nomes de testes já existentes. Entrega um plano ordenado por prioridade em vez de prometer que uma alteração está segura.

<div align="center"><img src="assets/terminal-preview.png" alt="Prévia ilustrativa do relatório no terminal" width="960" /></div>

| Entrada | O que o agente faz |
| :--- | :--- |
| **Alterações locais** | Compara `HEAD` ao workspace e inclui arquivos ainda não rastreados. |
| **Index** | Examina apenas mudanças preparadas com `git add`. |
| **Dois refs** | Analisa o intervalo entre commits, tags ou branches escolhidos. |
| **Plano** | Ordena arquivos por prioridade, lista razões e sugere testes para o caminho principal, erros e limites. |
| **Exportação** | Emite texto para terminal, Markdown ou JSON para automação. |

## Primeiros passos

Requisitos: **Python 3.11+** e **Git**. Sem chave de API, sem dependências de execução e sem envio do código para serviços externos.

```bash
python -m pip install -e .
ara432 scan /caminho/do/seu/projeto
```

Para experimentar com um repositório sintético criado e descartado pelo próprio exemplo:

```bash
python examples/demo.py
```

O resultado desse exemplo também está em [`examples/sample-report.md`](examples/sample-report.md).

### Escolha o diff

```bash
# Mudanças locais em relação a HEAD, incluindo não rastreados
ara432 scan . --mode working

# Somente mudanças preparadas
ara432 scan . --mode staged

# Compare dois refs
ara432 scan . --mode range --base main --head feature/minha-branch
```

## Como ele pensa

<div align="center"><img src="assets/grafico.svg" alt="Diagrama: git diff, análise e plano de testes" width="960" /></div>

```mermaid
flowchart LR
  A[Git diff] --> B[Arquivos e hunks]
  B --> C[Símbolos e testes próximos]
  C --> D[Prioridade e cenários]
  D --> E[Terminal · Markdown · JSON]
```

O ARA 432 usa uma pontuação explicável: mudanças em código e configuração recebem atenção maior; termos ligados a acesso, pagamento, validação, exclusão e dados sensíveis elevam a prioridade. Mudanças grandes e substituições contam como sinais adicionais. Em Python, ele usa `ast` para localizar funções e classes tocadas pelas linhas adicionadas. Para encontrar testes, compara nomes de arquivos; isso **não prova cobertura**. Arquivos grandes ou binários são tratados pelo tipo e pelo estado do Git, sem leitura integral.

## Saídas e CI

```bash
ara432 scan . --format markdown --output plano-regressao.md
ara432 scan . --format json --output plano-regressao.json
ara432 scan . --mode range --base HEAD~1 --head HEAD --fail-on alta
```

`--fail-on alta` retorna **2** se houver ao menos uma mudança de prioridade alta; `--fail-on média` retorna **2** para média ou alta. Retorno **1** indica erro de leitura ou escrita; **0**, análise concluída sem atingir o limiar. O `argparse` também usa **2** para argumentos inválidos. O agente nunca executa os testes sugeridos.

Para verificar este projeto:

```bash
python -m unittest discover -s tests -v
python -m compileall -q ara432 tests
```

O workflow do GitHub (`.github/workflows/ci.yml`, em `ubuntu-24.04`) executa essas verificações — mais a instalação editável e o exemplo reproduzível — em push e pull request. Os testes criam repositórios temporários para cobrir alterações locais, staged, comparação entre commits, arquivos com espaços e repositórios ainda sem commit.

## Privacidade

O Regressa roda **100% local**: não pede chave de API, não faz chamadas de rede e não envia seu código para nenhum serviço. Ele apenas executa comandos `git` no repositório indicado e lê os arquivos Python alterados para mapear símbolos via `ast`. O relatório não inclui trechos do código — só caminhos, prioridades, razões e nomes de símbolos e testes próximos (revise mesmo assim antes de compartilhar, pois nomes podem ser sensíveis).

## Limites

- A pontuação é **heurística**, não uma medida de probabilidade de falha.
- O agente não lê a semântica de JavaScript, Go ou outras linguagens em AST nesta versão; nesses casos usa extensão, diff e nomes de arquivos.
- Os símbolos Python são mapeados a partir do arquivo atual no workspace; em comparação histórica, podem divergir do conteúdo do ref analisado.
- O relatório não inclui trechos do código alterado. Ainda assim, nomes de caminhos e símbolos podem ser sensíveis; revise antes de compartilhar.

## Estrutura

```text
ara432/
├── ara432/            # pacote Python (CLI + analisador, zero dependências)
│   ├── cli.py         # comando `ara432 scan`
│   └── analyzer.py    # leitura do diff, pontuação e relatórios
├── tests/             # testes unitários (unittest)
├── examples/          # exemplo reproduzível e relatório de amostra
├── assets/            # logo, GIF, print e diagrama
└── .github/workflows/ # CI (ci.yml)
```

Histórico de mudanças em [`CHANGELOG.md`](CHANGELOG.md).

## Licença

[MIT](LICENSE) © [allyxzs](https://github.com/allyxzs)

<div align="center"><sub>Feito por <a href="https://github.com/allyxzs">allyxzs</a> · ARA 432 · MIT</sub></div>
