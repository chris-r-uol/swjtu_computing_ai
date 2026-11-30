# %% [markdown]
# # 1. Python foundations
#
# **Tutorial 1, first half.** About an hour, but go at your own speed.
#
# This notebook teaches the parts of Python you need to do useful work with
# transport data. That is a much smaller set of things than a full Python
# course would cover. We are not trying to make you a software engineer in an
# hour; we are trying to get you to the point where data stops being a
# picture of numbers and becomes something you can ask questions of.
#
# Run every cell. Change the numbers in them. Break them on purpose.

# %%
from transport_ai.coursekit import check, exercise, hint, see_also, solution

# %% [markdown]
# ## 1. A variable is a name for a value
#
# Programming is mostly giving names to things and then combining them.

# %%
route = "K1"
delay_minutes = 7.4
passengers = 23
is_late = True

print(route, delay_minutes, passengers, is_late)

# %% [markdown]
# Four different **types** there, and the difference matters more than it
# looks:
#
# | Type | Name in Python | Example |
# |---|---|---|
# | Text | `str` | `"K1"` |
# | Whole number | `int` | `23` |
# | Decimal number | `float` | `7.4` |
# | True or false | `bool` | `True` |
#
# Ask Python what type something is with `type()`.

# %%
print(type(route))
print(type(delay_minutes))
print(type(passengers))
print(type(is_late))

# %% [markdown]
# ### Why type matters
#
# The `+` symbol does two completely different jobs depending on type.

# %%
print(5 + 3)        # numbers: adds them
print("5" + "3")    # text: joins them together

# %% [markdown]
# `"5" + "3"` gives `"53"`, not `8`. Python is not confused — it is doing
# exactly what you asked. This is the single most common source of early
# bugs, and it happens constantly with real data, because **everything read
# from a CSV file arrives as text until you convert it**.
#
# Now run the next cell. It fails on purpose.

# %%
# allow-fail
print("5" + 3)

# %% [markdown]
# Read that error message. Really read it.
#
# ```
# TypeError: can only concatenate str (not "int") to str
# ```
#
# It tells you three things: what kind of problem (`TypeError`), what Python
# was trying to do (`concatenate`, which means join text), and what went
# wrong (it got an `int` instead).
#
# Error messages are not telling you off. They are the most useful
# documentation you will get, and they are free. Most students' instinct is
# to skim past them. Fight that instinct — it costs people hours every week
# for years.

# %% [markdown]
# ### Converting between types
#
# Use `int()`, `float()` and `str()`.

# %%
print(int("23") + 1)
print(float("7.4") * 2)
print("Route " + str(88))

# %% [markdown]
# ## 2. Arithmetic
#
# The usual symbols, plus two you may not have seen.

