#!/usr/bin/env python3
"""Generate docs/django-python-inventory.md. Run from the repository root."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC = REPO_ROOT / "src"
OUTPUT = REPO_ROOT / "docs" / "django-python-inventory.md"


def iter_py_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(root.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        if "migrations" in p.parts:
            continue
        out.append(p)
    return out


def top_level_defs(path: Path) -> tuple[list[tuple[str, str, int]] | None, str | None]:
    text = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as e:
        return None, f"*(parse error: {e})*"

    items: list[tuple[str, str, int]] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            items.append(("class", node.name, node.lineno))
        elif isinstance(node, ast.AsyncFunctionDef):
            items.append(("async def", node.name, node.lineno))
        elif isinstance(node, ast.FunctionDef):
            items.append(("def", node.name, node.lineno))
    return items, None


def emit_file_section(lines: list[str], py_path: Path, title: str) -> None:
    lines.append(f"### {title}")
    items, err = top_level_defs(py_path)
    if err:
        lines.append(err)
    elif not items:
        lines.append("*(no top-level classes or functions)*")
    else:
        for kind, name, lineno in items:
            lines.append(f"- `{kind} {name}` — line {lineno}")
    lines.append("")


def main() -> int:
    if not SRC.is_dir():
        print(f"Expected src directory at {SRC}", file=sys.stderr)
        return 1

    lines: list[str] = []
    lines.append("# Django Python inventory")
    lines.append("")
    lines.append(
        "Auto-generated inventory of module-level `class`, `def`, and `async def` "
        "in each Django app under `src/`, plus the `pollydub` project package. "
        "Methods and nested definitions are omitted. `**/migrations/**` paths are excluded."
    )
    lines.append("")
    lines.append("Regenerate:")
    lines.append("")
    lines.append("```")
    lines.append("python scripts/generate_django_python_inventory.py")
    lines.append("```")
    lines.append("")

    apps = sorted(
        d for d in SRC.iterdir() if d.is_dir() and (d / "apps.py").is_file()
    )
    for app_dir in apps:
        lines.append(f"## {app_dir.name}")
        lines.append("")
        for py_path in iter_py_files(app_dir):
            rel = py_path.relative_to(app_dir).as_posix()
            emit_file_section(lines, py_path, rel)

    lines.append("## pollydub (project package)")
    lines.append("")
    pollydub = SRC / "pollydub"
    if pollydub.is_dir():
        for py_path in iter_py_files(pollydub):
            rel = py_path.relative_to(pollydub).as_posix()
            emit_file_section(lines, py_path, rel)

    lines.append("## Non-app")
    lines.append("")
    manage = SRC / "manage.py"
    emit_file_section(lines, manage, "manage.py")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
