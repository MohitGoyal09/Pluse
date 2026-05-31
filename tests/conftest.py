from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def clear_crustdata_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    monkeypatch.delenv("CRUSTDATA_BASE_URL", raising=False)
