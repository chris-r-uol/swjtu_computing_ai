"""Tests for transport_ai.vision.

The images are drawn with maths rather than downloaded, so the tests check
that the maths produces something a model could actually learn from. A
dataset where the classes are indistinguishable would let every later
exercise "work" while teaching nothing.
"""

from __future__ import annotations

import numpy as np
import pytest

from transport_ai import vision


class TestDrawSign:
    @pytest.mark.parametrize("shape", [0, 1, 2, 3])
    def test_each_shape_draws(self, shape):
        rng = np.random.default_rng(0)
        picture = vision.draw_sign(shape, rng)
        assert picture.shape == (vision.IMAGE_SIZE, vision.IMAGE_SIZE)
        assert picture.dtype == np.float32

    def test_pixels_stay_between_zero_and_one(self):
        rng = np.random.default_rng(0)
        for shape in range(4):
            picture = vision.draw_sign(shape, rng, difficulty=3.0)
            assert picture.min() >= 0.0
            assert picture.max() <= 1.0

    def test_a_sign_is_actually_drawn(self):
        # A blank image would pass every other test here.
        rng = np.random.default_rng(0)
        picture = vision.draw_sign(0, rng, difficulty=0.0)
        assert picture.sum() > 20

    def test_difficulty_zero_is_repeatable(self):
        a = vision.draw_sign(1, np.random.default_rng(3), difficulty=0.0)
        b = vision.draw_sign(1, np.random.default_rng(3), difficulty=0.0)
        assert np.array_equal(a, b)

    def test_harder_images_are_noisier(self):
        easy = vision.draw_sign(0, np.random.default_rng(1), difficulty=0.0)
        hard = vision.draw_sign(0, np.random.default_rng(1), difficulty=2.0)
        assert hard.std() != easy.std()

    def test_an_unknown_shape_is_rejected(self):
        with pytest.raises(ValueError, match="shape must be"):
            vision.draw_sign(9, np.random.default_rng(0))


class TestDatasets:
    def test_balanced_classes(self):
        images, labels = vision.make_sign_dataset(n_per_class=25)
        assert images.shape == (100, 32, 32)
        assert np.bincount(labels).tolist() == [25, 25, 25, 25]

    def test_rows_are_shuffled(self):
        # Sorted labels would let a model learn the order instead of the
        # pictures, and the accuracy would be meaningless.
        _, labels = vision.make_sign_dataset(n_per_class=50)
        assert not np.array_equal(labels, np.sort(labels))

    def test_same_seed_gives_the_same_data(self):
        first = vision.make_sign_dataset(n_per_class=10, seed=4)[0]
        second = vision.make_sign_dataset(n_per_class=10, seed=4)[0]
        assert np.array_equal(first, second)

    def test_split_keeps_the_balance_and_loses_nothing(self):
        images, labels = vision.make_sign_dataset(n_per_class=40)
        x_train, y_train, x_test, y_test = vision.train_test_split_images(
            images, labels, test_fraction=0.25)
        assert len(x_train) + len(x_test) == len(images)
        assert np.bincount(y_test).tolist() == [10, 10, 10, 10]

    def test_train_and_test_do_not_overlap(self):
        # If an image appeared in both, the test accuracy would be a lie.
        images, labels = vision.make_sign_dataset(n_per_class=20)
        x_train, _, x_test, _ = vision.train_test_split_images(images, labels)
        train_rows = {image.tobytes() for image in x_train}
        assert not any(image.tobytes() in train_rows for image in x_test)


class TestSceneDataset:
    def test_shape_and_balance(self):
        images, labels = vision.make_scene_dataset(n_per_class=15, scene_size=48)
        assert images.shape == (60, 48, 48)
        assert np.bincount(labels).tolist() == [15, 15, 15, 15]

    def test_the_sign_really_moves_around(self):
        # The whole point of this dataset. If every sign sat in the middle,
        # the comparison in Tutorial 3 would show nothing.
        images, _ = vision.make_scene_dataset(n_per_class=40, jitter=True)
        centres_of_mass = []
        for image in images[:40]:
            rows = image.sum(axis=1)
            centres_of_mass.append(float((rows * np.arange(len(rows))).sum()
                                         / max(rows.sum(), 1e-6)))
        assert np.std(centres_of_mass) > 2.0

    def test_no_jitter_puts_every_sign_in_the_same_place(self):
        images, _ = vision.make_scene_dataset(n_per_class=10, jitter=False)
        centres = []
        for image in images:
            rows = image.sum(axis=1)
            centres.append(float((rows * np.arange(len(rows))).sum()
                                 / max(rows.sum(), 1e-6)))
        assert np.std(centres) < 1.5

    def test_a_sign_bigger_than_the_scene_is_rejected(self):
        with pytest.raises(ValueError, match="smaller than"):
            vision.make_scene_dataset(n_per_class=2, scene_size=20, sign_size=20)


def test_the_classes_are_actually_distinguishable():
    """A sanity check on the whole idea.

    If a simple model cannot do better than guessing, the dataset is noise
    and every vision exercise in the course would be meaningless.
    """
    from sklearn.linear_model import LogisticRegression

    images, labels = vision.make_sign_dataset(n_per_class=120)
    x_train, y_train, x_test, y_test = vision.train_test_split_images(images, labels)

    model = LogisticRegression(max_iter=600)
    model.fit(x_train.reshape(len(x_train), -1), y_train)
    accuracy = model.score(x_test.reshape(len(x_test), -1), y_test)

    assert accuracy > 0.5, f"chance is 0.25 and this only managed {accuracy:.2f}"


def test_moving_the_sign_makes_it_much_harder_for_a_flat_model():
    """The finding Tutorial 3 is built on, pinned down as a test.

    A model that reads fixed pixel positions does well when the sign is
    always centred, and badly when it moves. If this ever stopped being
    true, the convolution exercise would lose its point.
    """
    from sklearn.linear_model import LogisticRegression

    def accuracy(jitter: bool) -> float:
        images, labels = vision.make_scene_dataset(n_per_class=150, jitter=jitter)
        x_train, y_train, x_test, y_test = vision.train_test_split_images(
            images, labels)
        model = LogisticRegression(max_iter=600)
        model.fit(x_train.reshape(len(x_train), -1), y_train)
        return model.score(x_test.reshape(len(x_test), -1), y_test)

    centred = accuracy(jitter=False)
    moving = accuracy(jitter=True)

    assert centred > 0.75, f"centred signs should be easy, got {centred:.2f}"
    assert moving < centred - 0.15, (
        f"moving the sign should hurt a flat model a lot: "
        f"centred {centred:.2f}, moving {moving:.2f}"
    )
