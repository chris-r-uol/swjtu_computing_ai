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
EXPLAINER_FILE = ROOT / "content" / "explainers.yml"
NOTEBOOK_SRC = ROOT / "notebooks_src"
SITE_DATA = ROOT / "docs" / "data"
NOTEBOOK_DIR = ROOT / "notebooks"

REQUIRED_FIELDS = ["id", "title", "session", "notebook", "skills",
                   "difficulty", "time_minutes", "runtime", "brief",
                   "hints", "solution", "walkthrough"]

VALID_SESSIONS = {"tutorial-1", "tutorial-2", "tutorial-3",
                  "self-study", "studio-a", "studio-b"}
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

    # Match the shape of a real exercise id, not any word after the word
    # "exercise". The looser pattern used to flag ordinary prose such as
    # "carries on from the previous exercise: model, X_test, y_test".
    pattern = re.compile(r"exercise:\s*((?:t\d|s[ab])-\d{2}-[a-z0-9-]+)")
    for notebook in sorted(NOTEBOOK_DIR.glob("*.ipynb")):
        text = notebook.read_text(encoding="utf-8")
        for identifier in set(pattern.findall(text)):
            if identifier not in known:
                problems.append(
                    f"{notebook.name}: refers to exercise '{identifier}', "
                    "which is not in the bank")
    return problems


# ---------------------------------------------------------------------------
# The map between the notebooks and the website
# ---------------------------------------------------------------------------

SECTION_PATTERN = re.compile(r"^# ## (?:(\d+)\.\s*)?(.+)$")
TITLE_PATTERN = re.compile(r"^# # (?:\d+\.\s*)?(.+)$")
EXERCISE_CALL = re.compile(r'exercise\("([a-z0-9-]+)"\)')
SEE_ALSO_CALL = re.compile(r'see_also\("([a-z0-9-]+)"\)')


def read_notebook_structure() -> list[dict[str, Any]]:
    """Work out the shape of each notebook by reading its source.

    A student moving between the notebook and the website needs to know
    which part of one matches which part of the other. Rather than write
    that mapping down twice and hope it stays true, we read it out of the
    notebook sources: the `## 5. Loops ...` headings become sections, and
    whichever `exercise("...")` calls appear under a heading belong to that
    section.

    The only consequence that matters: renaming a section heading cannot
    silently break the website, because the website is generated from the
    heading rather than from a copy of it.
    """
    notebooks: list[dict[str, Any]] = []

    for path in sorted(NOTEBOOK_SRC.glob("*.py")):
        title = path.stem.replace("_", " ")
        sections: list[dict[str, Any]] = []
        current: dict[str, Any] | None = None

        for line in path.read_text(encoding="utf-8").splitlines():
            heading = TITLE_PATTERN.match(line)
            if heading and not sections:
                title = heading.group(1).strip()
                continue

            section = SECTION_PATTERN.match(line)
            if section:
                current = {
                    "number": int(section.group(1)) if section.group(1) else None,
                    "heading": section.group(2).strip(),
                    "exercises": [],
                    "see_also": [],
                }
                sections.append(current)
                continue

            found = EXERCISE_CALL.search(line)
            if found and current is not None:
                if found.group(1) not in current["exercises"]:
                    current["exercises"].append(found.group(1))

            pointer = SEE_ALSO_CALL.search(line)
            if pointer and current is not None:
                if pointer.group(1) not in current["see_also"]:
                    current["see_also"].append(pointer.group(1))

        notebooks.append({
            "notebook": path.stem + ".ipynb",
            "title": title,
            "sections": sections,
        })

    return notebooks


def load_explainers() -> list[dict[str, Any]]:
    if not EXPLAINER_FILE.exists():
        return []
    document = yaml.safe_load(EXPLAINER_FILE.read_text(encoding="utf-8")) or {}
    return document.get("explainers", [])


