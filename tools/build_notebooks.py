"""Turn the notebook sources in `notebooks_src/` into real `.ipynb` files.

Why do it this way? A `.ipynb` file is JSON with the code buried inside lists
of strings. That is fine for a machine and miserable for a person: you cannot
read a diff, two people editing the same notebook conflict constantly, and a
stray output cell can add megabytes to the repository.

So the teaching material is written as ordinary Python files using the
well-known "percent" format, and this script builds the notebooks from them.

    # %% [markdown]
    # ## A heading
    # Some explanation.

    # %%
    print("a code cell")

Students open and edit the `.ipynb` files as normal. Maintainers edit the
`.py` sources and run:

    python tools/build_notebooks.py

Add --check to verify the notebooks are up to date without writing anything,
which is what the CI workflow does.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "notebooks_src"
OUTPUT_DIR = ROOT / "notebooks"

CELL_MARKER = "# %%"
MARKDOWN_MARKER = "# %% [markdown]"
RAW_MARKER = "# %% [raw]"


def split_cells(text: str) -> list[tuple[str, str]]:
    """Split a percent-format file into (cell_type, source) pairs."""
    lines = text.splitlines()
    cells: list[tuple[str, list[str]]] = []
    current_type = "code"
    current: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith(CELL_MARKER):
            if current:
                cells.append((current_type, current))
            current = []
            if stripped.startswith(MARKDOWN_MARKER):
                current_type = "markdown"
            elif stripped.startswith(RAW_MARKER):
                current_type = "raw"
            else:
                current_type = "code"
            continue
        current.append(line)

    if current:
        cells.append((current_type, current))

    result: list[tuple[str, str]] = []
    for cell_type, body in cells:
        if cell_type == "markdown":
            # Markdown cells are written as comments, so strip the "# ".
            cleaned = []
            for line in body:
                if line.startswith("# "):
                    cleaned.append(line[2:])
                elif line.strip() == "#":
                    cleaned.append("")
                else:
                    cleaned.append(line)
            source = "\n".join(cleaned).strip("\n")
        else:
            source = "\n".join(body).strip("\n")

        if source.strip():
            result.append((cell_type, source))

    return result


# Every notebook gets this cell added at the top. It means a notebook works
# whether or not `pip install -e .` has been run, and whether it is opened
# from the repository root or from inside `notebooks/`. Without it, the first
# `from transport_ai import ...` fails with a confusing error, which is a
# miserable way to begin a session.
BOOTSTRAP = '''# Makes `transport_ai` importable, wherever this notebook is opened from.
# You only need this because the course module lives in `src/`.
import sys
from pathlib import Path

for folder in [Path.cwd(), *Path.cwd().parents]:
    if (folder / "src" / "transport_ai").is_dir():
        sys.path.insert(0, str(folder / "src"))
        break
'''


def to_notebook(cells: list[tuple[str, str]]) -> dict:
    """Build the notebook JSON structure.

    We write nbformat 4.5 and give every cell an id, which is what modern
    Jupyter expects. Outputs are always empty: the repository stores the
    questions, not one person's answers.
    """
    # Put the bootstrap in as the second cell: after the title, before any
    # teaching, so it is out of the way but still visible.
    cells = list(cells)
    insert_at = 1 if cells and cells[0][0] == "markdown" else 0
    cells.insert(insert_at, ("code", BOOTSTRAP.strip()))

    notebook_cells = []
    for index, (cell_type, source) in enumerate(cells):
        # Jupyter stores source as a list of lines, each keeping its newline
        # except the last one.
        lines = source.split("\n")
        source_lines = [line + "\n" for line in lines[:-1]] + [lines[-1]]

        cell: dict = {
            "cell_type": cell_type,
            "id": f"cell-{index:03d}",
            "metadata": {},
            "source": source_lines,
        }
        if cell_type == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
        notebook_cells.append(cell)

    return {
        "cells": notebook_cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.12",
                "mimetype": "text/x-python",
                "file_extension": ".py",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def build_one(source_path: Path) -> tuple[Path, str]:
    text = source_path.read_text(encoding="utf-8")
    cells = split_cells(text)
    if not cells:
        raise ValueError(f"{source_path.name} produced no cells")
    notebook = to_notebook(cells)
    target = OUTPUT_DIR / (source_path.stem + ".ipynb")
    content = json.dumps(notebook, indent=1, ensure_ascii=False) + "\n"
    return target, content


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="fail if any notebook is out of date")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sources = sorted(SOURCE_DIR.glob("*.py"))
    if not sources:
        print(f"No notebook sources found in {SOURCE_DIR.relative_to(ROOT)}")
        return 1

    stale: list[str] = []
    for source_path in sources:
        target, content = build_one(source_path)
        existing = target.read_text(encoding="utf-8") if target.exists() else None

        if args.check:
            if existing != content:
                stale.append(target.name)
            continue

        if existing == content:
            print(f"  unchanged  {target.name}")
        else:
            target.write_text(content, encoding="utf-8")
            cell_count = len(json.loads(content)["cells"])
            print(f"  built      {target.name}  ({cell_count} cells)")

    if args.check:
        if stale:
            print("These notebooks are out of date with their sources:")
            for name in stale:
                print(f"  - {name}")
            print("\nRun:  python tools/build_notebooks.py")
            return 1
        print(f"All {len(sources)} notebooks are up to date.")
        return 0

    print(f"\n{len(sources)} notebooks in {OUTPUT_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
