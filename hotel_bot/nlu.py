"""Natural-language understanding for the hotel booking assistant (Member 1).

Turns one user message into a ParseResult: an intent plus whatever booking
details (slots) the message contains. Two back ends share the same output:

  RuleParser  - default. Regular expressions + a small date resolver.
                Deterministic, needs no GPU or API key, easy to unit-test.
  LLMParser   - optional (NLU_BACKEND=llm). Asks an OpenAI-compatible endpoint
                (e.g. vLLM serving Qwen2.5-7B-Instruct on the lab GPU) for the
                same JSON. Falls back to RuleParser if the call or JSON fails.

The parser only *extracts*. It never decides whether a value is valid or
available - that is the dialogue manager's and the service's job.
"""

from __future__ import annotations

import calendar
import json
import os
import re
import urllib.request
from dataclasses import dataclass, field
from datetime import date, timedelta

# ---------------------------------------------------------------- vocabularies
WORD_NUMBERS = {
    "one": 1, "a": 1, "an": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}
NUM = r"(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)"

ROOM_TYPES = {  # word in the message -> room type in the catalogue
    "single": "Single", "double": "Double", "twin": "Double",
    "suite": "Suite", "family": "Suite",
}
UNKNOWN_ROOM_WORDS = ["penthouse", "villa", "cottage", "presidential", "deluxe", "studio", "dorm", "bunk"]

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MONTHS["sept"] = 9
MONTH_RE = r"(" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
WEEKDAYS = {d.lower(): i for i, d in enumerate(calendar.day_name)}
WEEKDAY_RE = r"(" + "|".join(WEEKDAYS) + r")"

OUT_OF_SCOPE_WORDS = ["flight", "train", "bus ticket", "weather", "taxi", "cab", "visa",
                      "restaurant", "movie", "stock", "joke", "recipe", "cricket", "news"]

CHANGE_WORDS = r"\b(change|instead|actually|make it|move|shift|update|rather|switch|correct|wrong|modify)\b"


@dataclass
class ParseResult:
    intent: str = "unknown"           # book | change | confirm | deny | reset | lookup | greet | help | thanks | retry | out_of_scope | unknown
    slots: dict = field(default_factory=dict)   # check_in, check_out (date), nights, guests (int), room_type (str)
    date_target: str | None = None    # for a single date: "check_in", "check_out" or None (not said)
    date_is_weekday: bool = False     # the single date was a bare weekday ("Friday", not "next Friday")
    bare_number: int | None = None    # a number with no unit, e.g. "make it 3" - meaning depends on context
    unknown_room_type: str | None = None
    booking_id: str | None = None
    option_number: int | None = None  # "option 2", "the second one"
    vague_reference: bool = False     # "that one", "book it" with no detail
    backend: str = "rules"
    text: str = ""                    # the original message

    def has_details(self) -> bool:
        return bool(self.slots) or self.unknown_room_type is not None


# ---------------------------------------------------------------- date resolver
def _to_int(tok: str) -> int:
    return int(tok) if tok.isdigit() else WORD_NUMBERS[tok]


def _future_date(month: int, day: int, today: date, year: int | None = None) -> date | None:
    """Day+month with no year means the next time that date comes round."""
    try:
        if year:
            return date(year, month, day)
        d = date(today.year, month, day)
        return d if d >= today else date(today.year + 1, month, day)
    except ValueError:
        return None  # e.g. 31 Feb - the dialogue manager will ask again


