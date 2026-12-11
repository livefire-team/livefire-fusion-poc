import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import pytest  # noqa: E402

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


def test_auth_failure_after_success_eventually_recovers(monkeypatch):
    # Simulate time so we can move across the refresh/backoff window deterministically.
    import secret_provider

    t = {"now": 0.0}

    def fake_monotonic():
        return t["now"]

    monkeypatch.setattr(secret_provider.time, "monotonic", fake_monotonic)

    src = Source("pw1", PermissionError("403"), "pw2")
    provider = SecretProvider(src, refresh_seconds=10)

    # First call succeeds and caches the value at t=0.
    assert provider.get() == "pw1"
    assert src.calls == 1

    # Move past the refresh window so the next call re-fetches and hits an auth failure.
    t["now"] = 11.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 2

    # After another refresh window, the provider should retry and recover once Key Vault allows access.
    t["now"] = 22.0
    assert provider.get() == "pw2"
    assert src.calls == 3
