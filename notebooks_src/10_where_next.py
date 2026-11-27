# %% [markdown]
# # 10. Where to go next
#
# **Not taught in a session.** This is here for after the module, and you
# keep access to it.
#
# Three directions open up from what you have learned. None of them was the
# focus of this module. All three are now within reach, and each section
# below gives you a first step small enough to actually take.

# %%
import numpy as np

from transport_ai import data, geo, safety, vision

# %% [markdown]
# ## 1. Reinforcement learning
#
# Everything in this module learned from examples with known answers. You
# had a delay, and you knew the right delay.
#
# A lot of transport problems are not like that. There is no correct way to
# time a traffic signal that somebody can show you. There are only
# **consequences**: queues, delays, emissions, people waiting.
#
# Reinforcement learning is how you learn from consequences. An agent takes
# an action, the world changes, it gets a reward, and it adjusts.
#
# Traffic signal control is one of the most natural applications there is,
# and it is an active research area at both our universities.
#
# ### Start here: a junction you can control
#
# The hard part is not the learning. It is the simulation. Build the
# simulation first and the learning becomes straightforward.

# %%
class SimpleJunction:
    """One junction, two directions, one light. Deliberately very simple.

    Each step is 10 seconds. Cars arrive at random. The light is either
    north-south green or east-west green, and cars only leave on green.

    One detail matters more than any other: **switching costs you a step**.
    While the light is changing, nobody moves. Real junctions lose time the
    same way, and it is the reason signal control is interesting rather than
    obvious.

    This is nowhere near a real traffic model. No turning movements, no
    yellow phase, no spillback, and arrivals that depend on nothing. But it
    has the thing that matters for learning: an action that changes what
    happens next, and a cost for taking it.
    """

    def __init__(self, arrival_rates=(0.25, 0.15), departures=6, seed=0):
        self.arrival_rates = arrival_rates
        self.departures = departures
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(self):
        self.queues = [0, 0]      # north-south, east-west
        self.green = 0            # which direction currently has green
        self.steps = 0
        return self.state()

    def state(self):
        return (min(self.queues[0], 20), min(self.queues[1], 20), self.green)

    def step(self, action):
        """action: 0 = keep the current green, 1 = switch.

        Returns (state, reward, done). The reward is the negative total
        queue, so an agent is rewarded for keeping queues short.
        """
        if action == 1:
            self.green = 1 - self.green
            leaving = 0           # nobody moves while the light changes
        else:
            leaving = self.departures

        self.queues[self.green] = max(0, self.queues[self.green] - leaving)

        for direction, rate in enumerate(self.arrival_rates):
            self.queues[direction] += self.rng.poisson(rate * 10)

        self.steps += 1
        reward = -(self.queues[0] + self.queues[1])
        return self.state(), reward, self.steps >= 360


def run_policy(policy, seed=0):
    """Run a control policy for an hour. Returns (mean queue, switches)."""
    junction = SimpleJunction(seed=seed)
    state = junction.reset()
    total_queue = 0
    switches = 0
    for _ in range(360):
        action = policy(state)
        switches += action
        state, reward, done = junction.step(action)
        total_queue += -reward
        if done:
            break
    return total_queue / 360, switches


def score(make_policy, seeds=5):
    """Average a policy over several random hours."""
    results = [run_policy(make_policy(), seed=seed) for seed in range(seeds)]
    return (float(np.mean([q for q, _ in results])),
            float(np.mean([s for _, s in results])))


# %%
# Four control rules, none of which learn anything.

def never_switch(state):
    """Leave the light alone forever."""
    return 0


def fixed_timer(period=6):
    """Switch every `period` steps, whatever is happening."""
    counter = {"n": 0}

    def policy(state):
        counter["n"] += 1
        return 1 if counter["n"] % period == 0 else 0
    return policy


def greedy(state):
    """Always give green to whichever direction has the longer queue."""
    north_south, east_west, green = state
    busier = 0 if north_south >= east_west else 1
    return 1 if busier != green else 0


