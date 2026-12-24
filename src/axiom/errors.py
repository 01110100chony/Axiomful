"""Errors shared by the command line and numerical backend."""


class InferenceError(RuntimeError):
    """No defensible interval could be produced."""
