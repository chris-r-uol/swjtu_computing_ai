"""A tiny image dataset, drawn with maths instead of downloaded.

The usual teaching dataset for traffic signs is GTSRB, which is a large
download from a European server. That is a poor choice for a class in
Chengdu. So we draw our own signs here, in numpy, in about a tenth of a
second.

The signs are plain shapes, which is enough to show everything that matters:
how an image becomes a tensor, why a convolution helps, what overfitting
looks like, and how a model behaves when the picture is dark or blurred.

Four classes, matching the shape language real signs use:

    0  circle    — an order you must obey, like a speed limit
    1  triangle  — a warning
    2  octagon   — stop
    3  square    — information

Use it like this:

    from transport_ai import vision
    images, labels = vision.make_sign_dataset(n_per_class=300)
    images.shape      # (1200, 32, 32)
    vision.show_grid(images[:12], labels[:12])
"""

from __future__ import annotations

import numpy as np

IMAGE_SIZE = 32
CLASS_NAMES = ("circle", "triangle", "octagon", "square")


# ---------------------------------------------------------------------------
# Drawing one shape
# ---------------------------------------------------------------------------

def _grid(size: int) -> tuple[np.ndarray, np.ndarray]:
    """Coordinates from -1 to 1 across the image, so shapes are size-free."""
    axis = np.linspace(-1.0, 1.0, size)
    return np.meshgrid(axis, axis)


def _regular_polygon(size: int, sides: int, radius: float, rotation: float) -> np.ndarray:
    """A filled regular polygon, as a 2D array of 0.0 and 1.0.

    We use the standard trick for this. For a polygon with n sides, a point is
    inside when its distance from the centre is less than the radius adjusted
    by the angle — the polygon is a circle whose radius wobbles n times as you
    go round.
    """
    x, y = _grid(size)
    distance = np.sqrt(x**2 + y**2)
    angle = np.arctan2(y, x) + rotation

    wedge = 2 * np.pi / sides
    # Distance from centre to the edge of the polygon, in this direction.
    edge = np.cos(wedge / 2) / np.cos((angle % wedge) - wedge / 2)
    return (distance <= radius * edge).astype(np.float32)


def _disc(size: int, radius: float) -> np.ndarray:
    x, y = _grid(size)
    return (np.sqrt(x**2 + y**2) <= radius).astype(np.float32)


def draw_sign(
    shape: int,
    rng: np.random.Generator,
    size: int = IMAGE_SIZE,
    difficulty: float = 1.0,
) -> np.ndarray:
    """Draw one sign image as a 2D array of numbers between 0 and 1.

    Parameters
    ----------
    shape
        0 circle, 1 triangle, 2 octagon, 3 square.
    rng
        A numpy random generator. Pass the same seed to get the same picture.
    size
        Width and height in pixels.
    difficulty
        How hard to make it. 0 gives a clean shape. 1 gives realistic noise,
        shifts and brightness changes. Above 1 gets harder still — useful for
        asking whether a model still works in bad conditions.
    """
    radius = float(rng.uniform(0.55, 0.80))
    rotation = float(rng.uniform(-0.25, 0.25)) * difficulty

    if shape == 0:
        picture = _disc(size, radius)
    elif shape == 1:
        picture = _regular_polygon(size, 3, radius, rotation + np.pi / 2)
    elif shape == 2:
        picture = _regular_polygon(size, 8, radius, rotation)
    elif shape == 3:
        picture = _regular_polygon(size, 4, radius, rotation + np.pi / 4)
    else:
        raise ValueError(f"shape must be 0, 1, 2 or 3, not {shape!r}")

    # A sign is usually a bright ring on a darker face, so give it an outline.
    inner = picture.copy()
    if shape == 0:
        inner = _disc(size, radius * 0.62)
    else:
        sides = {1: 3, 2: 8, 3: 4}[shape]
        extra = {1: np.pi / 2, 2: 0.0, 3: np.pi / 4}[shape]
        inner = _regular_polygon(size, sides, radius * 0.62, rotation + extra)
    picture = picture * 0.95 - inner * 0.55

    if difficulty > 0:
        # Move it off centre, the way a camera never frames a sign perfectly.
        shift_x = int(rng.integers(-2, 3) * difficulty)
        shift_y = int(rng.integers(-2, 3) * difficulty)
        picture = np.roll(picture, (shift_y, shift_x), axis=(0, 1))

        # Lighting and sensor noise.
        brightness = 1.0 + float(rng.normal(0, 0.18)) * difficulty
        picture = picture * brightness
        picture = picture + rng.normal(0, 0.10 * difficulty, picture.shape)

    return np.clip(picture, 0.0, 1.0).astype(np.float32)


# ---------------------------------------------------------------------------
# Building a dataset
# ---------------------------------------------------------------------------