def greedy_with_minimum_green(minimum=3):
    """Greedy, but refuse to switch again too soon."""
    counter = {"since_switch": 0}

    def policy(state):
        north_south, east_west, green = state
        counter["since_switch"] += 1
        busier = 0 if north_south >= east_west else 1
        if busier != green and counter["since_switch"] >= minimum:
            counter["since_switch"] = 0
            return 1
        return 0
    return policy


print(f"{'policy':28s} {'mean queue':>11s} {'switches':>9s}")
for name, make in [
    ("never switch", lambda: never_switch),
    ("fixed timer, every 6", lambda: fixed_timer(6)),
    ("greedy longest queue", lambda: greedy),
    ("greedy + minimum green 3", lambda: greedy_with_minimum_green(3)),
]:
    queue, switches = score(make)
    print(f"{name:28s} {queue:11.2f} {switches:9.0f}")

# %% [markdown]
# ### Read that table carefully
#
# | Policy | Mean queue | Switches |
# |---|---|---|
# | never switch | 271 | 0 |
# | fixed timer, every 6 | 33 | 60 |
# | greedy longest queue | 146 | 167 |
# | greedy + minimum green 3 | **16** | 103 |
#
# **Never switching is a disaster.** One direction is served and the other
# grows without limit. No surprise.
#
# **The fixed timer is decent.** It is also what a great many real junctions
# actually do.
#
# **The greedy rule is much worse than the timer** — and this is the
# interesting one. It looks obviously sensible: always serve the longer
# queue. But it switches 167 times in an hour, and every switch wastes a
# step. It spends its time changing the lights instead of moving traffic.
#
# **Adding a minimum green time fixes it completely.** The same greedy rule,
# forbidden from switching again within 30 seconds, gives half the queue of
# the fixed timer.
#
# ### Why this is the right place to start reinforcement learning
#
# The winning rule needed **one insight**: switching costs something, so do
# not do it too often. A human had to supply that.
#
# That is exactly the kind of thing an agent can learn from consequences,
# because the cost is already in the reward — every wasted step shows up as
# a longer queue in the very next step.
#
# So the question is not "can RL control a junction", which it obviously
# can. It is: **can an agent discover the minimum-green idea on its own, and
# can it beat 16?**
#
# That is a real question with a real baseline, and it is a far better
# project than training an agent and reporting that it works.
#
# ### Your next step
#
# Implement Q-learning on this junction. The state is already small and
# discrete — two queue lengths capped at 20, and which light is green, so
# 21 × 21 × 2 = 882 states. A lookup table is enough; you do not need a
# neural network at all.
#
# 1. Make a table mapping each state to the value of each action.
# 2. Act mostly greedily, sometimes at random, so it keeps exploring.
# 3. After each step, move the value towards
#    `reward + 0.9 * best value of the next state`.
# 4. Compare against `greedy_with_minimum_green(3)`.
#
# **Be ready for it to lose at first.** Beating a good hand-written rule is
# genuinely hard, and finding that out yourself is worth more than being
# told.
#
# **Then make the simulation harder**, which is where the real work is:
# arrivals that change through the day, a yellow phase, pedestrians waiting
# to cross, or two junctions close enough to block each other.

# %% [markdown]
# ## 2. Computer vision, and models that know when to stop
#
# You trained a sign classifier and watched it fall apart as conditions got
# worse. That curve is the beginning of a serious field.
#
# ### The question that matters
#
# Your model always answers. At difficulty 3.0, when it is barely better
# than guessing, it still returns a class with apparent confidence.
#
# A model that can say **"I cannot see"** is worth more than one with higher
# accuracy, because a system can act on that. It can slow down, hand over to
# a human, or ask another sensor.

# %%
# How confident is the model when it is wrong? Usually: very.
# This is the experiment to run yourself.
#
#   probabilities = torch.softmax(model(images), dim=1)
#   confidence, predicted = probabilities.max(dim=1)
#
# Then plot confidence for the right answers against the wrong ones. If the
# two overlap heavily, the confidence number is not telling you anything,
# and most models are far more confident than they deserve to be.

