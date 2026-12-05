"""Check that your setup is working, and say what to do if it is not.

Run this whenever something seems wrong:

    python tools/doctor.py

It checks your Python version, the packages, the course module, the data
files, the exercise bank and the notebooks. Every failure comes with the
command that fixes it. Nothing here changes anything — it only looks.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TICK = "  ok   "
CROSS = "  FAIL "
WARN = "  note "

problems: list[str] = []
notes: list[str] = []


def ok(message: str) -> None:
    print(f"{TICK} {message}")


def fail(message: str, fix: str) -> None:
    print(f"{CROSS} {message}")
    problems.append(f"{message}\n         fix:  {fix}")


def note(message: str, detail: str = "") -> None:
    print(f"{WARN} {message}")
    if detail:
        notes.append(f"{message}\n         {detail}")


def heading(text: str) -> None:
    print(f"\n{text}")
    print("-" * len(text))


# ---------------------------------------------------------------------------

def check_python() -> None:
    heading("Python")
    version = sys.version_info
    if version >= (3, 11):
        ok(f"Python {version.major}.{version.minor}.{version.micro}")
    else:
        fail(f"Python {version.major}.{version.minor} is too old "
             "(the course needs 3.11 or newer)",
             "use the Codespace, or install a newer Python")


REQUIRED = [
    ("numpy", "numbers and arrays"),
    ("pandas", "tables of data"),
    ("matplotlib", "charts"),
    ("sklearn", "classic machine learning"),
    ("torch", "neural networks (Tutorial 3)"),
    ("yaml", "reading the exercise bank"),
    ("pytest", "running the tests"),
]

OPTIONAL = [
    ("tensorflow", "one section of Tutorial 3",
     "pip install -r requirements-deep.txt"),
    ("geopandas", "spatial analysis, if your project needs it",
     "pip install -r requirements-geo.txt"),
]


def check_packages() -> None:
    heading("Packages")
    for name, why in REQUIRED:
        try:
            module = importlib.import_module(name)
            version = getattr(module, "__version__", "")
            ok(f"{name:12s} {version:10s} — {why}")
        except ImportError:
            fail(f"{name} is missing — needed for {why}",
                 "pip install -r requirements.txt")

    for name, why, how in OPTIONAL:
        try:
            module = importlib.import_module(name)
            version = getattr(module, "__version__", "")
            ok(f"{name:12s} {version:10s} — {why}")
        except ImportError:
            note(f"{name} is not installed — only needed for {why}", how)


def check_notebook_kernel() -> None:
    """The check that matters most if notebooks will not run.

    "The kernel will not start" is the single most common thing to go wrong
    in a Codespace, and the error VS Code shows is not very informative. So
    look at the three things it actually depends on.
    """
    heading("Notebook kernel")

    try:
        import ipykernel
        ok(f"ipykernel {ipykernel.__version__}")
    except ImportError:
        fail("ipykernel is missing, so no notebook can run",
             "pip install -r requirements.txt")
        return

    try:
        from jupyter_client.kernelspec import KernelSpecManager
        specs = KernelSpecManager().find_kernel_specs()
        if specs:
            for name, path in sorted(specs.items()):
                ok(f"kernel '{name}' at {path}")
        else:
            fail("no Jupyter kernels are registered",
                 "python -m ipykernel install --user --name python3")
    except ImportError:
        note("jupyter_client is not installed, so kernels cannot be listed",
             "pip install -r requirements.txt")

    # VS Code runs notebooks with the interpreter it has selected, which is
    # not always the one that ran this script. Saying which one this is
    # lets a student compare it with the one shown in the notebook's kernel
    # picker, which is usually where the mismatch shows up.
    ok(f"this Python is {sys.executable}")


def check_torch_build() -> None:
    """Catch the CUDA build of PyTorch, which has no business in a Codespace."""
    heading("PyTorch build")
    try:
        import torch
    except ImportError:
        note("torch is not installed", "pip install -r requirements.txt")
        return

    version = torch.__version__
    if "+cpu" in version:
        ok(f"torch {version} — the CPU build, which is what we want")
    elif "+cu" in version or torch.version.cuda:
        note(f"torch {version} is the CUDA build",
             "It works, but it is about 4 GB larger than the CPU build and "
             "nothing here can use a GPU. To replace it:\n"
             "         pip install -r requirements.txt --force-reinstall")
    else:
        ok(f"torch {version}")


def check_course_module() -> None:
    heading("The course module")
    try:
        import transport_ai
        ok(f"transport_ai {transport_ai.__version__} imports")
    except ImportError:
        fail("cannot import transport_ai",
             "pip install -e .     (then restart the notebook kernel)")
        return

    for name in ["data", "clean", "metrics", "plots", "vision", "geo",
                 "safety", "traffic", "coursekit"]:
        try:
            importlib.import_module(f"transport_ai.{name}")
            ok(f"transport_ai.{name}")
        except Exception as error:  # noqa: BLE001
            fail(f"transport_ai.{name} will not import: {error}",
                 "this is a bug in the course — please report it")


EXPECTED_ROWS = {
    "journey_survey.csv": 480,
    "bus_punctuality.csv": 4032,
    "road_sensors.csv": 10791,
    "metro_counts.csv": 5040,
    "incidents.csv": 640,
}


def check_data() -> None:
    heading("Data files")

    synthetic = ROOT / "data" / "synthetic"
    if not synthetic.is_dir() or not list(synthetic.glob("*.csv")):
        fail("the invented Chengdu data is missing",
             "python tools/make_data.py")
    else:
        try:
            from transport_ai import data
            loaders = {
                "journey_survey.csv": data.load_journey_survey,
                "bus_punctuality.csv": data.load_bus_punctuality,
                "road_sensors.csv": data.load_road_sensors,
                "metro_counts.csv": data.load_metro_counts,
                "incidents.csv": data.load_incidents,
            }
            for filename, loader in loaders.items():
                rows = len(loader())
                expected = EXPECTED_ROWS[filename]
                if rows == expected:
                    ok(f"{filename:24s} {rows:>7,} rows")
                else:
                    fail(f"{filename} has {rows:,} rows, expected {expected:,}",
                         "python tools/make_data.py")
        except Exception as error:  # noqa: BLE001
            fail(f"could not read the Chengdu data: {error}",
                 "python tools/make_data.py")

    osm = ROOT / "data" / "osm"
    for city in ["chengdu", "leeds"]:
        path = osm / f"{city}.gpkg"
        if path.exists():
            size_mb = path.stat().st_size / 1e6
            ok(f"{city + '.gpkg':24s} {size_mb:>7.1f} MB")
        else:
            fail(f"data/osm/{city}.gpkg is missing",
                 "these files are committed — try: git checkout data/osm/")

    stats19 = ROOT / "data" / "stats19"
    for filename in ["collisions.csv", "casualties.csv", "vehicles.csv",
                     "code_lookups.csv"]:
        path = stats19 / filename
        if path.exists():
            ok(f"stats19/{filename}")
        else:
            fail(f"data/stats19/{filename} is missing",
                 "these files are committed — try: git checkout data/stats19/")

    path = ROOT / "data" / "traffic" / "counts.csv"
    if path.exists():
        ok("traffic/counts.csv")
    else:
        fail("data/traffic/counts.csv is missing",
             "this file is committed — try: git checkout data/traffic/")


def check_exercise_bank() -> None:
    heading("Exercise bank")
    try:
        from transport_ai.coursekit import _bank
        bank = _bank()
        ok(f"{len(bank)} exercises loaded")

        missing_notebook = [
            identifier for identifier, entry in bank.items()
            if not (ROOT / "notebooks" / entry["notebook"]).exists()
        ]
        if missing_notebook:
            fail(f"{len(missing_notebook)} exercises point at a missing notebook",
                 "python tools/build_notebooks.py")
        else:
            ok("every exercise points at a notebook that exists")
    except Exception as error:  # noqa: BLE001
        fail(f"could not read the exercise bank: {error}",
             "check that content/exercises/ is present and PyYAML installed")


def check_notebooks() -> None:
    heading("Notebooks")
    notebooks = sorted((ROOT / "notebooks").glob("*.ipynb"))
    if not notebooks:
        fail("there are no notebooks", "python tools/build_notebooks.py")
        return
    ok(f"{len(notebooks)} notebooks present")

    sources = sorted((ROOT / "notebooks_src").glob("*.py"))
    if len(sources) != len(notebooks):
        note(f"{len(sources)} sources but {len(notebooks)} notebooks",
             "python tools/build_notebooks.py")


def check_site_data() -> None:
    heading("Website data")
    path = ROOT / "docs" / "data" / "exercises.json"
    if path.exists():
        ok(f"docs/data/exercises.json  ({path.stat().st_size / 1000:.0f} KB)")
    else:
        note("the website data file has not been built",
             "python tools/build.py")


def main() -> int:
    print("=" * 62)
    print(" Computing with AI — checking your setup")
    print("=" * 62)

    check_python()
    check_packages()
    check_notebook_kernel()
    check_torch_build()
    check_course_module()
    check_data()
    check_exercise_bank()
    check_notebooks()
    check_site_data()

    print()
    print("=" * 62)
    if problems:
        print(f" {len(problems)} thing(s) need fixing")
        print("=" * 62)
        for problem in problems:
            print(f"\n  - {problem}")
        print("\nIf you are stuck, the quickest fix is usually to delete the")
        print("Codespace and make a new one. Nothing you lose matters, as")
        print("long as your own work is committed.")
        return 1

    print(" Everything is working.")
    print("=" * 62)
    if notes:
        print("\nOptional things you do not have (this is fine):")
        for item in notes:
            print(f"  - {item}")
    print("\nOpen notebooks/00_start_here.ipynb to begin.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
