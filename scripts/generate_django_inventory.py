#!/usr/bin/env python3
"""Generate docs/django-python-inventory.md. Run from the repository root."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC = REPO_ROOT / "src"
OUTPUT = REPO_ROOT / "docs" / "django-inventory.md"


def iter_py_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(root.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        if "migrations" in p.parts:
            continue
        out.append(p)
    return out


def _bullet_for_source_line(line: str) -> str:
    """One markdown bullet with the full source line; escape for inline code if safe."""
    line = line.rstrip("\n\r")
    if "`" in line:
        return f"- `` {line} ``"
    return f"- `{line}`"


def top_level_def_lines(path: Path) -> tuple[list[str] | None, str | None]:
    text = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as e:
        return None, f"*(parse error: {e})*"

    source_lines = text.splitlines()
    items: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef, ast.FunctionDef)):
            ln = node.lineno
            if ln is not None and 1 <= ln <= len(source_lines):
                items.append(source_lines[ln - 1])
    return items, None


def file_section_lines(title: str, py_path: Path) -> list[str]:
    items, err = top_level_def_lines(py_path)
    if err:
        return [f"### {title}", err, ""]
    if not items:
        return []
    out = [f"### {title}"]
    for src_line in items:
        out.append(_bullet_for_source_line(src_line))
    out.append("")
    return out


def main() -> int:
    if not SRC.is_dir():
        print(f"Expected src directory at {SRC}", file=sys.stderr)
        return 1

    lines: list[str] = []
    lines.append("# Django Class and Function Inventory")
    lines.append("")
    lines.append(
        "Auto-generated inventory of the full source line of each module-level `class`, "
        "`def`, and `async def` in each Django app under `src/`, plus the `pollydub` "
        "project package. Methods and nested definitions are omitted. "
        "`**/migrations/**` paths are excluded. Files with no top-level classes or "
        "functions are omitted."
    )
    lines.append("")
    lines.append("Regenerate:")
    lines.append("")
    lines.append("```")
    lines.append("python scripts/generate_django_inventory.py")
    lines.append("```")
    lines.append("")

    apps = sorted(
        d for d in SRC.iterdir() if d.is_dir() and (d / "apps.py").is_file()
    )
    for app_dir in apps:
        file_chunks: list[str] = []
        for py_path in iter_py_files(app_dir):
            rel = py_path.relative_to(app_dir).as_posix()
            file_chunks.extend(file_section_lines(rel, py_path))
        if file_chunks:
            lines.append(f"## {app_dir.name}")
            lines.append("")
            lines.extend(file_chunks)

    pollydub = SRC / "pollydub"
    if pollydub.is_dir():
        poly_chunks: list[str] = []
        for py_path in iter_py_files(pollydub):
            rel = py_path.relative_to(pollydub).as_posix()
            poly_chunks.extend(file_section_lines(rel, py_path))
        if poly_chunks:
            lines.append("## pollydub (project package)")
            lines.append("")
            lines.extend(poly_chunks)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
