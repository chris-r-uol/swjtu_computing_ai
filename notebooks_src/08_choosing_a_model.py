# %% [markdown]
# # 8. Choosing a model
#
# **Self-study, about 45 minutes.** Work through this before Studio A.
#
# Tutorial 3 taught you one kind of model in depth: a neural network, fitted
# with a loop you wrote yourself. That was the right way to learn how
# training works, but it left a gap. In the studio you have to **choose** a
# method for your own question, and so far you have only met one.
#
# This notebook fills the gap. It is deliberately practical: the readings
# cover what these methods are, so here we fit them, check them, and work
# out which questions they answer.
#
# Three things by the end:
#
# * tell a regression, a classification and a clustering problem apart
# * fit and honestly check a classifier, and a clustering
# * know why a count is not a rate — with the numbers to prove it

# %%
from transport_ai.coursekit import check, exercise, hint, see_also, solution

# %% [markdown]
# ## 1. What kind of question is this?
#
# Nearly every modelling question in transport is one of three shapes.
#
# | Shape | You are predicting | Example |
# |---|---|---|
# | **Regression** | a number | how late will this bus be? |
# | **Classification** | one of a few labels | will this collision be serious? |
# | **Clustering** | nothing — you are *finding* groups | what types of road do we have? |
#
# The first two are **supervised**: the data already contains the right
# answer for the rows you train on, so the model learns to reproduce it, and
# you can score it by holding some rows back.
#
# Clustering is **unsupervised**. There is no right answer anywhere, because
# the groups do not exist until you make them. That changes everything about
# how you check your work, which is why it is worth deciding which shape you
# have before writing any code.
#
# A neural network is not a fourth shape. It is a kind of model that can do
# regression or classification — you choose it when the relationship is
# complicated enough to need it, and on tables of numbers it usually is not.

# %%
exercise("t4-01-what-kind-of-question")

# %%
questions = {
    "How many minutes late will the 07:45 bus be?": "",
    "Will this collision injure someone seriously?": "",
    "Which of our 400 count points behave alike?": "",
    "Is this sign a stop sign or a speed limit?": "",
    "What will tomorrow's peak flow be on the ring road?": "",
    "Are there natural types of station in our network?": "",
}

for question, answer in questions.items():
    print(f"{answer:<15} {question}")

# %%
check("t4-01-what-kind-of-question", globals())

# %% [markdown]
# ## 2. Classification: will this collision be serious?
#
# A real question, on real data. If you could tell from the conditions at
# the scene which collisions end badly, you would know where to put the
# safety money.
#
# **Logistic regression** is the standard starting point. Despite the name
# it is a classifier: it predicts the probability of a yes, then calls
# anything above a half a yes. It is fast, it has no settings to tune, and
# you can read its coefficients — all reasons to try it before anything
# clever.

# %%
see_also("logistic")

# %%
exercise("t4-02-fit-a-classifier")

# %%
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from transport_ai import safety

collisions = safety.load_collisions()

FEATURES = ["speed_limit", "light_conditions", "weather_conditions",
            "road_surface_conditions", "road_type",
            "urban_or_rural_area", "number_of_vehicles"]

# Your turn: build X and y, split, fit, and work out `accuracy`.


# %%
check("t4-02-fit-a-classifier", globals())

# %%
solution("t4-02-fit-a-classifier")

# %% [markdown]
# ## 3. Why accuracy lies
#
# You should have something near 69% accurate. That sounds fine.
#
# It is worse than useless, and finding out why is the most valuable thing
# in this notebook.

# %%
see_also("decision-tree")

# %%
exercise("t4-03-why-accuracy-lies")

# %%
from sklearn.metrics import confusion_matrix, roc_auc_score

# Carries on from the previous exercise: model, X_test, y_test.


# %%
check("t4-03-why-accuracy-lies", globals())

# %%
solution("t4-03-why-accuracy-lies")

