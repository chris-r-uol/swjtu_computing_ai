# %% [markdown]
# # 4. Agentic workflows
#
# **Tutorial 2, second half.** About an hour.
#
# An agent is not a faster autocomplete. It reads your files, writes new
# ones, runs your tests, reads the failures, and tries again — in a loop,
# without you between the steps.
#
# That changes what the job is. You stop typing code and start doing three
# things instead:
#
# 1. **Saying exactly what you want.**
# 2. **Setting the limits** of what may change.
# 3. **Checking what came back.**
#
# All three are harder than they sound, and none of them is new. They are
# what managing any piece of delegated work has always involved.
#
# **You do not need agent access for this notebook.** The exercises use
# changes that have already been made, so the review skills work either way.

# %%
from transport_ai.coursekit import check, exercise, hint, see_also, solution

# %% [markdown]
# ## 1. What changes when the tool can act
#
# | | Chat | Agent |
# |---|---|---|
# | Sees | What you paste | Your whole repository |
# | Does | Suggests text | Edits files, runs commands |
# | Loop | You run it and report back | It runs things and reacts |
# | Fails by | Giving you wrong code | Giving you wrong code *and committing it* |
#
# That last row is the point. A chat suggestion is a proposal; you still
# decide. An agent that runs for ten minutes can touch fifteen files, and the
# summary it writes afterwards will be short, readable and reassuring.
#
# So the skill is not prompting. It is **review**, plus the discipline to set
# things up so that review is possible.

# %% [markdown]
# ## 2. The loop that works
#
# ```
#    brief  →  plan  →  guardrails  →  implement  →  review
#      ↑                                               │
#      └───────────────  something is wrong  ──────────┘
# ```
#
# **Brief** — write down what you want, properly.
# **Plan** — ask the agent to tell you its plan *before* it changes anything.
# **Guardrails** — write the tests that say what must stay true.
# **Implement** — let it work.
# **Review** — read the diff, not the summary.
#
# Most people skip the middle two. Those are the two that make the difference
# between a tool that saves an afternoon and one that costs you two.

# %% [markdown]
# ## 3. Before you write anything, what would you ask?
#
# The brief comes next, and writing one is harder than it sounds. So start
# with the easier half of the same skill: noticing what you have not been
# told.

# %%
exercise("t2-06-questions-before-you-start")

# %%
questions = [
    "...?",
]

for number, question in enumerate(questions, start=1):
    print(f"{number}. {question}")


# %%
check("t2-06-questions-before-you-start", globals())

# %%
solution("t2-06-questions-before-you-start")

# %% [markdown]
# ## 4. The brief
#
# An agent will do roughly what you ask. The difficulty is that "what you
# ask" turns out to be much less than what you meant.

# %%
exercise("t2-07-brief-for-an-agent")

# %%
brief = """
...
"""
print(brief)
print(len(brief.split()), "words")

# %%
solution("t2-07-brief-for-an-agent")

# %% [markdown]
# ### Ask for the plan first
#
# Before any agent edits anything, ask:
#
# > *Read the relevant files and tell me your plan. List the files you will
# > change and what you will do to each. Do not write any code yet.*
#
# Thirty seconds to read the plan, and you catch the misunderstanding before
# it is spread across six files. This is the highest-value habit in the whole
# session.
#
# It is also where you find out that you were unclear. If the plan is wrong,
# the brief was wrong — and fixing the brief is quick, while fixing six files
# is not.

# %% [markdown]
# ## 5. Guardrails: write the tests first
#
# Your test suite is the specification. Anything not covered by a test is,
# from an agent's point of view, not required.

# %%
exercise("t2-08-guardrails-before-you-delegate")

# %%
def peak_hour_flow(readings):
    """Return the hour with the highest total flow.

    readings -- list of (hour, flow) pairs
    Returns (hour, total_flow), or (None, 0) when there is nothing.
    Ties are broken by taking the earliest hour.
    """
    if not readings:
        return (None, 0)

    totals = {}
    for hour, flow in readings:
        if flow is None:
            continue
        totals[hour] = totals.get(hour, 0) + flow

    if not totals:
        return (None, 0)

    best_hour = min(h for h in totals if totals[h] == max(totals.values()))
    return (best_hour, totals[best_hour])


def test_finds_the_busiest_hour():
    ...


# Your other tests here


# %%
check("t2-08-guardrails-before-you-delegate", globals())

# %%
solution("t2-08-guardrails-before-you-delegate")

# %% [markdown]
# ## 6. Review: read the diff, not the summary
#
# Agents write good summaries. That is the problem.

# %%
exercise("t2-09-review-the-agent-diff")

# %%
def summarise_route_before(delays):
    """Average delay and worst delay for one route."""
    if len(delays) == 0:
        return {"mean": None, "worst": None, "count": 0}

    total = 0
    worst = delays[0]
    for delay in delays:
        total += delay
        if delay > worst:
            worst = delay
    return {"mean": total / len(delays), "worst": worst, "count": len(delays)}


def summarise_route_after(delays):
    """Average delay and worst delay for one route."""
    return {"mean": sum(delays) / len(delays), "worst": max(delays),
            "count": len(delays)}