def build_map(exercises: list[dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
    """Join the notebook structure, the exercises and the explainers together."""
    problems: list[str] = []
    notebooks = read_notebook_structure()
    explainers = load_explainers()

    by_notebook = {entry["notebook"]: entry for entry in notebooks}
    known_exercises = {str(e["id"]): e for e in exercises}

    # Collect every place each exercise is shown. An exercise can legitimately
    # appear more than once — 00_start_here demonstrates one of Tutorial 1's
    # exercises while explaining how hints work — so the question is not
    # "where does it appear" but "which one is its home".
    appearances: dict[str, list[dict[str, Any]]] = {}
    for entry in notebooks:
        for section in entry["sections"]:
            for identifier in section["exercises"]:
                appearances.setdefault(identifier, []).append({
                    "notebook": entry["notebook"],
                    "notebook_title": entry["title"],
                    "section": section["number"],
                    "heading": section["heading"],
                })

    # The bank decides the home, and the notebook has to actually contain it.
    # If those disagree, a student following one of them ends up in the wrong
    # place, which is the whole problem this map exists to prevent.
    placement: dict[str, dict[str, Any]] = {}
    for identifier, exercise in known_exercises.items():
        seen = appearances.get(identifier, [])
        if not seen:
            problems.append(
                f"exercise '{identifier}' is in the bank but no notebook "
                f"calls exercise(\"{identifier}\")")
            continue

        home = next((a for a in seen
                     if a["notebook"] == exercise.get("notebook")), None)
        if home is None:
            problems.append(
                f"exercise '{identifier}' says it is in "
                f"{exercise.get('notebook')}, but it only appears in "
                f"{', '.join(sorted({a['notebook'] for a in seen}))}")
            continue

        home = dict(home)
        elsewhere = [a for a in seen if a is not None
                     and a["notebook"] != home["notebook"]]
        if elsewhere:
            home["also_in"] = elsewhere
        placement[identifier] = home

    # An exercise shown in a notebook but missing from the bank would give a
    # student a hint panel pointing at nothing.
    for identifier in appearances:
        if identifier not in known_exercises:
            problems.append(
                f"notebooks call exercise(\"{identifier}\"), which is not "
                "in the bank")

    known_explainers = {e["id"] for e in explainers}
    for entry in notebooks:
        for section in entry["sections"]:
            for pointer in section.get("see_also", []):
                if pointer not in known_explainers:
                    problems.append(
                        f"{entry['notebook']} calls see_also(\"{pointer}\"), "
                        "which is not in content/explainers.yml")

    # Attach the explainers to their sections.
    for explainer in explainers:
        entry = by_notebook.get(explainer["notebook"])
        if entry is None:
            problems.append(
                f"explainer '{explainer['id']}' points at "
                f"{explainer['notebook']}, which does not exist")
            continue

        match = next((s for s in entry["sections"]
                      if s["number"] == explainer["section"]), None)
        if match is None:
            problems.append(
                f"explainer '{explainer['id']}' points at "
                f"{explainer['notebook']} section {explainer['section']}, "
                f"which does not exist")
            continue

        if match["heading"] != explainer["heading"]:
            problems.append(
                f"explainer '{explainer['id']}' expects section "
                f"{explainer['section']} to be called "
                f"'{explainer['heading']}' but it is now "
                f"'{match['heading']}' — update content/explainers.yml")
            continue

        if not (ROOT / "docs" / explainer["page"]).exists():
            problems.append(
                f"explainer '{explainer['id']}' page docs/"
                f"{explainer['page']} is missing")

        # Both halves must agree. The file says this page belongs to this
        # section; the section has to actually point back at the page, or a
        # student working in the notebook never learns the page exists.
        if explainer["id"] not in match.get("see_also", []):
            problems.append(
                f"{explainer['notebook']} section {explainer['section']} "
                f"should call see_also(\"{explainer['id']}\"), because "
                f"content/explainers.yml says the page belongs there")

        match["explainer"] = {
            "id": explainer["id"],
            # "explainer" follows one notebook section; "model" follows a
            # model from end to end and is listed under its own heading on
            # the home page. Both reach the site the same way.
            "kind": explainer.get("kind", "explainer"),
            "page": explainer["page"],
            "title": explainer["title"],
            "does": " ".join(str(explainer.get("does", "")).split()),
        }

    return {"notebooks": notebooks, "placement": placement}, problems


# Short references like `t2-03` in the prose, which are not full ids and so
# survive a rename without complaint. This caught a stale timetable in the
# tutor notes the first time it ran.
SHORT_REFERENCE = re.compile(r"`((?:t[1234]|s[ab])-\d{2})`")
PROSE_FILES = ["README.md", "teaching/README.md", "content/README.md"]


def check_short_references(exercises: list[dict[str, Any]]) -> list[str]:
    """Check that `t2-03` style references in the prose still point somewhere."""
    problems: list[str] = []
    prefixes = {str(e["id"])[:5] for e in exercises}

    for name in PROSE_FILES:
        path = ROOT / name
        if not path.exists():
            continue
        for match in sorted(set(SHORT_REFERENCE.findall(path.read_text("utf-8")))):
            if match not in prefixes:
                problems.append(
                    f"{name} mentions `{match}`, which is not an exercise any "
                    "more — it was probably renumbered")
    return problems


# ---------------------------------------------------------------------------
# How hard the exercises get, and in what order
# ---------------------------------------------------------------------------

# The studios are not a difficulty ladder. They are scaffolding for a project
# the student chose, worked through in the order the session runs, so the
# rule below does not apply to them.
LADDER_EXEMPT = {"studio-a", "studio-b"}


def check_difficulty_order(exercises: list[dict[str, Any]],
                           course_map: dict[str, Any]) -> list[str]:
    """A session should start gently and build.

    A student who meets a stretch exercise as the very first thing they are
    asked to do learns that this subject is not for them. That is a bad
    lesson and an avoidable one, so it is checked rather than left to
    whoever edits the notebooks next.

    Two rules, both about the start rather than the whole curve:

    * no notebook opens with a stretch exercise
    * every taught session offers a warm-up before its first stretch

    Dips later on are fine, and often deliberate — an easier exercise after a
    hard one is a rest, not a mistake.
    """
    problems: list[str] = []
    bank = {str(e["id"]): e for e in exercises}

    ordered: dict[str, list[str]] = {}
    for notebook in course_map["notebooks"]:
        ids = [identifier
               for section in notebook["sections"]
               for identifier in section["exercises"]
               if course_map["placement"].get(identifier, {}).get("notebook")
               == notebook["notebook"]]
        if ids:
            ordered[notebook["notebook"]] = ids

    for filename, ids in ordered.items():
        session = bank[ids[0]].get("session")
        if session in LADDER_EXEMPT:
            continue
        first = bank[ids[0]]
        if first.get("difficulty") == 3:
            problems.append(
                f"{filename} opens with a stretch exercise "
                f"('{first['id']}'). Put a warm-up or a normal one first — a "
                "student who cannot do the very first thing tends to stop.")

    by_session: dict[str, list[str]] = {}
    for _filename, ids in sorted(ordered.items()):
        for identifier in ids:
            session = bank[identifier].get("session")
            by_session.setdefault(session, []).append(identifier)

    for session, ids in by_session.items():
        if session in LADDER_EXEMPT:
            continue
        levels = [bank[i].get("difficulty") for i in ids]
        if 1 not in levels:
            problems.append(
                f"session '{session}' has no warm-up exercise at all. "
                "Every taught session needs somewhere gentle to start.")
            continue
        first_warm = levels.index(1)
        first_stretch = levels.index(3) if 3 in levels else len(levels)
        if first_warm > first_stretch:
            problems.append(
                f"session '{session}' asks for a stretch exercise "
                f"('{ids[first_stretch]}') before it offers any warm-up "
                f"(the first is '{ids[first_warm]}').")

    return problems


# ---------------------------------------------------------------------------
# Figures the website draws
# ---------------------------------------------------------------------------

def build_figures() -> dict[str, Any]:
    """Numbers the explainer pages need, worked out from the real data.

    The alternative was typing them into the JavaScript, where they would
    quietly stop being true the first time anybody changed the generator.
    Deriving them here means a page cannot claim something the data does not
    say.
    """
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    from transport_ai import data  # noqa: PLC0415

    survey = data.load_journey_survey()
    grouped = survey.groupby("mode")

    by_mode = []
    for mode, rows in grouped:
        minutes = float(rows["travel_time_minutes"].sum())
        by_mode.append({
            "mode": str(mode),
            "trips": int(len(rows)),
            "mean_minutes": round(float(rows["travel_time_minutes"].mean()), 1),
            "mean_km": round(float(rows["distance_km"].mean()), 2),
            "speed_kph": round(float(rows["distance_km"].sum()) / (minutes / 60), 1),
            "satisfaction": round(float(rows["satisfaction"].mean()), 2),
        })

    by_mode.sort(key=lambda row: row["mean_minutes"])
    return {"journey_by_mode": by_mode}


# ---------------------------------------------------------------------------
# Writing the website data
# ---------------------------------------------------------------------------

PUBLIC_FIELDS = ["id", "title", "session", "notebook", "skills", "difficulty",
                 "time_minutes", "runtime", "brief", "starter", "hints",
                 "solution", "walkthrough", "check", "discussion", "rubric"]


def build_site_data(exercises: list[dict[str, Any]],
                    course_map: dict[str, Any]) -> dict[str, Any]:
    """Shape the bank into the JSON the website reads."""
    placement = course_map["placement"]

    public = []
    for exercise in exercises:
        entry = {field: exercise.get(field) for field in PUBLIC_FIELDS
                 if exercise.get(field) is not None}
        # Carry the notebook section with every exercise, so the website can
        # tell a student exactly where this sits in the notebook rather than
        # just naming the file.
        where = placement.get(str(exercise.get("id")))
        if where:
            entry["where"] = where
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
        "notebooks": course_map["notebooks"],
        "figures": build_figures(),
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

    print("\nMapping the notebooks to the website...")
    course_map, map_problems = build_map(exercises)
    all_problems.extend(map_problems)
    section_count = sum(len(n["sections"]) for n in course_map["notebooks"])
    explainer_count = sum(
        1 for n in course_map["notebooks"] for s in n["sections"]
        if s.get("explainer"))
    print(f"  {len(course_map['notebooks'])} notebooks, {section_count} "
          f"sections, {explainer_count} explainers, "
          f"{len(map_problems)} problems")

    print("\nChecking the prose still refers to real exercises...")
    prose_problems = check_short_references(exercises)
    all_problems.extend(prose_problems)
    print(f"  {len(prose_problems)} problems")

    print("\nChecking each session starts gently and builds...")
    order_problems = check_difficulty_order(exercises, course_map)
    all_problems.extend(order_problems)
    print(f"  {len(order_problems)} problems")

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
    payload = build_site_data(exercises, course_map)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")

    print(f"\nWrote {target.relative_to(ROOT)} "
          f"({target.stat().st_size / 1000:.0f} KB)")
    print("\nEverything agrees. The notebooks and the website will show the "
          "same hints and the same answers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
