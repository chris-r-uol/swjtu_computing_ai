# %% [markdown]
# # 6. Training a model properly
#
# **Tutorial 3, second part.** About forty minutes.
#
# You have written the five steps by hand. Now we use PyTorch's own tools —
# and more importantly, we learn to tell whether the result is any good.
#
# That second part is the one people skip, and it is the one that matters.

# %%
import torch
from torch import nn

from transport_ai import data
from transport_ai.coursekit import check, exercise, hint, see_also, solution

torch.manual_seed(0)

# %% [markdown]
# ## 1. Models out of layers
#
# `nn.Sequential` stacks layers. Data goes in the top and comes out the
# bottom.

# %%
see_also("mlp")

# %%
example = nn.Sequential(
    nn.Linear(10, 32),
    nn.ReLU(),
    nn.Linear(32, 1),
)

print(example)
print()
for name, parameter in example.named_parameters():
    print(f"  {name:16s} {tuple(parameter.shape)}  "
          f"{parameter.numel():>4} numbers")
print()
print("total:", sum(p.numel() for p in example.parameters()))

# %% [markdown]
# ### Why the ReLU is not decoration
#
# Two `Linear` layers with nothing between them are mathematically identical
# to one `Linear` layer. Multiplying by one matrix then another is just
# multiplying by a third. All those parameters would buy nothing.

# %%
with_relu = nn.Sequential(nn.Linear(1, 8), nn.ReLU(), nn.Linear(8, 1))
without = nn.Sequential(nn.Linear(1, 8), nn.Linear(8, 1))

test_input = torch.linspace(-3, 3, 100).reshape(-1, 1)

import matplotlib.pyplot as plt

from transport_ai import plots

plots.use_course_style()

with torch.no_grad():
    fig, ax = plt.subplots()
    ax.plot(test_input, without(test_input), color=plots.MUTED,
            label="no activation — always a straight line")
    ax.plot(test_input, with_relu(test_input), color=plots.ACCENT,
            label="with ReLU — can bend")
    ax.set_title("What an activation function buys you")
    ax.legend()
    plt.show()

# %% [markdown]
# The grey line is straight no matter how many layers you stack. The orange
# one bends. That bend is the entire reason deep networks can represent
# anything interesting.
#
# **The pattern of deep learning:** alternate something linear with
# something that bends, and repeat.

# %%
exercise("t3-06-build-a-model")

# %%
n_features = 10

# Your code here


# %%
check("t3-06-build-a-model", globals())

# %% [markdown]
# ## 2. The training loop, with PyTorch's tools
#
# Same five steps. PyTorch keeps track of which tensors are parameters, so
# you do not have to name each one.
#
# | By hand | With PyTorch |
# |---|---|
# | `pred = x @ w + b` | `model(X)` |
# | `((pred - y) ** 2).mean()` | `loss_function(prediction, y)` |
# | `loss.backward()` | `loss.backward()` |
# | `w -= lr * w.grad` | `optimiser.step()` |
# | `w.grad.zero_()` | `optimiser.zero_grad()` |

# %%
see_also("perceptron")

# %%
exercise("t3-07-write-the-training-loop")

# %%
features = data.bus_delay_features()
X_raw = torch.tensor(features.drop(columns=["delay_minutes"]).values,
                     dtype=torch.float32)
X = (X_raw - X_raw.mean(dim=0)) / (X_raw.std(dim=0) + 1e-8)
y = torch.tensor(features["delay_minutes"].values,
                 dtype=torch.float32).reshape(-1, 1)

model = nn.Sequential(nn.Linear(X.shape[1], 32), nn.ReLU(), nn.Linear(32, 1))
loss_function = nn.MSELoss()
optimiser = torch.optim.Adam(model.parameters(), lr=0.01)

losses = []

# Your loop here


# %%
check("t3-07-write-the-training-loop", globals())

# %%
solution("t3-07-write-the-training-loop")

# %% [markdown]
# ### Say it in real units
#
# The loss is in **squared minutes**, which means nothing to anybody. Take
# the square root before you tell a human being.

# %%
if losses:
    print(f"Final loss (squared minutes): {losses[-1]:.3f}")
    print(f"Roughly, typical error:       {losses[-1] ** 0.5:.2f} minutes")
else:
    print("Write the loop above first.")

# %% [markdown]
# "The MSE is 2.3" is unreadable. "It predicts delay to within about a
# minute and a half" is something a transport planner can act on. Always
# convert back.

# %% [markdown]
# ## 3. The honest measurement
#
# A model that has seen a row can repeat its answer without having learned
# anything. The only measurement that means anything is on data it has never
# seen.

# %%
exercise("t3-08-hold-some-data-back")

# %%
# Your code here


# %%
check("t3-08-hold-some-data-back", globals())

# %%
solution("t3-08-hold-some-data-back")

