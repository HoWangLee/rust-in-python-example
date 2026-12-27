"""Python-facing API; the heavy lifting lives in the Rust extension."""

from ._rust_demo import sum_squares

__all__ = ["sum_squares"]