print("The sign dataset supports this directly:")
for difficulty in [0.6, 1.5, 3.0]:
    images, labels = vision.make_scene_dataset(
        n_per_class=50, difficulty=difficulty, seed=11)
    print(f"  difficulty {difficulty}: {len(images)} images, "
          f"mean pixel {images.mean():.3f}, contrast {images.std():.3f}")

# %% [markdown]
# ### Where to go
#
# * **Calibration** — does a confidence of 0.9 mean right 90% of the time?
#   Usually not. Temperature scaling is the standard fix and is about
#   fifteen lines.
# * **Out-of-distribution detection** — can the model tell that this image
#   is not like anything it was trained on?
# * **Testing for the rare case** — average performance is the wrong target
#   when the rare case is the dangerous one.
# * **Object detection** — finding *where* things are, not just what. YOLO
#   and Faster R-CNN are the usual starting points, and both build directly
#   on the convolution ideas you used.
#
# For transport specifically, the interesting work is rarely a better
# classifier. It is knowing what to do when the classifier is unsure.

# %% [markdown]
# ## 3. Spatial analysis
#
# You have two real road networks and nine thousand real collisions. Putting
# them together is a genuine piece of transport analysis, and harder than it
# first looks.

# %%
leeds_roads = geo.load_network("leeds")
leeds_collisions = safety.load_collisions(city="Leeds")

box = geo.bounding_box(leeds_roads)
inside = (
    leeds_collisions["longitude"].between(box["min_lon"], box["max_lon"])
    & leeds_collisions["latitude"].between(box["min_lat"], box["max_lat"])
)

print(f"Road network covers: "
      f"{box['min_lon']:.3f} to {box['max_lon']:.3f} longitude")
print(f"Collisions in Leeds:        {len(leeds_collisions):,}")
print(f"Collisions inside that box: {inside.sum():,} "
      f"({inside.mean() * 100:.0f}%)")

# %% [markdown]
# Only about 58% of Leeds collisions fall inside the road extract.
#
# **That is the first real problem, and it is the kind that sinks projects
# quietly.** If you matched collisions to roads and then compared road
# types, you would be describing central Leeds while believing you were
# describing Leeds.
#
# Options: cut the collisions to the network's area and say so, get a larger
# network extract, or compare rates within the covered area only. All three
# are defensible. Not noticing is not.
#
# ### Where to go
#
# * Match each collision to its nearest road segment and compare severity by
#   road class.
# * Find the junctions with the most collisions — and then find a
#   denominator, because the busiest junction will top any raw count.
# * `geopandas` gives you spatial joins and distance calculations properly;
#   `requirements-geo.txt` installs it.
# * Network analysis: shortest paths, centrality, and which streets carry
#   the most through-traffic by structure alone.

# %% [markdown]
# ## 4. Things worth learning next, in general
#
# **If you want to be employable with data:** SQL, and `polars` or
# `duckdb` for data too big for pandas. Less glamorous than deep learning
# and far more often what the job actually is.
#
# **If you want to do research:** read papers with the code open beside
# them. Reproduce one small result. That single exercise teaches more than
# any course.
#
# **If you want to build things people use:** learn to deploy. A model in a
# notebook helps nobody. FastAPI, Docker, and a scheduled job cover most of
# it.
#
# **Whatever you do:** keep writing tests. It is the habit that separates
# people whose code can be trusted from people whose code cannot, and it
# stays true however the tools change.

# %% [markdown]
# ## A last word
#
# This module gave you Python, good practice, AI tools, and neural networks.
# Those will change. PyTorch will be replaced, the AI tools will get much
# better, and some of the specific advice here will date.
#
# What will not change is the habit underneath all of it: **ask what the
# number actually means, and check.**
#
# That is what made the metro look slow, the network look fast, the join
# look harmless, and the sign classifier look safe. Every one of those was
# correct code. Every one of them would have gone into a report.
#
# You now notice. Keep noticing.