# %% [markdown]
# ### Reading a training curve
#
# This is the chart you will spend the most time looking at.

# %%
import numpy as np

epochs = np.arange(1, 201)
healthy_train = 8 * np.exp(-epochs / 40) + 2.2
healthy_val = 8 * np.exp(-epochs / 40) + 2.4
overfit_train = 8 * np.exp(-epochs / 25) + 0.3
overfit_val = 8 * np.exp(-epochs / 45) + 2.0 + (epochs / 200) ** 2 * 3
stuck_train = np.full_like(epochs, 9.5, dtype=float)
stuck_val = np.full_like(epochs, 9.6, dtype=float)

fig, axes = plt.subplots(1, 3, figsize=(14, 4))
for ax, (train, val, title, message) in zip(axes, [
    (healthy_train, healthy_val, "Healthy", "both fall together"),
    (overfit_train, overfit_val, "Overfitting", "validation turns upward"),
    (stuck_train, stuck_val, "Not learning", "neither moves"),
]):
    ax.plot(epochs, train, color=plots.INK, label="training")
    ax.plot(epochs, val, color=plots.ACCENT, label="validation")
    ax.set_title(f"{title}\n{message}", fontsize=10)
    ax.set_xlabel("epoch")
    ax.set_ylabel("loss")
    ax.legend(fontsize=8)
plt.tight_layout()
plt.show()

# %% [markdown]
# **Healthy.** Both fall and stay close. Keep going.
#
# **Overfitting.** Training loss keeps falling while validation loss turns
# upward. The model is memorising the training rows rather than learning a
# pattern. Stop at the lowest point of the orange line — that is all "early
# stopping" means. You can also use a smaller model, or more data.
#
# **Not learning.** Neither moves. Learning rate too low, forgot
# `optimiser.step()`, or the inputs are not scaled.
#
# Plot these two lines for every model you train. It takes one line of code
# and tells you more than any single number.

# %%
# Your own curves from the exercise above:
if "train_losses" in globals() and train_losses:
    plots.training_curve(train_losses, val_losses,
                         title="Bus delay model")
    plt.show()
else:
    print("Run the split-and-train exercise above first.")

# %% [markdown]
# ## 4. The question people forget to ask
#
# Is the model actually better than doing something simple?

# %%
exercise("t3-09-beat-the-baseline")

# %%
# Your code here


# %%
check("t3-09-beat-the-baseline", globals())

# %%
solution("t3-09-beat-the-baseline")

# %% [markdown]
# ### Sit with that result
#
# | Method | Error |
# |---|---|
# | Always guess the average | about 1.66 minutes |
# | Linear regression | about 1.18 minutes |
# | Neural network | about 1.18 minutes |
#
# The neural network beats doing nothing by about 29%, and beats linear
# regression by **essentially nothing**.
#
# Linear regression has 11 numbers, fits instantly, has no learning rate, no
# epochs, and cannot produce `nan`. You can read its coefficients and
# explain them to a transport planner. On this problem it is the better
# choice.
#
# Reporting that honestly is better work than leaving the comparison out.
#
# **Why?** Look at `tools/make_data.py`. Delay grows along the route, rain
# adds some, the peak adds some — effects that mostly *add up*. A linear
# model is exactly the right shape for things that add up.
#
# Neural networks earn their keep on images, text, audio, sequences, and
# problems with strong interactions between inputs. On small tables of
# numbers, linear models and gradient boosting are usually as good or
# better. This is well known among people who do this for a living and is
# often left out of introductory courses.
#
# In the next notebook we meet a problem where the network wins
# overwhelmingly — and you will be able to see exactly why.

# %%
# Which features is the linear model actually using?
from sklearn.linear_model import LinearRegression

if "X_train" in globals():
    linear = LinearRegression().fit(X_train.numpy(), y_train.numpy().ravel())
    names = list(features.drop(columns=["delay_minutes"]).columns)
    importance = sorted(zip(names, linear.coef_), key=lambda p: -abs(p[1]))

    print("Effect on delay, per standard deviation of each feature:")
    for name, weight in importance:
        bar = "#" * int(abs(weight) * 12)
        print(f"  {name:22s} {weight:+6.3f}  {bar}")

# %% [markdown]
# `stop_seq` dominates: delay builds up along the route. `rain` and
# `is_peak` add to it. The route itself barely matters — exactly what you
# found in Tutorial 1 by grouping.
#
# You can read that table. That is worth a great deal, and it is something a
# neural network will not give you.

# %% [markdown]
# ## What you can do now
#
# * build a model from layers, and say why the activation is there
# * write a training loop with an optimiser
# * split data properly, and scale using training statistics only
# * read a training curve and name what is wrong
# * compare against a baseline before believing anything
# * report an honest negative result
#
# ---
#
# **Next:** `07_vision_and_frameworks.ipynb` — images, convolutions, and
# reading TensorFlow code.
