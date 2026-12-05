# %% [markdown]
# # 7. Images, convolutions, and other frameworks
#
# **Tutorial 3, third part.** About forty minutes.
#
# Two jobs in this notebook.
#
# First, a problem where a neural network wins overwhelmingly — and where
# you can see exactly why. That matters, because the last notebook ended
# with a network that was no better than linear regression.
#
# Second, reading TensorFlow and Keras, because a lot of transport and
# computer vision code is written in them.
#
# This notebook also takes us to the edge of the module: robustness,
# confusion, and what it means to put a model somewhere it can hurt someone.

# %%
import numpy as np
import torch
from torch import nn

from transport_ai import vision
from transport_ai.coursekit import check, exercise, hint, see_also, solution

torch.manual_seed(0)

# %% [markdown]
# ## 1. The data, drawn rather than downloaded
#
# The usual teaching dataset for traffic signs is GTSRB, a large download
# from a European server — a poor choice for a class in Chengdu. So we draw
# our own, in numpy, in about a tenth of a second.
#
# Four classes, matching the shape language real signs use:
#
# | | Shape | Means |
# |---|---|---|
# | 0 | circle | an order you must obey, such as a speed limit |
# | 1 | triangle | a warning |
# | 2 | octagon | stop |
# | 3 | square | information |

# %%
import matplotlib.pyplot as plt

from transport_ai import plots

plots.use_course_style()

images, labels = vision.make_sign_dataset(n_per_class=200)
print("images:", images.shape, " labels:", labels.shape)

vision.show_grid(images[:12], labels[:12], title="Signs, centred in the frame")
plt.show()

# %% [markdown]
# ## 2. An image is just numbers
#
# A 32 by 32 grey picture is 1,024 numbers between 0 and 1.

# %%
one_sign = images[0]
print("one image:", one_sign.shape, one_sign.dtype)
print()
print("the top-left corner, as numbers:")
print(np.round(one_sign[12:20, 12:20], 2))

# %%
exercise("t3-10-image-as-tensor")

# %%
# Your code here


# %%
check("t3-10-image-as-tensor", globals())

# %% [markdown]
# ## 3. The experiment that explains convolutions
#
# Now the important part.
#
# `make_scene_dataset` puts a **small** sign somewhere in a **larger**
# picture — the way a sign appears in a photograph from a moving vehicle.
# With `jitter=False` it sits in the middle every time. With `jitter=True`
# it lands anywhere.


# %%
see_also("convolution")

# %%
centred, centred_labels = vision.make_scene_dataset(n_per_class=6, jitter=False)
moving, moving_labels = vision.make_scene_dataset(n_per_class=6, jitter=True)

vision.show_grid(centred[:8], centred_labels[:8], title="Always in the middle")
plt.show()
vision.show_grid(moving[:8], moving_labels[:8], title="Anywhere in the frame")
plt.show()

# %% [markdown]
# Same signs. Same noise. The only difference is where in the picture they
# are.
#
# **Predict before you run it:** how much will that hurt a model that reads
# raw pixels?

# %%
exercise("t3-11-why-convolutions-exist")

# %%
from sklearn.linear_model import LogisticRegression


def flat_model_accuracy(jitter):
    """Train logistic regression on raw pixels and return test accuracy."""
    images, labels = vision.make_scene_dataset(n_per_class=300, jitter=jitter)
    x_train, y_train, x_test, y_test = vision.train_test_split_images(images, labels)
    # Your code here
    ...


# %%
check("t3-11-why-convolutions-exist", globals())

# %%
solution("t3-11-why-convolutions-exist")

# %% [markdown]
# ### Why it collapses
#
# A flat model learns one weight per pixel position. It can learn "if pixel
# (24, 24) is bright this is probably a circle", and that works perfectly as
# long as circles are always in the middle.
#
# Move the sign to a corner and every one of those weights points at the
# wrong place. The model has no way to know a circle in the corner is the
# same thing as a circle in the middle — as far as it is concerned they
# share no pixels at all.
#
# ### What a convolution does instead
#
# It learns a small filter, say 3×3, and slides **the same filter** across
# the whole image. Learn to detect a corner once, detect corners everywhere.
#
# That property is called **translation invariance**. It is not that
# convolutional networks are bigger. It is that they are built to match
# something true about images: a thing is the same thing wherever it
# appears.

