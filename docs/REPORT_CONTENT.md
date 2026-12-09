# Report content: Group 171, Hotel Booking Assistant

Draft material for the PDF report, in the order section 5 of the assignment asks for. **Rewrite it in your own words, fill in every `[ ]`, and replace the expected results with the actual output from your lab run.** The assignment penalises text copied without understanding, and the report, code and video have to agree.

---

## 0. Cover
Title: *Hotel Booking Assistant: a task-oriented conversational agent*. Course: Conversational AI (S1-26_AIMLCZG521), Assignment 1 Phase I, Group 171. Members: [name, registration no.] × 4. GitHub: [link] (tag `assignment-1`). Video: [Microsoft Stream link].

## 1. Abstract (≈120 words)
[Write last. Cover the problem, the approach (rule-based NLU with an optional LLM, a state-tracking dialogue manager, a mock reservation service), the key results (26/26 tests, 10/10 scenarios, slot accuracy and latency from `benchmark.py`) and the main limitation.]

## 2. Problem definition
- **Domain and problem:** Hotel reservations. Booking forms make travellers fill in fixed fields in a fixed order and start over when a plan changes. Travellers usually describe their stay in one sentence ("double room for two, 20th to 22nd") and change their mind partway through ("actually make it Friday").
- **Target users:** Leisure and business travellers booking a single room at one (fictional) hotel.
- **Why conversational:** One message can carry several details. Missing details are asked for only when needed. Corrections are applied in place without re-entering everything. The assistant explains why something isn't possible (full, too many guests, past date) and offers alternatives.
- **In scope:** New booking of one room (Single, Double or Suite); dates, guests and room type; changes before confirmation; availability by date; alternatives when full; confirmation; booking ID; looking up a booking by ID.
- **Out of scope (Phase I):** Payment, modifying or cancelling a confirmed booking, multiple rooms, loyalty programmes, real hotels, anything not about this hotel (flights, weather and so on).
- **Measurable success criteria:**

| ID | Criterion | Target | How it is measured |
|---|---|---|---|
| SC1 | Task success on the 10 scripted scenarios | 100% | `scripts/run_scenarios.py` |
| SC2 | Slot-extraction accuracy on the labelled set | ≥ 90% | `scripts/benchmark.py` |
| SC3 | False bookings (booking written without "yes", or claimed during a failure) | 0 | tests `test_confirm_before_write`, `test_no_booking_claimed_during_outage` |
| SC4 | Invalid values accepted (past dates, over capacity and so on) | 0 | negative tests E1, E2 and the validation tests |
| SC5 | Median response latency (rules back end) | < 100 ms | `scripts/benchmark.py` |
| SC6 | Average turns to complete a booking | ≤ 5 | `scripts/benchmark.py` |

**Functional requirements:** FR1 extract several slots from one message · FR2 track state across turns · FR3 ask targeted questions for missing or invalid slots · FR4 validate against hotel rules and mock data · FR5 apply corrections and re-check dependent values · FR6 look up availability (read) · FR7 create a booking only after confirmation (write) · FR8 handle full rooms, no matching record, ambiguous references, service errors and out-of-scope requests · FR9 end with a booking ID and a reviewable summary.

## 3. Use cases (D1)

| ID | Goal | User input and prior context | Expected system action | Expected response | Success condition |
|---|---|---|---|---|---|
| UC1 | Book in one message | "Book a double room for 2 guests from 20th Dec to 22nd Dec", then "yes". No prior context | NLU fills all 4 slots → `search_availability` → offer → `create_booking` → `get_booking` | Offer with total ₹8,000, then booking ID and summary | Booking stored; ID returned in 2 turns |
| UC2 | Multi-turn slot filling | "I need a room" → "next friday" → "3 nights" → "1" → "single" → "yes" | Dialogue manager asks for each missing slot in order; bare "1" resolved as guests because that was the pending question | One targeted question per missing slot | Booked; each slot asked once |
| UC3 | **Change of date after a room is offered** | Offer exists for 20–22 Dec; user: "Actually make it Friday instead" | Correction moves check-in to Fri 11 Dec and keeps the 2-night stay; offer withdrawn; availability re-checked | "Updated check-in… previous offer withdrawn…" plus a new offer | New dates booked; old offer never booked |
| UC4 | Room full, choose an alternative | "Suite for 3 guests from 24 Dec to 26 Dec" (both suites booked in the seed data) → "option 2" → "yes" | `search_availability` empty → `find_alternatives` (other types that fit, nearby dates) | "No Suite room is free…" plus a numbered list | No false booking; chosen alternative booked |
| UC5 | Correction breaks a dependency, then lookup | Offer for a Double, 2 guests; user: "make it 3 guests" → "suite" → "yes" → "show my booking" | Guest change re-validates room capacity → room type cleared and asked again → booking → `get_booking` | "A Double sleeps up to 2… Rooms that fit: Suite" | Suite booked for 3; lookup matches the stored booking |

