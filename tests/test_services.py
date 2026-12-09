"""Member 3 - mock service tests."""
from datetime import date

import pytest

from hotel_bot.services import BookingNotFound, RoomNoLongerAvailable, ServiceUnavailable

D = date


def test_availability_respects_existing_bookings(service):
    assert service.search_availability("Suite", D(2026, 12, 24), D(2026, 12, 26)) == []   # both suites seeded
    assert len(service.search_availability("Suite", D(2026, 12, 27), D(2026, 12, 29))) == 2


def test_checkout_day_is_free_for_next_guest(service):
    # Suite 302 checks out on 26 Dec, so a stay from 26 Dec must be possible
    rooms = service.search_availability("Suite", D(2026, 12, 26), D(2026, 12, 27))
    assert [r["room_id"] for r in rooms] == ["302"]


def test_create_booking_writes_and_reads_back(service):
    b = service.create_booking("Double", D(2026, 12, 20), D(2026, 12, 22), 2)
    assert b["total_inr"] == 8000 and b["status"] == "CONFIRMED"
    assert service.get_booking(b["booking_id"])["room_id"] == b["room_id"]


def test_double_booking_is_refused(service):
    for _ in range(3):
        service.create_booking("Double", D(2026, 12, 20), D(2026, 12, 22), 2)
    with pytest.raises(RoomNoLongerAvailable):
        service.create_booking("Double", D(2026, 12, 21), D(2026, 12, 23), 2)


def test_unknown_booking_and_outage(service):
    with pytest.raises(BookingNotFound):
        service.get_booking("HTL-NOPE00")
    service.outage = True
    with pytest.raises(ServiceUnavailable):
        service.search_availability("Single", D(2026, 12, 20), D(2026, 12, 21))


def test_corrupt_data_file_is_reported(service):
    service.bookings_file.write_text("{not json")
    with pytest.raises(ServiceUnavailable):
        service.search_availability("Single", D(2026, 12, 20), D(2026, 12, 21))


def test_alternatives_when_full(service):
    alt = service.find_alternatives("Suite", D(2026, 12, 24), D(2026, 12, 26), guests=3, today=D(2026, 12, 8))
    assert alt["other_types"] == []          # Single/Double can't take 3 guests
    assert alt["other_dates"]                # but nearby dates exist
