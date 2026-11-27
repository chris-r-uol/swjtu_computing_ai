# %% [markdown]
# # 3. Coding with AI help
#
# **Tutorial 2, first half.** About an hour.
#
# You can now write Python and check whether it is right. That order matters,
# because this session is about letting a machine write code for you, and the
# only thing that makes that safe is being able to tell good code from bad.
#
# By the end you will be able to:
#
# * use autocomplete and chat tools well, rather than hopefully
# * recognise the three ways they go wrong
# * check AI-written code quickly, with tests rather than by reading
#
# **You do not need a Copilot subscription for this notebook.** Every
# exercise uses code that has already been generated, so the thinking works
# the same either way. Where live tools help, it says so.

# %%
from transport_ai.coursekit import check, exercise, hint, see_also, solution

# %% [markdown]
# ## 1. Three different tools
#
# People say "AI" for all of these. They behave very differently and the
# differences matter.
#
# | | What it does | Sees | Good for |
# |---|---|---|---|
# | **Autocomplete** | Finishes the line you are typing | The open file, roughly | Boilerplate, repetitive edits |
# | **Chat** | Answers a question, writes a block of code | What you paste in | "How do I...", explaining errors |
# | **Agent** | Reads files, writes files, runs commands, repeats | Your whole project | Multi-file tasks, with supervision |
#
# This notebook covers the first two. The next one covers agents, which are
# different enough to need their own session.

# %% [markdown]
# ## 2. What these tools are actually doing
#
# Worth thirty seconds, because it explains every failure you will see.
#
# A language model predicts what text is likely to come next, having been
# trained on an enormous amount of writing and code. That is it. There is no
# step where it runs your code, checks a fact, or knows what your data looks
# like.
#
# So it is extremely good at producing code that **looks like** correct code
# for your problem — because code that looks right is exactly what it was
# trained to produce. Often that is the same thing as being right. Sometimes
# it is not, and nothing in the output distinguishes the two cases.
#
# This leads to three failure modes, and they are worth naming because you
# will meet all of them today.
#
# **1. Confidently invented.** Function names and arguments that do not
# exist, delivered in exactly the same tone as the correct ones.
#
# **2. No idea what your data looks like.** It cannot see your file. It will
# assume the column is clean, because most columns in its training data were.
#
# **3. Plausible but wrong.** The code runs, the number looks reasonable, and
# it answers a slightly different question than the one you asked.
#
# We meet them in that order, which is also the order of how hard they are to
# catch. The first one shouts at you. The last one goes into a report.

# %% [markdown]
# ## 3. Failure one: confidently invented
#
# Ask for something that does not exist and you will often get it anyway.
#
# Real example of the kind of thing produced for "load the Chengdu bus data":
#
# ```python
# from transport_ai import data
#
# buses = data.load_chengdu_buses(clean=True, year=2026)
# buses.summarise_punctuality(window="uk_standard")
# ```
#
# Every line is wrong. `load_chengdu_buses` does not exist, DataFrames have
# no `summarise_punctuality` method, and there is no `window` argument
# anywhere. It is written in exactly the same confident tone as working code.
#
# Try it and see.

# %%
# allow-fail
from transport_ai import data

buses = data.load_chengdu_buses(clean=True, year=2026)

# %% [markdown]
# `AttributeError: module 'transport_ai.data' has no attribute
# 'load_chengdu_buses'`.
#
# This failure is the **least** dangerous of the three, because it is loud.
# Run the code and you know immediately. The two that follow are quiet, and
# those are the ones to worry about.
#
# First, the habit that makes this one a non-event.

# %%
exercise("t2-01-check-what-exists")

# %%
from transport_ai import data

# Your turn.
# 1. Ask Python what this module really contains.
# 2. Load the bus data into `buses`.


# %%
check("t2-01-check-what-exists", globals())

# %%
solution("t2-01-check-what-exists")

# %% [markdown]
# `dir()` and `help()` are the fastest fact-check you have, and they are
# always right, because they read the real code rather than remembering it.

# %% [markdown]
# ## 4. Failure two: it cannot see your data
#
# An AI assistant has never looked at your file. It writes code for the data
# it imagines, which is clean.

