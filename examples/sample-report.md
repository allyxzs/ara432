# ARA 432 — Plano de regressão

**Modo:** working · **Arquivos:** 2 · **Alta:** 1 · **Média:** 0 · **Baixa:** 1

Sugestões heurísticas. Nenhum teste foi executado pelo agente.

## src/billing.py · ALTA (73/100)

Estado `M` · +2 / -0

**Por quê:** Código executável foi alterado. O diff toca termos ligados a acesso, dados ou operações sensíveis.

**Testes sugeridos:**
- Cubra o caminho principal e um caso de erro na parte alterada.
- Verifique entradas limites e comportamento anterior.
- Teste autorização, recusa de entrada inválida e ausência de efeitos indevidos.
- Priorize os símbolos alterados: `charge`.
- Reexecute os testes relacionados encontrados no repositório.

**Testes próximos:** `tests/test_billing.py`

## README.md · BAIXA (22/100)

Estado `?` · +1 / -0

**Por quê:** Mudança de documentação. Arquivo não rastreado, adicionado ou removido.

**Testes sugeridos:**
- Confira exemplos e comandos documentados contra o comportamento atual.
- Confira referências e integração do arquivo com o restante do projeto.

