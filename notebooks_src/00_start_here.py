# %% [markdown]
# # Start here
#
# **Computing with AI** — Southwest Jiaotong University and the Institute for
# Transport Studies, University of Leeds.
#
# Welcome. This notebook takes about fifteen minutes. It checks that
# everything works, shows you where things are, and explains how to get help.
#
# You do not need any Python before today.

# %% [markdown]
# ## What this module is for
#
# By the end you will be able to do four things.
#
# 1. **Write Python** well enough to load transport data, clean it, and
#    answer a question with it.
# 2. **Work properly**: find your own bugs, write tests, and put reusable
#    code in a module instead of copying it between notebooks.
# 3. **Use AI tools well** — autocomplete, chat, and coding agents — and,
#    just as importantly, check what they give you.
# 4. **Train a neural network** in PyTorch, and read code written in
#    TensorFlow.
#
# Then you build something of your own.
#
# The examples are all about transport, because that is what both our
# universities work on, and because transport data has every problem that
# makes data interesting: it is messy, it changes over time, and the easy
# answer is often wrong.

# %% [markdown]
# ## How the sessions fit together
#
# | Session | Length | What we do |
# |---|---|---|
# | Tutorial 1 | 2 hours | Python foundations, then debugging, testing and modules |
# | Tutorial 2 | 2 hours | AI-assisted coding, then agentic workflows |
# | Tutorial 3 | 2 hours | Tensors, training loops, and a first neural network |
# | Studio A | 3 hours | Choose a project, get a first version working |
# | Studio B | 3 hours | Improve it, test it, and present it |
#
# **Everything is available now.** Nothing is locked. If you already know
# Python, skip ahead — go straight to notebook `03` and come back if
# something does not make sense. If you have never programmed, work through
# in order and take the time you need. You keep access to all of this after
# the module ends.

# %% [markdown]
# ## Two places to learn, on purpose
#
# **These notebooks** are where you write code and break things.
#
# **The website** explains the ideas, with diagrams and small interactive
# widgets you can poke at without writing anything. It also holds every hint
# and every answer.
#
# They are not copies of each other. If an idea does not click here, try it
# there — it will be explained a different way.
#
# The hints and answers are the same in both places. Not "kept in step by
# hand", but genuinely the same text: both are read from one set of files in
# `content/exercises/`. If you find somewhere they disagree, that is a bug,
# and we would like to know.

# %% [markdown]
# ## Check that everything works
#
# Run the cell below. Click it, then press **Shift and Enter** together.
#
# The first time you run a cell it can take a few seconds to wake up.

# %%
import sys

print("Python version:", sys.version.split()[0])
print()

missing = []
for package in ["numpy", "pandas", "matplotlib", "sklearn", "torch", "yaml"]:
    try:
        __import__(package)
        print(f"  ok       {package}")
    except ImportError:
        print(f"  MISSING  {package}")
        missing.append(package)

print()
if missing:
    print("Some packages are missing. In the terminal, run:")
    print("    pip install -r requirements.txt")
else:
    print("Everything you need is installed.")

# %% [markdown]
# Now check that the course module and its data are in place.

# %%
from transport_ai import data

print("Datasets you can load:")
for name in data.available_datasets():
    print("   ", name)

survey = data.load_journey_survey()
print()
print(f"The travel survey has {len(survey)} rows and {len(survey.columns)} columns.")
survey.head()

# %% [markdown]
# If that printed a small table, you are ready.
#
# If it did not, run this in the terminal and try again:
#
# ```bash
# python tools/make_data.py
# ```
#
# And if you are still stuck, run `python tools/doctor.py`, which checks
# everything at once and tells you what to do.

# %% [markdown]
# ## How to get help
#
# Four ways, and you should use all of them.

# %%
from transport_ai.coursekit import check, exercise, hint, list_exercises, solution

# Show an exercise
exercise("t1-01-speed-from-distance")

# %% [markdown]
# When you are stuck, ask for a hint. Each time you call `hint` you get a
# more specific one. There are usually three.

# %%
hint("t1-01-speed-from-distance")

# %% [markdown]
# Run it again for the next hint.

# %%
hint("t1-01-speed-from-distance")

# %% [markdown]
# When you have written an answer, check it. Pass `globals()` so the checker
# can see your variables.

# %%
# Pretend this is your answer:
distance_km = 11.4
time_minutes = 19
time_hours = time_minutes / 60
speed_kph = distance_km / time_hours

check("t1-01-speed-from-distance", globals())

# %% [markdown]
# And when you want the answer and the explanation:

# %%
solution("t1-01-speed-from-distance")

# %% [markdown]
# ### On looking at answers
#
# Looking at the answer is allowed. It is part of how people learn to
# program.
#
# But look at it **after** you have written something wrong, not before.
# Being stuck for five minutes is where the learning happens. Being stuck for
# twenty-five minutes is not, and that is what the hints are for.
#
# A good order: try, get stuck, hint 1, try, hint 2, try, answer, then **type
# the answer out yourself** rather than copying it. Your fingers remember
# things your eyes do not.

# %% [markdown]
# ## What there is to work on
#
# Run this to see everything in the bank. You can filter it.

# %%
list_exercises(session="tutorial-1")

# %%
# Or by what it teaches:
list_exercises(skill="loops")

# %% [markdown]
# ## The data you will use
#
# Everything is inside this repository. Nothing downloads while you work.
# That is deliberate: this module runs in Chengdu and in Leeds, and access to
# servers outside China is not reliable. An exercise that fails because a
# website is unreachable is a bad exercise.
#
# There are three kinds of data.
#
# **Invented Chengdu data** (`data/synthetic/`) — bus punctuality, road
# sensors, metro counts, incident reports, a travel survey. The numbers are
# made up, but the problems in them are real: missing readings, impossible
# speeds, duplicated rows, buses that lose time in the rain. Because it is
# generated from a fixed seed, everyone gets exactly the same numbers, which
# is why a hint can tell you what answer to expect.
#
# **Real road networks** (`data/osm/`) — OpenStreetMap extracts of Chengdu
# and Leeds. Actual roads, paths and stations.
#
# **Real road safety records** (`data/stats19/`) — every road collision
# reported to the police in Leeds and Sheffield from 2021 to 2024. Nine
# thousand collisions, the people hurt in them, and the vehicles involved.
#
# That last one is real injuries to real people. We use it because road
# safety is one of the places where getting the analysis right matters most.
# Treat it with care.

# %%
from transport_ai import geo, safety

roads = geo.load_network("chengdu")
print(f"Chengdu road network: {len(roads):,} segments")
print(f"Total length: {roads['length_m'].sum() / 1000:,.0f} km")
print()

collisions = safety.load_collisions(labelled=True)
print(f"Road safety records: {len(collisions):,} collisions")
print(collisions.groupby("city").size().to_string())

# %% [markdown]
# ## One last thing: you cannot break it
#
# This is a Codespace. It is a computer that belongs to you, running in the
# cloud, and it is a copy. If you delete something important, or install
# something that breaks everything, you can throw it away and make a new one.
# Nothing you do here affects anybody else.
#
# So experiment. Change the numbers. Delete a line and see what the error
# says. Reading error messages is a skill, and the only way to practise it is
# to cause some.
#
# ---
#
# **Next:** open `01_python_foundations.ipynb`.
#
# Already know Python? Go to `02_good_practice.ipynb`, or jump to
# `03_ai_assisted_coding.ipynb`.
