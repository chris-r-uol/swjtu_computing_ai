# %% [markdown]
# # 2. Working properly: bugs, tests, and modules
#
# **Tutorial 1, second half.** About an hour.
#
# You can now write Python that works. This notebook is about the gap
# between "it works" and "I can trust it" — which is most of the job.
#
# Three skills:
#
# 1. **Debugging** — finding out why code does the wrong thing.
# 2. **Testing** — checking it stays right when you change it.
# 3. **Modules** — putting code where you can use it again.
#
# These are the things that separate code you can hand to somebody from code
# that only works on your laptop on a Tuesday.

# %%
from transport_ai.coursekit import check, exercise, hint, see_also, solution

# %% [markdown]
# ## 1. Two kinds of wrong
#
# There are only two, and they are nothing alike.


# %%
see_also("traceback")

# %% [markdown]
# ### The honest kind: it crashes
#
# Python stops, prints red text, and tells you where. This is the good kind.

# %%
# allow-fail
delays = [1.5, 3.2, "no data", 7.4]
print(sum(delays))

# %% [markdown]
# ### Reading a traceback
#
# Tracebacks are read **from the bottom up**.
#
# * The **last line** says what went wrong: `TypeError: unsupported operand
#   type(s) for +: 'int' and 'str'`.
# * The lines above show how Python got there.
# * The arrow `---->` points at the line that failed.
#
# When a traceback is long, the bottom line and the last arrow are almost
# always all you need. The middle is Python's own code, and you can ignore
# it.

# %%
exercise("t1-11-read-the-traceback")

# %%
# allow-fail
# This is the broken code from the exercise. Run it, read the error, then fix
# it right here in this cell.
delays = ["1.5", "3.2", "0.8", "7.4"]

total = 0
for delay in delays:
    total = total + delay

print("Total delay:", total)

# %%
check("t1-11-read-the-traceback", globals())

# %% [markdown]
# ### The dangerous kind: it runs and the answer is wrong
#
# No error. No warning. A perfectly plausible number that is simply not true.
#
# This is the kind that reaches a report.

# %%
exercise("t1-12-find-the-logic-bug")

# %%
def on_time_percentage(delays):
    on_time = 0
    for delay in delays:
        if delay >= -1:
            if delay <= 5:
                on_time += 1
        return on_time / len(delays) * 100


print(on_time_percentage([1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3]))

# %% [markdown]
# It printed 12.5. By hand, six of those eight delays are inside the window,
# so the answer should be 75.0.
#
# Nothing told you that. You only know because you worked it out first.

# %%
hint("t1-12-find-the-logic-bug")

# %%
# Fix it here


# %%
check("t1-12-find-the-logic-bug", globals())

# %% [markdown]
# ## 2. How to actually find a bug
#
# Not by staring at it. By narrowing down where it is.

# %% [markdown]
# ### Technique 1: print inside the loop
#
# Crude, instant, and still what most professionals reach for first.

# %%
def on_time_percentage_noisy(delays):
    on_time = 0
    for delay in delays:
        inside = -1 <= delay <= 5
        print(f"  delay {delay:6.1f}  on time? {inside}  running total {on_time}")
        if inside:
            on_time += 1
    return on_time / len(delays) * 100


print("Result:", on_time_percentage_noisy([1.5, 7.4, -0.8, 12.6]))

# %% [markdown]
# Print **three things**: what you are looking at, what you decided about
# it, and the state so far. One of those three will be wrong, and that tells
# you which line to look at.
#
# A print that says only `print(x)` tells you much less than one that says
# `print("after filtering, x =", x)`.

# %% [markdown]
# ### Technique 2: assert what you believe
#
# An `assert` is a sentence saying "this must be true here". If it is not,
# you find out at that line instead of three cells later.

# %%
# allow-fail
def average_speed(distance_km, time_minutes):
    assert distance_km > 0, f"distance must be positive, got {distance_km}"
    assert time_minutes > 0, f"time must be positive, got {time_minutes}"
    return distance_km / (time_minutes / 60)


print(average_speed(11.4, 19))
print(average_speed(11.4, 0))     # this one stops immediately

# %% [markdown]
# Without the assert, the second call raises `ZeroDivisionError` from inside
# the arithmetic, which tells you the symptom. With it, you get "time must be
# positive, got 0", which tells you the cause.
#
# Put asserts where data enters a function. They cost nothing and they turn
# confusing failures into obvious ones.

