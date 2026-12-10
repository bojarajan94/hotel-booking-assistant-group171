## UC5 - Correction that breaks a dependent value, then look-up

*Success condition:* Guest change re-validates room capacity, asks for a fitting room, books, booking retrieved

**User:** double room, 2 guests, 15 Dec for 2 nights

**Assistant:** Good news - a **Double** room is available.  
  
- Check-in: Tue 15 Dec 2026  
- Check-out: Thu 17 Dec 2026 (2 night(s))  
- Guests: 2  
- Rate: ₹4,000/night, total **₹8,000**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** make it 3 guests

**Assistant:** Updated number of guests: 2 → **3**.  
  
The previous offer is withdrawn - re-checking availability with the new details.  
  
A Double room sleeps up to 2, so it can't take 3 guests. Rooms that fit: Suite.  
  
So far: check-in Tue 15 Dec 2026, check-out Thu 17 Dec 2026, 3 guest(s). Which room type would you like - Single (1 guest), Double (2) or Suite (up to 4)?

**User:** suite

**Assistant:** Good news - a **Suite** room is available.  
  
- Check-in: Tue 15 Dec 2026  
- Check-out: Thu 17 Dec 2026 (2 night(s))  
- Guests: 3  
- Rate: ₹7,500/night, total **₹15,000**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** yes

**Assistant:** ✅ **Booking confirmed.**  
  
- Booking ID: **HTL-5E3DE7**  
- Status: CONFIRMED  
- Room: Suite (room 301)  
- Check-in: Tue 15 Dec 2026  
- Check-out: Thu 17 Dec 2026 (2 night(s))  
- Guests: 3  
- Total: ₹15,000  
  
Keep this booking ID. You can ask me to *show booking HTL-5E3DE7* at any time.

**User:** show my booking

**Assistant:** Here is that booking:  
  
- Booking ID: **HTL-5E3DE7**  
- Status: CONFIRMED  
- Room: Suite (room 301)  
- Check-in: Tue 15 Dec 2026  
- Check-out: Thu 17 Dec 2026 (2 night(s))  
- Guests: 3  
- Total: ₹15,000

**Result:** PASS  (final phase: `booked`)
