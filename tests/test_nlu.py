"""Member 1 - NLU tests."""
from datetime import date

from conftest import TODAY
from hotel_bot.nlu import LLMParser


def test_extracts_several_details_from_one_message(parser):
    r = parser.parse("Book a double room for 2 guests from 20th Dec to 22nd Dec", TODAY)
    assert r.intent == "book"
    assert r.slots == {"room_type": "Double", "guests": 2,
                       "check_in": date(2026, 12, 20), "check_out": date(2026, 12, 22)}


def test_relative_dates_and_nights(parser):
    r = parser.parse("suite for 3 people next friday for 2 nights", TODAY)
    assert r.slots["date"] == date(2026, 12, 11)   # role decided later by the dialogue manager
    assert r.slots["nights"] == 2 and r.slots["guests"] == 3 and r.slots["room_type"] == "Suite"


def test_weekday_range_rolls_forward(parser):
    r = parser.parse("single room from friday to sunday", TODAY)
    assert (r.slots["check_in"], r.slots["check_out"]) == (date(2026, 12, 11), date(2026, 12, 13))


def test_correction_intent_and_target(parser):
    r = parser.parse("change check-out to 28 Dec", TODAY)
    assert r.intent == "change" and r.date_target == "check_out" and r.slots["check_out"] == date(2026, 12, 28)


def test_date_without_year_goes_to_next_year_if_past(parser):
    r = parser.parse("check in 5 jan", TODAY)
    assert r.slots["check_in"] == date(2027, 1, 5)


def test_bare_number_is_flagged_not_guessed(parser):
    r = parser.parse("make it 3", TODAY)
    assert r.bare_number == 3 and "guests" not in r.slots


def test_out_of_scope_and_unknown_room(parser):
    assert parser.parse("what's the weather in goa", TODAY).intent == "out_of_scope"
    assert parser.parse("a penthouse please", TODAY).unknown_room_type == "Penthouse"


def test_llm_parser_uses_model_json(monkeypatch):
    p = LLMParser(base_url="http://unused")
    monkeypatch.setattr(p, "_call", lambda prompt: '{"intent":"book","check_in":"2026-12-20",'
                        '"check_out":"2026-12-22","guests":2,"room_type":"Double"}')
    r = p.parse("two of us, 20-22 dec, double", TODAY)
    assert r.backend == "llm" and r.slots["guests"] == 2 and r.slots["check_out"] == date(2026, 12, 22)


def test_llm_parser_falls_back_to_rules_on_error(monkeypatch):
    p = LLMParser(base_url="http://unused")

    def boom(prompt):
        raise ConnectionError("no server")
    monkeypatch.setattr(p, "_call", boom)
    r = p.parse("double room for 2 guests from 20th Dec to 22nd Dec", TODAY)
    assert r.backend.startswith("rules") and r.slots["room_type"] == "Double"
