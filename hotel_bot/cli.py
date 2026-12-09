"""Terminal chat for the hotel booking assistant (Member 4).

Useful in the BITS Prayogshala lab, where a terminal is easier than a web UI.
Run:  python -m hotel_bot.cli
Commands: /state  show the dialogue state   /outage on|off  simulate a back-end failure   /quit
"""

import re

from .dialogue_manager import DialogueManager


def plain(text: str) -> str:
    return re.sub(r"\*\*?([^*]+)\*\*?", r"\1", text)  # drop markdown bold/italics for the terminal


def main() -> None:
    bot = DialogueManager(log_file="logs/cli_session.jsonl")
    print(f"Hotel Booking Assistant (Group 171) - NLU: {type(bot.parser).__name__}, today: {bot.today}")
    print("Type /quit to exit, /state to see the dialogue state, /outage on|off to simulate a failure.\n")
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text == "/quit":
            break
        if text == "/state":
            print(bot.state.as_log(), "\n")
            continue
        if text.startswith("/outage"):
            bot.service.outage = text.endswith("on")
            print(f"[mock service outage = {bot.service.outage}]\n")
            continue
        print("Bot:", plain(bot.respond(text)).replace("\n", "\n     "), "\n")


if __name__ == "__main__":
    main()
