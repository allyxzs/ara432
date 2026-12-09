"""Read-only Git diff analysis. No repository code is executed."""
from __future__ import annotations

import ast
import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
SOURCE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".java", ".rs", ".rb", ".php", ".c", ".cpp", ".cs"}
CONFIG_NAMES = {"pyproject.toml", "package.json", "requirements.txt", "go.mod", "Cargo.toml", "Dockerfile", "docker-compose.yml"}
SENSITIVE = re.compile(r"\b(auth|password|token|secret|permission|role|payment|billing|checkout|delete|remove|migrat|encrypt|validat|session|csrf|sql)\w*\b", re.I)
TEST_NAME = re.compile(r"(^|/)(tests?|specs?)/|(^|/)(test_[^/]+|[^/]+[._](test|spec))\.", re.I)
DOC_EXT = {".md", ".rst", ".txt"}


class ScanError(Exception):
    pass


@dataclass
class Change:
    path: str
    status: str
    additions: int
    deletions: int
    lines: list[int]
    symbols: list[str]
    priority: str
    score: int
    reasons: list[str]
    scenarios: list[str]
    related_tests: list[str]


def _git(repo: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=False, timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise ScanError("Git indisponível ou demorou demais para responder.") from exc
    if result.returncode:
        raise ScanError(result.stderr.decode("utf-8", "replace").strip() or "Git não conseguiu ler o repositório.")
    return result.stdout


def _inside(repo: Path, path: str) -> Path | None:
    target = (repo / path).resolve()
    try:
        target.relative_to(repo.resolve())
    except ValueError:
        return None
    return target


def _changed(repo: Path, mode: str, base: str, head: str) -> list[tuple[str, str]]:
    if mode == "range":
        raw = _git(repo, "diff", "--name-status", "-z", "--find-renames", base, head, "--")
    elif mode == "staged":
        raw = _git(repo, "diff", "--cached", "--name-status", "-z", "--find-renames", "--")
    else:
        head_exists = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "HEAD"], capture_output=True, check=False, timeout=10).returncode == 0
        if not head_exists:
            known = _git(repo, "ls-files", "-z").decode("utf-8", "surrogateescape")
            other = _git(repo, "ls-files", "--others", "--exclude-standard", "-z").decode("utf-8", "surrogateescape")
            return [(p, "?") for p in (known + other).split("\0") if p]
        raw = _git(repo, "diff", "HEAD", "--name-status", "-z", "--find-renames", "--")
    chunks = raw.decode("utf-8", "surrogateescape").split("\0")
    results: list[tuple[str, str]] = []
    i = 0
    while i < len(chunks) and chunks[i]:
        status = chunks[i]
        if status[0] in "RC":
            if i + 2 >= len(chunks): raise ScanError("Saída do Git incompleta.")
            path = chunks[i + 2]
            i += 3
        else:
            if i + 1 >= len(chunks): raise ScanError("Saída do Git incompleta.")
            path = chunks[i + 1]
            i += 2
        results.append((path, status))
    if mode == "working":
        extras = _git(repo, "ls-files", "--others", "--exclude-standard", "-z")
        results.extend((p, "?") for p in extras.decode("utf-8", "surrogateescape").split("\0") if p)
    return list(dict.fromkeys(results))


def _patch(repo: Path, path: str, status: str, mode: str, base: str, head: str) -> str:
    if status == "?":
        target = _inside(repo, path)
        if target is None or not target.is_file(): return ""
        try:
            if target.stat().st_size > 200_000: return ""
            lines = target.read_text(encoding="utf-8").splitlines()
            return "@@ -0,0 +1,%d @@\n%s" % (len(lines), "\n".join("+" + line for line in lines))
        except (UnicodeError, OSError):
            return ""
    args = ["diff", "--no-ext-diff", "--no-textconv", "--unified=0", "--no-color"]
    if mode == "range": args += [base, head]
    elif mode == "staged": args += ["--cached"]
    else: args += ["HEAD"]
    return _git(repo, *args, "--", path).decode("utf-8", "replace")


def _hunks(patch: str) -> tuple[int, int, list[int], str]:
    additions = deletions = 0
    changed_lines: list[int] = []
    evidence: list[str] = []
    line_number = None
    for line in patch.splitlines():
        hunk = HUNK.match(line)
        if hunk:
            line_number = int(hunk.group(1))
        elif line.startswith("+") and not line.startswith("+++"):
            additions += 1
            if line_number is not None and len(changed_lines) < 1500: changed_lines.append(line_number)
            line_number = line_number + 1 if line_number is not None else None
            evidence.append(line[1:][:500])
        elif line.startswith("-") and not line.startswith("---"):
            deletions += 1
            evidence.append(line[1:][:500])
        elif line.startswith(" ") and line_number is not None:
            line_number += 1
    return additions, deletions, changed_lines, "\n".join(evidence[:500])


def _symbols(repo: Path, path: str, lines: list[int]) -> list[str]:
    if Path(path).suffix != ".py" or not lines: return []
    target = _inside(repo, path)
    if target is None or not target.is_file() or target.stat().st_size > 500_000: return []
    try:
        tree = ast.parse(target.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeError, OSError):
        return []
    found: set[str] = set()
    def visit(node: ast.AST, prefix: str = "") -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = prefix + child.name
                if any(child.lineno <= n <= (child.end_lineno or child.lineno) for n in lines): found.add(name)
                visit(child, name + ".")
            else: visit(child, prefix)
    visit(tree)
    return sorted(found, key=lambda x: (x.count("."), x))[:8]


