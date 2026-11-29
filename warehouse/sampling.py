import random


def sample_occupancy(day):
    """Reproducible synthetic occupancy for a past date (same date -> same value)."""
    return random.Random(day.toordinal()).randint(4, 18)