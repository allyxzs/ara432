"""Command-line interface for ARA 432."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyzer import ScanError, markdown, scan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ara432", description="ARA 432 — Regressa: priorize testes a partir de um git diff.")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("scan", help="Analisar alterações sem executar código do projeto.")
    command.add_argument("repo", nargs="?", default=".", help="Caminho do repositório local")
    command.add_argument("--mode", choices=["working", "staged", "range"], default="working", help="working: HEAD + não rastreados; staged: index; range: dois refs")
    command.add_argument("--base", default="HEAD~1", help="Ref inicial em --mode range")
    command.add_argument("--head", default="HEAD", help="Ref final em --mode range")
    command.add_argument("--format", choices=["terminal", "markdown", "json"], default="terminal")
    command.add_argument("--output", type=Path, help="Salvar o relatório em um arquivo")
    command.add_argument("--max-files", type=int, default=200, help="Limite de arquivos (1–1000)")
    command.add_argument("--fail-on", choices=["alta", "média"], help="Retorna código 2 se houver prioridade indicada ou superior")
    args = parser.parse_args(argv)
    try:
        report = scan(args.repo, mode=args.mode, base=args.base, head=args.head, max_files=args.max_files)
    except ScanError as exc:
        print(f"ARA 432: {exc}", file=sys.stderr)
        return 1
    if args.format == "json": output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    elif args.format == "markdown": output = markdown(report) + "\n"
    else:
        s = report["summary"]
        lines = ["◈ ARA 432 / REGRESSA", f"{s['files']} arquivo(s) · {s['high']} alta · {s['medium']} média · {s['low']} baixa", ""]
        for change in report["changes"]:
            lines += [f"[{change['priority'].upper():5}] {change['path']}  (+{change['additions']}/-{change['deletions']})", "  " + " ".join(change["reasons"])]
            if change["symbols"]: lines.append("  Símbolos: " + ", ".join(change["symbols"]))
            if change["related_tests"]: lines.append("  Testes próximos: " + ", ".join(change["related_tests"]))
            for scenario in change["scenarios"][:3]: lines.append("  • " + scenario)
            lines.append("")
        if not report["changes"]: lines.append("Nenhuma alteração encontrada.")
        lines.append("Sugestões heurísticas; nenhum teste foi executado.")
        output = "\n".join(lines) + "\n"
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        except OSError as exc:
            print(f"ARA 432: não foi possível salvar o relatório: {exc}", file=sys.stderr)
            return 1
        print(f"Relatório salvo em {args.output}")
    else: print(output, end="")
    if args.fail_on == "alta" and report["summary"]["high"]: return 2
    if args.fail_on == "média" and (report["summary"]["high"] or report["summary"]["medium"]): return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
