# Hotel Booking Assistant — Group 171

Conversational AI (S1-26_AIMLCZG521) · Assignment 1 (Phase I) · Travel & Hospitality

A task-oriented assistant that helps a traveller book a hotel room. It collects dates, number of guests and room type, checks a mock room inventory by date, handles a change of dates after a room has been offered, and books only after the user confirms. It then returns a booking ID. All data is synthetic. The "hotel" is two JSON files behind a mock service.

## Quick start

```bash
git clone <repo-url> && cd <repo-folder>
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python scripts/reset_data.py      # restore the seed bookings
streamlit run app.py              # web chat UI  -> http://localhost:8501
python -m hotel_bot.cli           # or: terminal chat
pytest -v                         # 26 automated tests
python scripts/run_scenarios.py   # 5 use cases + 5 edge cases -> transcripts/
```

Tested with Python 3.10–3.13. Neither the core assistant nor the tests need a GPU, an API key or internet access.

## Try these messages

| What to type | What it shows |
|---|---|
| `Book a double room for 2 guests from 20th Dec to 22nd Dec` | several details taken from one message |
| `Actually make it Friday instead` | date change after an offer: offer withdrawn, stay length kept, availability re-checked |
| `make it 3 guests` | correction that breaks a dependency (a Double can't take 3) |
| `Suite for 3 guests from 24 Dec to 26 Dec` | room full, so numbered alternatives are offered (`option 2`) |
| `yes` | the only thing that triggers the write |
| `show my booking` / `show booking HTL-ZZZ999` | lookup / no matching record |
| `What's the weather in Goa?` | out-of-scope request |

In the Streamlit sidebar you can watch the dialogue state live and switch on **Simulate service outage**. In the terminal, `/outage on` does the same.

## Project structure

```
app.py                       Streamlit chat UI                        (Member 4)
hotel_bot/cli.py             terminal chat for the lab                (Member 4)
hotel_bot/nlu.py             intent + slot extraction, date resolver,
                             optional LLM parser                      (Member 1)
hotel_bot/dialogue_manager.py  state, validation, corrections,
                             confirm-before-write, responses          (Member 2)
hotel_bot/services.py        mock reservation API (lookup + write)    (Member 3)
data/rooms.json              8 synthetic rooms (Single/Double/Suite)
data/bookings_seed.json      5 seed bookings (Christmas suites and New Year doubles are full)
tests/                       pytest suite (NLU, services, dialogue)
scripts/run_scenarios.py     runs the use cases, checks success conditions, writes transcripts
scripts/reset_data.py        resets bookings.json to the seed
scripts/lab_env_report.sh    prints environment details for the report
docs/architecture.png        architecture diagram (source: docs/architecture.dot)
```

## Configuration (all optional; see `.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `NLU_BACKEND` | `rules` | `llm` uses an OpenAI-compatible model server for extraction, falling back to the rules on error |
| `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` | `http://localhost:8000/v1`, `Qwen/Qwen2.5-7B-Instruct`, `EMPTY` | the model server used when `NLU_BACKEND=llm` |
| `HOTEL_TODAY` | real date | fixes "today" so demos are reproducible |
| `HOTEL_MOCK_OUTAGE` | `0` | `1` makes the mock service fail |

### Optional: LLM extraction on the lab GPU

```bash
pip install vllm
vllm serve Qwen/Qwen2.5-7B-Instruct --max-model-len 4096 --gpu-memory-utilization 0.85 &
export NLU_BACKEND=llm
python -m hotel_bot.cli
```

The LLM only extracts details into JSON. Validation, availability and booking stay in deterministic code, so the model cannot invent a room or claim a booking.

## Hotel rules (sample policy)

- Check-in must be today or later, and at most 365 days ahead.
- Check-out must be after check-in. The maximum stay is 14 nights.
- Room capacity: Single 1 guest, Double 2, Suite 4. The maximum is 4 guests per booking.
- The check-out day is free for the next guest.
- Nothing is written until the user says yes. Availability is re-checked at write time.

## Phase II (planned, not implemented)

Modifying or cancelling existing bookings, multi-room group bookings, an LLM-based response generator with guardrails, evaluation dashboards, security hardening and AgentOps.