# %%
print(17 / 5)    # 3.4   normal division
print(17 // 5)   # 3     divide and throw away the remainder
print(17 % 5)    # 2     the remainder only
print(17 ** 2)   # 289   17 to the power of 2

# %% [markdown]
# `%` is more useful than it looks. It answers "is this divisible by..." and
# "which slot does this fall into", which comes up constantly with time.

# %%
minutes_since_midnight = 525
print("Hour:", minutes_since_midnight // 60)
print("Minute:", minutes_since_midnight % 60)

# %% [markdown]
# ### Your turn

# %%
exercise("t1-01-speed-from-distance")

# %%
distance_km = 11.4
time_minutes = 19

# Your code here


# %%
check("t1-01-speed-from-distance", globals())

# %% [markdown]
# ## 3. Lists hold many values
#
# One delay is not very interesting. A morning of delays is.


# %%
see_also("indexing")

# %%
delays = [1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3]

print(delays)
print("How many:", len(delays))
print("First:", delays[0])
print("Last:", delays[-1])
print("The first three:", delays[0:3])

# %% [markdown]
# Two things that catch everybody out.
#
# **Counting starts at zero.** The first item is `delays[0]`. There is a good
# reason for this, but mostly you just have to get used to it.
#
# **A slice stops before the end number.** `delays[0:3]` gives you items 0, 1
# and 2 — three items, not four. Read it as "from 0, up to but not including
# 3".
#
# Negative numbers count from the end, so `delays[-1]` is the last one. That
# is genuinely useful: you do not have to know how long the list is.

# %%
# Python has built-in functions for the obvious questions
print("Worst:", max(delays))
print("Best:", min(delays))
print("Total:", sum(delays))
print("Sorted:", sorted(delays))

# %% [markdown]
# There is no `average()` function. You make one by dividing the total by
# the count.

# %%
average = sum(delays) / len(delays)
print("Average delay:", round(average, 2), "minutes")

# %%
exercise("t1-02-delay-list")

# %%
delays = [1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3]

# Your code here


# %%
check("t1-02-delay-list", globals())

# %% [markdown]
# ### Think about what the average told you
#
# The average delay is 3.79 minutes. Is that a good description of this
# morning?
#
# Look at the list again. Most buses were within a few minutes. One was 12.6
# minutes late, and that single bus pulls the average up on its own.
#
# This is why transport authorities do not report average delay. They report
# the **percentage on time**, and often the **95th percentile** — the delay
# that 95% of journeys come in under. A passenger who must not be late plans
# around the bad day, not the average day.
#
# We will write both of those measures today.

# %% [markdown]
# ## 4. Making decisions
#
# `if` runs some code only when something is true.

# %%
delay = 7.2

if delay > 5:
    print("This bus is late.")

# %% [markdown]
# The indentation is not decoration. The indented lines are the ones that
# belong to the `if`. Python uses spacing where other languages use brackets,
# which makes code easier to read and means a misplaced space is a real bug.
#
# Add `elif` ("else if") and `else` for more cases.

# %%
delay = 7.2

if delay < -1:
    print("early")
elif delay <= 5:
    print("on time")
else:
    print("late")

# %% [markdown]
# The order matters. `elif` only runs if everything above it was false, so
# each test can assume the earlier ones failed.
#
# The comparisons you have: `==` equal, `!=` not equal, `<`, `>`, `<=`, `>=`.
#
# **`=` and `==` are different.** One `=` means "put this value in this
# name". Two `==` means "are these the same?". Mixing them up is a rite of
# passage.

# %%
exercise("t1-03-classify-one-delay")

# %%
delay = 7.2

# Your code here


# %%
solution("t1-03-classify-one-delay")

# %% [markdown]
# ## 5. Loops do something to every item
#
# This is where programming starts to save you time.


# %%
see_also("loops")

# %%
for delay in delays:
    print(delay)

# %% [markdown]
# Put an `if` inside the loop to handle each item differently.

# %%
for delay in delays:
    if delay > 5:
        print(delay, "— late")
    else:
        print(delay, "— acceptable")

# %% [markdown]
# ### Counting with a loop
#
# The pattern: make a counter before the loop, add to it inside.

# %%
late_count = 0

for delay in delays:
    if delay > 5:
        late_count = late_count + 1

print("Late buses:", late_count)

# %% [markdown]
# `late_count = late_count + 1` reads oddly at first. It is not an equation —
# it means "work out the right side, then put the answer in the name on the
# left". You will usually see it written short, as `late_count += 1`.
#
# **The classic mistake** is putting `late_count = 0` inside the loop. Then
# it resets every time round and you always end up with 0 or 1. If a counter
# gives you a suspiciously small answer, check where you started it.

# %%
exercise("t1-04-count-late-buses")

# %%
delays = [1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3]
late_count = 0

# Your code here


# %%
check("t1-04-count-late-buses", globals())

# %% [markdown]
# ## 6. Dictionaries: looking things up
#
# A list is good when order matters. A dictionary is good when you want to
# look something up by name.

# %%
route_delays = {
    "K1": [1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3],
    "K2": [0.4, 1.1, 2.8, 1.9, 0.7],
    "47": [5.6, 8.2, 11.4, 6.9, 7.1, 9.8],
    "88": [2.2, 1.8, 3.1],
}

print(route_delays["47"])
print("Routes we have:", list(route_delays.keys()))

# %% [markdown]
# Looping over a dictionary gives you the keys. Use `.items()` to get both
# the key and its value.

# %%
for route, route_delay_list in route_delays.items():
    print(route, "has", len(route_delay_list), "records")

# %% [markdown]
# ### f-strings: putting values into text
#
# Put an `f` before the quote mark, then put code in curly brackets.

# %%
route = "47"
average = 8.17

print(f"Route {route} averages {average} minutes late")
print(f"Route {route} averages {average:.1f} minutes late")   # one decimal
print(f"Two plus two is {2 + 2}")                             # any code works

# %%
exercise("t1-05-route-dictionary")

# %%
# Your code here


# %%
check("t1-05-route-dictionary", globals())

# %% [markdown]
# ## 7. Functions: naming a piece of work
#
# When you have written something twice, give it a name.

# %%
def average_delay(delay_list):
    """Return the mean delay in minutes."""
    return sum(delay_list) / len(delay_list)


print(average_delay([1.0, 2.0, 3.0]))
print(average_delay(route_delays["47"]))

# %% [markdown]
# Four parts:
#
# * `def` starts a function
# * `average_delay` is its name
# * `(delay_list)` is what it needs — the **parameter**
# * `return` is the answer it gives back
#
# The text in triple quotes is a **docstring**. It says what the function is
# for. Write one every time. In six weeks you will not remember whether your
# function wanted minutes or seconds, and the docstring is where you tell
# yourself.
#
# ### Return, do not print
#
# This is worth getting right from the start.

# %%
def printing_version(delay_list):
    print(sum(delay_list) / len(delay_list))


def returning_version(delay_list):
    return sum(delay_list) / len(delay_list)


a = printing_version([1.0, 2.0, 3.0])
b = returning_version([1.0, 2.0, 3.0])

print("printing version gave us:", a)
print("returning version gave us:", b)
print("can we double it?", b * 2)

# %% [markdown]
# The printing version put something on the screen and handed back `None` —
# Python's word for nothing. You cannot do anything further with it.
#
# **Printing is for people. Returning is for programs.** A function that
# returns can be tested, reused, and combined. A function that only prints
# is a dead end.

# %% [markdown]
# ### Default values
#
# Give a parameter a default and the caller can leave it out.

# %%
def is_on_time(delay, early_limit=-1.0, late_limit=5.0):
    """True if this delay is inside the on-time window."""
    return early_limit <= delay <= late_limit


print(is_on_time(3.0))                   # uses the defaults
print(is_on_time(3.0, late_limit=2.0))   # stricter standard

# %% [markdown]
# Note `early_limit <= delay <= late_limit`. Python lets you chain
# comparisons exactly as you would write them in maths.

# %%
exercise("t1-06-write-a-function")

# %%
def on_time_percentage(delays, early_limit=-1.0, late_limit=5.0):
    """Your docstring here."""
    # Your code here
    ...


# %%
check("t1-06-write-a-function", globals())

# %% [markdown]
# ## 8. Text handling
#
# Timetables arrive as text. To do arithmetic you need numbers.

# %%
clock = "08:45"

print(clock.split(":"))
print(clock.upper(), clock.replace(":", "h"))
print("The time is " + clock)

# %%
exercise("t1-07-parse-clock-time")

# %%
def minutes_since_midnight(clock):
    # Your code here
    ...


# %%
check("t1-07-parse-clock-time", globals())

# %% [markdown]
# ## 9. Comprehensions: a loop on one line
#
# Very common in real Python, so you need to be able to read them.

# %%
late = [d for d in delays if d > 5]
seconds = [d * 60 for d in delays]

print(late)
print(seconds)

# %% [markdown]
# Read from the middle out: `for d in delays` is the loop, `if d > 5` throws
# things away, and the bit at the front says what to keep.
#
# Use them while they stay short. Once a comprehension needs two conditions
# and a calculation, a normal loop over several lines is kinder to whoever
# reads it next — usually you.

# %%
exercise("t1-08-filter-with-comprehension")

# %%
# Your code here


# %%
check("t1-08-filter-with-comprehension", globals())

# %% [markdown]
# ## 10. Real data: pandas
#
# Everything so far has used lists you typed in. Real datasets have thousands
# of rows, and you do not want a loop for every question.
#
# **pandas** gives you a DataFrame: a table with named columns, like a
# spreadsheet you talk to in code.


# %%
see_also("grouping")

# %%
from transport_ai import data

survey = data.load_journey_survey()

print("Shape (rows, columns):", survey.shape)
survey.head()

# %% [markdown]
# Three commands to run on any new dataset, every time, before anything else.

# %%
survey.info()

# %%
survey.describe()

# %%
survey["mode"].value_counts()

# %% [markdown]
# Getting at the data:

# %%
# One column
print(survey["travel_time_minutes"].mean())

# Rows that match a condition
long_trips = survey[survey["travel_time_minutes"] > 60]
print("Trips over an hour:", len(long_trips))

# Two conditions — note the & and the round brackets
long_metro = survey[(survey["mode"] == "metro") & (survey["distance_km"] > 15)]
print("Long metro trips:", len(long_metro))

# %% [markdown]
# **Use `&` and `|`, not `and` and `or`.** `and` asks "is this one thing
# true?", and a column of 480 values is not one thing. You will meet the
# error `The truth value of a Series is ambiguous` the first time you forget.
# Now you know what it means.
#
# The round brackets around each condition are required too, because `&`
# binds more tightly than `>` does.

# %% [markdown]
# ### Grouping
#
# `groupby` is the one to learn properly. "Split the rows into groups, then
# work something out for each group."

# %%
survey.groupby("mode")["travel_time_minutes"].mean().round(1).sort_values()

# %%
exercise("t1-09-first-dataframe")

# %%
# Your code here


# %%
solution("t1-09-first-dataframe")

# %% [markdown]
# ### The lesson hiding in that exercise
#
# The metro looks slow — 33 minutes on average, slower than walking. That is
# the wrong conclusion, and the code was not wrong. The question was.
#
# Check the distances:

# %%
survey.groupby("mode")[["distance_km", "travel_time_minutes"]].mean().round(1)

# %% [markdown]
# People use the metro for long trips and walk for short ones. Comparing
# journey times across modes compares two things at once: how fast the mode
# is, and how far people go on it.
#
# Work out speed instead:

# %%
speeds = survey.groupby("mode").apply(
    lambda group: group["distance_km"].sum() / (group["travel_time_minutes"].sum() / 60),
    include_groups=False,
)
speeds.round(1).sort_values(ascending=False)

# %% [markdown]
# The metro is the **fastest** mode in the data.
#
# Remember this. Most bad analysis is not broken code. It is correct code
# answering a question that was not the one that mattered.

# %% [markdown]
# ## 11. Putting it together
#
# Now the real bus data: 4,032 arrivals across four routes and a fortnight.

# %%
buses = data.load_bus_punctuality()
print(buses.shape)
buses.head()

# %%
exercise("t1-10-punctuality-by-route")

# %%
# Your code here


# %%
check("t1-10-punctuality-by-route", globals())

# %%
solution("t1-10-punctuality-by-route")

# %% [markdown]
# ## What you can do now
#
# * variables, types, and why `"5" + 3` fails
# * lists, and why the average can mislead you
# * `if` / `elif` / `else`
# * loops and counters
# * dictionaries and f-strings
# * functions, with docstrings and defaults
# * splitting text and converting it to numbers
# * comprehensions
# * loading a DataFrame, filtering it, and grouping it
#
# More than that, you have met the idea that runs through the whole module:
# **correct code can still give you the wrong answer**, and noticing that is
# the actual skill.
#
# ---
#
# **Next:** `02_good_practice.ipynb` — finding bugs, writing tests, and
# putting your code somewhere you can use it again.
#
# On the website there are extra practice questions for anything above that
# felt shaky, and a widget that steps through a loop one line at a time,
# which helps if loops have not clicked yet.