# %%
exercise("t2-02-missing-data-ruins-the-mean")

# %%
sensors_raw = data.load_road_sensors()


def mean_speed_by_sensor(sensors):
    """Return the mean recorded speed for each sensor."""
    return sensors.groupby("sensor_id")["speed_kph"].mean()


ai_answer = mean_speed_by_sensor(sensors_raw)
print(ai_answer.round(1))

# Your turn: build correct_speeds.


# %%
check("t2-02-missing-data-ruins-the-mean", globals())

# %% [markdown]
# ### The ten-second habit
#
# Before you average anything, look at it. Three lines, every time.

# %%
print(sensors_raw["speed_kph"].describe())
print()
print("Minimum:", sensors_raw["speed_kph"].min())
print("Maximum:", sensors_raw["speed_kph"].max())

# %% [markdown]
# A minimum of -1 and a maximum over 200 km/h. You now know there is a
# problem, and no amount of reading the code would have told you.
#
# **This step is yours.** No AI tool can do it, because it cannot see the
# file. It is also the cheapest useful thing you will ever do.

# %% [markdown]
# ## 5. Asking well
#
# Most bad AI output is a reasonable answer to a badly asked question.

# %%
exercise("t2-03-prompt-that-gets-good-code")

# %%
# Rewrite this request:
#
#   "analyse the bus data and tell me which routes are bad"
#
# Your version:

prompt = """
...
"""
print(prompt)

# %%
solution("t2-03-prompt-that-gets-good-code")

# %% [markdown]
# ### A prompt that works, in five parts
#
# 1. **Context** — which data, loaded how, which repository conventions.
# 2. **Task** — one clear sentence.
# 3. **Definitions** — pin down every vague word. "Bad", "nearby", "peak",
#    "average" all need defining.
# 4. **Output** — what shape should the answer be?
# 5. **Checks** — "state your assumptions", "write a test".
#
# Parts 3 and 5 are where most of the value is, and they are the two that
# people leave out.
#
# ### Two phrases worth memorising
#
# > *"State any assumptions you are making about the data."*
#
# This turns silent guesses into a list you can read. One of them is usually
# wrong, and you find out before it costs you anything.
#
# > *"If anything is ambiguous, ask me rather than choosing."*
#
# The default behaviour is to guess and carry on. A guess you never see is
# far more expensive than a question you have to answer.

# %% [markdown]
# ## 6. Failure three: the one that survives a good prompt
#
# This is the dangerous one. There is no error message and nothing to read
# that would tell you.


# %%
see_also("averages")

# %%
exercise("t2-04-average-of-averages")

# %%
from transport_ai import clean, data

sensors = clean.clean_sensors(data.load_road_sensors())
trusted = sensors[~sensors["speed_suspect"] & ~sensors["flow_suspect"]]
trusted = trusted.dropna(subset=["speed_kph", "flow_vehicles"])


def network_average_speed(trusted):
    """Return the average speed across the network in km/h."""
    return trusted["speed_kph"].mean()


ai_answer = network_average_speed(trusted)
print(f"AI answer: {ai_answer:.2f} km/h")

# Your turn: work out driver_speed.


# %%
check("t2-04-average-of-averages", globals())

# %%
solution("t2-04-average-of-averages")

# %% [markdown]
# ### See it for yourself
#
# Look at when the road is busy and when it is fast.

# %%
import matplotlib.pyplot as plt

from transport_ai import plots

plots.use_course_style()

by_hour = trusted.copy()
by_hour["hour"] = by_hour["timestamp"].dt.hour
hourly = by_hour.groupby("hour").agg(
    speed=("speed_kph", "mean"),
    flow=("flow_vehicles", "sum"),
)

fig, ax1 = plt.subplots()
ax1.plot(hourly.index, hourly["speed"], color=plots.INK, label="speed")
ax1.set_xlabel("hour of day")
ax1.set_ylabel("mean speed (km/h)", color=plots.INK)

