## UC1 - Single-message booking with all details

*Success condition:* Booking written to bookings.json and a booking ID returned

**User:** Book a double room for 2 guests from 20th Dec to 22nd Dec

**Assistant:** Good news - a **Double** room is available.  
  
- Check-in: Sun 20 Dec 2026  
- Check-out: Tue 22 Dec 2026 (2 night(s))  
- Guests: 2  
- Rate: ₹4,000/night, total **₹8,000**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** yes

**Assistant:** ✅ **Booking confirmed.**  
  
- Booking ID: **HTL-B961B6**  
- Status: CONFIRMED  
- Room: Double (room 201)  
- Check-in: Sun 20 Dec 2026  
- Check-out: Tue 22 Dec 2026 (2 night(s))  
- Guests: 2  
- Total: ₹8,000  
  
Keep this booking ID. You can ask me to *show booking HTL-B961B6* at any time.

**Result:** PASS  (final phase: `booked`)
