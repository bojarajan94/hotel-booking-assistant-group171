"""Mock back-end services for the hotel booking assistant (Member 3).

Everything here is synthetic. The "hotel" is two JSON files:
  data/rooms.json     - the room catalogue (room number, type, capacity, nightly rate)
  data/bookings.json  - existing bookings, used to work out availability by date

The dialogue manager never touches the files directly. It calls this service,
which plays the part of a real property-management API:
  * lookup  : list_room_types(), search_availability(), find_alternatives(), get_booking()
  * write   : create_booking()   (only called after the user has confirmed)
Failures are raised as typed exceptions so the caller can report what really happened.
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Business rules of the (fictional) hotel. Kept in one place so the report can cite them.
RULES = {
    "max_nights": 14,          # longest stay that can be booked through the assistant
    "booking_window_days": 365,  # how far ahead a check-in may be
    "max_guests_per_room": 4,
}


class ServiceError(Exception):
    """Base class for anything the mock back end can fail with."""


class ServiceUnavailable(ServiceError):
    """The back end is down (simulated outage or unreadable data file)."""


class RoomNoLongerAvailable(ServiceError):
    """The room was taken between the offer and the confirmation."""


class BookingNotFound(ServiceError):
    """No booking exists with the requested ID."""


@dataclass
class Room:
    room_id: str
    room_type: str
    capacity: int
    rate: int  # INR per night

    def to_dict(self) -> dict:
        return {"room_id": self.room_id, "room_type": self.room_type,
                "capacity": self.capacity, "rate": self.rate}


def _overlaps(a_in: date, a_out: date, b_in: date, b_out: date) -> bool:
    """Two stays clash if each starts before the other ends (check-out day is free)."""
    return a_in < b_out and b_in < a_out


class HotelService:
    """File-backed mock of a hotel reservation API."""

    def __init__(self, data_dir: str | Path | None = None, outage: bool | None = None):
        self.data_dir = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
        self.rooms_file = self.data_dir / "rooms.json"
        self.bookings_file = self.data_dir / "bookings.json"
        # An outage can be switched on for demos/tests: HOTEL_MOCK_OUTAGE=1 or service.outage = True
        self.outage = outage if outage is not None else os.getenv("HOTEL_MOCK_OUTAGE") == "1"

    # ------------------------------------------------------------------ storage
    def _check_up(self) -> None:
        if self.outage:
            raise ServiceUnavailable("Reservation system is not responding (simulated outage).")

    def _read_json(self, path: Path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            if path == self.bookings_file:
                return []
            raise ServiceUnavailable(f"Data file missing: {path.name}")
        except json.JSONDecodeError as exc:
            raise ServiceUnavailable(f"Data file is corrupt: {path.name} ({exc.msg})")

    def _write_bookings(self, bookings: list[dict]) -> None:
        # Write to a temp file and swap it in, so a crash never leaves half a file.
        fd, tmp = tempfile.mkstemp(dir=self.data_dir, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(bookings, f, indent=2)
        os.replace(tmp, self.bookings_file)

    def _rooms(self) -> list[Room]:
        return [Room(**r) for r in self._read_json(self.rooms_file)]

    def _bookings(self) -> list[dict]:
        return self._read_json(self.bookings_file)

    # ------------------------------------------------------------------ lookups
    def list_room_types(self) -> dict[str, dict]:
        """{'Single': {'capacity': 1, 'rate': 2500, 'count': 3}, ...}"""
        self._check_up()
        types: dict[str, dict] = {}
        for room in self._rooms():
            t = types.setdefault(room.room_type, {"capacity": room.capacity, "rate": room.rate, "count": 0})
            t["count"] += 1
        return types

    def search_availability(self, room_type: str, check_in: date, check_out: date) -> list[dict]:
        """Rooms of this type with no clashing booking for the whole stay."""
        self._check_up()
        bookings = [b for b in self._bookings() if b.get("status", "CONFIRMED") == "CONFIRMED"]
        free = []
        for room in self._rooms():
            if room.room_type != room_type:
                continue
            clash = any(
                b["room_id"] == room.room_id and _overlaps(
                    check_in, check_out, date.fromisoformat(b["check_in"]), date.fromisoformat(b["check_out"]))
                for b in bookings
            )
            if not clash:
                free.append(room.to_dict())
        return free

    def find_alternatives(self, room_type: str, check_in: date, check_out: date,
                          guests: int, max_shift: int = 3, today: date | None = None) -> dict:
        """When the requested room is full: other room types on the same dates,
        and the same room type on nearby dates (same length of stay)."""
        self._check_up()
        types = self.list_room_types()
        other_types = [
            t for t, info in types.items()
            if t != room_type and info["capacity"] >= guests and self.search_availability(t, check_in, check_out)
        ]
        nights = (check_out - check_in).days
        other_dates = []
        for shift in range(1, max_shift + 1):
            for sign in (-1, 1):
                ci = check_in + timedelta(days=sign * shift)
                if ci < (today or date.today()):
                    continue
                co = ci + timedelta(days=nights)
                if self.search_availability(room_type, ci, co):
                    other_dates.append((ci, co))
        other_dates.sort(key=lambda d: abs((d[0] - check_in).days))
        return {"other_types": other_types, "other_dates": other_dates[:3]}

    def get_booking(self, booking_id: str) -> dict:
        self._check_up()
        for b in self._bookings():
            if b["booking_id"].upper() == booking_id.upper():
                return b
        raise BookingNotFound(f"No booking found with ID {booking_id}.")

    # ------------------------------------------------------------------ write
    def create_booking(self, room_type: str, check_in: date, check_out: date, guests: int) -> dict:
        """Book the first free room of this type. Re-checks availability at write
        time, because the room could have gone since it was offered."""
        self._check_up()
        free = self.search_availability(room_type, check_in, check_out)
        if not free:
            raise RoomNoLongerAvailable(f"No {room_type} room is free from {check_in} to {check_out} any more.")
        room = free[0]
        nights = (check_out - check_in).days
        booking = {
            "booking_id": "HTL-" + uuid.uuid4().hex[:6].upper(),
            "room_id": room["room_id"],
            "room_type": room_type,
            "check_in": check_in.isoformat(),
            "check_out": check_out.isoformat(),
            "nights": nights,
            "guests": guests,
            "rate_per_night": room["rate"],
            "total_inr": room["rate"] * nights,
            "status": "CONFIRMED",
        }
        bookings = self._bookings()
        bookings.append(booking)
        self._write_bookings(bookings)
        return booking
