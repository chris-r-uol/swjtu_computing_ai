"""Hints, answers and progress, inside the notebook.

The website and these notebooks must never disagree about an exercise. The
way we guarantee that is simple: there is exactly one copy of every brief,
hint and answer, in `content/exercises/`, and both surfaces read it. This
module is the notebook's reader.

Four functions, and you will use all of them:

    exercise("t1-04-count-late-buses")   show the task and the starter code
    hint("t1-04-count-late-buses")       one hint, a little more each time
    solution("t1-04-count-late-buses")   the answer, when you are ready
    check("t1-04-count-late-buses")      test your own code against it
    see_also("loops")                    the matching page on the website

A word about `solution`. Looking at the answer is allowed. Looking at the
answer *before you have written anything* is how you finish the session with
notes you cannot use. Write something wrong first. Being stuck for five
minutes is where the learning happens; being stuck for twenty-five is not,
and that is what the hints are for.
"""

from __future__ import annotations

import contextlib
import io
from functools import lru_cache
from typing import Any

from transport_ai.data import course_root

# How many hints each exercise has given out so far in this session.
_hints_given: dict[str, int] = {}

# The published course website. Every link printed in a notebook is built
# from this, so there is one place to change if it ever moves.
SITE = "https://chris-r-uol.github.io/swjtu_computing_ai"


# ---------------------------------------------------------------------------
# Reading the bank
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _bank() -> dict[str, dict[str, Any]]:
    try:
        import yaml
    except ImportError as error:  # pragma: no cover
        raise ImportError(
            "PyYAML is needed to read the exercise bank.\n"
            "    pip install PyYAML"
        ) from error

    folder = course_root() / "content" / "exercises"
    bank: dict[str, dict[str, Any]] = {}
    for path in sorted(folder.glob("*.yml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for entry in document.get("exercises", []):
            bank[str(entry["id"])] = entry
    return bank


def _get(exercise_id: str) -> dict[str, Any]:
    bank = _bank()
    if exercise_id not in bank:
        close = [key for key in bank
                 if key.startswith(exercise_id.split("-")[0])][:6]
        raise KeyError(
            f"There is no exercise called {exercise_id!r}.\n"
            f"Did you mean one of these? {close}"
        )
    return bank[exercise_id]


# ---------------------------------------------------------------------------
# Showing things nicely
# ---------------------------------------------------------------------------

def _show(markdown: str) -> None:
    """Render markdown in Jupyter, or print it anywhere else."""
    try:
        from IPython.display import Markdown, display  # noqa: PLC0415
        display(Markdown(markdown))
    except Exception:  # noqa: BLE001 - not in a notebook, plain text is fine
        plain = markdown.replace("**", "").replace("### ", "").replace("## ", "")
        print(plain)


DIFFICULTY_LABEL = {1: "warm-up", 2: "normal", 3: "stretch"}


def exercise(exercise_id: str) -> None:
    """Show the task, how long it should take, and the starter code."""
    entry = _get(exercise_id)
    difficulty = DIFFICULTY_LABEL.get(entry.get("difficulty", 2), "normal")

    parts = [
        f"### {entry['title']}",
        f"*{difficulty} · about {entry['time_minutes']} minutes · "
        f"`{exercise_id}`*",
        "",
        str(entry["brief"]).strip(),
    ]

    if entry.get("starter"):
        parts += ["", "**Start from this:**", "",
                  "```python", str(entry["starter"]).rstrip(), "```"]

    if entry.get("rubric"):
        parts += ["", "**A good answer does all of these:**", ""]
        for item in entry["rubric"]:
            parts.append(f"- {item}")

    total = len(entry.get("hints", []))
    parts += [
        "",
        f"Stuck? `hint(\"{exercise_id}\")` — there are {total}. "
        f"Then `solution(\"{exercise_id}\")`.",
        "",
        f"Same exercise on the website, with the hints and the answer laid "
        f"out on one page: [{exercise_id}]({SITE}/exercise.html"
        f"?id={exercise_id})",
    ]
    _show("\n".join(parts))


def hint(exercise_id: str, level: int | None = None) -> None:
    """Give the next hint. Call it again for a more specific one.

    Pass `level=1` to go back to the first hint.
    """
    entry = _get(exercise_id)
    hints = entry.get("hints") or []
    if not hints:
        _show("This exercise has no hints.")
        return

    if level is None:
        level = _hints_given.get(exercise_id, 0) + 1
    level = max(1, min(level, len(hints)))
    _hints_given[exercise_id] = level

    body = [f"**Hint {level} of {len(hints)}** — {entry['title']}", "",
            str(hints[level - 1]).strip()]

    if level < len(hints):
        body += ["", f"*Still stuck? Run `hint(\"{exercise_id}\")` again.*"]
    else:
        body += ["", "*That is the last hint. Have a go, then check your "
                 f"answer with `solution(\"{exercise_id}\")`.*"]
    _show("\n".join(body))


def solution(exercise_id: str, explain: bool = True) -> None:
    """Show the answer and why it works.

    Read the explanation, not only the code. The code tells you what to type.
    The explanation tells you what to do next time.
    """
    entry = _get(exercise_id)
    parts = [f"### Answer — {entry['title']}", "",
             "```python", str(entry["solution"]).rstrip(), "```"]
    if explain and entry.get("walkthrough"):
        parts += ["", "**Why it works**", "",
                  str(entry["walkthrough"]).strip()]
    if entry.get("discussion"):
        parts += ["", "**Something to think about**", "",
                  str(entry["discussion"]).strip()]
    _show("\n".join(parts))


def check(exercise_id: str, namespace: dict[str, Any] | None = None) -> None:
    """Test *your* code against the exercise's checks.

    Call it after you have written your answer, like this:

        check("t1-04-count-late-buses", globals())

    It runs the same assertions the course uses to test its own answers. If
    one fails, the message tells you which.
    """
    entry = _get(exercise_id)
    checks = entry.get("check")
    # Nothing is returned on purpose. A returned True or False would be
    # echoed under the message in every notebook cell, and the message
    # already says what happened.
    if not checks:
        _show(f"`{exercise_id}` has no automatic check. "
              "Compare your answer with `solution()` instead.")
        return

    if namespace is None:
        _show(
            "**Pass your variables in**, like this:\n\n"
            f"```python\ncheck(\"{exercise_id}\", globals())\n```\n\n"
            "Without `globals()` this function cannot see the variables you "
            "made."
        )
        return

    scope = dict(namespace)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(str(checks), f"<check {exercise_id}>", "exec"), scope)  # noqa: S102
    except AssertionError as error:
        message = str(error) or "one of the checks did not hold"
        _show(f"**Not yet.** {message}\n\n"
              f"Try `hint(\"{exercise_id}\")`.")
        return
    except NameError as error:
        _show(f"**Something is missing.** {error}\n\n"
              "The check expects a variable your code has not made yet. "
              f"Look at the starter code in `exercise(\"{exercise_id}\")`.")
        return
    except Exception as error:  # noqa: BLE001
        _show(f"**That raised an error.** `{type(error).__name__}: {error}`")
        return

    _show(f"**Correct.** Well done — `{exercise_id}` passes every check.")


@lru_cache(maxsize=1)
def _explainers() -> dict[str, dict[str, Any]]:
    try:
        import yaml
    except ImportError:  # pragma: no cover
        return {}
    path = course_root() / "content" / "explainers.yml"
    if not path.exists():
        return {}
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(e["id"]): e for e in document.get("explainers", [])}


