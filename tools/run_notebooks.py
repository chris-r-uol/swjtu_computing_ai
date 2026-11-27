"""Run every notebook from top to bottom and report what breaks.

This is the strongest check in the repository. A teaching notebook that
raises an error halfway down is worse than useless: a room of students hits
it at the same moment, and the session stops.

So before every release, and on every push, we execute all of them.

    python tools/run_notebooks.py              # all of them
    python tools/run_notebooks.py 01 05        # only ones whose name matches
    python tools/run_notebooks.py --timeout 600

Notebooks are run in a copy, so the versions in the repository keep their
empty outputs and the git history stays small.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK_DIR = ROOT / "notebooks"

# Cells that need something we do not install by default are allowed to fail
# quietly, as long as the notebook itself handles it. Mark such a cell with
# this comment and the notebook keeps going.
ALLOW_FAIL_TAG = "# allow-fail"


def run_one(path: Path, timeout: int) -> tuple[bool, str, float]:
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError

    notebook = nbformat.read(path, as_version=4)

    for cell in notebook.cells:
        if cell.cell_type == "code" and ALLOW_FAIL_TAG in cell.source:
            cell.metadata.setdefault("tags", []).append("raises-exception")

    client = NotebookClient(
        notebook,
        timeout=timeout,
        kernel_name="python3",
        allow_errors=False,
        resources={"metadata": {"path": str(NOTEBOOK_DIR)}},
    )

    started = time.time()
    try:
        client.execute()
    except CellExecutionError as error:
        text = str(error)
        # Keep the useful end of the traceback, not the whole thing.
        lines = [line for line in text.splitlines() if line.strip()]
        return False, "\n".join(lines[-12:]), time.time() - started
    except Exception as error:  # noqa: BLE001
        return False, f"{type(error).__name__}: {error}", time.time() - started

    return True, "", time.time() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patterns", nargs="*",
                        help="only run notebooks whose name contains these")
    parser.add_argument("--timeout", type=int, default=900,
                        help="seconds allowed per notebook (default 900)")
    args = parser.parse_args()

    notebooks = sorted(NOTEBOOK_DIR.glob("*.ipynb"))
    if args.patterns:
        notebooks = [n for n in notebooks
                     if any(p in n.name for p in args.patterns)]

    if not notebooks:
        print("No notebooks matched.")
        return 1

    print(f"Running {len(notebooks)} notebook(s). This takes a few minutes.\n")

    failures = []
    for path in notebooks:
        print(f"  {path.name} ... ", end="", flush=True)
        ok, message, seconds = run_one(path, args.timeout)
        if ok:
            print(f"ok ({seconds:.0f}s)")
        else:
            print(f"FAILED ({seconds:.0f}s)")
            failures.append((path.name, message))

    if failures:
        print("\n" + "=" * 70)
        print(f"{len(failures)} notebook(s) failed")
        print("=" * 70)
        for name, message in failures:
            print(f"\n--- {name} ---")
            for line in message.splitlines():
                print(f"  {line}")
        return 1

    print(f"\nAll {len(notebooks)} notebooks ran to the end.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