# %%
exercise("t3-12-build-a-cnn")

# %%
images, labels = vision.make_scene_dataset(n_per_class=300, jitter=True)
x_train, y_train, x_test, y_test = vision.train_test_split_images(images, labels)

X_train = torch.tensor(x_train).unsqueeze(1)
y_train_t = torch.tensor(y_train)
X_test = torch.tensor(x_test).unsqueeze(1)
y_test_t = torch.tensor(y_test)

# Your code here


# %%
check("t3-12-build-a-cnn", globals())

# %%
solution("t3-12-build-a-cnn")

# %% [markdown]
# ### The result in one table
#
# | Model | Moving signs | Parameters |
# |---|---|---|
# | Logistic regression on pixels | about 0.50 | about 9,200 |
# | Convolutional network | about 0.89 | about 14,000 |
#
# A similar number of parameters. Completely different result.
#
# **The lesson is not "bigger is better".** It is that a model whose
# structure matches the structure of the problem wins. Choosing an
# architecture is choosing what you are willing to assume about your data.

# %% [markdown]
# ### What each layer does
#
# | Layer | What it is for |
# |---|---|
# | `Conv2d(1, 16, 3, padding=1)` | learn 16 small filters, apply them everywhere |
# | `MaxPool2d(2)` | halve the size; keep "found around here", drop exact position |
# | second and third `Conv2d` | build larger patterns from smaller ones |
# | `AdaptiveMaxPool2d(1)` | *was this pattern anywhere at all?* position now gone |
# | `Linear(32, 4)` | decide which class those answers point to |
#
# The adaptive pool is the one doing the heavy lifting. Swap it for a
# `Flatten()` and a big `Linear` and you get ten times the parameters and
# worse accuracy, because the model starts caring about position again. It
# is worth trying, once, to see it happen.

# %% [markdown]
# ## 4. Accuracy is not enough
#
# For anything safety related, *when* a model is wrong matters far more than
# *how often*.

# %%
exercise("t3-13-where-does-it-fail")

# %%
# Your code here


# %%
check("t3-13-where-does-it-fail", globals())

# %%
solution("t3-13-where-does-it-fail")

# %% [markdown]
# ### The confusion matrix
#
# Almost every mistake is **circle confused with octagon**. Triangles and
# squares are nearly always right.
#
# At this size, with noise, a circle and an octagon genuinely look alike — a
# person would struggle too. The useful thing is that the table *told you*,
# and an accuracy figure never would.
#
# In real sign recognition the octagon is **stop**. Confusing it with a
# circular speed limit sign is not an ordinary error; it is the specific
# error that drives a vehicle through a junction.
#
# A model at 95% accuracy whose errors are all "stop read as speed limit" is
# far more dangerous than one at 90% whose errors are spread evenly. The
# single number cannot tell you which you have.

# %%
# Draw the robustness curve.
if "robustness" in globals():
    fig, ax = plt.subplots()
    difficulties = list(robustness)
    accuracies = [robustness[d] for d in difficulties]
    ax.plot(difficulties, accuracies, marker="o", color=plots.ACCENT, linewidth=2)
    ax.axhline(0.25, color=plots.MUTED, linestyle="--", label="random guessing")
    ax.axvline(0.6, color=plots.INK, linestyle=":", label="trained here")
    ax.set_xlabel("difficulty — noise, shift and brightness")
    ax.set_ylabel("accuracy")
    ax.set_ylim(0, 1)
    ax.set_title("How the model copes with worse conditions")
    ax.legend()
    plt.show()
else:
    print("Run the exercise above first.")