# %% [markdown]
# ### Technique 3: cut the problem in half
#
# When you have no idea where a bug is, do not read the code from the top.
# Check the middle.
#
# Suppose six steps turn raw data into a chart and the chart is wrong. Check
# after step three. Is the data right there? If yes, the bug is in steps four
# to six. If no, it is in one to three. One check removes half the code.
#
# Four checks narrow sixteen steps down to one. Reading from the top gets you
# there eventually, but much more slowly, and it is how people lose
# afternoons.

# %%
from transport_ai import clean, data

sensors = data.load_road_sensors()

# Check what you have at each stage, rather than at the end.
print("1. loaded          ", sensors.shape)
print("2. after de-duping ", clean.drop_duplicate_readings(sensors).shape)
print("3. missing speeds  ", int(sensors["speed_kph"].isna().sum()))
print("4. sentinel values ", int((sensors["speed_kph"] == -1).sum()))
print("5. impossible      ", int((sensors["speed_kph"] > 150).sum()))

# %% [markdown]
# ## 3. The bug nobody thought about
#
# Most real bugs are not wrong logic. They are cases the author never
# considered.

# %%
exercise("t1-13-break-it-with-an-empty-list")

# %%
def on_time_percentage(delays):
    on_time = 0
    for delay in delays:
        if -1 <= delay <= 5:
            on_time += 1
    return on_time / len(delays) * 100


# Try it:
# print(on_time_percentage([]))

# %%
check("t1-13-break-it-with-an-empty-list", globals())

# %%
solution("t1-13-break-it-with-an-empty-list")

# %% [markdown]
# ### The awkward-input habit
#
# Before you trust a function, ask what the most awkward thing you could
# hand it is:
#
# * nothing at all — an empty list, an empty table
# * one single item
# * a negative number, or a zero
# * text where a number should be
# * a missing value
# * something enormous
#
# These are called **edge cases**, and they are where almost all real bugs
# live. Asking the question on purpose, every time, is most of what testing
# is.

# %% [markdown]
# ## 4. Tests: checking it stays right
#
# A test is a small piece of code that says what the answer should be. You
# write it once and it checks forever.
#
# The structure is always the same three steps:
#
# 1. **Arrange** — make an input whose answer you already know.
# 2. **Act** — call the function.
# 3. **Assert** — say what must be true.


# %%
see_also("failing-tests")

# %%
def test_two_buses_one_late():
    # Arrange: one on time, one very late. By hand, that is 50%.
    delays = [1.0, 30.0]

    # Act
    result = on_time_percentage(delays)

    # Assert
    assert result == 50.0


test_two_buses_one_late()
print("passed")

# %% [markdown]
# **The answer must come from your head, not from the code.** If you run the
# function and paste its output into the assert, you have recorded what the
# code does today — bugs included — and locked them in. That is not a test.
# It is a photograph.

# %%
exercise("t1-14-write-your-first-test")

# %%
import math


def on_time_percentage(delays):
    if len(delays) == 0:
        return float("nan")
    on_time = 0
    for delay in delays:
        if -1 <= delay <= 5:
            on_time += 1
    return on_time / len(delays) * 100


def test_all_on_time():
    ...


# Your other three tests here


# %%
check("t1-14-write-your-first-test", globals())

# %% [markdown]
# ### A test must be able to fail
#
# A test that passes no matter what is worse than no test, because it buys
# you confidence you have not earned.
#
# Check yours by breaking the code on purpose. If the test still passes, the
# test is wrong.

# %%
def strict_version(delays):
    """Deliberately wrong: uses < 5 instead of <= 5."""
    if len(delays) == 0:
        return float("nan")
    return sum(1 for d in delays if -1 <= d < 5) / len(delays) * 100


print("A bus exactly 5 minutes late...")
print("  correct rule says:", on_time_percentage([5.0]))
print("  broken rule says: ", strict_version([5.0]))
print()
print("A test that only checks [0.0, 1.0] would pass for both.")
print("  correct:", on_time_percentage([0.0, 1.0]), " broken:", strict_version([0.0, 1.0]))
print()
print("So test the boundary, or you are testing nothing.")

# %% [markdown]
# ### pytest: running tests properly
#
# Real projects do not call tests by hand. **pytest** finds every function
# beginning with `test_` and runs it.
#
# This repository has a `tests/` folder. Open it — those files are written
# to be read, not just run.
#
# In the terminal:
#
# ```bash
# pytest                              # everything
# pytest tests/test_metrics.py        # one file
# pytest -k punctuality               # anything matching a word
# pytest -v                           # one line per test
# ```
#
# Run it now, in the terminal, and watch about a hundred tests pass.

# %%
# You can also run pytest from inside a notebook, which is useful while you
# are working on one file.
import subprocess

result = subprocess.run(
    ["python", "-m", "pytest", "../tests/test_metrics.py", "-q", "--no-header"],
    capture_output=True, text=True,
)
print(result.stdout[-1500:])

