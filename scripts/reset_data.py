"""Restore data/bookings.json to the seed bookings (run before a demo).
Run:  python scripts/reset_data.py
"""
import shutil
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
shutil.copy(DATA / "bookings_seed.json", DATA / "bookings.json")
print("bookings.json reset to the 5 seed bookings.")
