# Group 171: steps to finish and submit Assignment 1

Do these in order. Tick each box as you go. The 📸 marks are screenshots for the report. Save every screenshot with its number, e.g. `S05_pytest.png`.

---

## Step 0: Pick who owns which module (10 min, whole team)

| Member | Owns | Files they commit |
|---|---|---|
| M1 | NLU | `hotel_bot/nlu.py`, `tests/test_nlu.py` |
| M2 | Dialogue manager | `hotel_bot/dialogue_manager.py`, `tests/test_dialogue.py` |
| M3 | Mock services + data | `hotel_bot/services.py`, `data/` (all 3 JSON files), `tests/test_services.py`, `tests/conftest.py`, `scripts/reset_data.py` |
| M4 | Interface, evaluation, docs | `app.py`, `hotel_bot/cli.py`, `hotel_bot/__init__.py`, `scripts/run_scenarios.py`, `scripts/benchmark.py`, `scripts/lab_env_report.sh`, `README.md`, `requirements.txt`, `.gitignore`, `.env.example`, `docs/` |

The teammate who wrote the first version (git author "BOJ") keeps that first commit in the history. Whoever you choose as M1–M4, **each person must read, run and be able to explain their own files.** The viva can ask you to change something live.

- [ ] Each member reads their file(s) and runs their own tests: `pytest tests/test_<module>.py -v`
- [ ] Each member makes at least one small change of their own that they can talk about, for example new phrasings and tests (M1), a new rule (M2), an extra seed booking (M3), or a UI improvement (M4). Re-run `pytest` afterwards.

## Step 1: Put the repo on GitHub with four authors (repo owner, then everyone)

The current repo's remote still points to the placeholder `YOUR_USERNAME`, so it has never been pushed.

**Repo owner (one person):**
1. On github.com, create a **private** repo named `hotel-booking-assistant-group171`. Don't add a README.
2. Settings → Collaborators: add the other three members **and the faculty account(s)**.
3. In PowerShell, in your project folder (with the new files copied in, see Step 1a):
   ```powershell
   git remote set-url origin https://github.com/<owner>/hotel-booking-assistant-group171.git
   git tag -d assignment-1          # old tag points at the unfinished version
   git push -u origin main          # use "master" if that is your branch name (check with: git branch)
   ```

**Step 1a: copy the new files in.** Unzip `Group171_project.zip`. Copy its contents into your `Hotel_Booking_Assistant_Group171` folder and say yes to replacing files. Then delete the old `chatbot.py`, `tools.py`, `inventory.json`, `bookings.json` (the new data is in `data/`).

**Then each member commits their own files from their own laptop and GitHub account.** Do it in this order so the code works after the final push:
```powershell
git clone https://github.com/<owner>/hotel-booking-assistant-group171.git
cd hotel-booking-assistant-group171
git config user.name "Your Name"; git config user.email "your-github-email"
# copy ONLY your files from the zip into the same paths, then:
git add <your files>
git commit -m "M3: mock reservation service, seed data and service tests"
git pull --rebase; git push
```
Suggested order: M3 → M1 → M2 → M4. The repo owner then deletes the old files: `git rm chatbot.py tools.py inventory.json bookings.json` and commits.

- [ ] GitHub's Insights → Contributors page shows **four** people
- [ ] 📸 **S12**: GitHub commit history showing all four authors

## Step 2: Run it in BITS Prayogshala (≈20–30 min of GPU time)

The core assistant doesn't need the GPU. Do everything else on your laptop first and use the lab only for this run and the screenshots. **Close the session as soon as you're done**, because time costs budget.

Before launching:
- [ ] Repo is pushed (Step 1), so you can clone it in the lab.
- [ ] Browser: turn off tab sleeping for the lab site (the warning in the lab page), keep the laptop awake and plugged in.

1. Open the lab page → select **NVIDIA RTX PRO 4500 Blackwell** → **Launch GPU Lab**.
   📸 **S01**: the lab page showing course, GPU and budget.
2. Open a terminal (in JupyterLab: File → New → Terminal).
3. Run:
   ```bash
   nvidia-smi
   git clone https://github.com/<owner>/hotel-booking-assistant-group171.git
   cd hotel-booking-assistant-group171
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   mkdir -p logs && bash scripts/lab_env_report.sh | tee logs/lab_env.txt
   ```
   For a private repo, git asks for a username and password. The password must be a GitHub **personal access token** (GitHub → Settings → Developer settings → Personal access tokens → fine-grained, read access to this repo). Delete it afterwards.
   📸 **S02**: `nvidia-smi` plus the environment report (Python version, GPU, commit).
4. Tests:
   ```bash
   pytest -v
   ```
   📸 **S03**: `26 passed`
5. Scenarios and transcripts:
   ```bash
   python scripts/run_scenarios.py
   ```
   📸 **S04**: `10/10 scenarios passed`
6. Metrics:
   ```bash
   python scripts/benchmark.py
   ```
   📸 **S05**: slot accuracy, task success, latency. Copy the numbers into the report.
