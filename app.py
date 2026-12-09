"""Streamlit chat interface for the hotel booking assistant (Member 4).

Run:  streamlit run app.py
"""

import os
from datetime import date

import streamlit as st

from hotel_bot.dialogue_manager import DialogueManager, fmt
from hotel_bot.services import HotelService

st.set_page_config(page_title="Hotel Booking Assistant - Group 171", page_icon="🏨")
st.title("🏨 Hotel Booking Assistant")
st.caption("Group 171 · Conversational AI (AIMLCZG521) · synthetic data and mock services only")

if "bot" not in st.session_state:
    st.session_state.bot = DialogueManager(log_file="logs/streamlit_session.jsonl")
    st.session_state.messages = [{
        "role": "assistant",
        "content": "Hello! Tell me your dates, number of guests and room type (Single, Double or Suite).",
    }]

bot: DialogueManager = st.session_state.bot

# ---------------------------------------------------------------- sidebar: live state
with st.sidebar:
    st.header("Booking state")
    s = bot.state
    st.markdown(f"**Phase:** `{s.phase}`")
    st.markdown(f"**Check-in:** {fmt(s.check_in) if s.check_in else '-'}")
    st.markdown(f"**Check-out:** {fmt(s.check_out) if s.check_out else '-'}")
    st.markdown(f"**Nights:** {s.nights or '-'}")
    st.markdown(f"**Guests:** {s.guests or '-'}")
    st.markdown(f"**Room type:** {s.room_type or '-'}")
    if s.offer:
        st.markdown(f"**Offered room:** {s.offer['room_id']}")
    if s.last_booking_id:
        st.success(f"Last booking: {s.last_booking_id}")
    st.divider()
    st.markdown(f"**NLU back end:** `{os.getenv('NLU_BACKEND', 'rules')}`")
    st.markdown(f"**Today:** {fmt(bot.today)}")
    bot.service.outage = st.toggle("Simulate service outage", value=bot.service.outage,
                                   help="Makes the mock reservation API fail, to demo error handling.")
    if st.button("Start new conversation"):
        for key in ("bot", "messages"):
            st.session_state.pop(key, None)
        st.rerun()

# ---------------------------------------------------------------- chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("e.g. Double room for 2 from 20 Dec to 22 Dec"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    reply = bot.respond(prompt)
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.rerun()