def see_also(explainer_id: str) -> None:
    """Point at the website page that covers this part of the notebook.

    Call it at the top of a section. The text comes from
    `content/explainers.yml`, which also records which notebook and section
    the page belongs to — and `tools/build.py` checks that the section here
    is the section the file claims. So the two surfaces cannot drift apart
    without the build saying so.
    """
    entry = _explainers().get(explainer_id)
    if entry is None:
        known = sorted(_explainers())
        _show(f"There is no explainer called `{explainer_id}`. "
              f"These exist: {known}")
        return

    url = f"{SITE}/{entry['page']}"
    does = " ".join(str(entry.get("does", "")).split())
    _show(
        f"> **On the website: [{entry['title']}]({url})**  \n"
        f"> {does}  \n"
        f"> *This page covers {entry['notebook']} section "
        f"{entry['section']}, which is this one.*"
    )


# ---------------------------------------------------------------------------
# Finding your way around
# ---------------------------------------------------------------------------

def list_exercises(session: str | None = None,
                   skill: str | None = None) -> None:
    """List the exercises, optionally filtered by session or by skill."""
    rows = []
    for identifier, entry in _bank().items():
        if session and entry.get("session") != session:
            continue
        if skill and skill not in (entry.get("skills") or []):
            continue
        rows.append((identifier, entry))

    if not rows:
        _show("No exercises match that. Try `list_exercises()` with nothing "
              "in the brackets.")
        return

    lines = ["| id | title | level | minutes |", "|---|---|---|---|"]
    for identifier, entry in rows:
        lines.append(
            f"| `{identifier}` | {entry['title']} | "
            f"{DIFFICULTY_LABEL.get(entry.get('difficulty', 2), '')} | "
            f"{entry.get('time_minutes', '?')} |"
        )
    lines.append("")
    lines.append(f"*{len(rows)} exercises.*")
    _show("\n".join(lines))


def website(exercise_id: str | None = None) -> None:
    """Print the web address for an exercise, or for the course site."""
    base = SITE
    if exercise_id:
        _get(exercise_id)
        _show(f"Open this exercise on the website: "
              f"<{base}/exercise.html?id={exercise_id}>")
    else:
        _show(f"The course website: <{base}/>")
