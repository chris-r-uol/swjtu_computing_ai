# %% [markdown]
# # 8. Studio A — choose something, and get it working
#
# **Three hours.** This is not a tutorial. There is nothing to work through.
# It is your project, and this notebook is a set of tools and a schedule.
#
# **What you must have by the end of today:** something that runs end to
# end, however rough. A loaded dataset, a baseline, and a number.
#
# Not a plan for something good. A bad version of the whole thing.
#
# That rule exists because it is the single best predictor of whether a
# project gets finished. A rough version that works can be improved in any
# direction. A beautiful half of something cannot.

# %%
from transport_ai.coursekit import check, exercise, hint, list_exercises, solution

# %% [markdown]
# ## Today's schedule
#
# | Time | What |
# |---|---|
# | 0:00 – 0:30 | Look at the data. Choose a question. |
# | 0:30 – 0:50 | Write your scope. Get it checked by somebody. |
# | 0:50 – 1:00 | Break |
# | 1:00 – 1:30 | Load your data and run the quality check. |
# | 1:30 – 2:30 | Build the **baseline**. Not the model. The baseline. |
# | 2:30 – 2:50 | One improvement on the baseline. |
# | 2:50 – 3:00 | Write down where you got to and what is next. |
#
# Notice how much time is on scoping and how little is on modelling. That
# proportion is deliberate and it matches how real projects go.

# %% [markdown]
# ## 1. What you have to work with
#
# Three kinds of data, all already in the repository, none of it needing the
# internet.

# %%
from transport_ai import data, geo, safety

print("INVENTED CHENGDU DATA")
for name in data.available_datasets():
    print("   ", name)

print()
print("REAL ROAD NETWORKS (OpenStreetMap)")
for city in geo.CITIES:
    network = geo.load_network(city, with_geometry=False)
    print(f"    {city:10s} {len(network):>6,} segments")

print()
print("REAL ROAD SAFETY RECORDS (STATS19, Leeds and Sheffield, 2021-2024)")
print(f"    collisions {len(safety.load_collisions()):>6,}")
print(f"    casualties {len(safety.load_casualties()):>6,}")
print(f"    vehicles   {len(safety.load_vehicles()):>6,}")

# %% [markdown]
# ## 2. Project ideas
#
# Pick one of these, or bring your own. They are graded by how much is
# already done for you, not by how clever they are.
#
# ### Comfortable
#
# **1. What makes a bus late?**
# Bus punctuality data. Predict delay, compare against linear regression,
# find which features matter. You have already done most of this; the work
# is doing it properly and reporting it well.
#
# **2. When is the metro busiest, and where?**
# Metro counts. Find the patterns by station type, build a simple forecast
# of entries for the next hour, and say where the network is under strain.
#
# **3. Cleaning a broken sensor feed.**
# Road sensor data. Build a proper cleaning pipeline with tests, then show
# how much the headline numbers change before and after. A good project for
# someone who wants to be excellent at the unglamorous part.
#
# ### Harder
#
# **4. What makes a collision serious?**
# STATS19. Predict killed-or-serious from conditions. Deal with unbalanced
# classes. The interesting work is in the limitations, not the model.
#
# **5. Who gets hurt, and how do they travel?**
# STATS19 casualties joined to vehicles. Compare pedestrians, cyclists and
# car occupants. Be careful with the joins — you have seen what goes wrong.
#
# **6. Where are the roads, and where are the collisions?**
# OpenStreetMap plus STATS19. Match collisions to nearby road types and ask
# whether severity differs by road class. Note that the two datasets cover
# different areas, which is a real problem you will have to handle.
#
# ### Stretch — these point beyond the module
#
# **7. Traffic signals that learn.**
# Write a tiny simulation of one junction: arrivals, a queue, a light you
# can switch. Then try to control it. Start with fixed timing, then
# something reactive, then — if you get there — a simple reinforcement
# learning agent. This is the natural bridge to reinforcement learning, and
# the simulation is the hard part, not the learning.
#
# **8. A sign classifier that knows when it cannot see.**
# Extend the vision work. Train on clean images, measure the confidence as
# conditions get worse, and add a "do not know" output. Then ask whether the
# confidence is honest — models are usually overconfident, and finding that
# out yourself is the point.
#
# **9. Reading incident reports.**
# The `incidents.csv` file has written descriptions. Classify them into
# categories from the text alone. Start with word counting, not a language
# model. Then ask what the simple method misses.