def _related(path: str, available: set[str]) -> list[str]:
    source = Path(path)
    stem = source.stem
    if stem.startswith("test_") or stem.endswith("_test"): return [path]
    candidates = [p for p in available if TEST_NAME.search(p) and (stem in Path(p).stem or Path(p).stem in {"test_" + stem, stem + "_test", stem + ".spec"})]
    return sorted(candidates)[:5]


def _recommend(path: str, status: str, additions: int, deletions: int, evidence: str, symbols: list[str], related: list[str]) -> tuple[int, list[str], list[str]]:
    p = Path(path); low = path.lower(); reasons: list[str] = []; scenarios: list[str] = []
    if TEST_NAME.search(low):
        score = 25; reasons.append("O próprio teste foi alterado."); scenarios.append("Execute o teste alterado e confirme a falha esperada antes da correção, quando aplicável.")
    elif p.suffix in DOC_EXT:
        score = 10; reasons.append("Mudança de documentação."); scenarios.append("Confira exemplos e comandos documentados contra o comportamento atual.")
    elif p.suffix in SOURCE_EXT:
        score = 45; reasons.append("Código executável foi alterado."); scenarios.extend(["Cubra o caminho principal e um caso de erro na parte alterada.", "Verifique entradas limites e comportamento anterior."])
    elif p.name in CONFIG_NAMES or low.startswith(".github/workflows/"):
        score = 55; reasons.append("Configuração de execução ou CI alterada."); scenarios.append("Execute o build ou a verificação afetada em ambiente limpo.")
    else:
        score = 20; reasons.append("Arquivo alterado fora dos padrões de código conhecidos."); scenarios.append("Revise o comportamento afetado manualmente.")
    if status[0] in "DA?":
        score += 12; reasons.append("Arquivo não rastreado, adicionado ou removido.")
        scenarios.append("Confira referências e integração do arquivo com o restante do projeto.")
    if status[0] in "RC":
        score += 8; reasons.append("Arquivo renomeado ou copiado.")
    if deletions and additions:
        score += 7; reasons.append("Trechos foram substituídos.")
    if additions + deletions >= 80:
        score += 12; reasons.append("Mudança extensa.")
    if SENSITIVE.search(evidence):
        score += 28; reasons.append("O diff toca termos ligados a acesso, dados ou operações sensíveis.")
        scenarios.append("Teste autorização, recusa de entrada inválida e ausência de efeitos indevidos.")
    if symbols: scenarios.append("Priorize os símbolos alterados: " + ", ".join(f"`{s}`" for s in symbols[:4]) + ".")
    if related: scenarios.append("Reexecute os testes relacionados encontrados no repositório.")
    elif p.suffix in SOURCE_EXT: scenarios.append("Crie um teste de regressão para o comportamento alterado; nenhum teste próximo foi encontrado pelo nome.")
    return min(score, 100), reasons, list(dict.fromkeys(scenarios))[:5]


def scan(repo: str = ".", *, mode: str = "working", base: str = "HEAD~1", head: str = "HEAD", max_files: int = 200) -> dict[str, Any]:
    root = Path(repo).resolve()
    if not root.is_dir(): raise ScanError("Caminho do repositório não encontrado.")
    _git(root, "rev-parse", "--is-inside-work-tree")
    if mode not in {"working", "staged", "range"}: raise ScanError("Modo inválido.")
    if not (1 <= max_files <= 1000): raise ScanError("--max-files deve estar entre 1 e 1000.")
    changes = _changed(root, mode, base, head)
    if len(changes) > max_files: raise ScanError(f"Diff contém {len(changes)} arquivos; aumente --max-files para analisar todos.")
    tracked = _git(root, "ls-files", "-z").decode("utf-8", "surrogateescape")
    available = set(p for p in tracked.split("\0") if p) | {p for p, _ in changes}
    findings: list[Change] = []
    for path, status in changes:
        patch = _patch(root, path, status, mode, base, head)
        additions, deletions, lines, evidence = _hunks(patch)
        symbols = _symbols(root, path, lines)
        related = _related(path, available)
        score, reasons, scenarios = _recommend(path, status, additions, deletions, evidence, symbols, related)
        priority = "alta" if score >= 70 else "média" if score >= 40 else "baixa"
        findings.append(Change(path, status, additions, deletions, lines[:20], symbols, priority, score, reasons, scenarios, related))
    findings.sort(key=lambda f: (-f.score, f.path))
    return {"agent": "ARA 432 — Regressa", "version": "1.0.0", "mode": mode, "base": base if mode == "range" else None, "head": head if mode == "range" else None, "repository": str(root), "summary": {"files": len(findings), "high": sum(f.priority == "alta" for f in findings), "medium": sum(f.priority == "média" for f in findings), "low": sum(f.priority == "baixa" for f in findings)}, "changes": [asdict(f) for f in findings]}


def markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = ["# ARA 432 — Plano de regressão", "", f"**Modo:** {report['mode']} · **Arquivos:** {s['files']} · **Alta:** {s['high']} · **Média:** {s['medium']} · **Baixa:** {s['low']}", "", "Sugestões heurísticas. Nenhum teste foi executado pelo agente.", ""]
    if not report["changes"]: lines.append("Nenhuma alteração encontrada.")
    for c in report["changes"]:
        lines += [f"## {c['path']} · {c['priority'].upper()} ({c['score']}/100)", "", f"Estado `{c['status']}` · +{c['additions']} / -{c['deletions']}", "", "**Por quê:** " + " ".join(c["reasons"]), "", "**Testes sugeridos:**"]
        lines.extend("- " + x for x in c["scenarios"])
        if c["related_tests"]: lines += ["", "**Testes próximos:** " + ", ".join(f"`{p}`" for p in c["related_tests"])]
        lines.append("")
    return "\n".join(lines)
