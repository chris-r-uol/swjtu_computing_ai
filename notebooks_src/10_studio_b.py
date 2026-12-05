# %% [markdown]
# # 9. Studio B — make it good, and make it honest
#
# **Three hours.** You arrive with something that runs. You leave with
# something you could show somebody.
#
# The temptation today is to spend all three hours making the model better.
# Resist it. A model one percent better that nobody understands is worth
# less than the same model with a clear account of where it fails.
#
# Today is about three things:
#
# 1. **Improving** — one change at a time, measured.
# 2. **Understanding** — where it is wrong, and why.
# 3. **Communicating** — so somebody else can use what you found.

# %%
from transport_ai.coursekit import check, exercise, hint, solution

# %% [markdown]
# ## Today's schedule
#
# | Time | What |
# |---|---|
# | 0:00 – 0:15 | Read your handover. Run everything. Check it still works. |
# | 0:15 – 1:15 | Improvements, one at a time, each one measured. |
# | 1:15 – 1:30 | Break |
# | 1:30 – 2:00 | Error analysis: where is it wrong? |
# | 2:00 – 2:25 | Limitations: what can this not tell anyone? |
# | 2:25 – 2:50 | Write your one page. |
# | 2:50 – 3:00 | Show somebody. |

# %% [markdown]
# ## 1. Start by checking it still works
#
# Kernel → Restart and Run All, on yesterday's notebook.
#
# This catches the thing that catches everybody: a notebook that worked
# because of a variable defined in a cell you later deleted. Find out now,
# while it is a five minute problem.

# %% [markdown]
# ## 2. Improve, one change at a time
#
# Keep a log. Genuinely — a list, in a cell. It takes seconds and it stops
# you going round in circles at 2pm.

# %%
changes = [
    # ("what I changed", "score before", "score after", "keep it?"),
    ("baseline — always predict the mean", None, 1.658, "yes"),
]

for change, before, after, keep in changes:
    print(f"{change:45s} {str(before):>8} -> {after:<8} {keep}")

# %% [markdown]
# ### Things worth trying, roughly in order of value
#
# **Better features, not a bigger model.** Almost always the best return.
# Does hour of day matter? Day of week? An interaction between two columns
# you already have? Feature work beats architecture work on small datasets,
# consistently.
#
# **Clean the data better.** Go back to what `first_look` told you. Handle
# it properly and see what changes.
#
# **A different model.** Linear, then gradient boosting, then a neural
# network — in that order, not the other way round.
#
# **Tune the thing you already have.** Learning rate, hidden layer size,
# number of epochs. This is the lowest-value option and the most tempting,
# because it feels like progress and requires no thought.
#
# ### The rule
#
# **One change. Measure. Write it down. Keep it or throw it away.**
#
# If you change three things at once you will not know which helped, and one
# of them is probably hurting.

# %%
# --- Your improvements go here ---


# %% [markdown]
# ## 3. Where is it wrong?
#
# This is the part that turns a project into a piece of analysis.

# %%
exercise("sb-01-where-is-it-wrong")

# %%
import pandas as pd


def error_by_group(frame, truth, prediction, group):
    """Break a model's error down by a grouping column."""
    ...


# %%
check("sb-01-where-is-it-wrong", globals())

# %%
solution("sb-01-where-is-it-wrong")

# %% [markdown]
# ### A worked example on the bus model
#
# Run this and look at what the overall error was hiding.

# %%
import torch
from torch import nn

from transport_ai import data

torch.manual_seed(0)

features = data.bus_delay_features()
buses = data.load_bus_punctuality()

X_raw = torch.tensor(features.drop(columns=["delay_minutes"]).values,
                     dtype=torch.float32)
X = (X_raw - X_raw.mean(dim=0)) / (X_raw.std(dim=0) + 1e-8)
y = torch.tensor(features["delay_minutes"].values,
                 dtype=torch.float32).reshape(-1, 1)

model = nn.Sequential(nn.Linear(X.shape[1], 32), nn.ReLU(), nn.Linear(32, 1))
optimiser = torch.optim.Adam(model.parameters(), lr=0.01)
loss_function = nn.MSELoss()

for _ in range(300):
    optimiser.zero_grad()
    loss_function(model(X), y).backward()
    optimiser.step()

with torch.no_grad():
    predictions = model(X).numpy().ravel()

