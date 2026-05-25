# -*- coding: utf-8 -*-
"""
cayal.generar_contexto_ia
-------------------------
Clase utilitaria para generar un archivo Markdown con el contexto del proyecto.

Incluye:
- Árbol de directorios filtrado
- Dependencias / archivos clave (pyproject, requirements, etc.)
- Snippets de archivos de código
"""

from __future__ import annotations
import os
import pathlib
import datetime
from dataclasses import dataclass, field
from typing import Iterable, List, Set, Tuple


@dataclass
class GenerarContextoIA:
    root: str = "."
    out: str = "project_context.md"

    ignore_dirs: Set[str] = field(default_factory=lambda: {
        ".git", ".idea", ".vscode", ".venv", "venv", "__pycache__",
        "node_modules", "dist", "build"
    })
    include_exts: Set[str] = field(default_factory=lambda: {
        ".py", ".toml", ".ini", ".cfg", ".yaml", ".yml", ".txt", ".md"
    })
    max_file_kb: int = 200
    head_lines: int = 120
    tail_lines: int = 60
    max_files: int = 12
    entrypoints: Tuple[str, ...] = ("main.py", "app.py", "manage.py")
    include_patterns: Tuple[str, ...] = (
        "pyproject.toml", "requirements.txt", "Pipfile",
        "setup.cfg", "setup.py", ".env.example", ".env.sample",
    )

    _root_path: pathlib.Path = field(init=False)

    def __post_init__(self):
        self._root_path = pathlib.Path(self.root).resolve()

    def build(self) -> pathlib.Path:
        """Genera el archivo Markdown con el contexto del proyecto."""
        lines: List[str] = []
        lines.append(self._header())
        lines.append("## Árbol de directorios (filtrado)\n")
        lines.extend(self._render_tree())

        # Archivos clave
        for name in self.include_patterns:
            p = self._root_path / name
            if p.exists():
                lines.append(f"\n## {name}\n**{self._rel(p)}**")
                lines.append(self._read_snippet(p))

        # Entry-points y archivos recientes
        candidates: List[pathlib.Path] = []
        for pattern in self.entrypoints:
            p = self._root_path / pattern
            if p.exists():
                candidates.append(p)

        extra_py: List[pathlib.Path] = []
        for p in self._root_path.rglob("*.py"):
            if self._should_skip_file(p):
                continue
            extra_py.append(p)

        extra_py_sorted = sorted(
            extra_py, key=lambda p: p.stat().st_mtime, reverse=True
        )
        extra_py_picked = []
        for p in extra_py_sorted:
            if p in candidates:
                continue
            extra_py_picked.append(p)
            if len(extra_py_picked) >= self.max_files:
                break

        for p in candidates + extra_py_picked:
            rel = self._rel(p)
            lines.append(f"\n## {rel}")
            lines.append(self._read_snippet(p))

        out_path = self._root_path / self.out
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path

    # ---------- helpers internos ----------

    def _header(self) -> str:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"# Project Context Dump\n\nRuta: `{self._root_path}`\nFecha: {ts}\n"

    def _rel(self, p: pathlib.Path) -> str:
        try:
            return str(p.relative_to(self._root_path)).replace("\\", "/")
        except ValueError:
            return str(p)

    def _should_skip_dir(self, d: pathlib.Path) -> bool:
        return d.name in self.ignore_dirs or d.name.startswith(".")

    def _should_skip_file(self, p: pathlib.Path) -> bool:
        return (
            p.suffix.lower() not in self.include_exts
            or any(part in self.ignore_dirs for part in p.parts)
        )

    def _render_tree(self) -> List[str]:
        lines: List[str] = []
        root = self._root_path
        for dirpath, dirnames, filenames in os.walk(root):
            d = pathlib.Path(dirpath)
            dirnames[:] = [dn for dn in dirnames if not self._should_skip_dir(d / dn)]
            level = len(self._rel(d).split("/")) if d != root else 0
            indent = "  " * max(0, level - 1)
            if d != root:
                lines.append(f"{indent}- **{d.name}/**")
            for f in sorted(filenames):
                p = d / f
                if self._should_skip_file(p):
                    continue
                size_kb = int((p.stat().st_size or 0) / 1024)
                lines.append(f"{indent}  - {f} ({size_kb} KB)")
        lines.append("")
        return lines

    def _read_snippet(self, p: pathlib.Path) -> str:
        try:
            data = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception as e:
            return f"\n> [No se pudo leer `{self._rel(p)}`: {e}]\n"
        size_kb = p.stat().st_size / 1024.0
        lang = (p.suffix[1:] if p.suffix else "").lower()
        if size_kb <= self.max_file_kb:
            return f"\n```{lang}\n" + "\n".join(data[:800]) + "\n```\n"
        head = "\n".join(data[:self.head_lines])
        tail = "\n".join(data[-self.tail_lines:])
        return (
            f"\n> Archivo grande ({size_kb:.0f} KB). "
            f"Mostrando primeras {self.head_lines} y últimas {self.tail_lines} líneas.\n\n"
            f"```{lang}\n{head}\n```\n...\n```{lang}\n{tail}\n```\n"
        )