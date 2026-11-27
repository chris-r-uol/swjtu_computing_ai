# The exercise bank

Every exercise in this course is defined **once**, here, in YAML. Both the
notebooks and the website read from these files. That is the only way to keep
a hint on the website identical to the hint a student sees in a notebook.

Never write a hint or an answer directly into a notebook or a web page.
Write it here, then run:

```bash
python tools/build.py
```

That command rebuilds `docs/data/exercises.json` for the website and checks
that every answer still works.

## Fields

| Field | Required | What it is |
|---|---|---|
| `id` | yes | Unique, lower case, e.g. `t1-05-late-buses`. Used by both surfaces. |
| `title` | yes | Short name shown as a heading. |
| `session` | yes | `tutorial-1`, `tutorial-2`, `tutorial-3`, `studio-a`, `studio-b`. |
| `notebook` | yes | The notebook file this belongs to. |
| `skills` | yes | List of tags, e.g. `[loops, conditionals]`. Drives the website filter. |
| `difficulty` | yes | 1 warm-up, 2 normal, 3 stretch. |
| `time_minutes` | yes | Honest estimate for a student who has done the reading. |
| `brief` | yes | The task. Markdown. Keep it to a few short sentences. |
| `starter` | no | Code the student begins from. |
| `hints` | yes | Two to four hints, each one step more specific. The last hint must not be the answer. |
| `solution` | yes | A complete, working answer. |
| `walkthrough` | yes | Why the answer works, and the mistake people usually make. |
| `check` | no | Assertions run against the solution in CI. This is what stops answers rotting. |
| `runtime` | yes | `browser` if it runs in Pyodide on the website, `notebook` if it needs PyTorch or the data files. |
| `discussion` | no | A question with no single right answer, for the tutor to raise. |

## Rules for hints

Three hints, and they must do three different jobs:

1. **Point at the right idea.** Name the tool, not the code. "You need a loop
   and a counter."
2. **Show the shape.** Give the structure with the key part missing.
3. **Unstick them.** Give the hard line, but not the whole answer.

A student who reads all three hints should still have to write something.
