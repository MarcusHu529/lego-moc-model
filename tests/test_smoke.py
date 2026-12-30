"""Smoke test verifying the package imports cleanly under pytest."""

import lego


def test_package_version() -> None:
    assert lego.__version__ == "0.1.0"
