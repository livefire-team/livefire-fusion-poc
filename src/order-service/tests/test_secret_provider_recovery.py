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


def test_auth_failure_after_success_is_temporary_and_recovers():
    """After a successful read, an auth failure should not permanently block future reads."""
    src = Source("pw1", PermissionError("403"), "pw2")
    provider = SecretProvider(src, refresh_seconds=0)

    # First call succeeds and caches the secret.
    assert provider.get() == "pw1"

    # Next call sees an auth failure and surfaces it as SecretUnavailable.
    with pytest.raises(SecretUnavailable):
        provider.get()

    # Once authorization is restored, a subsequent call should succeed again.
    assert provider.get() == "pw2"
