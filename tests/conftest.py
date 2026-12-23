import pytest

from backend.core.rate_limit import limiter


@pytest.fixture(autouse=True)
def reset_rate_limits():
    # Clear rate-limit counters before each test.
    limiter.reset()

    yield

    # Clear counters after each test.
    limiter.reset()
