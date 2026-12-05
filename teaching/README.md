# Notes for whoever is running the sessions

Written for a tutor who did not build this. It covers what each session is
for, where students reliably get stuck, and what is worth doing live.

The whole module hangs on one idea, and it is worth saying out loud in the
first ten minutes and again at the end:

> **Correct code can still give you the wrong answer, and noticing is the
> job.**

Every session has a worked example of it. Those examples are the spine. If
you are short of time, cut the syntax and keep them.

---

## Before the first session

- Make a Codespace yourself from a clean clone and time it. It is three to
  four minutes, and students will all do it at once.
- Run `python tools/doctor.py` and read its output, so you recognise it when
  a student shows you theirs.
- Check the website is published and that you can reach it from the teaching
  room.
- Decide what you will say about AI tools and assessment, and say it on day
  one rather than later.

---

## Tutorial 1 — Python foundations (2 hours)

**Notebooks:** `01_python_foundations`, `02_good_practice`

### Shape of the session

| Time | What |
|---|---|
| 0:00 | Setup, `00_start_here`, the four ways to get help |
| 0:20 | Notebook 01: variables through to functions |
| 1:00 | Break |
| 1:10 | Notebook 01: pandas, and the metro example |
| 1:30 | Notebook 02: the two kinds of bug, and the first test |
| 2:00 | End |

You will not finish notebook 02 in the room. That is fine and expected — say
so, rather than rushing.

### The moment that matters

`t1-09-first-dataframe`. Students compute average journey time by mode and
find the metro is slower than walking. The code is right. The question was
wrong: people use the metro for long trips.

**Do this live.** Ask the room what it means before you show the distance
column. Several will say the metro is slow. Let that sit for a moment before
you add one line and turn it around.

### Where they get stuck

| Problem | What to say |
|---|---|
| `"5" + 3` | Type is not decoration. Everything from a CSV is text until you convert it. |
| Counter inside the loop | Ask them to predict the answer before running it. |
| `and` instead of `&` in pandas | "`and` asks *is this one thing true*, and a column of 4,032 values is not one thing." |
| Indentation | Say it is not style; it is what decides which lines belong to what. |
| Won't read the traceback | Read one aloud, slowly, bottom line first. Most have never been shown how. |

### If the group is already confident

Send them to `t1-10-punctuality-by-route` and then straight to notebook 03.
Ask them to bring back an answer to the discussion question: *you found that
punctuality falls in heavy rain — before you tell anyone, what else could
explain it?*

---

## Tutorial 2 — Working with AI (2 hours)

**Notebooks:** `03_ai_assisted_coding`, `04_agentic_workflows`

The most novel session, and the one where the teaching is least about
syntax. **No student needs Copilot access.** Every exercise uses code that
has already been generated.

### Shape of the session

| Time | What |
|---|---|
| 0:00 | Three tools, three failure modes |
| 0:10 | `t2-01` — the invented function (warm-up; everybody gets this one) |
| 0:25 | `t2-02` — it cannot see your data |
| 0:40 | `t2-03` — prompting as specification |
| 1:00 | Break |
| 1:10 | `t2-04` — the average that is 25% too high |
| 1:30 | Agents: the loop, the questions, the brief |
| 1:45 | `t2-09` and `t2-10` — reviewing a diff, and the join |
| 2:00 | End |

Each session runs warm-up, then normal, then stretch, and that is enforced
rather than hoped for: `tools/build.py` fails the build if a notebook opens
with a stretch exercise, or if a session reaches one before offering a
warm-up.

### The moment that matters

`t2-04-average-of-averages`, which is the **fourth** exercise, not the first.
It used to open the session. Opening on the hardest thing in the notebook is
a good way to lose the students who most need the session, so they now reach
it having already got three right.

The AI's code computes the mean of detector readings: 46.4 km/h. The honest figure, weighted by how many vehicles were
there, is 37.2.

Students find this hard to believe until they see the chart in the notebook,
where the speed line dips exactly where the traffic area is tallest. **Show
that chart.** Then say the sentence the module is built on: the code was not
wrong, the question was.

The website explainer *Which average?* has a draggable version. It works well
on a projector.

### Where they get stuck

- **They look for a bug in the code.** There isn't one. Keep redirecting to
  "what is being counted once?"
- **"So AI is bad?"** No — say clearly that these tools are genuinely useful
  and the point is supervision, not avoidance. The students who conclude they
  should not use AI have missed as badly as the ones who trust it blindly.
- **Writing a brief feels like wasted effort.** Agree with them: for a
  one-line function it *is*. Then point at a fifteen-file change.

