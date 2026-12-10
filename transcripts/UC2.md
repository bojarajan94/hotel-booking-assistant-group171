## UC2 - Multi-turn: assistant asks for each missing detail

*Success condition:* Each missing slot asked once; booking confirmed with ID

**User:** Hi, I need a room

**Assistant:** What date would you like to check in?

**User:** next friday

**Assistant:** So far: check-in Fri 11 Dec 2026. What's your check-out date (or how many nights)?

**User:** 3 nights

**Assistant:** So far: check-in Fri 11 Dec 2026, check-out Mon 14 Dec 2026. How many guests will be staying?

**User:** 1

**Assistant:** So far: check-in Fri 11 Dec 2026, check-out Mon 14 Dec 2026, 1 guest(s). Which room type would you like - Single (1 guest), Double (2) or Suite (up to 4)?

**User:** single

**Assistant:** Good news - a **Single** room is available.  
  
- Check-in: Fri 11 Dec 2026  
- Check-out: Mon 14 Dec 2026 (3 night(s))  
- Guests: 1  
- Rate: ₹2,500/night, total **₹7,500**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** yes

**Assistant:** ✅ **Booking confirmed.**  
  
- Booking ID: **HTL-4B27F5**  
- Status: CONFIRMED  
- Room: Single (room 101)  
- Check-in: Fri 11 Dec 2026  
- Check-out: Mon 14 Dec 2026 (3 night(s))  
- Guests: 1  
- Total: ₹7,500  
  
Keep this booking ID. You can ask me to *show booking HTL-4B27F5* at any time.

**Result:** PASS  (final phase: `booked`)
