"""Dialogue manager for the hotel booking assistant (Member 2).

Owns the conversation: it keeps the booking state across turns, decides what
to ask next, validates every value against the hotel rules and the mock data,
applies corrections (and re-checks whatever depended on the corrected value),
and only writes a booking after an explicit "yes".

Phases:
    collecting  -> still missing or invalid details
    offered     -> a specific room has been offered; waiting for yes/no
    booked      -> booking written; summary shown
A correction in the "offered" phase withdraws the offer and re-checks availability.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from .nlu import LLMParser, ParseResult, make_parser
from .services import (RULES, BookingNotFound, HotelService, RoomNoLongerAvailable,
                       ServiceError, ServiceUnavailable)

SLOT_ORDER = ["check_in", "check_out", "guests", "room_type"]


def weekday_near(anchor: date, weekday: int, today: date) -> date:
    """The given weekday within 3 days of anchor (e.g. Friday near Sun 20 Dec -> Fri 18 Dec).
    Never in the past: if that day has gone, use the same weekday a week later."""
    d = anchor + timedelta(days=(weekday - anchor.weekday() + 3) % 7 - 3)
    return d if d >= today else d + timedelta(days=7)
SLOT_LABEL = {"check_in": "check-in date", "check_out": "check-out date", "guests": "number of guests",
              "room_type": "room type"}

log = logging.getLogger("hotel_bot")


def fmt(d: date) -> str:
    return d.strftime("%a %d %b %Y")


def inr(amount: int) -> str:
    return f"₹{amount:,}"


@dataclass
class BookingState:
    check_in: date | None = None
    check_out: date | None = None
    guests: int | None = None
    room_type: str | None = None
    phase: str = "collecting"
    offer: dict | None = None             # the room currently offered
    alternatives: list[dict] = field(default_factory=list)  # numbered options shown when full
    pending: str | None = None            # slot we last asked about
    pending_nights: int | None = None     # "3 nights" said before any check-in date
    ambiguous_value: int | None = None    # number waiting for "guests or nights?"
    last_booking_id: str | None = None

    @property
    def nights(self) -> int | None:
        if self.check_in and self.check_out:
            return (self.check_out - self.check_in).days
        return None

    def details(self) -> dict:
        return {k: getattr(self, k) for k in SLOT_ORDER}

    def as_log(self) -> dict:
        return {**{k: (str(v) if v is not None else None) for k, v in self.details().items()},
                "phase": self.phase, "pending": self.pending}


class DialogueManager:
    def __init__(self, service: HotelService | None = None, parser=None, today: date | None = None,
                 log_file: str | Path | None = None):
        self.service = service or HotelService()
        self.parser = parser or make_parser()
        self._today = today
        self.state = BookingState()
        self.log_file = Path(log_file) if log_file else None

    @property
    def today(self) -> date:
        if self._today:
            return self._today
        env = os.getenv("HOTEL_TODAY")  # fixed "today" for reproducible demos and tests
        return date.fromisoformat(env) if env else date.today()

    # ================================================================ entry point
    def respond(self, text: str) -> str:
        s = self.state
        hint = (s.check_in or s.check_out).month if (s.check_in or s.check_out) else None
        if isinstance(self.parser, LLMParser):
            p = self.parser.parse(text, self.today, hint, state=s.as_log())
        else:
            p = self.parser.parse(text, self.today, hint)
        try:
            reply = self._route(p)
        except ServiceUnavailable:
            reply = ("Sorry, the reservation system isn't responding right now, so **nothing has been booked**. "
                     "Your details are kept - say *retry* (or *yes* again) to try again.")
        self._log(text, p, reply)
        return reply

    def _log(self, text: str, p: ParseResult, reply: str) -> None:
        entry = {"user": text, "intent": p.intent, "backend": p.backend,
                 "slots": {k: str(v) for k, v in p.slots.items()}, "state": self.state.as_log(), "bot": reply}
        log.info(json.dumps(entry, ensure_ascii=False))
        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # ================================================================ routing
    def _route(self, p: ParseResult) -> str:
        s = self.state

        # Answer to "Do you mean 3 guests or 3 nights?"
        if s.pending == "ambiguous_number" and s.ambiguous_value is not None and not p.slots:
            words = p.text.lower()
            if "guest" in words or "people" in words or "person" in words:
                p.slots, p.bare_number, p.intent = {"guests": s.ambiguous_value}, None, "change"
            elif "night" in words:
                p.slots, p.bare_number, p.intent = {"nights": s.ambiguous_value}, None, "change"
            if p.slots:                      # resolved - carry on normally
                s.pending, s.ambiguous_value = None, None

        if p.intent == "reset":
            last = s.last_booking_id
            self.state = BookingState(last_booking_id=last)
            return "No problem - I've cleared that request and nothing was booked. What dates would you like?"
        if p.intent == "lookup":
            return self._lookup(p.booking_id or s.last_booking_id)
        if p.intent == "greet" and not p.has_details():
            return ("Hello! I can book a room at our hotel. Tell me your dates, number of guests and "
                    "room type (Single, Double or Suite) - all in one message if you like.")
        if p.intent == "help":
            return self._help()
        if p.intent == "thanks":
            return "You're welcome! " + (f"Your booking ID is **{s.last_booking_id}**." if s.last_booking_id else "")
        if p.intent == "out_of_scope":
            return ("Sorry, I can only help with booking a room at this hotel (dates, guests, room type) "
                    "and looking up an existing booking. I can't help with that request.")

        # A new request after a finished booking starts a fresh one.
        if s.phase == "booked" and p.intent in ("book", "change") and p.has_details():
            self.state = BookingState(last_booking_id=s.last_booking_id)
            s = self.state

        if p.intent == "confirm":
            if s.phase == "offered":
                return self._book()
            if s.phase == "booked":
                return f"That booking is already confirmed: **{s.last_booking_id}**."
            return "There's nothing to confirm yet. " + self._next_step()
        if p.intent == "deny":
            if s.phase == "offered":
                s.phase, s.offer = "collecting", None
                return ("OK, I haven't booked anything. What would you like to change - "
                        "the dates, number of guests or room type?")
            return "OK. " + self._next_step()
        if p.intent == "choose":
            return self._choose(p)
        if p.intent == "retry":
            return self._next_step()

        if p.intent == "change" and not p.has_details() and p.bare_number is None:
            return ("Sure - what would you like to change? For example *check-in 26 Dec*, "
                    "*check-out to the 30th*, *3 guests* or *a Suite instead*.")

        # book / change / unknown: apply whatever details the message carried
        notes = self._apply(p)
        return self._next_step(notes)

    # ================================================================ updating state
    def _apply(self, p: ParseResult) -> list[str]:
        """Merge the parsed details into the state. Returns notes describing what changed."""
        s = self.state
        before = s.details()
        notes: list[str] = []
        slots = dict(p.slots)

        if p.unknown_room_type:
            notes.append(f"Sorry, we don't have a {p.unknown_room_type} room. We offer Single, Double and Suite.")
            if s.pending == "room_type" or s.room_type is None:
                s.pending = "room_type"

        # A bare number ("3") answers whatever we last asked; "make it 3" with nothing pending is ambiguous.
        if p.bare_number is not None:
            if s.pending == "guests":
                slots["guests"] = p.bare_number
            elif s.pending == "check_out" and s.check_in:
                slots["nights"] = p.bare_number
            else:
                notes.append(f"Do you mean **{p.bare_number} guests** or **{p.bare_number} nights**? "
                             f"Please say which.")
                s.pending = "ambiguous_number"
                s.ambiguous_value = p.bare_number
                return notes

        old_nights = s.nights

        # Work out which date the user meant
        if "date" in slots:
            d = slots.pop("date")
            if s.pending == "check_out" and s.check_in:
                slots["check_out"] = d
            elif s.check_in and s.check_out:
                # "make it Friday instead": move the stay, keep its length.
                # A bare weekday means that day in the week already being discussed, not the next one from today.
                if p.date_is_weekday:
                    d = weekday_near(s.check_in, d.weekday(), self.today)
                slots["check_in"] = d
                if "nights" not in slots:
                    slots["nights"] = old_nights
            elif s.check_in and not s.check_out and d > s.check_in and p.intent != "change":
                slots["check_out"] = d
            else:
                slots["check_in"] = d

        if "check_in" in slots:
            s.check_in = slots["check_in"]
            if "nights" not in slots and "check_out" not in slots and s.check_out and s.check_out <= s.check_in and old_nights:
                # Moved check-in past the old check-out: keep the same number of nights
                s.check_out = s.check_in + timedelta(days=old_nights)
                notes.append(f"I kept your stay at {old_nights} night(s), so check-out is now {fmt(s.check_out)}.")
        if "check_out" in slots:
            s.check_out = slots["check_out"]
        if "nights" in slots and slots["nights"]:
            if s.check_in:
                s.check_out = s.check_in + timedelta(days=slots["nights"])
            else:
                s.pending_nights = slots["nights"]
        elif s.pending_nights and s.check_in and not s.check_out:
            s.check_out = s.check_in + timedelta(days=s.pending_nights)
            s.pending_nights = None
        if "guests" in slots:
            s.guests = slots["guests"]
        if "room_type" in slots:
            s.room_type = slots["room_type"]

        # Report corrections the user made to values they had already given
        after = s.details()
        changed = [k for k in SLOT_ORDER if before[k] is not None and before[k] != after[k]]
        updates = []
        for k in changed:
            old, new = before[k], after[k]
            if isinstance(old, date):
                old, new = fmt(old), fmt(new)
            updates.append(f"Updated {SLOT_LABEL[k]}: {old} → **{new}**.")
        notes[:0] = updates
        if changed and s.phase == "offered":
            notes.append("The previous offer is withdrawn - re-checking availability with the new details.")
        if changed or any(before[k] != after[k] for k in SLOT_ORDER):
            s.phase, s.offer, s.alternatives = "collecting", None, []
        if s.pending == "ambiguous_number" and slots:
            s.pending, s.ambiguous_value = None, None
        return notes

    # ================================================================ validation
    def _validate(self) -> tuple[str | None, str | None]:
        """Check every filled slot against the rules. Returns (slot, problem) or (None, None).
        An invalid value is cleared so it is asked for again."""
        s = self.state
        today = self.today
        if s.check_in and s.check_in < today:
            bad = s.check_in
            s.check_in = None
            if s.check_out and s.check_out <= today:
                s.check_out = None
            return "check_in", f"{fmt(bad)} is in the past - check-in must be today ({fmt(today)}) or later."
        if s.check_out and s.check_out <= today:
            bad = s.check_out
            s.check_out = None
            return "check_out", f"{fmt(bad)} is in the past - check-out must be after today ({fmt(today)})."
        if s.check_in:
            if s.check_in > today + timedelta(days=RULES["booking_window_days"]):
                s.check_in = None
                return "check_in", f"We only take bookings up to {RULES['booking_window_days']} days ahead."
        if s.check_in and s.check_out:
            if s.check_out <= s.check_in:
                bad = s.check_out
                s.check_out = None
                return "check_out", f"Check-out ({fmt(bad)}) must be after check-in ({fmt(s.check_in)})."
            if s.nights > RULES["max_nights"]:
                n = s.nights
                s.check_out = None
                return "check_out", f"That's {n} nights; the maximum stay is {RULES['max_nights']} nights."
        if s.guests is not None and not 1 <= s.guests <= RULES["max_guests_per_room"]:
            n = s.guests
            s.guests = None
            return "guests", (f"{n} guests is more than one room can take (maximum {RULES['max_guests_per_room']}). "
                              "For larger groups please contact the front desk.")
        if s.room_type and s.guests:
            types = self.service.list_room_types()
            cap = types[s.room_type]["capacity"]
            if s.guests > cap:
                fits = [t for t, i in types.items() if i["capacity"] >= s.guests]
                rt = s.room_type
                s.room_type = None
                return "room_type", (f"A {rt} room sleeps up to {cap}, so it can't take {s.guests} guests. "
                                     f"Rooms that fit: {', '.join(fits)}.")
        return None, None

    # ================================================================ next step
    def _next_step(self, notes: list[str] | None = None) -> str:
        s = self.state
        notes = list(notes or [])
        if s.pending == "ambiguous_number":
            v = s.ambiguous_value
            return " ".join(notes) or f"Do you mean **{v} guests** or **{v} nights**? Please say which."

        slot, problem = self._validate()
        if problem:
            notes.append(problem)

        missing = [k for k in SLOT_ORDER if getattr(s, k) is None]
        if missing:
            s.pending = missing[0]
            notes.append(self._question(missing[0]))
            return "\n\n".join(notes)

        s.pending = None
        notes.append(self._check_and_offer())
        return "\n\n".join(notes)

    def _question(self, slot: str) -> str:
        s = self.state
        have = []
        if s.check_in:
            have.append(f"check-in {fmt(s.check_in)}")
        if s.check_out:
            have.append(f"check-out {fmt(s.check_out)}")
        if s.guests:
            have.append(f"{s.guests} guest(s)")
        if s.room_type:
            have.append(f"{s.room_type} room")
        prefix = f"So far: {', '.join(have)}. " if have else ""
        q = {
            "check_in": "What date would you like to check in?",
            "check_out": "What's your check-out date (or how many nights)?",
            "guests": "How many guests will be staying?",
            "room_type": "Which room type would you like - Single (1 guest), Double (2) or Suite (up to 4)?",
        }[slot]
        return prefix + q

    def _check_and_offer(self) -> str:
        """Lookup: ask the mock service for a room. Offer it, or offer alternatives."""
        s = self.state
        free = self.service.search_availability(s.room_type, s.check_in, s.check_out)
        if free:
            room = free[0]
            s.offer = room
            s.phase = "offered"
            total = room["rate"] * s.nights
            return (f"Good news - a **{s.room_type}** room is available.\n\n"
                    f"- Check-in: {fmt(s.check_in)}\n- Check-out: {fmt(s.check_out)} ({s.nights} night(s))\n"
                    f"- Guests: {s.guests}\n- Rate: {inr(room['rate'])}/night, total **{inr(total)}**\n\n"
                    "Shall I book it? (yes / no - or tell me what to change)")

        alt = self.service.find_alternatives(s.room_type, s.check_in, s.check_out, s.guests, today=self.today)
        s.alternatives = ([{"room_type": t, "check_in": s.check_in, "check_out": s.check_out}
                           for t in alt["other_types"]] +
                          [{"room_type": s.room_type, "check_in": ci, "check_out": co} for ci, co in alt["other_dates"]])
        msg = f"Sorry, no {s.room_type} room is free from {fmt(s.check_in)} to {fmt(s.check_out)}."
        if not s.alternatives:
            return msg + " I couldn't find a nearby alternative either. Would you like to try different dates?"
        lines = [f"{i}. {a['room_type']}, {fmt(a['check_in'])} → {fmt(a['check_out'])}"
                 for i, a in enumerate(s.alternatives, 1)]
        return msg + " These are available instead:\n\n" + "\n".join(lines) + \
            "\n\nReply with an option number (e.g. *option 1*) or give me different details."

    def _choose(self, p: ParseResult) -> str:
        s = self.state
        if not s.alternatives:
            if s.phase == "offered" and p.vague_reference:
                return self._book_prompt()
            return "I haven't shown you any options to choose from yet. " + self._next_step()
        if p.option_number is None:
            if len(s.alternatives) == 1:
                choice = s.alternatives[0]
            else:
                return (f"There are {len(s.alternatives)} options - which one do you mean? "
                        f"Please reply with a number from 1 to {len(s.alternatives)}.")
        elif not 1 <= p.option_number <= len(s.alternatives):
            return f"Please pick an option between 1 and {len(s.alternatives)}."
        else:
            choice = s.alternatives[p.option_number - 1]
        s.room_type, s.check_in, s.check_out = choice["room_type"], choice["check_in"], choice["check_out"]
        s.alternatives = []
        return self._next_step()

    def _book_prompt(self) -> str:
        return "Just to confirm - shall I book the room I offered? (yes / no)"

    # ================================================================ write + result
    def _book(self) -> str:
        s = self.state
        try:
            b = self.service.create_booking(s.room_type, s.check_in, s.check_out, s.guests)
            saved = self.service.get_booking(b["booking_id"])  # read back: report what was really stored
        except RoomNoLongerAvailable:
            s.phase, s.offer = "collecting", None
            return "Sorry - that room was taken just now, so **nothing was booked**.\n\n" + self._check_and_offer()
        except ServiceUnavailable:
            raise
        except ServiceError as exc:
            return f"The booking could not be completed ({exc}). **Nothing was booked.**"
        s.phase = "booked"
        s.last_booking_id = saved["booking_id"]
        return ("✅ **Booking confirmed.**\n\n" + self._summary(saved) +
                "\n\nKeep this booking ID. You can ask me to *show booking "
                f"{saved['booking_id']}* at any time.")

    def _summary(self, b: dict) -> str:
        ci, co = date.fromisoformat(b["check_in"]), date.fromisoformat(b["check_out"])
        return (f"- Booking ID: **{b['booking_id']}**\n- Status: {b['status']}\n"
                f"- Room: {b['room_type']} (room {b['room_id']})\n"
                f"- Check-in: {fmt(ci)}\n- Check-out: {fmt(co)} ({b['nights']} night(s))\n"
                f"- Guests: {b['guests']}\n- Total: {inr(b['total_inr'])}")

    def _lookup(self, booking_id: str | None) -> str:
        if not booking_id:
            return "Please give me the booking ID - it looks like HTL-1A2B3C."
        try:
            b = self.service.get_booking(booking_id)
        except BookingNotFound:
            return (f"I couldn't find a booking with ID **{booking_id}**. "
                    "Please check the ID (format HTL- followed by 6 characters).")
        return "Here is that booking:\n\n" + self._summary(b)

    def _help(self) -> str:
        return ("I can:\n- book a Single, Double or Suite room - tell me dates, guests and room type\n"
                "- change any detail before you confirm (e.g. *make it Friday instead*, *3 guests*)\n"
                "- look up a booking (*show booking HTL-XXXXXX*)\n- *start over* at any time")
