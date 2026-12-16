import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import pytest  # noqa: E402
import secret_provider  # noqa: E402

from secret_provider import SecretProvider, SecretUnavailable  # noqa: E402


class Source:
    def __init__(self, *results):
        self.results, self.calls = list(results), 0

    def __call__(self):
        self.calls += 1
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def test_returns_cached_value_inside_refresh_window():
    src = Source("pw1")
    provider = SecretProvider(src, refresh_seconds=60)
    assert provider.get() == "pw1"
    assert provider.get() == "pw1"
    assert src.calls == 1


def test_refreshes_after_window():
    src = Source("pw1", "pw2")
    provider = SecretProvider(src, refresh_seconds=0)
    assert provider.get() == "pw1"
    assert provider.get() == "pw2"


def test_first_read_failure_is_not_cached():
    src = Source(PermissionError("403"), "pw1")
    provider = SecretProvider(src, refresh_seconds=60)
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert provider.get() == "pw1"


def test_auth_failure_after_success_is_throttled_and_recovers(monkeypatch):
    class Clock:
        def __init__(self):
            self.now = 0.0

        def __call__(self):
            return self.now

    clock = Clock()
    monkeypatch.setattr(secret_provider.time, "monotonic", clock)

    src = Source("pw1", PermissionError("403"), PermissionError("403"), "pw2")
    provider = SecretProvider(src, refresh_seconds=60)

    # Initial successful read at t=0
    clock.now = 0.0
    assert provider.get() == "pw1"
    assert src.calls == 1

    # Cached success within refresh window
    clock.now = 30.0
    assert provider.get() == "pw1"
    assert src.calls == 1

    # Window expired: auth failure; cached failure begins
    clock.now = 61.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 2

    # Within failure window, failure is cached and no extra fetch happens
    clock.now = 90.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 2

    # After failure window, another attempt hits Key Vault once
    clock.now = 122.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 3

    # Once access is restored, provider recovers and returns new secret
    clock.now = 183.0
    assert provider.get() == "pw2"
    assert src.calls == 4

    # Subsequent calls within window use recovered cached value
    clock.now = 190.0
    assert provider.get() == "pw2"
    assert src.calls == 4
