> Updated in 0.5.1: touch-to-move, virtual UI platforms and icon parkour are removed. See [current cleanup guide](CLEANUP_0_5_1.md); older descriptions below are historical.

# 0.3.0 approved defaults

Cursor reactions, click stunts, petting and occasional chasing remain enabled. Dragging is optional and **off** by default. Cursor and petting sensitivity start at **60%**; sound stays **off**. Pre-0.3 settings migrate once to these requested values, while an existing Ghost preference remains respected. Later choices persist.

Desktop Awareness and Pause Desktop Interactions are available in the tray. See DESKTOP_AWARENESS.md for environment behavior, feature controls and validation limits.

# Interaction upgrade — approved artwork reused unchanged

## Controls

New installations default to **Interactive**. Existing saved `interaction: false` remains respected as a user's Ghost preference. The tray's **Interactive mode (off = Ghost)** switch persists immediately. The original settings window retains its appearance; the tray's **Interaction preferences…** opens additional controls using the same existing stylesheet.

Interactive mode accepts input only on the currently painted character's alpha silhouette. Ghost passes all clicks through while optionally noticing the cursor. Transparent margins, including the large space around a curled pose, remain pass-through. No keyboard/global mouse hook is installed.

| Gesture | Response |
| --- | --- |
| Nearby moving cursor | Occasional curiosity, turn/peek, approach, retreat/pause/return or brief chase |
| One click | Contextual jump, peek, sit or playful reaction; sleeping wakes through stretch |
| Double click | Random existing backflip, jump or tail-chase sequence |
| Triple click | Bounded sprint → jump → backflip/tail chase → settle |
| Gentle back-and-forth hover over head/back | Happiness/trust increase, heart, sitting/rest; sleeping is left alone |
| Hold left button about 350ms | Pick up if safe; preserve grab offset while dragging |
| Release | Restore gravity, fall, landing and recovery |
| Click while hanging | Release and fall to the supported bottom edge |
| Right click on the dog | Stunt, Play, Rest, Return to edge, Ghost mode, existing Settings |

Single/double reactions wait for the Windows double-click interval to exclude a later triple click. Triple-click dispatches at the third release. Inputs during a protected stunt or landing can replace **one** pending reaction with a three-second expiry. A running sequence contains at most four steps and a ten-second deadline. Repeated clicks cannot create an unlimited queue.

## Settings and safety

Interaction preferences: Interactive/Ghost, cursor sensitivity (50–200%), petting sensitivity (50–200%), chasing, dragging, click stunts and spontaneous interaction frequency (0–100%). Frequency controls spontaneous proximity responses, not intentional clicks. Existing personality, activity, size, animation speed, sound and fullscreen defaults are preserved.

Pursuit lasts at most 2.5 seconds, with a two-character-size displacement limit plus bounded deceleration. It stays on the existing bottom surface; it does not chase into arbitrary work areas. A 30-second chase cooldown and playfulness/trust probability prevent permanent following. Proximity cooldowns vary with frequency and curiosity. Mouse sampling uses 4–10 Hz normally and up to ~60 Hz only while held. Qt delivers clicks/releases; no input stream is stored or transmitted.

Relationship state is light and transient: trust, excitement, attention and annoyance affect chase probability and reaction selection. Positive input raises existing happiness. Repeated rapid clicks may cause playful retreat. Values decay gently; ignoring the dog creates no chores, penalties or notifications.

Priority is safety/visibility cancellation → intentional hold (at a safe point) → airborne/landing/noninterruptible recovery → explicit click → petting → proximity → existing autonomy. Mode changes, hiding and pause cancel unfinished gestures and release a held dog safely. No frame duration, anchor, sprite, renderer quality, effect artwork or autonomous weighting was changed.

## Deliberate limits

There are no barrel-roll or somersault assets; the system chooses available jump/backflip/tail-chase clips. Tail wagging is whatever movement is already present in those approved frames. No new pupil layers, expressions or particles were generated. Pettable zones use the current alpha silhouette plus a relative head/back height band, not anatomical segmentation. Pickup during a noninterruptible stunt/landing is ignored until safe. Toss momentum is omitted; release starts a bounded natural fall.