# %% [markdown]
# ## 5. Modules: somewhere to put code that works
#
# A notebook is a workbench. It is for trying things. It is a bad place to
# keep anything you want to use twice, because the only way to reuse a
# notebook cell is to copy it, and copies drift apart.
#
# A **module** is a `.py` file you can import.

# %%
from transport_ai import metrics

buses = data.load_bus_punctuality()

print(metrics.on_time_percentage(buses["delay_minutes"]))
print(metrics.percentile_delay(buses["delay_minutes"], 95))
print()
print(metrics.summarise_delays(buses, "route_id"))

# %% [markdown]
# That code lives in `src/transport_ai/metrics.py`. Open it. It is ordinary
# Python — functions exactly like the ones you have been writing, in a file
# instead of a cell.
#
# Every function has a docstring, and you can read them without leaving the
# notebook:

# %%
help(metrics.excess_wait_time)

# %% [markdown]
# ### What belongs where
#
# | Put it in the module | Keep it in the notebook |
# |---|---|
# | Takes arguments, returns a value | Loading today's data |
# | Does not print or plot | Printing, plotting, looking |
# | You will want it again | One-off exploring |
# | You could write a test for it | Notes and explanation |
#
# The real test: **could you write a test for it?** If yes, it belongs in the
# module, because that is the only place a test can reach it.

# %%
exercise("t1-16-move-code-into-the-module")

# %%
from transport_ai import data, metrics

buses = data.load_bus_punctuality()


def worst_route(buses, n=1):
    """Your docstring here."""
    ...


# %%
check("t1-16-move-code-into-the-module", globals())

# %% [markdown]
# ### Now test what you moved
#
# Your function is in the module, which means — finally — you can write a
# real test for it. This is the pay-off for the last two sections, and it is
# the hardest exercise in the notebook.

# %%
exercise("t1-15-test-a-cleaning-function")

# %%
import numpy as np
import pandas as pd

from transport_ai import clean


def tiny_frame():
    """Three readings: one good, one sentinel, one good."""
    return pd.DataFrame({
        "sensor_id": ["S01", "S01", "S01"],
        "speed_kph": [45.0, -1.0, 55.0],
    })


def test_sentinel_becomes_missing():
    ...


# Your other two tests here


# %%
check("t1-15-test-a-cleaning-function", globals())

# %%
solution("t1-15-test-a-cleaning-function")

# %% [markdown]
# ### Actually moving it
#
# 1. Open `src/transport_ai/metrics.py`.
# 2. Paste your function at the bottom. Keep the docstring.
# 3. Save.
# 4. In the notebook: `from transport_ai.metrics import worst_route`.
#
# The Codespace has already run `pip install -e .`, which means the module is
# installed "in place" — your edits take effect immediately, with no
# reinstalling. If a notebook that is already running does not see your new
# function, use **Kernel → Restart**.

# %% [markdown]
# ## 6. Code that reads well
#
# Two small habits that are worth more than they look.
#
# **Names.** `d` tells the reader nothing. `delay_minutes` tells them the
# quantity and the unit. Units in names prevent a whole family of bugs —
# `time_minutes` and `time_hours` can never be confused the way `t` and `t2`
# can.
#
# **Docstrings.** One sentence saying what the function returns. Write it
# before the code if you can; if you cannot write the sentence, you do not
# yet know what the function is for.
#
# There is a tool, `ruff`, that checks the mechanical parts of style for you:

# %%
result = subprocess.run(
    ["python", "-m", "ruff", "check", "../src/transport_ai/", "--statistics"],
    capture_output=True, text=True,
)

if "No module named ruff" in result.stderr:
    print("ruff is not installed here. Install it with:")
    print("    pip install ruff")
    print("The Codespace installs it for you, so this is only a local setup.")
else:
    print(result.stdout or "ruff found nothing to complain about.")

# %% [markdown]
# `ruff` catches unused imports, undefined names, and inconsistent style. It
# does not catch wrong answers. Style tools and tests do different jobs, and
# you want both.

# %% [markdown]
# ## What you can do now
#
# * read a traceback from the bottom up
# * tell a crash apart from a wrong answer, and know which is worse
# * debug with prints, asserts, and cutting the problem in half
# * think of edge cases on purpose
# * write a test, and check that it can fail
# * run pytest
# * decide what belongs in a module and move it there
#
# **You have finished Tutorial 1.** Everything after this builds on it. In
# particular, the next session is about getting AI to write code for you —
# and the only reason that is safe is that you can now tell whether what it
# wrote is any good.
#
# ---
#
# **Next:** `03_ai_assisted_coding.ipynb`.
