import pytest


@pytest.fixture(autouse=True)
def isolated_state(tmp_path, monkeypatch):
    """No test may touch the real user's state directory."""
    state = tmp_path / "state"
    monkeypatch.setenv("AA_STATE_HOME", str(state))
    return state
