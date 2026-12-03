# Scheduling validation

Internal local-time opportunities default to 11:00 and 18:00, 50% each, maximum one success daily and a 15-minute grace period. Settings permit two daily sessions, different times, probability, grace and layout strategy. Persistent deterministic draws prevent rerolling a rejected opportunity after restart. Successful sessions and evaluated opportunities are distinct records.

Tests cover restart, daily cap, two-session override, ineligibility, grace, missed slots and probability zero. No Windows task, startup entry or wake timer is installed. Eligibility requires visible idle desktop, screen on, unlocked and no conflicting interaction/fullscreen state. The physical transport acceptance gate makes real scheduling ineligible in 0.5.0; schedule logic is tested but no real scheduled organization session was run. Screen-off notification handling is tested synthetically, not by physically powering off the display.
