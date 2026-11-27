# %% [markdown]
# # 5. Tensors and gradients
#
# **Tutorial 3, first part.** About forty minutes.
#
# This is where we go inside the machine. By the end of this notebook you
# will have trained a model with no framework at all — just arithmetic and
# the chain rule — so that when we use PyTorch's tools in the next notebook,
# you know exactly what they are doing for you.
#
# Two ideas, and that is all:
#
# 1. A **tensor** is an array that remembers what was done to it.
# 2. **Autograd** uses that memory to work out gradients.
#
# Everything else in deep learning is built on those two.

# %%
import torch

from transport_ai.coursekit import check, exercise, hint, see_also, solution

print("PyTorch", torch.__version__)

# %% [markdown]
# ## 1. A tensor is an array
#
# If you know numpy, you already know most of this.

# %%
delays = torch.tensor([1.5, 3.2, -0.8, 7.4])

print(delays)
print("shape:", delays.shape)
print("type: ", delays.dtype)
print("mean: ", delays.mean())
print("max:  ", delays.max())

# %% [markdown]
# Three things are different from a plain Python list, and all three matter.
#
# **Every item has the same type.** A tensor is one block of numbers, which
# is why operations on it are fast.
#
# **Operations apply to everything at once.** No loop needed.
#
# **It can remember its own history.** That is the part that makes training
# possible, and we come to it shortly.

# %%
print(delays * 60)        # every value, no loop
print(delays > 5)         # a true/false tensor
print(delays[delays > 5]) # only the late ones

# %% [markdown]
# ## 2. Shapes
#
# Nearly every PyTorch error you will ever see is a shape error, so it is
# worth spending ten minutes here rather than two hours later.


# %%
see_also("shapes")

# %%
values = [1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3]

flat = torch.tensor(values)
column = flat.reshape(-1, 1)
square = flat.reshape(2, 4)

print("flat  ", flat.shape)
print("column", column.shape)
print("square", square.shape)
print()
print(square)

# %% [markdown]
# `-1` means "work this one out for me". `flat.reshape(-1, 1)` says "one
# column, as many rows as it takes". Prefer that to typing the number: it
# keeps working when your data changes size.

# %%
exercise("t3-01-make-some-tensors")

# %%
values = [1.5, 3.2, -0.8, 7.4, 2.1, 0.0, 12.6, 4.3]

# Your code here


# %%
check("t3-01-make-some-tensors", globals())

# %% [markdown]
# ### Broadcasting, and the bug it causes
#
# When shapes do not match, PyTorch often stretches them to fit. Usually
# helpful. Occasionally disastrous.

# %%
predictions = torch.tensor([[1.0], [2.0], [3.0]])   # shape [3, 1]
targets_wrong = torch.tensor([1.0, 2.0, 3.0])        # shape [3]
targets_right = torch.tensor([[1.0], [2.0], [3.0]])  # shape [3, 1]

print("right shapes:", (predictions - targets_right).shape)
print("wrong shapes:", (predictions - targets_wrong).shape)

# %% [markdown]
# Look at that second answer. `[3, 1]` minus `[3]` gives **`[3, 3]`** — a
# three by three grid comparing every prediction with every target.
#
# If that goes into a loss function you get a number. It is a perfectly
# valid number. It is also completely wrong, and your model will not learn.
# Nothing raises an error.
#
# **This is the most common silent bug in beginner PyTorch code.** The cure
# is simple: make your targets the same shape as your predictions, and print
# both shapes whenever a model refuses to learn.

# %%
exercise("t3-02-dataframe-to-tensor")

# %%
from transport_ai import data

features = data.bus_delay_features()
print(features.shape)
features.head()

# %%
# Your code here


# %%
check("t3-02-dataframe-to-tensor", globals())

# %% [markdown]
# ## 3. Scaling, and why it is not optional

# %%
if "X" in globals():
    print("Before scaling — look at how different these are:")
    print("means:", X.mean(dim=0).round(decimals=2))
    print("sds:  ", X.std(dim=0).round(decimals=2))
else:
    print("Build X in the exercise above first, then run this cell.")

# %%
exercise("t3-03-scale-the-features")

# %%
# Your code here


# %%
check("t3-03-scale-the-features", globals())

# %%
solution("t3-03-scale-the-features")

# %% [markdown]
# ## 4. Autograd: PyTorch does your calculus
#
# Now the idea the whole field rests on.

# %%
x = torch.tensor(3.0, requires_grad=True)

y = x**2

print("y =", y.item())
print("y knows where it came from:", y.grad_fn)