### Worth doing live

Take a vague prompt from the room, run it against whatever assistant you
have, and review the output together. It is more convincing than any
prepared example — particularly when it works, and you still find the
assumption it made silently.

---

## Tutorial 3 — Neural networks (2 hours)

**Notebooks:** `05_tensors_and_autograd`, `06_training_a_model`,
`07_vision_and_frameworks`

Three notebooks in two hours is too much for most students to finish. The
notebooks are written to be worked through afterwards; in the room, aim to
get everybody through 05 and most of 06.

### Shape of the session

| Time | What |
|---|---|
| 0:00 | Tensors, shapes, and the broadcasting bug |
| 0:25 | Autograd — check PyTorch against calculus by hand |
| 0:40 | `t3-05` — training with no framework |
| 1:00 | Break |
| 1:10 | The same loop with PyTorch's tools; training curves |
| 1:35 | `t3-09` — the honest comparison |
| 1:50 | Demo notebook 07; set it as follow-up |
| 2:00 | End |

### The two moments that matter

**`t3-09-beat-the-baseline`.** The neural network gets 1.18 minutes of error.
Linear regression gets 1.18 minutes. The network wins by nothing.

Do not soften this. Walk through *why* — the data generator adds its effects
up, and linear models are the right shape for things that add up. Then say
plainly that on small tables of numbers, linear models and gradient boosting
are usually as good or better, and that this is well known among people who
do it for a living and routinely left out of introductory courses.

**`t3-11` and `t3-13`.** Then show a problem where the network wins
overwhelmingly: a sign that can appear anywhere in the frame takes a flat
model from 85% to 50%, while a convolutional model gets 89% with a tenth of
the parameters.

Finish on the confusion matrix. Every error the model makes is circle
confused with octagon — in real signs, *stop* confused with a speed limit. A
model at 95% whose mistakes are all that one pair is more dangerous than one
at 90% whose mistakes are spread evenly. That lands, and it is the bridge to
anybody who wants to go on to vision safety work.

### Where they get stuck

| Problem | What to say |
|---|---|
| Loss is `nan` | Learning rate too high, or a missing `zero_grad()`. Those two cover most cases. |
| Loss will not move | Not scaled, learning rate too low, or `optimiser.step()` missing. |
| Shape errors | Print both shapes. It is almost always the answer. |
| `[3,1]` against `[3]` | Use the website's *Shapes and broadcasting* page — it is quicker than explaining. |
| "Why is it not better?" | Good. That is the lesson, not a problem. |

---

## Studio A — Build something (3 hours)

**Notebook:** `09_studio_a`

### The rule that decides whether anybody finishes

By 2:30 every student must have something that runs end to end: data loaded,
a baseline, a number. Not a plan for something good — a bad version of the
whole thing.

**Enforce this.** It is the single best predictor of a finished project.
Walk the room at 1:30 and again at 2:15 and ask the same question: *what
runs right now?*

### Scoping is the session, not the warm-up

Twenty minutes of scoping saves two hours. Have every student read their
scope to somebody else, who asks three questions:

1. What will you have at 2:30 today?
2. What is your baseline, and what number does it get?
3. What will you do if the main idea does not work?

If they cannot answer all three in a sentence each, send them back to the
scope. Do not let them start coding.

### What to watch for

- **Too big.** Almost all of them, the first time. The fix is the
  *out of scope* heading: make them write down the three most interesting
  things they are not going to do.
- **No baseline.** Without one they cannot tell whether they succeeded.
- **Mapping.** Maps look impressive and eat a whole session. Allow it only
  when the question genuinely needs it.
- **Project 6** (OSM plus STATS19): only 58% of Leeds collisions fall inside
  the road extract. Make sure they find that themselves — it is a better
  lesson than being told.

---

## Studio B — Make it good (3 hours)

**Notebook:** `10_studio_b`

### Keep them off the model

The temptation is to spend three hours tuning. Push them towards error
analysis and writing up — those are where the marks and the learning are.

Say it plainly: *a model one percent better that nobody understands is worth
less than the same model with a clear account of where it fails.*

### The two things that lift a project

**Error analysis** (`sb-01`). Break the error down by group and look at the
bias, not just the size. On the bus model, the error is much worse on heavy
rain days and the bias is negative — it under-predicts delay exactly when
passengers are suffering most. One overall number hides that completely.

**Limitations** (`sb-02`). The heading everybody leaves out is *what this
must not be used for*. Students think admitting limits makes their work look
weak. It is the opposite, and the gap between a good project and an excellent
one is usually this section.

