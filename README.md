# Computing with AI

An introduction to programming, AI-assisted development and machine learning,
taught through transport data.

A collaboration between **Southwest Jiaotong University**, Chengdu, and the
**Institute for Transport Studies, University of Leeds**.

**Website:** <https://chris-r-uol.github.io/swjtu_computing_ai/>
**Repository:** <https://github.com/chris-r-uol/swjtu_computing_ai>

Students need no Python before they start. By the end they can load and clean
real data, write tests, use AI coding tools critically, train a neural
network, and — most importantly — tell when a correct-looking number is
wrong.

---

## For students

1. Open the Codespace: **Code → Codespaces → Create codespace on main**.
   The first build takes three or four minutes.
2. Open `notebooks/00_start_here.ipynb`.
3. Use the website for hints, answers and interactive explainers.

If anything looks broken:

```bash
python tools/doctor.py
```

It checks everything and tells you the command that fixes each problem.

---

## The shape of the module

| Session | Length | Notebooks |
|---|---|---|
| Tutorial 1 — Python foundations | 2 h | `01`, `02` |
| Tutorial 2 — Working with AI | 2 h | `03`, `04` |
| Tutorial 3 — Neural networks | 2 h | `05`, `06`, `07` |
| Choosing a model | self-study, ~45 min | `08` |
| Studio A — Build something | 3 h | `09` |
| Studio B — Make it good | 3 h | `10` |
| After the module | — | `11` |

Notebook `08` is not taught in a session. It covers classification and
clustering — the methods the studios ask students to choose between — and is
meant to be worked through before Studio A.

**Nothing is staged.** Everything is available from day one. Students who
already know Python move ahead; students who do not have a resource they can
work through at their own pace, and keep afterwards.

---

## Two surfaces, one source of truth

The course is delivered twice over, deliberately differently.

**The notebooks** (in the Codespace) are hands-on: write code, break things,
run tests.

**The website** (`docs/`, published to GitHub Pages) explains the same ideas
a different way, with interactive widgets that do things a notebook cannot —
stepping through a loop, dragging a sign around a frame, watching a learning
rate explode.

They are **not** copies of each other. But they line up section by section,
and the hints and answers *are* the same — neither by anybody's discipline:

```
content/exercises/*.yml          ← written once, here
         │
         ├─ transport_ai.coursekit  → hint() / solution() in the notebooks
         └─ tools/build.py          → docs/data/exercises.json for the website
```

`tools/build.py` runs every published answer against its own checks before it
writes anything. An answer that has quietly stopped working fails the build.

The same script reads the notebook sources to work out which sections exist
and which exercises sit in each, and publishes that as the website's
**Contents** page. A student in notebook 01 section 5 can find the matching
page; a student on that page is told which section it belongs to. Rename a
heading and the website follows. Point an explainer at the wrong section and
the build says so.

It also checks the **order** exercises are met in. Each taught session starts
with a warm-up and builds towards the stretch ones: no notebook may open on a
stretch exercise, and no session may reach one before offering something
gentle. Meeting the hardest thing first is how you lose the students who most
need the session.

---

## Repository layout

```
notebooks/            the student-facing .ipynb files (generated)
notebooks_src/        their source, in percent format — edit these
content/exercises/    the exercise bank: briefs, hints, answers, checks
src/transport_ai/     the course module students import and read
tests/                unit tests, written to be read as examples
data/                 everything the course uses; nothing is downloaded
docs/                 the website, plain HTML/CSS/JS, no build step
tools/                the scripts that keep it all in step
teaching/             notes for whoever is running the sessions
```

### Why notebooks are generated

A `.ipynb` is JSON with code buried in lists of strings: unreadable diffs,
constant merge conflicts, and megabytes of stray output. So the teaching
material lives in `notebooks_src/*.py` and `tools/build_notebooks.py` builds
the notebooks from it. Students edit the notebooks as normal; maintainers
edit the sources.

---

## For maintainers

### Everyday commands

```bash
python tools/doctor.py              # is everything working?
python tools/make_data.py           # rebuild the invented Chengdu data
python tools/build_notebooks.py     # notebooks_src/*.py  →  notebooks/*.ipynb
python tools/build.py               # check every answer, build the site data
python tools/run_notebooks.py       # execute every notebook end to end
pytest                              # the unit tests
ruff check src/ tools/ tests/       # style
```

### Previewing the website

```bash
python -m http.server 8111 --directory docs
```