# %% [markdown]
# ## 3. Scope it
#
# Twenty minutes on this will save you two hours later.

# %%
exercise("sa-01-scope-your-project")

# %%
scope = """
QUESTION

DATA

METHOD

SUCCESS

RISKS

OUT OF SCOPE
"""
print(scope)

# %%
solution("sa-01-scope-your-project")

# %% [markdown]
# ### Before you move on
#
# Read your scope to somebody else and have them ask you these three
# questions:
#
# 1. **What will you have at 2:30 today?**
# 2. **What is your baseline, and what number does it get?**
# 3. **What will you do if the main idea does not work?**
#
# If you cannot answer all three in a sentence each, the scope is not
# finished. Go back to it now, not in an hour.

# %% [markdown]
# ## 4. Look at the data before you model it

# %%
exercise("sa-02-look-before-you-model")

# %%
import pandas as pd

from transport_ai import data


def first_look(frame):
    """Return a summary of the things that commonly go wrong."""
    ...


# %%
check("sa-02-look-before-you-model", globals())

# %%
solution("sa-02-look-before-you-model")

# %% [markdown]
# ### Run it on *your* dataset now
#
# Then write down, in the cell below, the three things that surprised you.
# You will need them for the limitations section in Studio B, and you will
# not remember them by then.

# %%
# What surprised me about my data:
#
# 1.
# 2.
# 3.

# %% [markdown]
# ## 5. The baseline
#
# **Spend an hour here. This is the most important part of the day.**
#
# A baseline is the simplest thing that produces an answer. It exists to
# tell you whether your real work was worth anything.
#
# | Your project | A good baseline |
# |---|---|
# | Predicting a number | always predict the mean |
# | Predicting a category | always predict the most common one |
# | Ranking things | rank by the obvious column |
# | Finding a pattern over time | yesterday's value |
# | Classifying text | count a few keywords |
#
# Without one, "my model got 0.82" is unreadable. Nobody, including you, can
# tell whether that is excellent or embarrassing.

# %%
# A worked baseline, so you can see how little code it takes.
from transport_ai import safety

collisions = safety.load_collisions(labelled=True)
collisions["serious"] = collisions["collision_severity"].isin([1, 2])

most_common = collisions["serious"].mode()[0]
baseline_accuracy = (collisions["serious"] == most_common).mean()

print(f"Always predict '{most_common}' for every collision.")
print(f"Accuracy: {baseline_accuracy:.3f}")
print()
print("Any model you build must beat this, and the margin is what matters.")
print("Note that it is already 70% right while being completely useless —")
print("which is exactly why accuracy is a poor measure on unbalanced data.")

# %% [markdown]
# ### Now build yours
#
# Use the cells below. Keep it crude. You are not trying to be right yet,
# you are trying to have something that runs.

# %%
# --- Your baseline ---


# %%
# --- Your baseline's score ---


# %% [markdown]
# ## 6. One improvement
#
# Only now. One change, measured against the baseline.
#
# Good first improvements:
#
# * add the feature you think matters most
# * use a real model instead of a constant
# * clean the data properly and run it again
# * split the data honestly, if you had not
#
# Make **one** change and measure it. If you change three things at once you
# will not know which one helped, and one of them is probably hurting.

# %%
# --- Your improvement ---


# %%
# --- Did it beat the baseline? By how much? ---


# %% [markdown]
# ## 7. Finish the day properly
#
# Ten minutes, and do not skip it. Next week you will not remember any of
# this.

# %%
handover = """
WHERE I GOT TO


WHAT WORKS RIGHT NOW


WHAT IS BROKEN OR HALF DONE


THE FIRST THING I WILL DO IN STUDIO B


SOMETHING THAT SURPRISED ME

"""
print(handover)

# %% [markdown]
# ### Also, before you leave
#
# * **Commit your work.** `git add -A` then `git commit -m "studio A"`.
# * **Check your notebook runs from the top.** Kernel → Restart and Run All.
#   A notebook that only works if you run the cells in a particular order is
#   a notebook that does not work.
# * **Write down any number you quoted**, and where it came from.
#
# ---
#
# **Next:** `09_studio_b.ipynb` — making it good, and making it honest.