results = pd.DataFrame({
    "actual": features["delay_minutes"].values,
    "predicted": predictions,
    "weather": buses["weather"].values,
    "route_id": buses["route_id"].values,
    "stop_seq": buses["stop_seq"].values,
})

overall = (results["predicted"] - results["actual"]).abs().mean()
print(f"Overall mean error: {overall:.3f} minutes")
print()

if callable(globals().get("error_by_group")):
    try:
        print("Broken down by weather:")
        print(error_by_group(results, "actual", "predicted", "weather"))
    except Exception:
        print("Write error_by_group above, then run this cell again.")

# %% [markdown]
# The overall figure is about 1.2 minutes. Broken down by weather, the model
# is much worse on heavy rain days — and the bias is **negative**, meaning
# it predicts delays that are too small.
#
# That makes sense: heavy rain is one day in fourteen, so the model has
# barely seen it and gets pulled towards ordinary days.
#
# **Why bias matters more than error.** A noisy model is wrong in both
# directions and it averages out. A biased model is wrong the same way every
# time, for the same group. Here, a timetable built on this model would be
# too optimistic exactly on the days passengers are already suffering most.
#
# The single overall number hides that completely.

# %% [markdown]
# ### Do this for your own project
#
# Break your error down by at least two groupings:
#
# * **time** — hour, weekday against weekend
# * **place** — route, sensor, city, urban against rural
# * **conditions** — weather, lighting, how busy
# * **size of the true value** — is it worse at the extremes?
#
# That last one catches many models. They do well in the middle and badly at
# the ends, and the ends are usually what somebody cares about.

# %%
# --- Your error analysis ---


# %% [markdown]
# ## 4. What can this not tell anyone?

# %%
exercise("sb-02-say-what-it-cannot-do")

# %%
limitations = """
THE DATA

THE METHOD

THE RESULT

USING IT
"""
print(limitations)

# %%
solution("sb-02-say-what-it-cannot-do")

# %% [markdown]
# ## 5. Your one page
#
# Fill this in. One page, no more. If it does not fit, you have not decided
# what matters yet.

# %%
summary = """
TITLE


THE QUESTION
(one sentence)


WHAT I DID
(three sentences: the data, the baseline, the method)


WHAT I FOUND
(the result, with a number, compared with the baseline)


WHERE IT IS WRONG
(which group, and which direction)


WHAT THIS CANNOT TELL YOU
(two sentences, the most important limit first)


IF I HAD ANOTHER WEEK
(one thing)
"""
print(summary)

# %% [markdown]
# ### Three rules for writing it up
#
# **Every number gets a comparison.** "1.18 minutes" means nothing. "1.18
# minutes, against 1.66 for always guessing the average" means something.
#
# **Say what did not work.** A result that says "lighting stopped mattering
# once I controlled for speed limit" is a finding. Leaving it out is the
# only way to turn it into a failure.
#
# **Write for a transport planner, not a programmer.** They do not care
# which optimiser you used. They care what the number means and whether they
# can act on it.

# %% [markdown]
# ## 6. Show somebody
#
# Five minutes, to one other person. Make them ask you these:
#
# 1. What was your baseline, and by how much did you beat it?
# 2. Where is your model worst?
# 3. What would you need to answer this properly?
# 4. What is the one thing you would not want quoted out of context?
#
# If you can answer those four clearly, you have finished the module —
# whatever your accuracy is.

# %% [markdown]
# ## What this module was actually about
#
# Looking back over the five sessions, the thread was not Python and it was
# not PyTorch. It was this:
#
# **Correct code can give you the wrong answer, and noticing is the job.**
#
# Every session had a version of it:
#
# * Tutorial 1 — the metro looked slow because people use it for long trips
# * Tutorial 2 — the average speed was 25% too high because every quiet
#   moment counted as much as every busy one
# * Tutorial 2 — the join doubled the rows and nobody would have known
# * Tutorial 3 — the neural network did not beat linear regression, and
#   saying so was the right answer
# * Tutorial 3 — 89% accuracy hid the fact that every error was stop
#   confused with speed limit
#
# The code was fine every time. The thinking was where the work was.
#
# That is also the thing the tools cannot do for you. They will write the
# code, faster than you can, and increasingly well. They cannot tell you
# that you asked the wrong question — and that is now your job, for the rest
# of your career.
#
# ---
#
# **If you want to go further:** `11_where_next.ipynb`.