Open <http://localhost:8111>. There is no build step — it is plain files.

### How the site is published

GitHub Pages serves `docs/` directly from the `main` branch. Push to `main`
and the site updates a minute or so later; there is no deployment workflow,
because there is nothing to build.

`docs/.nojekyll` stops GitHub running Jekyll over the folder, which would
otherwise hide anything beginning with an underscore.

The one generated file, `docs/data/exercises.json`, is built by
`python tools/build.py` and committed. CI fails if it is out of date, which
is what stops a stale answer reaching students.

### Adding an exercise

1. Add an entry to the right file in `content/exercises/`. The fields are
   documented in [`content/README.md`](content/README.md).
2. Give it a `check:` block. This is what stops the answer rotting.
3. Reference it from a notebook source with `exercise("your-id")`.
4. Run `python tools/build.py`. It will tell you if anything is wrong —
   including if your last hint gives the whole answer away.
5. Run `python tools/build_notebooks.py` and commit both.

### What CI enforces

- the unit tests and doctests pass
- `ruff` is clean
- **the generated data is reproducible** — regenerating must not change a
  single byte, or every hint quoting a number becomes suspect
- **every published answer still passes its own checks**
- the notebooks are in step with their sources
- `docs/data/exercises.json` is committed and current
- every notebook runs top to bottom without error

---

## The data

Everything is **inside the repository**. No notebook, test or web page
downloads anything while a student is working.

That is a deliberate constraint, not an accident. Students on this module are
in Chengdu and in Leeds, and access to servers outside China is not reliable.
An exercise that fails because a data portal is unreachable is a bad
exercise.

| Folder | What | Licence |
|---|---|---|
| `data/synthetic/` | Invented Chengdu transport data, generated from a fixed seed | course material |
| `data/osm/` | Real road networks for Chengdu and Leeds | ODbL, © OpenStreetMap contributors |
| `data/stats19/` | Real road collisions, Leeds and Sheffield 2021–2024 | OGL v3.0, © Department for Transport |
| `data/traffic/` | Real traffic counts for the same two cities and years — the denominator | OGL v3.0, © Department for Transport |

Full provenance, including the known gaps and the traps we left in on
purpose, is in [`data/README.md`](data/README.md).

Any work using the STATS19 extract must carry:

> Contains public sector information licensed under the Open Government
> Licence v3.0. Source: Department for Transport, reported road casualty
> statistics (STATS19).

---

## Design decisions worth knowing about

**Invented data for teaching, real data for judgement.** Generated data is
identical for everybody, so a hint can say "you should get 86.9%" and be
right. But invented data has no surprises its author did not put there, so
the course also uses two real datasets, complete with their real problems —
under-reporting, a missing year for one city, extracts that cover different
areas.

**The CPU build of PyTorch, pinned deliberately.** Plain `torch` from PyPI
is the CUDA build on Linux: it pulls in 3.3 GB of NVIDIA libraries and
900 MB of Triton that a Codespace can never use, taking the environment to
6.1 GB and making setup slow enough to fail on a small machine. The
`+cpu` pins in `requirements.txt` avoid that, and `tools/doctor.py` warns if
somebody ends up with the CUDA build anyway.

**PyTorch first, TensorFlow read-only.** Tutorial 3 teaches PyTorch because
the training loop is visible, then maps the same model onto Keras so students
can read the large amount of published transport and vision code written in
it. TensorFlow is optional; the notebook degrades gracefully without it.

**The honest negative result is kept.** In Tutorial 3 the neural network does
*not* beat linear regression on the tabular task, and the notebook says so at
length. Tutorial 3's vision section then shows a problem where the network
wins by a mile. Students should leave knowing that choosing the model is a
judgement, not a ritual.

**Reading age around 16, in English.** Short sentences, plain words, one idea
per paragraph. The audience is international and mostly not writing in their
first language. Technical precision is never traded away for simplicity, but
sentence length is.

**AI tools taught through their failures.** Tutorial 2 does not need students
to have Copilot. Every exercise uses code that has already been generated,
with real bugs in it — an average that weights the wrong thing, a join that
double counts, an off-by-one hidden by Python's negative indexing. Live tools
help but are never required.

---

## Acknowledgements

Road safety data: Department for Transport, reported road casualty statistics
(STATS19), Open Government Licence v3.0.

Road network data: © OpenStreetMap contributors, Open Database Licence.