def find_dates(text: str, today: date, month_hint: int | None = None) -> list[tuple[int, date, str]]:
    """Return (position, date, kind) for every date mention, in message order.
    kind is 'abs' for calendar dates and 'weekday' for names like Friday."""
    t = text.lower()
    found: list[tuple[int, date, str]] = []
    taken: list[range] = []

    def add(m, d, kind="abs"):
        span = range(m.start(), m.end())
        if d and not any(set(span) & set(r) for r in taken):
            found.append((m.start(), d, kind))
            taken.append(span)

    for m in re.finditer(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t):                      # 2026-12-20
        try:
            add(m, date(int(m[1]), int(m[2]), int(m[3])))
        except ValueError:
            pass
    for m in re.finditer(r"\b(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?\b", t):            # 20/12 or 20/12/2026 (Indian day-first)
        year = int(m[3]) + (2000 if m[3] and len(m[3]) == 2 else 0) if m[3] else None
        if 1 <= int(m[2]) <= 12:
            add(m, _future_date(int(m[2]), int(m[1]), today, year))
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + MONTH_RE + r"(?:,?\s*(\d{4}))?", t):  # 20th Dec 2026
        add(m, _future_date(MONTHS[m[2]], int(m[1]), today, int(m[3]) if m[3] else None))
    for m in re.finditer(MONTH_RE + r"\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s*(\d{4}))?", t):  # Dec 20
        add(m, _future_date(MONTHS[m[1]], int(m[2]), today, int(m[3]) if m[3] else None))
    for m in re.finditer(r"\bday after tomorrow\b", t):
        add(m, today + timedelta(days=2))
    for m in re.finditer(r"\btomorrow\b", t):
        add(m, today + timedelta(days=1))
    for m in re.finditer(r"\btoday\b|\btonight\b", t):
        add(m, today)
    for m in re.finditer(r"\b(next\s+|this\s+|coming\s+)?" + WEEKDAY_RE + r"\b", t):     # (next) Friday
        ahead = (WEEKDAYS[m[2]] - today.weekday()) % 7
        if ahead == 0 and (m[1] or "").strip() != "this":
            ahead = 7
        add(m, today + timedelta(days=ahead), "weekday")
    # "the 28th" with no month: use the month we are already talking about
    for m in re.finditer(r"\b(?:the\s+)?(\d{1,2})(st|nd|rd|th)\b(?!\s+(?:of\s+)?" + MONTH_RE + ")", t):
        day = int(m[1])
        month = month_hint or today.month
        year = today.year if month >= today.month else today.year + 1
        d = None
        for k in range(12):  # first month from the hinted one where this day exists and is not past
            y, mo = divmod(month - 1 + k, 12)
            try:
                cand = date(year + y, mo + 1, day)
            except ValueError:
                continue
            if cand >= today:
                d = cand
                break
        add(m, d)
    found.sort(key=lambda x: x[0])
    return found