# %% [markdown]
# ### What that curve means
#
# The model was trained at difficulty 0.6. As conditions get worse it falls
# steeply, and by difficulty 3.0 it is close to guessing.
#
# Difficulty here is a crude stand-in for rain, fog, dusk, glare and a dirty
# camera lens. The shape of the curve is honest and general: **models do
# well on data that resembles their training data, and degrade quickly away
# from it.**
#
# And nothing in the model warns you. It returns a confident answer at
# difficulty 3.0 exactly as it does at 0.6. **Confidence and correctness are
# different things**, and models are not built to tell you which one you are
# getting.
#
# If you were asked whether this could go in a vehicle, the honest answer is
# something like:
#
# > It is 89% accurate in conditions like those it was trained on, and falls
# > to near chance in poor conditions. Its errors are concentrated on the
# > circle-octagon pair, which in real signs means confusing stop with a
# > speed limit. It must not be relied on alone, it needs testing in the
# > conditions it will actually face, and it needs a way of saying "I do not
# > know".
#
# Being able to write that paragraph is a better outcome from this tutorial
# than any accuracy number.

# %% [markdown]
# ## 5. Reading TensorFlow and Keras
#
# A great deal of published code, especially from before about 2020, is
# written in TensorFlow. You do not need to prefer it. You do need to read
# it.

# %%
exercise("t3-14-same-model-in-keras")

# %%
# allow-fail
try:
    import tensorflow as tf

    print("TensorFlow", tf.__version__)
except ImportError:
    print("TensorFlow is not installed.")
    print("If you want it:  pip install -r requirements-deep.txt")
    print("It is not needed — read the answer instead.")

# %%
# Your code here


# %%
solution("t3-14-same-model-in-keras")

# %% [markdown]
# ### The translation table
#
# | PyTorch | Keras |
# |---|---|
# | `nn.Linear(in, out)` | `Dense(out, activation=...)` |
# | `nn.Conv2d(in, out, k)` | `Conv2D(out, k)` |
# | you write the loop | `model.fit(...)` |
# | `torch.no_grad()` + compare | `model.evaluate(...)` |
# | `model(x)` in `no_grad` | `model.predict(x)` |
# | `(batch, channels, h, w)` | `(batch, h, w, channels)` |
#
# **That last row catches everybody.** PyTorch puts channels second; Keras
# puts them last. Converting code between the two without noticing gives you
# shape errors that look impossible.
#
# For learning, PyTorch is better, because the loop is visible and "the loss
# is nan" sends you to a line you wrote. For training a standard model
# quickly, Keras is genuinely less work — `fit` includes batching,
# shuffling, validation splits and early stopping that you would otherwise
# write yourself.

# %% [markdown]
# ## 6. Where this goes next
#
# You have now trained a network on numbers and on images. Three directions
# open up from here, and your project could go to any of them.
#
# **Computer vision.** What you built is a small version of what runs in
# driver assistance systems. The real versions detect and locate many
# objects at once, but the ideas are the ones you have just used:
# convolutions, pooling, and a classifier on the end.
#
# **Vision for safety.** The robustness curve is the beginning of a serious
# field. How does a model say "I cannot see"? How do you test for the rare
# case rather than the average one? How do you combine several sensors that
# fail in different ways? A model that knows when to stop trusting itself is
# worth more than one with higher accuracy.
#
# **Reinforcement learning.** Everything in this module learned from
# examples with known answers. Traffic signal control has no correct answer
# to copy — only consequences: queues, delays, emissions. Reinforcement
# learning is how you learn from consequences, and signal control is one of
# its most natural applications.
#
# None of those is the focus of this module. All three are now within reach,
# and `11_where_next.ipynb` suggests how to start on each.

# %% [markdown]
# ## What you can do now
#
# * get images into the right tensor shape
# * explain why a flat model fails when the object moves
# * build and train a convolutional network
# * read a confusion matrix and say which errors matter
# * measure how a model degrades in worse conditions
# * read Keras and TensorFlow code
#
# **You have finished Tutorial 3**, and with it the taught part of the
# module. The rest is your project.
#
# ---
#
# **Next:** `08_choosing_a_model.ipynb` — the other kinds of model, and
# how to pick one.
