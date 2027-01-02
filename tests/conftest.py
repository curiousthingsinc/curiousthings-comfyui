import json
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).parent
FIXTURES = TESTS / "fixtures" / "zymogen"


class FakeCli:
    """A command that runs fake_cli.py on one fixture, and what it was last given."""

    def __init__(self, fixture: str, record: Path):
        self.record = record
        self.command = [sys.executable, str(TESTS / "fake_cli.py"), str(FIXTURES / f"{fixture}.json"), str(record)]

    @property
    def given(self) -> dict:
        return json.loads(self.record.read_text(encoding="utf-8"))


@pytest.fixture
def fake_cli(tmp_path):
    return lambda fixture: FakeCli(fixture, tmp_path / f"{fixture}.record.json")