# ---------------------------------------------------------------- rule parser
class RuleParser:
    name = "rules"

    def parse(self, text: str, today: date | None = None, month_hint: int | None = None) -> ParseResult:
        today = today or date.today()
        t = " " + text.lower().strip() + " "
        r = ParseResult(backend=self.name, text=text)

        # --- booking reference
        m = re.search(r"\bhtl-[a-z0-9]{6}\b", t)
        if m:
            r.booking_id = m.group().upper()

        # --- room type
        for word, rtype in ROOM_TYPES.items():
            if re.search(rf"\b{word}\b(?!\s+(guest|person|people|adult))", t) and not re.search(rf"\b{word}\s+night", t):
                r.slots["room_type"] = rtype
                break
        for word in UNKNOWN_ROOM_WORDS:
            if re.search(rf"\b{word}\b", t):
                r.unknown_room_type = word.title()
                r.slots.pop("room_type", None)

        # --- guests
        m = re.search(NUM + r"\s*(guests?|people|persons?|adults?|pax|of us|travellers?|travelers?)\b", t)
        if m:
            r.slots["guests"] = _to_int(m[1])
        elif re.search(r"\b(just me|only me|myself|alone|solo)\b", t):
            r.slots["guests"] = 1
        elif re.search(r"\b(me and my \w+|my (wife|husband|partner) and (i|me)|a couple|for us two|the two of us)\b", t):
            r.slots["guests"] = 2
        else:
            m = re.search(r"\bfor\s+" + NUM + r"\b(?!\s*(nights?|days?|weeks?|st|nd|rd|th|/|\.|" + MONTH_RE + r"))", t)
            if m and m[1] not in ("a", "an"):
                r.slots["guests"] = _to_int(m[1])

        # --- length of stay
        m = re.search(NUM + r"\s*nights?\b", t) or re.search(r"\b(a|one)\s+night\b", t)
        if m:
            r.slots["nights"] = _to_int(m[1])
        elif re.search(r"\b(a|one)\s+week\b", t):
            r.slots["nights"] = 7

        # --- dates
        dates = find_dates(t, today, month_hint)
        if len(dates) >= 2:
            (_, d1, _), (_, d2, k2) = dates[0], dates[1]
            if k2 == "weekday" and d2 <= d1:   # "Friday to Sunday" - Sunday after that Friday
                d2 += timedelta(days=7 * ((d1 - d2).days // 7 + 1))
            r.slots["check_in"], r.slots["check_out"] = d1, d2
        elif len(dates) == 1:
            pos, d, kind = dates[0]
            # "Friday" alone can be re-anchored to the dates already chosen; "next/this Friday" stays relative to today
            r.date_is_weekday = kind == "weekday" and not re.match(r"(next|this|coming)\s", t[pos:])
            before = t[max(0, pos - 30):pos]
            if re.search(r"(check[\s-]?out|checkout|leav|depart|until|till|through)\w*\W*(on|to|date|is|be|as)?\W*$", before) \
                    or re.search(r"check[\s-]?out", t) and not re.search(r"check[\s-]?in", t):
                r.slots["check_out"] = d
                r.date_target = "check_out"
            elif re.search(r"(check[\s-]?in|checkin|arriv|from|starting)\w*\W*(on|to|date|is|be|as)?\W*$", before) \
                    or re.search(r"check[\s-]?in", t):
                r.slots["check_in"] = d
                r.date_target = "check_in"
            else:
                r.slots["date"] = d   # one date, role not stated - dialogue manager decides

        # --- references to offered options
        m = re.search(r"\boption\s*(\d)\b|\b(first|second|third)\s+(one|option)\b", t)
        if m:
            r.option_number = int(m[1]) if m[1] else {"first": 1, "second": 2, "third": 3}[m[2]]
        if re.search(r"\b(that one|this one|the other one|that room|the cheaper one|the bigger one)\b", t):
            r.vague_reference = True

        # --- a number with no unit ("make it 3", or answering "How many guests?" with "3")
        if not r.slots and r.option_number is None:
            m = re.fullmatch(r"\s*(?:make it|change it to|change to|it's|its|just)?\s*" + NUM + r"\s*(please)?\s*", t)
            if m:
                r.bare_number = _to_int(m[1])

        r.intent = self._intent(t, r)
        return r

    @staticmethod
    def _intent(t: str, r: ParseResult) -> str:
        s = t.strip().rstrip("!.")
        if re.search(r"\b(start over|reset|restart|cancel (the |this |my )?(booking|request)|never ?mind|forget it)\b", s):
            return "reset"
        if any(re.search(rf"\b{w}", s) for w in OUT_OF_SCOPE_WORDS) and \
                not re.search(r"\b(room|hotel|stay|suite|single|double)\b", s):
            return "out_of_scope"
        if r.booking_id or re.search(r"\b(my booking|booking status|show (me )?(my )?booking|look ?up)\b", s):
            if not r.slots:
                return "lookup"
        if re.search(r"\b(retry|try again)\b", s):
            return "retry"
        has_change = re.search(CHANGE_WORDS, s) is not None
        if r.has_details() or r.bare_number is not None:
            return "change" if has_change else "book"
        if r.option_number is not None or r.vague_reference:
            return "choose"
        if re.fullmatch(r"(yes|y|yeah|yep|yes please|confirm|confirmed|ok|okay|sure|go ahead|proceed|book it|"
                        r"please book|please confirm|yes,? (please )?(book it|confirm|go ahead)|do it|sounds good|confirm booking)", s):
            return "confirm"
        if re.fullmatch(r"(no|n|nope|not now|don'?t|do not|no thanks|wait|hold on|not yet)", s):
            return "deny"
        if re.search(r"\b(hi|hello|hey|good (morning|afternoon|evening))\b", s) and \
                not re.search(r"\b(book|room|hotel|stay|reserve)\b", s):
            return "greet"
        if re.search(r"\b(thanks|thank you|bye|goodbye)\b", s):
            return "thanks"
        if re.search(r"\b(help|what can you do)\b", s):
            return "help"
        if has_change:
            return "change"
        if re.search(r"\b(book|room|hotel|stay|reserve|reservation|available|availability)\b", s):
            return "book"
        return "out_of_scope"


# ---------------------------------------------------------------- optional LLM parser
LLM_PROMPT = """You extract hotel booking details from ONE user message.
Today is {today}. The conversation so far has these details: {state}.
Return ONLY a JSON object with these keys (use null when the message does not say):
  "intent": one of book, change, confirm, deny, reset, lookup, greet, help, thanks, retry, choose, out_of_scope
  "check_in": "YYYY-MM-DD" or null      "check_out": "YYYY-MM-DD" or null
  "single_date": "YYYY-MM-DD" or null  (a date whose role - check-in or check-out - the user did not say)
  "nights": integer or null             "guests": integer or null
  "room_type": "Single", "Double", "Suite" or null
  "unknown_room_type": a room type the user asked for that is not Single/Double/Suite, or null
  "booking_id": like "HTL-ABC123" or null
  "option_number": integer if the user picks a numbered option, else null
Rules: never invent values that are not in the message. Resolve relative dates (e.g. "next Friday") against today.
"intent" is "change" when the user corrects or replaces an earlier detail.
Message: {message}"""


class LLMParser:
    """Optional parser that calls an OpenAI-compatible /v1/chat/completions endpoint."""
    name = "llm"

    def __init__(self, base_url: str | None = None, model: str | None = None, api_key: str | None = None,
                 timeout: float = 30):
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "http://localhost:8000/v1")).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "EMPTY")
        self.timeout = timeout
        self.fallback = RuleParser()

    def _call(self, prompt: str) -> str:
        body = json.dumps({
            "model": self.model, "temperature": 0, "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}],
        }).encode()
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read())["choices"][0]["message"]["content"]

    def parse(self, text: str, today: date | None = None, month_hint: int | None = None,
              state: dict | None = None) -> ParseResult:
        today = today or date.today()
        try:
            raw = self._call(LLM_PROMPT.format(today=today.isoformat(), state=json.dumps(state or {}, default=str),
                                               message=text))
            data = json.loads(re.search(r"\{.*\}", raw, re.S).group())
            r = self._to_result(data)
            r.text = text
            return r
        except Exception:  # network error, bad JSON, wrong types: use the rules instead
            r = self.fallback.parse(text, today, month_hint)
            r.backend = "rules (LLM fallback)"
            return r

    def _to_result(self, d: dict) -> ParseResult:
        r = ParseResult(backend=self.name, intent=d.get("intent") or "unknown")
        for key in ("check_in", "check_out"):
            if d.get(key):
                r.slots[key] = date.fromisoformat(d[key])
        if d.get("single_date"):
            r.slots["date"] = date.fromisoformat(d["single_date"])
        for key in ("nights", "guests"):
            if d.get(key) is not None:
                r.slots[key] = int(d[key])
        if d.get("room_type") in ("Single", "Double", "Suite"):
            r.slots["room_type"] = d["room_type"]
        r.unknown_room_type = d.get("unknown_room_type")
        r.booking_id = (d.get("booking_id") or None) and d["booking_id"].upper()
        r.option_number = d.get("option_number")
        if len([k for k in ("check_in", "check_out") if k in r.slots]) == 1:
            r.date_target = "check_in" if "check_in" in r.slots else "check_out"
        return r


def make_parser():
    """NLU_BACKEND=llm selects the LLM parser; anything else uses the rules."""
    return LLMParser() if os.getenv("NLU_BACKEND", "rules").lower() == "llm" else RuleParser()