ax2 = ax1.twinx()
ax2.fill_between(hourly.index, hourly["flow"], color=plots.ACCENT, alpha=0.2)
ax2.set_ylabel("total vehicles", color=plots.ACCENT)
ax2.grid(False)

ax1.set_title("The road is slowest exactly when most people are on it")
plt.show()

# %% [markdown]
# The orange area is where the vehicles are. The blue line dips in exactly
# those hours.
#
# A plain average over 15-minute slots counts the empty, fast night-time
# hours as heavily as the packed, slow rush hours — and there are far more of
# them. That is the whole bug, and you can see it in one picture.

# %% [markdown]
# ## 7. Checking by testing, not by reading
#
# Reading code to find bugs is slow and people are bad at it — especially
# with code that looks tidy, which AI code usually does.
#
# Writing a test is faster and it leaves something behind.

# %%
exercise("t2-05-test-the-ai-code")

# %%
def headways(arrival_times_minutes):
    """Return the gaps in minutes between buses arriving at a stop."""
    gaps = []
    for i in range(len(arrival_times_minutes)):
        gaps.append(arrival_times_minutes[i] - arrival_times_minutes[i - 1])
    return gaps


# This looks fine:
print(headways([0, 10, 20]))


def test_headways_from_three_buses():
    ...


# %%
check("t2-05-test-the-ai-code", globals())

# %%
solution("t2-05-test-the-ai-code")

# %% [markdown]
# ## 8. Using the tools for real
#
# ### If you have GitHub Copilot in this Codespace
#
# Try these three things. They are the ones that genuinely save time.
#
# **Write the docstring first.** Type a function signature and a docstring
# saying exactly what it returns, then press Enter and wait. The more
# specific the docstring, the better the completion. This is the single
# highest-value habit with autocomplete.
#
# **Select code and ask "explain this".** Use it on `transport_ai/clean.py`.
# Then check the explanation against the code. Finding where an explanation
# is slightly wrong is excellent practice.
#
# **Ask for tests.** "Write pytest tests for this function, including edge
# cases." You will usually get four or five, two of which you had not thought
# of, and one that is wrong. All three of those outcomes are useful.
#
# ### If you do not have Copilot
#
# Nothing above is required. You can use any chat assistant you have access
# to, in a browser, by pasting code in. The thinking is identical. The
# exercises in this notebook all work on their own.

# %%
# Practice: write a precise docstring, then implement the function yourself.
# If you have Copilot, see how close its suggestion is to what you wanted.

def crowding_score(boardings, capacity):
    """Return how full a bus is, as a percentage of its seated capacity.

    boardings -- number of passengers who got on
    capacity  -- number of seats

    Returns a float between 0 and 100 or more; above 100 means standing
    passengers. Returns nan when capacity is zero or negative, because
    crowding is undefined rather than infinite.
    """
    # Your implementation:
    ...


# %% [markdown]
# ## 9. Honesty about what you used
#
# Two rules for this module, and for your project.
#
# **Say what you used.** If an AI tool wrote a substantial part of something
# you hand in, say so, in a sentence: which tool, and for what. This is not a
# penalty. Using these tools well is a skill we are teaching, and we would
# rather see it done openly.
#
# **You are responsible for all of it.** "The AI wrote it" explains nothing.
# If you submit code, you are saying you understand it and believe it is
# right. That is true of code from a textbook, a colleague, or a model.
#
# A practical test before you submit anything: **can you explain why each
# line is there, and what would break if you removed it?** If not, you have
# not finished reading it yet.

# %% [markdown]
# ## What you can do now
#
# * tell autocomplete, chat and agents apart, and pick the right one
# * name the three failure modes and recognise them in the wild
# * spot a plausible-but-wrong answer by asking what is being counted once
# * look at your data before trusting any number computed from it
# * check invented functions with `dir()` and `help()`
# * write a prompt that is really a specification
# * verify AI code by writing a test that would catch the bug
#
# The habit underneath all of it: **the code being correct and the answer
# being right are two different questions.** AI tools are good at the first
# one. The second is still yours.
#
# ---
#
# **Next:** `04_agentic_workflows.ipynb` — handing over a whole task, and
# keeping control of it.
