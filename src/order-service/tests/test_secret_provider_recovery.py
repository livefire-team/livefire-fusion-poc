import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import pytest  # noqa: E402
import secret_provider as sp  # noqa: E402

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


class FakeTime:
    def __init__(self):
        self.current = 0.0

    def monotonic(self):
        return self.current


def test_recovers_after_cached_auth_failure(monkeypatch):
    fake_time = FakeTime()
    monkeypatch.setattr(sp, "time", fake_time)

    src = Source("pw1", PermissionError("403"), "pw2")
    provider = SecretProvider(src, refresh_seconds=30)

    # Initial successful read.
    assert provider.get() == "pw1"
    assert src.calls == 1

    # Auth failure after the refresh window.
    fake_time.current = 31.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 2

    # Within the cached failure window we should not hit the source again.
    fake_time.current = 40.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 2

    # Once the failure window expires, the provider retries and recovers.
    fake_time.current = 70.0
    assert provider.get() == "pw2"
    assert src.calls == 3


def test_does_not_hammer_on_sustained_auth_failure(monkeypatch):
    fake_time = FakeTime()
    monkeypatch.setattr(sp, "time", fake_time)

    src = Source("pw1", PermissionError("403-a"), PermissionError("403-b"), PermissionError("403-c"))
    provider = SecretProvider(src, refresh_seconds=30)

    # First successful read.
    assert provider.get() == "pw1"
    assert src.calls == 1

    # First auth failure.
    fake_time.current = 31.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 2

    # Multiple calls within the first failure window must not call the source again.
    fake_time.current = 40.0
    for _ in range(3):
        with pytest.raises(SecretUnavailable):
            provider.get()
    assert src.calls == 2

    # After the window expires we should see at most one new call per window.
    fake_time.current = 65.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 3

    fake_time.current = 70.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 3

    fake_time.current = 100.0
    with pytest.raises(SecretUnavailable):
        provider.get()
    assert src.calls == 4