def make_sign_dataset(
    n_per_class: int = 250,
    size: int = IMAGE_SIZE,
    difficulty: float = 1.0,
    seed: int = 7,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (images, labels) for a balanced four-class sign dataset.

    images has shape (n_per_class * 4, size, size), values from 0 to 1.
    labels has shape (n_per_class * 4,), values 0 to 3.

    The rows are shuffled, because a model trained on sorted labels can learn
    the order instead of the pictures.
    """
    rng = np.random.default_rng(seed)

    images = np.zeros((n_per_class * len(CLASS_NAMES), size, size), dtype=np.float32)
    labels = np.zeros(n_per_class * len(CLASS_NAMES), dtype=np.int64)

    row = 0
    for shape in range(len(CLASS_NAMES)):
        for _ in range(n_per_class):
            images[row] = draw_sign(shape, rng, size=size, difficulty=difficulty)
            labels[row] = shape
            row += 1

    order = rng.permutation(len(labels))
    return images[order], labels[order]


def make_scene_dataset(
    n_per_class: int = 500,
    scene_size: int = 48,
    sign_size: int = 22,
    jitter: bool = True,
    difficulty: float = 0.6,
    seed: int = 7,
) -> tuple[np.ndarray, np.ndarray]:
    """A harder dataset: a small sign somewhere in a larger picture.

    This is the one that shows why convolutional networks exist.

    In `make_sign_dataset` the sign fills the frame and sits in the middle,
    so a plain model can learn "if these particular pixels are bright, it is
    a circle". Here the sign is small and lands anywhere in the picture, the
    way a sign does in a photograph taken from a moving vehicle.

    A model that looks at fixed pixel positions now has to learn every shape
    separately for every position it could appear in. A convolutional model
    looks for the same pattern everywhere, so it does not.

    Set `jitter=False` to put every sign in the middle instead, which is the
    comparison that makes the point.

    Returns (images, labels) with images of shape
    (n_per_class * 4, scene_size, scene_size).
    """
    if sign_size >= scene_size:
        raise ValueError("sign_size must be smaller than scene_size")

    rng = np.random.default_rng(seed)
    total = n_per_class * len(CLASS_NAMES)
    images = np.zeros((total, scene_size, scene_size), dtype=np.float32)
    labels = np.zeros(total, dtype=np.int64)

    row = 0
    for shape in range(len(CLASS_NAMES)):
        for _ in range(n_per_class):
            tile = draw_sign(shape, rng, size=sign_size, difficulty=difficulty)
            canvas = np.zeros((scene_size, scene_size), dtype=np.float32)

            room = scene_size - sign_size
            if jitter:
                top = int(rng.integers(0, room + 1))
                left = int(rng.integers(0, room + 1))
            else:
                top = left = room // 2

            canvas[top:top + sign_size, left:left + sign_size] = tile
            canvas += rng.normal(0, 0.04, canvas.shape)

            images[row] = np.clip(canvas, 0.0, 1.0)
            labels[row] = shape
            row += 1

    order = rng.permutation(total)
    return images[order], labels[order]


def train_test_split_images(
    images: np.ndarray,
    labels: np.ndarray,
    test_fraction: float = 0.25,
    seed: int = 7,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Split into training and test sets, keeping the class balance.

    Why split at all? Because a model that has seen a picture can recognise it
    again without having learned anything general. The test set is the only
    honest measure of whether it works.
    """
    rng = np.random.default_rng(seed)
    train_index: list[int] = []
    test_index: list[int] = []

    for label in np.unique(labels):
        positions = np.flatnonzero(labels == label)
        positions = rng.permutation(positions)
        cut = int(round(len(positions) * test_fraction))
        test_index.extend(positions[:cut].tolist())
        train_index.extend(positions[cut:].tolist())

    train_index = rng.permutation(train_index)
    test_index = rng.permutation(test_index)
    return (images[train_index], labels[train_index],
            images[test_index], labels[test_index])


def show_grid(images: np.ndarray, labels: np.ndarray | None = None,
              columns: int = 6, title: str = "") -> None:
    """Show a row of images with their class names underneath."""
    import matplotlib.pyplot as plt

    count = len(images)
    rows = (count + columns - 1) // columns
    fig, axes = plt.subplots(rows, columns, figsize=(columns * 1.3, rows * 1.45))
    axes = np.atleast_1d(axes).ravel()

    for index, ax in enumerate(axes):
        ax.axis("off")
        if index >= count:
            continue
        ax.imshow(images[index], cmap="gray", vmin=0, vmax=1)
        if labels is not None:
            ax.set_title(CLASS_NAMES[int(labels[index])], fontsize=8)

    if title:
        fig.suptitle(title, fontsize=11)
    fig.tight_layout()
