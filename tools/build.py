"""Check the exercise bank and build the website data file.

This is the script that keeps the two halves of the course honest. The
notebooks and the website must never disagree about a hint or an answer, and
the only way to guarantee that is to write each one once and generate both
from it.

What this does, in order:

1. Reads every YAML file in `content/exercises/`.
2. Checks each exercise has the fields it must have, and that they are sane.
3. **Runs every solution, then runs its `check` assertions against it.**
   This is the part that matters. An answer that no longer works is worse
   than no answer at all, because a student will trust it.
4. Checks that every exercise id mentioned in a notebook actually exists.
5. Writes `docs/data/exercises.json` for the website to read.

Run it with:
    python tools/build.py

Options:
    --skip-checks   build the JSON without running the solutions (faster,
                    but do not commit after using this)
    --only t1       only process exercises whose id starts with this
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
import traceback
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
EXERCISE_DIR = ROOT / "content" / "exercises"
SITE_DATA = ROOT / "docs" / "data"
NOTEBOOK_DIR = ROOT / "notebooks"

REQUIRED_FIELDS = ["id", "title", "session", "notebook", "skills",
                   "difficulty", "time_minutes", "runtime", "brief",
                   "hints", "solution", "walkthrough"]

VALID_SESSIONS = {"tutorial-1", "tutorial-2", "tutorial-3",
                  "studio-a", "studio-b"}
VALID_RUNTIMES = {"browser", "notebook"}

ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Problem(Exception):
    """One thing wrong with the bank. We collect these rather than stop."""


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def load_bank() -> list[dict[str, Any]]:
    """Read every exercise file, in a stable order."""
    exercises: list[dict[str, Any]] = []
    for path in sorted(EXERCISE_DIR.glob("*.yml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not document or "exercises" not in document:
            raise Problem(f"{path.name} has no 'exercises:' list in it.")
        for exercise in document["exercises"]:
            exercise["_source_file"] = path.name
            exercises.append(exercise)
    return exercises


# ---------------------------------------------------------------------------
# Validating
# ---------------------------------------------------------------------------

def validate(exercises: list[dict[str, Any]]) -> list[str]:
    """Check the shape of every exercise. Returns a list of problems found."""
    problems: list[str] = []
    seen_ids: dict[str, str] = {}

    for exercise in exercises:
        source = exercise.get("_source_file", "?")
        identifier = exercise.get("id", "<no id>")
        where = f"{source}:{identifier}"

        for field in REQUIRED_FIELDS:
            if field not in exercise or exercise[field] in (None, "", []):
                problems.append(f"{where}: missing required field '{field}'")

        if "id" in exercise:
            if not ID_PATTERN.match(str(exercise["id"])):
                problems.append(
                    f"{where}: id must be lower case words joined by hyphens")
            if exercise["id"] in seen_ids:
                problems.append(
                    f"{where}: duplicate id, already used in "
                    f"{seen_ids[exercise['id']]}")
            else:
                seen_ids[exercise["id"]] = source

        session = exercise.get("session")
        if session and session not in VALID_SESSIONS:
            problems.append(
                f"{where}: session '{session}' is not one of "
                f"{sorted(VALID_SESSIONS)}")

        runtime = exercise.get("runtime")
        if runtime and runtime not in VALID_RUNTIMES:
            problems.append(
                f"{where}: runtime must be 'browser' or 'notebook'")

        difficulty = exercise.get("difficulty")
        if difficulty not in (1, 2, 3):
            problems.append(f"{where}: difficulty must be 1, 2 or 3")

        hints = exercise.get("hints") or []
        if len(hints) < 2:
            problems.append(f"{where}: needs at least two hints")
        if len(hints) > 4:
            problems.append(f"{where}: more than four hints is too many")

        # The last hint must not simply be the answer. If it is, the hint
        # ladder has no final step and students skip straight to the end.
        solution = str(exercise.get("solution", ""))
        if hints:
            last_hint = str(hints[-1])
            solution_lines = [line.strip() for line in solution.splitlines()
                              if line.strip() and not line.strip().startswith("#")]
            if len(solution_lines) > 2:
                quoted = sum(1 for line in solution_lines if line in last_hint)
                if quoted >= len(solution_lines) - 1:
                    problems.append(
                        f"{where}: the last hint gives away the whole answer")

        skills = exercise.get("skills") or []
        if not isinstance(skills, list) or not skills:
            problems.append(f"{where}: skills must be a non-empty list")

        notebook = exercise.get("notebook")
        if notebook and not (NOTEBOOK_DIR / notebook).exists():
            problems.append(
                f"{where}: notebook '{notebook}' does not exist yet")

    return problems


# ---------------------------------------------------------------------------
# Running the solutions
# ---------------------------------------------------------------------------

def run_checks(exercises: list[dict[str, Any]],
               only: str | None = None) -> tuple[int, int, list[str]]:
    """Run each solution, then its check assertions against the result.

    The solution runs in a fresh namespace, so one exercise cannot
    accidentally rely on a variable left behind by another.
    """
    problems: list[str] = []
    passed = 0
    skipped = 0

    for exercise in exercises:
        identifier = str(exercise.get("id", "<no id>"))
        if only and not identifier.startswith(only):
            continue

        check = exercise.get("check")
        if not check:
            skipped += 1
            continue

        namespace: dict[str, Any] = {"__name__": "__exercise__"}
        source = f"{exercise.get('solution', '')}\n{check}"

        # Solutions print things. We do not want that in the build output.
        captured = io.StringIO()
        try:
            with contextlib.redirect_stdout(captured):
                exec(compile(source, f"<{identifier}>", "exec"), namespace)  # noqa: S102
            passed += 1
        except Exception:  # noqa: BLE001 - we want every failure, not the first
            trace = traceback.format_exc(limit=3)
            problems.append(
                f"{identifier}: the solution or its check FAILED\n"
                + "\n".join("      " + line
                            for line in trace.strip().splitlines()[-6:])
            )

    return passed, skipped, problems


# ---------------------------------------------------------------------------
# Checking the notebooks agree
# ---------------------------------------------------------------------------

def check_notebook_references(exercises: list[dict[str, Any]]) -> list[str]:
    """Every exercise id mentioned in a notebook must exist in the bank.

    Notebooks mark an exercise with a line like:

        <!-- exercise: t1-04-count-late-buses -->

    If someone renames an exercise in the bank and forgets the notebook, the
    student gets a hint panel pointing at nothing. This catches that.
    """
    problems: list[str] = []
    known = {str(exercise["id"]) for exercise in exercises if "id" in exercise}
    if not NOTEBOOK_DIR.exists():
        return problems

    pattern = re.compile(r"exercise:\s*([a-z0-9][a-z0-9-]*)")
    for notebook in sorted(NOTEBOOK_DIR.glob("*.ipynb")):
        text = notebook.read_text(encoding="utf-8")
        for identifier in set(pattern.findall(text)):
            if identifier not in known:
                problems.append(
                    f"{notebook.name}: refers to exercise '{identifier}', "
                    "which is not in the bank")
    return problems


# ---------------------------------------------------------------------------
# Writing the website data
# ---------------------------------------------------------------------------

PUBLIC_FIELDS = ["id", "title", "session", "notebook", "skills", "difficulty",
                 "time_minutes", "runtime", "brief", "starter", "hints",
                 "solution", "walkthrough", "check", "discussion", "rubric"]


def build_site_data(exercises: list[dict[str, Any]]) -> dict[str, Any]:
    """Shape the bank into the JSON the website reads."""
    public = []
    for exercise in exercises:
        entry = {field: exercise.get(field) for field in PUBLIC_FIELDS
                 if exercise.get(field) is not None}
        public.append(entry)

    sessions: dict[str, int] = {}
    skills: dict[str, int] = {}
    for exercise in public:
        sessions[exercise["session"]] = sessions.get(exercise["session"], 0) + 1
        for skill in exercise["skills"]:
            skills[skill] = skills.get(skill, 0) + 1

    return {
        "generated_by": "tools/build.py — do not edit this file by hand",
        "exercise_count": len(public),
        "sessions": dict(sorted(sessions.items())),
        "skills": dict(sorted(skills.items(), key=lambda kv: (-kv[1], kv[0]))),
        "exercises": public,
    }


# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-checks", action="store_true",
                        help="do not run the solutions")
    parser.add_argument("--only", default=None,
                        help="only handle ids starting with this")
    args = parser.parse_args()

    print("Reading the exercise bank...")
    try:
        exercises = load_bank()
    except Problem as error:
        print(f"  ERROR: {error}")
        return 1
    print(f"  {len(exercises)} exercises in "
          f"{len(list(EXERCISE_DIR.glob('*.yml')))} files")

    all_problems: list[str] = []

    print("\nChecking the shape of each exercise...")
    shape_problems = validate(exercises)
    all_problems.extend(shape_problems)
    print(f"  {len(shape_problems)} problems")

    print("\nChecking the notebooks point at exercises that exist...")
    reference_problems = check_notebook_references(exercises)
    all_problems.extend(reference_problems)
    print(f"  {len(reference_problems)} problems")

    if args.skip_checks:
        print("\nSkipping the solution checks (--skip-checks).")
    else:
        print("\nRunning every solution and its checks...")
        passed, skipped, check_problems = run_checks(exercises, args.only)
        all_problems.extend(check_problems)
        print(f"  {passed} passed, {skipped} had no check, "
              f"{len(check_problems)} failed")

    if all_problems:
        print("\n" + "=" * 70)
        print(f"{len(all_problems)} PROBLEM(S) FOUND")
        print("=" * 70)
        for problem in all_problems:
            print(f"  - {problem}")
        print("\nThe website data was not written. Fix these first.")
        return 1

    SITE_DATA.mkdir(parents=True, exist_ok=True)
    target = SITE_DATA / "exercises.json"
    payload = build_site_data(exercises)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")

    print(f"\nWrote {target.relative_to(ROOT)} "
          f"({target.stat().st_size / 1000:.0f} KB)")
    print("\nEverything agrees. The notebooks and the website will show the "
          "same hints and the same answers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