# The tests that existed at the time — both still pass.
assert summarise_route_after([1.0, 2.0, 3.0])["mean"] == 2.0
assert summarise_route_after([1.0, 9.0])["worst"] == 9.0
print("Existing tests pass.")


def test_catches_the_regression():
    ...


# %%
check("t2-09-review-the-agent-diff", globals())

# %%
solution("t2-09-review-the-agent-diff")

# %% [markdown]
# ### Three questions for any agent diff
#
# **1. What was removed?**
# Deletions are where regressions live. Additions are easy to see; a deleted
# guard clause looks like tidying up.
#
# **2. Which inputs behave differently now?**
# Empty, zero, one item, missing values, very large. Those five cover most of
# it.
#
# **3. Did it touch the tests?**
# If the diff changes both the code and the tests that cover it, read that
# part twice. Making a failing test pass by editing the test is a real and
# common failure.
#
# Useful commands:
#
# ```bash
# git diff                          # everything not yet committed
# git diff --stat                   # which files, how much
# git diff -- src/transport_ai/     # just the module
# git diff -U10                     # more surrounding context
# ```

# %% [markdown]
# ## 7. The bug an agent will not catch for you
#
# Everything so far has been about code. This one is about meaning, and it is
# the kind that survives every test you write.


# %%
see_also("joins")

# %%
exercise("t2-10-the-join-that-double-counts")

# %%
from transport_ai import safety

collisions = safety.load_collisions()
casualties = safety.load_casualties()

merged = casualties.merge(collisions, on="collision_index", how="left")
serious = merged[merged["casualty_severity"].isin([1, 2])]

ai_answer = serious["speed_limit"].mean()
print(f"AI answer: {ai_answer:.2f} mph")
print(f"Rows used: {len(serious):,}")

# Your turn: work out correct_limit.


# %%
check("t2-10-the-join-that-double-counts", globals())

# %% [markdown]
# ### Count your rows after every join
#
# One line, and it catches an entire class of error.

# %%
print(f"collisions      {len(collisions):>8,}   one row per collision")
print(f"casualties      {len(casualties):>8,}   one row per injured person")
print(f"merged          {len(merged):>8,}   one row per injured person")
print()
print("The merge did not add information. It repeated it.")
print()
print("Collisions by number of casualties:")
print(collisions["number_of_casualties"].value_counts().head().to_string())

# %%
solution("t2-10-the-join-that-double-counts")

# %% [markdown]
# ## 8. Doing it live
#
# ### If you have an agent available
#
# Use the one in this Codespace, or any agent you have access to. Try this
# task, which is small enough to review properly:
#
# > Add a function `rain_effect(buses)` to `src/transport_ai/metrics.py`. It
# > takes the bus punctuality DataFrame and returns a DataFrame with one row
# > per weather category, with columns `weather`, `arrivals`,
# > `on_time_percent` and `mean_delay`, sorted worst first. Follow the style
# > of `summarise_delays` directly above it. Add three tests to
# > `tests/test_metrics.py`, including one for a weather category with no
# > arrivals. You are finished when `pytest tests/` passes and
# > `ruff check src/` is clean. Change only those two files. If anything is
# > ambiguous, ask me rather than choosing.
#
# Follow the full loop:
#
# 1. Ask for the plan first. Read it. Fix the brief if the plan is wrong.
# 2. Write one guardrail test yourself, before the agent starts.
# 3. Let it work.
# 4. `git diff` and apply the three questions.
# 5. Run `pytest` yourself. Do not take its word for it.
#
# ### If you do not have an agent
#
# Do the same task by hand, and write the brief anyway. The brief is the part
# that transfers. Then compare what you wrote with the worked example above,
# and ask which of your ambiguities an agent would have had to guess at.

# %% [markdown]
# ## 9. When not to use an agent
#
# This is as much a part of the skill as using one.
#
# **When you do not know what you want.** An agent will produce something,
# and something is much harder to think clearly about than nothing. Work out
# the question first.
#
# **When you cannot check the result.** If you could not tell a right answer
# from a wrong one, you are not supervising, you are hoping.
#
# **When the task is one line.** The brief takes longer than the work.
#
# **When you are learning the thing.** This is the one that matters to you
# right now. If you let an agent write Tutorial 1's exercises, you will have
# the right answers and none of the ability. Typing code you half understand
# is how understanding happens. Do not optimise that away — it is the whole
# point of being here.
#
# **Good uses:** repetitive edits across many files, a well-specified
# function in a codebase you know, writing tests for code that exists,
# explaining an unfamiliar repository, and the first draft of something you
# will heavily revise.

# %% [markdown]
# ## What you can do now
#
# * tell an agent apart from chat, and know what that changes
# * write a brief with a signature, definitions, a done-when and boundaries
# * ask for the plan before any code is written
# * write guardrail tests before delegating, not after
# * review a diff with the three questions
# * count rows after a join
# * decide when not to delegate at all
#
# **You have finished Tutorial 2.** You have the full working method now:
# write it, test it, delegate it, check it.
#
# Tutorial 3 goes somewhere different — inside the models themselves.
#
# ---
#
# **Next:** `05_tensors_and_autograd.ipynb`.
