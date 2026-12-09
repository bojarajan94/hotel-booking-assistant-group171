import shutil
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hotel_bot.dialogue_manager import DialogueManager  # noqa: E402
from hotel_bot.nlu import RuleParser  # noqa: E402
from hotel_bot.services import HotelService  # noqa: E402

TODAY = date(2026, 12, 8)


@pytest.fixture
def service(tmp_path):
    """A fresh copy of the seed data for every test, so tests never affect each other."""
    shutil.copy(ROOT / "data" / "rooms.json", tmp_path)
    shutil.copy(ROOT / "data" / "bookings_seed.json", tmp_path / "bookings.json")
    return HotelService(tmp_path, outage=False)


@pytest.fixture
def bot(service):
    return DialogueManager(service, RuleParser(), today=TODAY)


@pytest.fixture
def parser():
    return RuleParser()
