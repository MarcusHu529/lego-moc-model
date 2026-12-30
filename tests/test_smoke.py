"""Smoke tests verifying package metadata and core runtime dependencies."""

from importlib.metadata import version

import numpy as np

import lego


def test_package_version_matches_metadata() -> None:
    assert lego.__version__ == version("lego-moc-model")


def test_numpy_available() -> None:
    arr = np.zeros((2, 2), dtype=np.bool_)
    assert arr.shape == (2, 2)