# %% [markdown]
# `requires_grad=True` tells PyTorch to start recording. From then on, every
# operation involving `x` is written down in a graph.
#
# `y.grad_fn` is that record: y remembers that it was produced by a power
# operation.

# %%
y.backward()
print("dy/dx at x=3:", x.grad.item())
print("calculus says 2x =", 2 * 3)

# %% [markdown]
# `backward()` walks that graph in reverse, applying the chain rule at each
# step, and leaves the answer in `x.grad`.
#
# That is all automatic differentiation is. Not an approximation, not
# symbolic algebra — the chain rule, applied mechanically to a recorded list
# of operations.

# %%
exercise("t3-04-gradients-by-autograd")

# %%
# Your code here


# %%
check("t3-04-gradients-by-autograd", globals())

# %% [markdown]
# ### Gradients add up — and that is why `zero_grad` exists

# %%
x = torch.tensor(2.0, requires_grad=True)

(x**2).backward()
print("after one backward: ", x.grad.item())

(x**2).backward()
print("after two backwards:", x.grad.item(), "  <- added, not replaced")

x.grad.zero_()
(x**2).backward()
print("after clearing:     ", x.grad.item())

# %% [markdown]
# PyTorch *adds* each new gradient to whatever is in `.grad`. That is
# deliberate — it lets you accumulate over several batches when memory is
# tight — but it means forgetting to clear makes your steps grow every
# round, and the loss explodes to `nan`.
#
# **If your loss becomes `nan`, check two things first:** a missing
# `zero_grad()`, and a learning rate that is too large.

# %% [markdown]
# ## 5. Train something, with no framework at all
#
# Five steps. Everything in the next notebook is a tidier way of writing
# exactly these.


# %%
see_also("gradient-descent")

# %%
exercise("t3-05-gradient-descent-by-hand")

# %%
torch.manual_seed(0)

distance = torch.linspace(1, 20, 60).reshape(-1, 1)
true_time = 2.5 * distance + 6 + torch.randn(60, 1) * 1.5

weight = torch.tensor([[0.0]], requires_grad=True)
bias = torch.tensor([[0.0]], requires_grad=True)

learning_rate = 0.005
losses = []

# Your loop here


# %%
check("t3-05-gradient-descent-by-hand", globals())

# %%
solution("t3-05-gradient-descent-by-hand")

# %% [markdown]
# ### Watch it learn
#
# Run the answer above, then this.

# %%
import matplotlib.pyplot as plt

from transport_ai import plots

plots.use_course_style()

if losses:
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))

    left.plot(losses, color=plots.INK)
    left.set_yscale("log")
    left.set_xlabel("step")
    left.set_ylabel("loss (log scale)")
    left.set_title("The loss falls, fast then slowly")

    right.scatter(distance.numpy(), true_time.numpy(), s=14,
                  color=plots.MUTED, label="data")
    with torch.no_grad():
        right.plot(distance.numpy(), (distance @ weight + bias).numpy(),
                   color=plots.ACCENT, linewidth=2, label="what we learned")
    right.set_xlabel("distance (km)")
    right.set_ylabel("journey time (minutes)")
    right.set_title("The line it found")
    right.legend()

    plt.tight_layout()
    plt.show()
else:
    print("Write the loop above first, then run this cell.")

# %% [markdown]
# The log scale on the left is worth noticing. Loss curves nearly always
# look like that: a steep drop, then a long flat tail. On a normal scale the
# flat part looks like nothing is happening. On a log scale you can see it
# is still improving.

# %% [markdown]
# ### Break it on purpose
#
# Go back and set `learning_rate = 0.02`. Run it again.
#
# The loss becomes `nan` within a few hundred steps. Our `distance` runs
# from 1 to 20, so the gradients are large; a step that size overshoots the
# bottom of the valley and lands higher up the other side, every round,
# until the numbers are too big to represent.
#
# Then try `0.0001`. No crash, but after 2,000 steps the weight has barely
# moved.
#
# **Between those two failures lies the whole practical difficulty of
# training models.** Scaling your inputs widens the gap between "too slow"
# and "explodes" enormously, which is why everybody scales.

# %% [markdown]
# ## What you can do now
#
# * make tensors, and reshape them on purpose
# * recognise a broadcasting bug before it costs you an afternoon
# * turn a DataFrame into model-ready tensors
# * standardise features, and say why
# * use `requires_grad` and `backward()` to get gradients
# * write a complete training loop from scratch
#
# **You have trained a model by hand.** Everything from here is convenience.
#
# ---
#
# **Next:** `06_training_a_model.ipynb`.
