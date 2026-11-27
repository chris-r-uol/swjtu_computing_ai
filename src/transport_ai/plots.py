"""A few plotting helpers.

Matplotlib can do almost anything, which means it asks you to say almost
everything. These helpers set the parts that are the same every time (clear
labels, no clutter, a sensible size) so that in the notebooks you can write
one line and get a readable chart.

The style choices here are deliberate:

* No gridlines behind bars — they add ink without adding information.
* Axis labels always include the unit. "Delay" is not a label; "Delay
  (minutes)" is.
* One colour unless colour means something. If every bar is a different
  colour, the reader looks for a meaning that is not there.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

INK = "#1f3a5f"
ACCENT = "#c2410c"
MUTED = "#94a3b8"


def use_course_style() -> None:
    """Apply the course chart style. Call this once at the top of a notebook."""
    plt.rcParams.update({
        "figure.figsize": (8, 4.5),
        "figure.dpi": 110,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 12,
        "axes.titleweight": "semibold",
        "axes.labelsize": 10,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "-",
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "font.size": 10,
    })


def time_series(
    frame: pd.DataFrame,
    x: str,
    y: str,
    title: str = "",
    ylabel: str | None = None,
    ax: plt.Axes | None = None,
) -> plt.Axes:
    """Draw one line over time."""
    if ax is None:
        _, ax = plt.subplots()
    ax.plot(frame[x], frame[y], color=INK, linewidth=1.4)
    ax.set_xlabel(x.replace("_", " "))
    ax.set_ylabel(ylabel or y.replace("_", " "))
    if title:
        ax.set_title(title)
    return ax


def ranked_bars(
    labels: list[str],
    values: list[float],
    title: str = "",
    xlabel: str = "",
    highlight: str | None = None,
    ax: plt.Axes | None = None,
) -> plt.Axes:
    """Horizontal bars, sorted, with the values written on them.

    Horizontal bars are easier to read than vertical ones when the labels are
    words, because the words run the same way as the text around them.
    """
    if ax is None:
        _, ax = plt.subplots()

    pairs = sorted(zip(labels, values, strict=True), key=lambda p: p[1])
    sorted_labels = [p[0] for p in pairs]
    sorted_values = [p[1] for p in pairs]
    colours = [ACCENT if label == highlight else INK for label in sorted_labels]

    ax.barh(sorted_labels, sorted_values, color=colours, height=0.65)
    ax.set_xlabel(xlabel)
    if title:
        ax.set_title(title)
    ax.grid(False)
    span = max(sorted_values) if sorted_values else 1
    for index, value in enumerate(sorted_values):
        ax.text(value + span * 0.01, index, f"{value:,.1f}",
                va="center", fontsize=9, color=INK)
    ax.set_xlim(0, span * 1.15)
    return ax


def training_curve(
    train_losses: list[float],
    validation_losses: list[float] | None = None,
    title: str = "Training progress",
    ax: plt.Axes | None = None,
) -> plt.Axes:
    """Plot loss against epoch — the chart you will look at most in Tutorial 3.

    Read it like this. Both lines falling together is good. The training line
    falling while the validation line rises means the model is memorising the
    training data instead of learning the pattern. That is overfitting.
    """
    if ax is None:
        _, ax = plt.subplots()
    epochs = range(1, len(train_losses) + 1)
    ax.plot(epochs, train_losses, color=INK, label="training loss")
    if validation_losses:
        ax.plot(range(1, len(validation_losses) + 1), validation_losses,
                color=ACCENT, label="validation loss")
        ax.legend()
    ax.set_xlabel("epoch")
    ax.set_ylabel("loss")
    ax.set_title(title)
    return ax
