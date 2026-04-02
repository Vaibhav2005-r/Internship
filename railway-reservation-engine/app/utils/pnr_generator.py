"""Utility for generating unique PNR (Passenger Name Record) strings."""

import secrets
import string

_ALPHABET = string.ascii_uppercase + string.digits  # A-Z + 0-9
_PNR_LENGTH = 10


def generate_pnr() -> str:
    """Return a cryptographically random 10-character alphanumeric PNR.

    Uses :mod:`secrets` to ensure unpredictability. The character set is
    uppercase ASCII letters (A-Z) and digits (0-9), giving 36^10 ≈ 3.6 × 10^15
    possible values — collision probability is negligible in practice.

    Returns:
        A 10-character uppercase alphanumeric string, e.g. ``'A3KX72BQ9M'``.
    """
    return "".join(secrets.choice(_ALPHABET) for _ in range(_PNR_LENGTH))