# %% [markdown]
# ### The rule to take away
#
# **On an unbalanced problem, accuracy measures the imbalance.**
#
# About 30% of collisions are serious, so a model that never says "serious"
# is 70% accurate by arithmetic alone. Ours called 22 collisions serious out
# of 2,255, and scored *below* the do-nothing baseline.
#
# Three things to look at instead, every time:
#
# | | What it tells you |
# |---|---|
# | the **confusion matrix** | which mistakes, not how many |
# | **ROC AUC** | can it rank at all? 0.5 is a coin toss |
# | **precision and recall** | when the two mistakes cost different amounts |
#
# And always, always compute the majority-class baseline first. It takes one
# line and it is the difference between a result and a number.

# %% [markdown]
# ## 4. Clustering: what is this road for?
#
# Now a question with no answer in the data at all.
#
# Nobody has labelled the roads of Leeds and Sheffield by purpose. But we
# know what kind of traffic uses each one — the share that is cycles, buses,
# cars, vans, lorries — and roads used for different things should look
# different.
#
# **k-means** is the usual first attempt. You tell it how many groups to
# find; it puts each point in the group whose centre is nearest, moves the
# centres, and repeats until nothing changes.

# %%
see_also("kmeans")

# %%
from transport_ai import traffic

counts = traffic.load_counts()
print(f"{len(counts):,} rows, {counts['count_point_id'].nunique()} count points")
print(counts.groupby(["city", "year"]).size().to_string())
print()
counts.head(3)

# %% [markdown]
# Before anything else — the habit from Tutorial 1 — look at what you have.

# %%
print("how the flows were arrived at:")
print(counts["estimation_method"].value_counts().to_string())
print()
print("missing link lengths, by road type:")
print(counts.groupby("road_type")["link_length_km"]
      .apply(lambda s: f"{s.isna().mean():.0%} missing").to_string())

# %% [markdown]
# Two things worth knowing before you use any of this.
#
# **Most of these flows are estimates**, modelled from nearby count points
# and earlier years rather than measured. That is ordinary practice for a
# national statistic, and it means the numbers are less precise than their
# decimal places suggest.
#
# **Minor roads have no link length**, so you cannot work out vehicle
# kilometres for them. That limitation comes back in section 6.

# %%
exercise("t4-04-cluster-the-roads")

# %%
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

mix = traffic.vehicle_mix(2024)
print(mix.shape)
mix.head()

# %%
# Your turn: scale, fit k-means with 2 clusters, get `labels`.


# %%
check("t4-04-cluster-the-roads", globals())

# %%
solution("t4-04-cluster-the-roads")

# %% [markdown]
# ### Two choices that did all the work
#
# **Shares, not counts.** Cluster the raw vehicle numbers and you separate
# busy roads from quiet ones, which you knew already. Dividing by the total
# changes the question from *how much* to *what kind*.
#
# **Scaling.** Cars are 70–85% of traffic nearly everywhere; cycles are
# rarely more than a few per cent. k-means measures straight-line distance,
# so without scaling the car share decides everything.
#
# Neither of those is a fact about the data. They are decisions you made,
# and different decisions give different groups — none of which is *wrong*.
# That is the uncomfortable part of unsupervised work, and the reason the
# next section matters.

# %% [markdown]
# ## 5. How many groups are there really?
#
# You used two clusters because the exercise said so. That is not a reason.
#
# There is no held-back answer to check against, so the question "is this
# clustering right?" has no answer either. What you can ask is whether it is
# **stable**, whether the groups are **big enough to describe**, and whether
# they line up with something you did **not** cluster on.

# %%
exercise("t4-05-choose-k")

# %%
import numpy as np
from sklearn.metrics import silhouette_score

scaled = StandardScaler().fit_transform(mix.values)

# Your turn: build `report`.


# %%
check("t4-05-choose-k", globals())

# %%
solution("t4-05-choose-k")

# %% [markdown]
# ### The trap, and why it matters
#
# The best silhouette score is at k = 3. k = 3 is the wrong answer.
#
# Its third cluster holds exactly **one** count point — a Leeds street that
# is 40% bicycles and 28% buses, where cars are presumably not allowed.
# Nowhere else looks like it, so k-means gives it a cluster of its own, and
# silhouette *rewards* that: a cluster of one is perfectly compact and far
# from everything else.
#
# A cluster of one is not a type of road. It is an outlier.
#
# **So a score cannot choose k for you.** Four things together can:
#
# 1. the elbow in inertia
# 2. the silhouette
# 3. the size of the smallest cluster — can you describe it?
# 4. can you **name** the groups? If you cannot say what cluster 3 *is*, you
#    do not have three types of road.
#
# This is the honest difference between the two halves of this notebook. A
# classifier is scored. A clustering is argued for.

