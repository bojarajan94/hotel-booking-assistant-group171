"""Evaluation metrics for the report (run in the lab and screenshot the output).

  1. Slot-extraction accuracy of the NLU on 20 hand-labelled messages
  2. Task success rate and turns-to-booking over the scenario suite
  3. Response latency per turn (median / p95 over 5 repeated runs)

Run:  python scripts/benchmark.py            (rules back end)
      NLU_BACKEND=llm python scripts/benchmark.py   (LLM back end, needs a model server)
"""

import os
import shutil
import statistics
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from hotel_bot.dialogue_manager import DialogueManager  # noqa: E402
from hotel_bot.nlu import make_parser  # noqa: E402
from hotel_bot.services import HotelService  # noqa: E402
from run_scenarios import SCENARIOS, TODAY  # noqa: E402

D = date
LABELLED = [  # (message, expected slots)  - "date" = a date whose role the user did not say
    ("Book a double room for 2 guests from 20th Dec to 22nd Dec", {"room_type": "Double", "guests": 2, "check_in": D(2026, 12, 20), "check_out": D(2026, 12, 22)}),
    ("single room for 1 guest 2026-12-15 to 2026-12-18", {"room_type": "Single", "guests": 1, "check_in": D(2026, 12, 15), "check_out": D(2026, 12, 18)}),
    ("I need a suite for 3 people next friday for 2 nights", {"room_type": "Suite", "guests": 3, "date": D(2026, 12, 11), "nights": 2}),
    ("me and my wife, Dec 20 to Dec 23", {"guests": 2, "check_in": D(2026, 12, 20), "check_out": D(2026, 12, 23)}),
    ("2 adults double 20/12 - 23/12", {"guests": 2, "room_type": "Double", "check_in": D(2026, 12, 20), "check_out": D(2026, 12, 23)}),
    ("change check-out to 28 Dec", {"check_out": D(2026, 12, 28)}),
    ("make it Friday instead", {"date": D(2026, 12, 11)}),
    ("actually the 26th", {"date": D(2026, 12, 26)}),
    ("just me, single room, tomorrow for one night", {"guests": 1, "room_type": "Single", "date": D(2026, 12, 9), "nights": 1}),
    ("family room for four from 2 jan to 5 jan", {"room_type": "Suite", "guests": 4, "check_in": D(2027, 1, 2), "check_out": D(2027, 1, 5)}),
    ("twin room for two travellers 10 jan 2027 to 12 jan 2027", {"room_type": "Double", "guests": 2, "check_in": D(2027, 1, 10), "check_out": D(2027, 1, 12)}),
    ("from friday to sunday single", {"room_type": "Single", "check_in": D(2026, 12, 11), "check_out": D(2026, 12, 13)}),
    ("3 guests", {"guests": 3}),
    ("suite", {"room_type": "Suite"}),
    ("check in on 18 dec", {"check_in": D(2026, 12, 18)}),
    ("a week from 1st january", {"nights": 7, "date": D(2027, 1, 1)}),
    ("room for one tomorrow", {"guests": 1, "date": D(2026, 12, 9)}),
    ("double for 2 nights from the 21st", {"room_type": "Double", "nights": 2, "check_in": D(2026, 12, 21)}),
    ("we are 4 people, suite please, 27 dec to 29 dec", {"guests": 4, "room_type": "Suite", "check_in": D(2026, 12, 27), "check_out": D(2026, 12, 29)}),
    ("leaving on 30 dec", {"check_out": D(2026, 12, 30)}),
]


def nlu_accuracy(parser) -> tuple[float, float, list]:
    correct_slots = total_slots = exact = 0
    misses = []
    for text, expected in LABELLED:
        kwargs = {"state": {}} if parser.name == "llm" else {}
        got = parser.parse(text, TODAY, 12, **kwargs).slots
        ok = 0
        for k, v in expected.items():
            # a date with an explicit role also counts for the unlabelled "date" slot
            g = got.get(k) if k != "date" else (got.get("date") or got.get("check_in"))
            ok += g == v
        correct_slots += ok
        total_slots += len(expected)
        exact += ok == len(expected) and set(got) <= set(expected) | {"date", "check_in", "check_out"}
        if ok != len(expected):
            misses.append((text, expected, got))
    return correct_slots / total_slots, exact / len(LABELLED), misses


def scenario_metrics(parser, repeats: int = 5):
    latencies, successes, turns_to_book = [], 0, []
    for _ in range(repeats):
        for scn in SCENARIOS:
            with tempfile.TemporaryDirectory() as tmp:
                shutil.copy(ROOT / "data" / "rooms.json", tmp)
                shutil.copy(ROOT / "data" / "bookings_seed.json", Path(tmp) / "bookings.json")
                svc = HotelService(tmp)
                dm = DialogueManager(svc, parser, today=TODAY)
                outs, n = [], 0
                for turn in scn["turns"]:
                    if turn.startswith("@outage"):
                        svc.outage = turn.endswith("on")
                        continue
                    t0 = time.perf_counter()
                    outs.append(dm.respond(turn))
                    latencies.append((time.perf_counter() - t0) * 1000)
                    n += 1
                if scn["check"](dm, outs):
                    successes += 1
                if dm.state.phase == "booked":
                    turns_to_book.append(n)
    lat = sorted(latencies)
    return {
        "task_success": successes / (len(SCENARIOS) * repeats),
        "median_ms": statistics.median(lat),
        "p95_ms": lat[int(0.95 * (len(lat) - 1))],
        "avg_turns_to_booking": statistics.mean(turns_to_book) if turns_to_book else None,
        "turns_measured": len(lat),
    }


def main():
    parser = make_parser()
    print(f"NLU back end: {parser.name}   (NLU_BACKEND={os.getenv('NLU_BACKEND', 'rules')})  today fixed at {TODAY}")
    slot_acc, exact, misses = nlu_accuracy(parser)
    print(f"\n1) NLU on {len(LABELLED)} labelled messages")
    print(f"   slot accuracy        : {slot_acc:.1%}")
    print(f"   exact-match messages : {exact:.1%}")
    for text, exp, got in misses:
        print(f"   MISS  {text!r}\n         expected {exp}\n         got      {got}")
    m = scenario_metrics(parser)
    print(f"\n2) Scenarios ({len(SCENARIOS)} scenarios x 5 runs)")
    print(f"   task success rate    : {m['task_success']:.1%}")
    print(f"   avg turns to booking : {m['avg_turns_to_booking']:.1f}")
    print(f"\n3) Latency over {m['turns_measured']} turns")
    print(f"   median {m['median_ms']:.2f} ms   p95 {m['p95_ms']:.2f} ms")


if __name__ == "__main__":
    main()