### The last twenty minutes

Pairs, five minutes each, four questions:

1. What was your baseline, and by how much did you beat it?
2. Where is your model worst?
3. What would you need to answer this properly?
4. What is the one thing you would not want quoted out of context?

A student who can answer those four clearly has finished the module, whatever
their accuracy.

---

## How this maps to the module learning outcomes

This resource is not the whole module — the guided readings and videos carry
the concepts, and this carries the practice. The table says where each
outcome is actually met here, so a gap is visible rather than assumed.

| Outcome | Where it is met | Notes |
|---|---|---|
| **1.** Familiar with the common ML and DL models in transport | `08` section 1 (regression / classification / clustering, and where neural networks fit); linear regression `06`; MLP `06`; CNN `07`; logistic regression `08`; k-means `08` | Breadth is deliberately a map plus four worked families, not a survey of everything |
| **2.** Prepare a transport dataset: define the observation, select variables, check missing and repeated records | `02` (cleaning, duplicates); `t2-10` (the observation changing under a join); `sa-02` (`first_look`: shape, missing, constant, duplicated, ranges); `08` section 4 (estimated flows, missing link lengths) | The phrase "define the observation" is used explicitly in `sa-02` and `t2-10` |
| **3.** Choose and fit a classification / clustering or neural network model for a stated transport question | `t4-01` (which shape of question); `t4-02` (logistic regression on collision severity); `t4-04` (k-means on traffic mix); `06`/`07` (neural networks) | Before `08` existed students had only one family and nothing to choose between |
| **4.** Justify a train/test split or cluster check, and compare with a reference | `t3-08` (split, with why to shuffle and why to scale on training statistics only); `t3-09` and `t4-03` (compare with a baseline); `t4-05` (elbow, silhouette, cluster sizes); `08` section 5 (clusters against road category, which was not clustered on) | `t4-05` is the cluster-check outcome, and it deliberately shows the best silhouette being the wrong answer |
| **5.** Interpret outcomes and identify a limit on their operational use | `t3-13` (confusion matrix, robustness curve, "what you would say about putting this in a vehicle"); `sb-01` (error and bias by group); `sb-02` (limitations, including what the work must not be used for); `t4-06` (major roads only, estimated flows, reported collisions only) | The strongest-covered outcome |

### On the objectives

**"Open-source transport datasets."** Three of the four data families are
genuinely open and vendored with their licences: OpenStreetMap networks
(ODbL), STATS19 collisions and DfT traffic counts (both OGL v3.0). The
Chengdu files are synthetic on purpose — generated from a fixed seed so that
every student gets identical numbers and a hint can say "you should get
86.9%" and be right. `data/README.md` states which is which and why.

**"Implement codes on open-source transport datasets."** Tutorials 2 and 3
and notebook `08` all work on the real open data; Tutorial 1 starts on the
synthetic files because reproducible numbers matter most while people are
learning the syntax.

### Known gaps, stated rather than hidden

* **Tree-based models** (decision trees, random forests, gradient boosting)
  are named in `08` as the usual alternative on tabular data but are not
  fitted anywhere. If a reading covers them, a student could add one to a
  project without help; if not, this is the most likely next addition.
* **Time series forecasting** is not covered. Several project ideas invite
  it, and students attempting one will need support.
* **Spatial methods** beyond plotting are not covered; `11` points at
  geopandas for anybody whose project needs them.

## Assessment notes

The exercise bank has `rubric:` entries on the open-ended tasks
(`t2-03`, `t2-06`, `t2-07`, `sa-01`, `sb-02`). They are written as observable criteria
and transfer straight into a marking scheme.

Things worth weighting heavily:

- **A baseline, and a comparison against it.** Without one, no result means
  anything.
- **Error analysis by group**, not just an overall score.
- **A limitations section that names a decision the work must not be used
  for.**
- **An honest negative result**, reported as a finding rather than hidden.

Things worth weighting lightly: model accuracy, the number of techniques
tried, how modern the method is.

On AI use: ask for a sentence saying which tools were used and for what. Make
clear it is not a penalty. The test to apply is whether the student can
explain why each line is there and what would break without it.

---

## If something is broken

```bash
python tools/doctor.py       # a student's setup
python tools/build.py        # every answer still passes its checks
python tools/run_notebooks.py  # every notebook runs end to end
```

CI runs all three on every push, so a broken notebook should never reach a
teaching room. If one does, `tools/run_notebooks.py` will name the cell.