# %% [markdown]
# ### Compare it with something you did not use
#
# The strongest check available: does the arrangement line up with a label
# that played no part in making it?

# %%
best = KMeans(n_clusters=2, n_init=10, random_state=0).fit(scaled)
latest = traffic.load_counts(year=2024).set_index("count_point_id")

comparison = pd.crosstab(
    pd.Series(best.labels_, index=mix.index, name="cluster"),
    latest.loc[mix.index, "road_category"],
)
print("cluster against road category — which we never gave the model:")
print(comparison.to_string())

# %% [markdown]
# The road categories are DfT's own: `TM` and `TA` are trunk roads, `PM` and
# `PA` principal, `MB` and `MCU` minor.
#
# The small cluster is heavily trunk-road; the large one is overwhelmingly
# principal and minor. The model was never told any of that — it saw only
# the mix of vehicles. Recovering a classification somebody else made, from
# different information, is about as much reassurance as unsupervised work
# ever gives you.

# %% [markdown]
# ## 6. The number that reverses the answer
#
# Since Tutorial 1 this course has said that a count is not a rate, and that
# comparing places needs a denominator. Now there is one.

# %%
exercise("t4-06-the-denominator")

# %%
# Your turn: build `rates`.


# %%
check("t4-06-the-denominator", globals())

# %%
solution("t4-06-the-denominator")

# %%
# The finished comparison, if you want to see it straight away.
print(traffic.collision_rate_by_city().to_string())
print()
print("share of flows actually counted rather than estimated:")
print(traffic.counted_share().to_string())

# %% [markdown]
# Leeds records **1.9 times** as many collisions as Sheffield. Per vehicle
# kilometre travelled, Leeds has about **0.6 times** Sheffield's rate.
#
# The answer reverses. Both numbers are correct, and they answer different
# questions:
#
# * *Where do more collisions happen?* Leeds. Useful for stationing
#   ambulances.
# * *Where is a journey more likely to end badly?* Sheffield. Useful for
#   spending a safety budget.
#
# Quoting the first while sounding like you answered the second is one of
# the commonest errors in transport reporting, and it is almost always
# honest rather than deliberate.

# %% [markdown]
# ## 7. Choosing, in practice
#
# For your project, in this order:
#
# **1. Name the shape of the question.** Number, label, or no labels at all.
# If you cannot say, the question is not finished yet.
#
# **2. Write down the baseline before you model anything.**
#
# | Shape | Baseline |
# |---|---|
# | regression | always predict the mean |
# | classification | always predict the most common class |
# | clustering | there is none — so plan your checks instead |
#
# **3. Fit the simplest thing that could work.** Linear or logistic
# regression. It takes two lines, it has no settings, and you can explain
# it. Often it is also the best thing you will fit.
#
# **4. Check it the way its shape demands.**
#
# | Shape | How |
# |---|---|
# | regression | held-back error, against the baseline |
# | classification | confusion matrix and AUC, against the baseline |
# | clustering | cluster sizes, stability, and an outside reference |
#
# **5. Only now consider something more complicated** — and only if the
# simple thing left something on the table. In Tutorial 3 it did not.
#
# **6. Say what the number does not cover.** Major roads only. Reported
# collisions only. Mostly modelled flows. That sentence is not a disclaimer;
# it is the part that makes the rest usable.

# %% [markdown]
# ## What you can do now
#
# * tell regression, classification and clustering apart, and say why it
#   matters before you write code
# * fit a logistic regression and read a confusion matrix
# * explain why accuracy lies on an unbalanced problem
# * fit a k-means clustering, and choose k for reasons you can defend
# * check a clustering against something you did not cluster on
# * turn a count into a rate, and notice when that reverses the answer
#
# You now have something to choose between. That was the point.
#
# ---
#
# **Next:** `09_studio_a.ipynb` — choose a question of your own.