7. Live chat in the terminal. Each member can do their own use case here:
   ```bash
   python scripts/reset_data.py
   python -m hotel_bot.cli
   ```
   Type, for example:
   ```
   Book a double room for 2 guests from 20th Dec to 22nd Dec
   Actually make it Friday instead
   /outage on
   yes
   /outage off
   yes
   show my booking
   What's the weather in Goa?
   /quit
   ```
   📸 **S06**: the date change after the offer · 📸 **S07**: outage, then retry and booking ID · 📸 **S08**: lookup and the out-of-scope reply
8. (Optional) Streamlit in the lab: `streamlit run app.py --server.port 8501 --server.headless true`. If the lab has a proxy, try opening `<your-lab-url>/proxy/8501/`. If it doesn't open, skip it and show Streamlit from your laptop instead (Step 3).
9. **(Optional, uses more budget) LLM back end on the GPU.** Only do this if you have budget left and want an LLM comparison in the report. It downloads about 15 GB and takes about 15–25 min:
   ```bash
   pip install vllm
   vllm serve Qwen/Qwen2.5-7B-Instruct --max-model-len 4096 --gpu-memory-utilization 0.85 > logs/vllm.log 2>&1 &
   # wait until: curl -s localhost:8000/v1/models  returns JSON
   NLU_BACKEND=llm python scripts/benchmark.py
   NLU_BACKEND=llm python -m hotel_bot.cli
   ```
   📸 **S09**: the vLLM server running plus the LLM benchmark output. Record the vLLM version, model ID and precision in the report. If it fails, the app keeps working on rules, and you can say so in Limitations.
10. Download the files you need (right-click → Download in the file browser): `transcripts/ALL_TRANSCRIPTS.md`, `logs/lab_env.txt`.
11. **Stop the GPU session.**

## Step 3: Laptop run with Streamlit (for the report and video)

```powershell
cd "C:\Users\Sudharsan\OneDrive - wilp.bits-pilani.ac.in\Documents\BITS\Sem3\ConversionalAI\Hotel_Booking_Assistant_Group171"
venv\Scripts\activate
pip install -r requirements.txt
python scripts\reset_data.py
streamlit run app.py
```
📸 **S10**: the chat with the sidebar showing phase `offered`, then `booked` · 📸 **S11**: a room-full case with numbered alternatives

## Step 4: Tag the submission

Once everything is pushed and the README commands work:
```powershell
git pull
git tag -a assignment-1 -m "Phase I submission"
git push origin assignment-1
```
- [ ] On GitHub, Tags shows `assignment-1` pointing at your final commit.

## Step 5: Video (required: Microsoft Stream, 12–20 min)

Yes, a video is required. The rules:
- 12–20 minutes, screen plus voice.
- All four members appear and **each one runs their own part**. A slides-only video or one person presenting for everyone loses marks.
- It must show the app starting, the repository structure, and all five use cases across the recording.
- Each member covers four things: their GitHub contribution (commits/files), one design decision, running their component or test, and one challenge they solved.
- Upload it to **Microsoft Stream** with your BITS account. Share it so faculty can view, and test the link in a private/incognito window.

A good way to record is a Teams meeting with all four members, recorded, with each person sharing their own screen in turn. The recording saves to Stream/OneDrive automatically.

**Suggested 16-minute plan** (write the real timestamps into the contribution matrix):

| Time | Who | What to show |
|---|---|---|
| 0:00–1:30 | M4 (all say name + reg. no.) | Problem, users, architecture diagram |
| 1:30–5:00 | M3 | `services.py`: overlap check, `create_booking` re-check, typed errors; run `pytest tests/test_services.py`; **UC4** (room full → alternatives) and the outage demo; challenge: check-out-day boundary |
| 5:00–8:30 | M1 | `nlu.py`: date resolver, multi-slot extraction; run `pytest tests/test_nlu.py`; **UC1** and **UC2**; challenge: "the 26th" with no month |
| 8:30–12:00 | M2 | `dialogue_manager.py`: state, phases, `_apply`, `_validate`; **UC3** (change date after offer) and **UC5** (3 guests in a Double); challenge: keeping the stay length when one date changes |
| 12:00–15:00 | M4 | App startup from the README, repo structure, Streamlit sidebar state; run `pytest -v`, `run_scenarios.py`, `benchmark.py`; negative cases E1/E2; challenge: reproducible transcripts |
| 15:00–16:00 | All | Limitations and Phase II plan |

## Step 6: Report (PDF)

Use `docs/REPORT_CONTENT.md` as the skeleton. Rewrite it in your own words, fill in every `[ ]`, and paste in screenshots S01–S12, `docs/architecture.png`, the transcripts and your actual test numbers. Include:
- [ ] GitHub link and the `assignment-1` tag
- [ ] Stream link (tested)
- [ ] Contribution matrix with commit links and video timestamps
- [ ] AI-assistance disclosure (required)
- [ ] Limitations and Phase II plan

## Final check before submitting
- [ ] Fresh clone at `assignment-1` → README commands work
- [ ] `pytest` shows 26 passed and `run_scenarios.py` shows 10/10 in your own run
- [ ] Report, commits and video agree on who did what
- [ ] No passwords, tokens or `.env` in the repo, report or video
