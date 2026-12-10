# Conversation transcripts - Group 171 (today fixed at 2026-12-08)

---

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

---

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

---

## UC3 - Change of dates after a room is offered

*Success condition:* Offer withdrawn, availability re-checked for new dates, 2-night stay kept, booked

**User:** Double room for 2 from 2026-12-20 to 2026-12-22

**Assistant:** Good news - a **Double** room is available.  
  
- Check-in: Sun 20 Dec 2026  
- Check-out: Tue 22 Dec 2026 (2 night(s))  
- Guests: 2  
- Rate: ₹4,000/night, total **₹8,000**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** Actually make it Friday instead

**Assistant:** Updated check-in date: Sun 20 Dec 2026 → **Fri 18 Dec 2026**.  
  
Updated check-out date: Tue 22 Dec 2026 → **Sun 20 Dec 2026**.  
  
The previous offer is withdrawn - re-checking availability with the new details.  
  
Good news - a **Double** room is available.  
  
- Check-in: Fri 18 Dec 2026  
- Check-out: Sun 20 Dec 2026 (2 night(s))  
- Guests: 2  
- Rate: ₹4,000/night, total **₹8,000**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** yes

**Assistant:** ✅ **Booking confirmed.**  
  
- Booking ID: **HTL-DE23B4**  
- Status: CONFIRMED  
- Room: Double (room 201)  
- Check-in: Fri 18 Dec 2026  
- Check-out: Sun 20 Dec 2026 (2 night(s))  
- Guests: 2  
- Total: ₹8,000  
  
Keep this booking ID. You can ask me to *show booking HTL-DE23B4* at any time.

**Result:** PASS  (final phase: `booked`)

---

## UC4 - Requested room full - alternatives offered

*Success condition:* No false booking; numbered alternatives from the mock inventory; chosen one booked

**User:** Suite for 3 guests from 24 Dec to 26 Dec

**Assistant:** Sorry, no Suite room is free from Thu 24 Dec 2026 to Sat 26 Dec 2026. These are available instead:  
  
1. Suite, Tue 22 Dec 2026 → Thu 24 Dec 2026  
2. Suite, Sat 26 Dec 2026 → Mon 28 Dec 2026  
3. Suite, Mon 21 Dec 2026 → Wed 23 Dec 2026  
  
Reply with an option number (e.g. *option 1*) or give me different details.

**User:** option 2

**Assistant:** Good news - a **Suite** room is available.  
  
- Check-in: Sat 26 Dec 2026  
- Check-out: Mon 28 Dec 2026 (2 night(s))  
- Guests: 3  
- Rate: ₹7,500/night, total **₹15,000**  
  
Shall I book it? (yes / no - or tell me what to change)

**User:** yes

**Assistant:** ✅ **Booking confirmed.**  
  
- Booking ID: **HTL-A0E8ED**  
- Status: CONFIRMED  
- Room: Suite (room 302)  
- Check-in: Sat 26 Dec 2026  
- Check-out: Mon 28 Dec 2026 (2 night(s))  
- Guests: 3  
- Total: ₹15,000  
  
Keep this booking ID. You can ask me to *show booking HTL-A0E8ED* at any time.

**Result:** PASS  (final phase: `booked`)

---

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

---

## E1 - Invalid dates (past date, check-out before check-in)

*Success condition:* Invalid values rejected with a reason and asked for again; nothing booked

**User:** single room for 1 guest from 2026-12-01 to 2026-12-03

**Assistant:** Tue 01 Dec 2026 is in the past - check-in must be today (Tue 08 Dec 2026) or later.  
  
So far: 1 guest(s), Single room. What date would you like to check in?

**User:** 15 dec

**Assistant:** So far: check-in Tue 15 Dec 2026, 1 guest(s), Single room. What's your check-out date (or how many nights)?

**User:** check out 14 dec

**Assistant:** Check-out (Mon 14 Dec 2026) must be after check-in (Tue 15 Dec 2026).  
  
So far: check-in Tue 15 Dec 2026, 1 guest(s), Single room. What's your check-out date (or how many nights)?

**User:** 16 dec

**Assistant:** Good news - a **Single** room is available.  
  
- Check-in: Tue 15 Dec 2026  
- Check-out: Wed 16 Dec 2026 (1 night(s))  
- Guests: 1  
- Rate: ₹2,500/night, total **₹2,500**  
  
Shall I book it? (yes / no - or tell me what to change)

**Result:** PASS  (final phase: `offered`)

---

## E2 - Out-of-scope request and unknown room type

*Success condition:* Polite refusal; no invented room type

**User:** What's the weather in Goa?

**Assistant:** Sorry, I can only help with booking a room at this hotel (dates, guests, room type) and looking up an existing booking. I can't help with that request.

**User:** Book a penthouse for 2 from 20 Dec to 21 Dec

**Assistant:** Sorry, we don't have a Penthouse room. We offer Single, Double and Suite.  
  
So far: check-in Sun 20 Dec 2026, check-out Mon 21 Dec 2026, 2 guest(s). Which room type would you like - Single (1 guest), Double (2) or Suite (up to 4)?

**Result:** PASS  (final phase: `collecting`)

---

## E3 - Mock service outage at confirmation

*Success condition:* Assistant does not claim a booking during the outage; succeeds after retry

**User:** single room 1 guest 20 dec to 21 dec

**Assistant:** Good news - a **Single** room is available.  
  
- Check-in: Sun 20 Dec 2026  
- Check-out: Mon 21 Dec 2026 (1 night(s))  
- Guests: 1  
- Rate: ₹2,500/night, total **₹2,500**  
  
Shall I book it? (yes / no - or tell me what to change)

> *[test harness: mock service outage switched ON]*

**User:** yes

**Assistant:** Sorry, the reservation system isn't responding right now, so **nothing has been booked**. Your details are kept - say *retry* (or *yes* again) to try again.

> *[test harness: mock service outage switched OFF]*

**User:** yes

**Assistant:** ✅ **Booking confirmed.**  
  
- Booking ID: **HTL-9E239F**  
- Status: CONFIRMED  
- Room: Single (room 101)  
- Check-in: Sun 20 Dec 2026  
- Check-out: Mon 21 Dec 2026 (1 night(s))  
- Guests: 1  
- Total: ₹2,500  
  
Keep this booking ID. You can ask me to *show booking HTL-9E239F* at any time.

**Result:** PASS  (final phase: `booked`)

---

## E4 - Look-up with no matching record

*Success condition:* Reports 'not found' instead of inventing a booking

**User:** show booking HTL-ZZZ999

**Assistant:** I couldn't find a booking with ID **HTL-ZZZ999**. Please check the ID (format HTL- followed by 6 characters).

**Result:** PASS  (final phase: `collecting`)

---

## E5 - Ambiguous reference and confirm with nothing offered

*Success condition:* Asks for clarification instead of guessing

**User:** yes

**Assistant:** There's nothing to confirm yet. What date would you like to check in?

**User:** make it 3

**Assistant:** Do you mean **3 guests** or **3 nights**? Please say which.

**User:** nights

**Assistant:** What date would you like to check in?

**Result:** PASS  (final phase: `collecting`)