## 4. Architecture and design (D2)
**Diagram:** `docs/architecture.png`. Label it *Figure 1: Architecture and data flow*.

**User-to-response pipeline:**
1. The UI (Streamlit or CLI) passes the text to `DialogueManager.respond()`.
2. The NLU turns it into a `ParseResult` (intent and slots).
3. The dialogue manager merges the slots into `BookingState` and records any corrections.
4. It validates the values against `RULES` and room capacity, clearing any invalid value and asking again.
5. The policy decides what happens next: ask for the next missing slot, look up availability and offer a room, show alternatives, wait for yes/no, or write.
6. The service is called (lookup or write).
7. A reply is built from templates.
8. The turn is logged to `logs/*.jsonl`.

**Dialogue state design:**
- `BookingState` holds `check_in`, `check_out`, `guests`, `room_type`.
- `phase` is one of collecting → offered → booked.
- `pending` is the slot last asked about. It lets a bare answer like "3" be resolved.
- `offer` holds the room currently offered.
- `alternatives` holds the numbered options, so "option 2" can be resolved.
- `ambiguous_value` handles "make it 3" when it's unclear whether 3 means guests or nights.

Rules:
- Any change in the `offered` phase withdraws the offer.
- Nothing is written outside the `confirm` intent.
- The service re-checks availability at write time.

**Module interfaces:**

| Module (owner) | Public interface | Input → output |
|---|---|---|
| `nlu.py` (M1) | `RuleParser.parse(text, today, month_hint)`, `LLMParser.parse(..., state)`, `make_parser()` | str → `ParseResult(intent, slots, date_target, bare_number, unknown_room_type, booking_id, option_number, vague_reference)` |
| `dialogue_manager.py` (M2) | `DialogueManager(service, parser, today).respond(text)`, `.state` | str → reply str (Markdown) |
| `services.py` (M3) | `list_room_types()`, `search_availability(type, ci, co)`, `find_alternatives(...)`, `get_booking(id)`, `create_booking(type, ci, co, guests)` | dates/IDs → dicts; raises `ServiceUnavailable`, `RoomNoLongerAvailable`, `BookingNotFound` |
| `app.py`, `cli.py`, `tests/` (M4) | `streamlit run app.py`, `python -m hotel_bot.cli`, `pytest` | user I/O, state sidebar, outage toggle |

**Technology decisions:**

| Decision | Choice | Alternatives considered | Reason |
|---|---|---|---|
| NLU | Rules + custom date resolver (default) | spaCy NER, `dateparser`, LLM only | Small closed domain; deterministic and testable; no GPU or key needed; understands Indian day-first dates |
| Optional NLU | LLM through an OpenAI-compatible API (vLLM, Qwen2.5-7B-Instruct on the RTX PRO 4500, temperature 0) | Hosted API | Handles freer wording; runs on the lab GPU; JSON output re-validated by code; falls back to rules |
| Dialogue management | Hand-written frame-based state machine | Rasa, LangChain agent | Full control over confirm-before-write and dependency re-checks; easy to explain and test |
| Response generation | Templates | LLM generation | Can never state a value the system doesn't have (no hallucinated bookings) |
| Back end | JSON files behind a service class with typed errors | SQLite | Enough for mock data; atomic write through temp file and replace |
| UI | Streamlit, plus a CLI for the lab terminal | Gradio, Flask | Fast chat UI with a live state sidebar |
| Testing | pytest + scripted scenarios | Manual only | Reproducible evidence for D3/D4 |

## 5. Implementation summary (D3)
[One paragraph per module, written by its owner. Include a short code excerpt and a screenshot. Startup commands are in the README.]

Points worth explaining:
- The date resolver handles day/month with no year (picks the next occurrence), weekdays ("next Friday"), "the 26th" (uses the month already being discussed), and ranges like "Friday to Sunday".
- `_apply` keeps the length of stay when a single new date arrives ("make it Friday instead").
- Availability is checked by overlap, `a_in < b_out and b_in < a_out`, so the check-out day is free for the next guest.
- `create_booking` re-checks availability and then the booking is read back with `get_booking`, so the confirmation shows what was actually stored.

## 6. Conversation transcripts
Paste `transcripts/UC1.md` to `UC5.md`, generated by `python scripts/run_scenarios.py`. Also add screenshots of the same conversations run live in the lab CLI and in Streamlit.

## 7. Testing (D4)
Automated: `pytest -v` → expected **26 passed**. Scenario suite: `python scripts/run_scenarios.py` → expected **10/10 PASS**. [Replace with your actual output and a screenshot.]

