"""Member 2 - dialogue manager tests (multi-turn behaviour)."""
import json


def talk(bot, *msgs):
    return [bot.respond(m) for m in msgs]


def test_asks_for_missing_details_in_order(bot):
    out = talk(bot, "I need a room", "20 dec", "2 nights", "2")
    assert "check in" in out[0]
    assert "How many guests" in out[2]
    assert "Which room type" in out[3]
    assert bot.state.phase == "collecting"


def test_confirm_before_write(bot, service):
    before = len(json.loads(service.bookings_file.read_text()))
    talk(bot, "double room for 2 from 20 dec to 22 dec")
    assert bot.state.phase == "offered"
    assert len(json.loads(service.bookings_file.read_text())) == before     # nothing written yet
    out = talk(bot, "yes")[0]
    assert "HTL-" in out and len(json.loads(service.bookings_file.read_text())) == before + 1


def test_date_change_after_offer_rechecks_and_keeps_length(bot):
    talk(bot, "double room for 2 from 20 dec to 22 dec")
    out = bot.respond("actually make it the 26th instead")
    assert "withdrawn" in out
    assert str(bot.state.check_in) == "2026-12-26" and str(bot.state.check_out) == "2026-12-28"
    assert bot.state.phase == "offered"


def test_weekday_change_stays_near_original_dates(bot):
    talk(bot, "double room for 2 from 20 dec to 22 dec")
    bot.respond("actually make it friday instead")
    assert str(bot.state.check_in) == "2026-12-18" and str(bot.state.check_out) == "2026-12-20"


def test_next_weekday_is_still_relative_to_today(bot):
    talk(bot, "double room for 2 from 20 dec to 22 dec")
    bot.respond("make it next friday instead")
    assert str(bot.state.check_in) == "2026-12-11"


def test_guest_change_revalidates_room_capacity(bot):
    talk(bot, "double room, 2 guests, 15 dec for 2 nights")
    out = bot.respond("make it 3 guests")
    assert "can't take 3 guests" in out and bot.state.room_type is None


def test_no_booking_claimed_during_outage(bot, service):
    talk(bot, "single room 1 guest 20 dec to 21 dec")
    service.outage = True
    out = bot.respond("yes")
    assert "nothing has been booked" in out and bot.state.phase == "offered"


def test_invalid_dates_rejected(bot):
    out = bot.respond("single room 1 guest from 2026-12-01 to 2026-12-03")
    assert "in the past" in out and bot.state.check_in is None


def test_too_many_guests_rejected(bot):
    out = bot.respond("suite for 9 guests from 20 dec to 22 dec")
    assert "more than one room can take" in out and bot.state.guests is None


def test_full_room_offers_alternatives_and_option_choice(bot):
    out = bot.respond("suite for 3 guests from 24 dec to 26 dec")
    assert "no Suite room is free" in out and "1." in out
    assert "which one" in bot.respond("that one")          # ambiguous reference -> ask
    bot.respond("option 1")
    assert bot.state.phase == "offered"


def test_confirm_with_nothing_offered_and_out_of_scope(bot):
    assert "nothing to confirm" in bot.respond("yes")
    assert "only help with booking" in bot.respond("book me a flight to delhi")


def test_lookup_not_found(bot):
    assert "couldn't find a booking" in bot.respond("show booking HTL-ZZZ999")
