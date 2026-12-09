"""Run the five use-case scenarios and the edge cases end to end, check each
one's success condition, and save the transcripts to transcripts/.

Run:  python scripts/run_scenarios.py
Every run uses a fresh copy of the seed data and a fixed "today" (2026-12-08),
so the output is the same on any machine.
"""

import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hotel_bot.dialogue_manager import DialogueManager  # noqa: E402
from hotel_bot.nlu import RuleParser  # noqa: E402
from hotel_bot.services import HotelService  # noqa: E402

TODAY = date(2026, 12, 8)

SCENARIOS = [
    {
        "id": "UC1", "title": "Single-message booking with all details",
        "turns": ["Book a double room for 2 guests from 20th Dec to 22nd Dec", "yes"],
        "check": lambda dm, out: dm.state.phase == "booked" and "HTL-" in out[-1],
        "success": "Booking written to bookings.json and a booking ID returned",
    },
    {
        "id": "UC2", "title": "Multi-turn: assistant asks for each missing detail",
        "turns": ["Hi, I need a room", "next friday", "3 nights", "1", "single", "yes"],
        "check": lambda dm, out: dm.state.phase == "booked" and "check in?" in out[0]
        and "check-out date" in out[1] and "How many guests" in out[2] and "Which room type" in out[3],
        "success": "Each missing slot asked once; booking confirmed with ID",
    },
    {
        "id": "UC3", "title": "Change of dates after a room is offered",
        "turns": ["Double room for 2 from 2026-12-20 to 2026-12-22", "Actually make it Friday instead", "yes"],
        "check": lambda dm, out: "withdrawn" in out[1] and dm.state.phase == "booked"
        and "Fri 11 Dec 2026" in out[2] and "Sun 13 Dec 2026" in out[2],
        "success": "Offer withdrawn, availability re-checked for new dates, 2-night stay kept, booked",
    },
    {
        "id": "UC4", "title": "Requested room full - alternatives offered",
        "turns": ["Suite for 3 guests from 24 Dec to 26 Dec", "option 2", "yes"],
        "check": lambda dm, out: "no Suite room is free" in out[0] and dm.state.phase == "booked",
        "success": "No false booking; numbered alternatives from the mock inventory; chosen one booked",
    },
    {
        "id": "UC5", "title": "Correction that breaks a dependent value, then look-up",
        "turns": ["double room, 2 guests, 15 Dec for 2 nights", "make it 3 guests", "suite", "yes",
                  "show my booking"],
        "check": lambda dm, out: "can't take 3 guests" in out[1] and dm.state.phase == "booked"
        and "Suite" in out[4],
        "success": "Guest change re-validates room capacity, asks for a fitting room, books, booking retrieved",
    },
    # ------------------------------------------------ negative / edge cases
    {
        "id": "E1", "title": "Invalid dates (past date, check-out before check-in)",
        "turns": ["single room for 1 guest from 2026-12-01 to 2026-12-03", "15 dec", "check out 14 dec", "16 dec"],
        "check": lambda dm, out: "in the past" in out[0] and "must be after check-in" in out[2]
        and dm.state.phase == "offered",
        "success": "Invalid values rejected with a reason and asked for again; nothing booked",
    },
    {
        "id": "E2", "title": "Out-of-scope request and unknown room type",
        "turns": ["What's the weather in Goa?", "Book a penthouse for 2 from 20 Dec to 21 Dec"],
        "check": lambda dm, out: "only help with booking" in out[0] and "don't have a Penthouse" in out[1],
        "success": "Polite refusal; no invented room type",
    },
    {
        "id": "E3", "title": "Mock service outage at confirmation",
        "turns": ["single room 1 guest 20 dec to 21 dec", "@outage on", "yes", "@outage off", "yes"],
        "check": lambda dm, out: "nothing has been booked" in out[1] and dm.state.phase == "booked",
        "success": "Assistant does not claim a booking during the outage; succeeds after retry",
    },
    {
        "id": "E4", "title": "Look-up with no matching record",
        "turns": ["show booking HTL-ZZZ999"],
        "check": lambda dm, out: "couldn't find a booking" in out[0],
        "success": "Reports 'not found' instead of inventing a booking",
    },
    {
        "id": "E5", "title": "Ambiguous reference and confirm with nothing offered",
        "turns": ["yes", "make it 3", "nights"],
        "check": lambda dm, out: "nothing to confirm" in out[0] and "guests** or" in out[1],
        "success": "Asks for clarification instead of guessing",
    },
]


def run(scn: dict, data_dir: Path) -> tuple[bool, str]:
    service = HotelService(data_dir)
    dm = DialogueManager(service, RuleParser(), today=TODAY)
    outputs, lines = [], [f"## {scn['id']} - {scn['title']}\n", f"*Success condition:* {scn['success']}\n"]
    for turn in scn["turns"]:
        if turn.startswith("@outage"):
            service.outage = turn.endswith("on")
            lines.append(f"> *[test harness: mock service outage switched {'ON' if service.outage else 'OFF'}]*\n")
            continue
        reply = dm.respond(turn)
        outputs.append(reply)
        lines.append(f"**User:** {turn}\n")
        lines.append("**Assistant:** " + reply.replace("\n", "  \n") + "\n")
    try:
        ok = bool(scn["check"](dm, outputs))
    except Exception:
        ok = False
    lines.append(f"**Result:** {'PASS' if ok else 'FAIL'}  (final phase: `{dm.state.phase}`)\n")
    return ok, "\n".join(lines)


def main() -> int:
    out_dir = ROOT / "transcripts"
    out_dir.mkdir(exist_ok=True)
    all_md, failures = [f"# Conversation transcripts - Group 171 (today fixed at {TODAY})\n"], 0
    for scn in SCENARIOS:
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(ROOT / "data" / "rooms.json", tmp)
            shutil.copy(ROOT / "data" / "bookings_seed.json", Path(tmp) / "bookings.json")
            ok, md = run(scn, Path(tmp))
        failures += not ok
        (out_dir / f"{scn['id']}.md").write_text(md, encoding="utf-8")
        all_md.append(md)
        print(f"{scn['id']:4} {'PASS' if ok else 'FAIL'}  {scn['title']}")
    (out_dir / "ALL_TRANSCRIPTS.md").write_text("\n---\n\n".join(all_md), encoding="utf-8")
    print(f"\n{len(SCENARIOS) - failures}/{len(SCENARIOS)} scenarios passed. Transcripts saved in transcripts/")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