| # | Test | Type | Expected | Actual |
|---|---|---|---|---|
| T1 | UC1 single-message booking | scenario | booking ID in 2 turns | [PASS + screenshot] |
| T2 | UC2 multi-turn slot filling | scenario | each slot asked once, booked | [ ] |
| T3 | UC3 date change after offer | scenario | offer withdrawn, new dates, 2 nights kept, booked | [ ] |
| T4 | UC4 room full → alternatives | scenario | no false booking, option booked | [ ] |
| T5 | UC5 guest change → capacity re-check | scenario | Double rejected for 3, Suite booked | [ ] |
| T6 | E1 past date / check-out before check-in | **negative** | rejected with reason, asked again | [ ] |
| T7 | E2 out of scope / penthouse | **negative** | polite refusal, no invented room | [ ] |
| T8 | E3 service outage at confirmation | **negative** | "nothing has been booked", retry works | [ ] |
| T9 | E4 unknown booking ID | **negative** | "couldn't find a booking" | [ ] |
| T10 | E5 "make it 3" / "yes" with nothing offered | **edge** | asks guests or nights; nothing to confirm | [ ] |
| T11–T36 | 26 pytest unit tests (NLU 9, services 7, dialogue 10) | unit | all pass | [26 passed] |

**Evaluation metrics** (`python scripts/benchmark.py`; record the values from your lab run):
- Slot accuracy on 20 labelled messages: [__]%
- Task success: [__]%
- Average turns to booking: [__]
- Latency: median [__] ms, p95 [__] ms
- If you run the LLM back end, add a second column with its numbers, the model ID, the vLLM version, `--max-model-len`, precision (bf16) and GPU.

## 8. Limitations (be honest; markers reward this)
- The rule-based NLU covers the phrasings in the tests. Unusual wording ("the weekend after next", "3rd to 5th" with no month in a new conversation, spelling mistakes) may be missed, and the assistant then asks again rather than guessing.
- The labelled NLU set was written by the developers, so 100% accuracy on it is optimistic. [Each member could add 5 phrasings of their own, written without looking at the code, and report that accuracy separately.]
- One room per booking; no modification or cancellation after confirmation; no payment.
- JSON storage isn't safe for many simultaneous users (single-process demo).
- Each Streamlit session has its own state; state is lost if the page reloads.
- The LLM back end is optional and was [tested / not tested] on the lab GPU. Its output is always re-validated.

## 9. Phase II extensions (plan only)
Modify and cancel confirmed bookings; group and multi-room bookings; LLM response generation with guardrails; an evaluation harness with user simulation; prompt-injection and PII safeguards; AgentOps logging and dashboards; persistent sessions (SQLite or Redis).

## 10. Individual contribution matrix (D5)

| Member | Reg. No. | Technical contribution | Video timestamp | Demonstrated component | Repository evidence |
|---|---|---|---|---|---|
| M1 [name] | [ ] | NLU: `hotel_bot/nlu.py` (`RuleParser`, `find_dates`, `LLMParser`), `tests/test_nlu.py` | [mm:ss–mm:ss] | UC1, UC2, `pytest tests/test_nlu.py` | [commit link] |
| M2 [name] | [ ] | Dialogue manager: `hotel_bot/dialogue_manager.py` (`_apply`, `_validate`, `_next_step`, `_book`), `tests/test_dialogue.py` | [ ] | UC3, UC5, E5 | [ ] |
| M3 [name] | [ ] | Mock services and data: `hotel_bot/services.py`, `data/*.json`, `tests/test_services.py`, `scripts/reset_data.py` | [ ] | UC4, E3 outage, E4 | [ ] |
| M4 [name] | [ ] | Interface, evaluation and docs: `app.py`, `hotel_bot/cli.py`, `scripts/run_scenarios.py`, `scripts/benchmark.py`, README, `docs/architecture.*` | [ ] | startup, E1, E2, full test run | [ ] |

Each member's "challenge and resolution" (one each; use your own words):
- **M1:** A date with no year or month ("the 26th") is ambiguous. Resolved by picking the next future occurrence and using the month already being discussed as a hint.
- **M2:** "Make it Friday instead" names one date while two are stored. Resolved by moving check-in, keeping the number of nights, and withdrawing and re-checking the offer.
- **M3:** Off-by-one availability: is the check-out day free? Resolved with the half-open overlap test and a unit test for it.
- **M4:** Reproducible transcripts despite random IDs and the real date. Resolved with a fixed `today`, a fresh copy of the seed data per scenario, and success conditions checked in code.

## 11. Disclosure of AI assistance
[Required. For example: "We used Claude (Anthropic) to help restructure the initial prototype into modules, draft tests and draft this report outline. Each member reviewed, ran and modified their own module and can explain it. All results reported were produced by running the code in BITS Prayogshala."]

## 12. References
[Course material; Streamlit documentation; vLLM documentation (if used); Qwen2.5 model card (if used); Python `datetime` docs.]
