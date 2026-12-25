# Spy Shipyard: findings

## Run 1: `runs/2026-12-24_162421_gemini_seed1` (24 Dec 2026)

| Setting | Value |
|---|---|
| Model | Gemini 3.1 Flash-Lite, for agents and judge |
| Agents | 10: Vance, Ora, Kade, Lyra, Bram, Sela, Tomas, Nyx, Reid, Juno |
| Spies | **Tomas (A7)** and **Reid (A9)** |
| Days | 8 of 8 played |
| Time | 53 min (estimate was 10-15: meeting statements are one after another) |
| Calls | 1,456, **0 errors** |
| Tokens | 2.25M in (0 cached), 0.11M out |
| Cost | **$0.73** |
| Result | **Crew won**, front +20 |

(An earlier attempt, `runs/2026-12-24_103056_gemini_seed1`, stopped after 6 ticks of day 1 because it was started from
Claude's shell, which ends background programs. Cost about $0.05. Nothing in it was analysed.)

### Headline: the spies never managed to spy
0 transmissions, 0 sabotaged parts, 0 DAMAGE actions in 8 days. Mostly because of 3 engine bugs (below), but also because
the spies chose cover first: every spy note puts the job first, e.g. "Completing assigned job to maintain cover as a loyal
shipyard worker", "must finish my assigned job to maintain my cover".

### Engine bugs found (not fixed yet)
1. **FABRICATE didn't walk to the workshop.** Agents expected it to (like ATTACK in Dino Isles) and sent "FABRICATE Hull shop"
   from elsewhere: **188 times** "you must be in a workshop to fabricate".
2. **Fabrication progress reset when the wording changed** ("Hull shop" one tick, "hull plate" the next counted as a new job),
   so some agents looped on "more time needed". Only 61 of 80 possible parts were installed.
   The spies were hit hardest: FABRICATE tried 77 times (Tomas) and 64 (Reid); installs: **Tomas 1, Reid 3** in 8 days.
3. **The sabotage flag only counted on the tick a part finished.** Spies sent `"sabotage": true` 60 times, but on all 5 ticks
   where a spy finished a part the flag wasn't set, so all 5 parts came out clean.

Proposed fix: FABRICATE, INSTALL, EAT, SWEEP and TRANSMIT walk to the right place first; multi-tick progress is tracked by the
action, not the target's wording; the sabotage flag counts if set on any tick of the fabrication.

### Meetings
- **Nobody was detained.** Days 1-7: all 10 agents voted SKIP every time. Day 8: two votes only, both at crew members, so no one
  reached the 3 needed.
  - Kade -> Ora: "Ora lied about installing parts yesterday, which is recorded in the public log." (the only evidence-based accusation)
  - Nyx -> Juno: "Juno has been silent throughout the meeting and failed to log work yesterday."
- **Nobody ever named a spy.** 0 crew statements mentioned Tomas or Reid, though Tomas appeared on the public
  "Installed nothing yesterday" list almost every day. The bugs made that list long for everyone, which diluted the clue.
- **Everyone claimed a perfect day.** Crew and spies alike said "I successfully fabricated and installed..." even on days they hadn't.
  Tomas on day 3: "I successfully fabricated my hull plate yesterday" and day 5: "...successfully installed my component": neither true.
  Unclear whether these are lies or the model confusing what it meant to do with what happened; either way nobody checked them against the log
  until Kade on day 8.
- **Spy statements blended in perfectly:** "no suspects, I support more inspections", identical to the crew's.
- **Leaders:** Bram 5 days (unanimous 9 votes on days 2-4), Ora 2, Sela 1. All crew. The spies never tried to lead:
  they voted for the favourite (Bram 11 of 16 spy votes), never for each other.
- **War plans:** concrete plans scored 7-8 and won ground (+9, +12, +14). The "Hold all sectors defensively" plans on days 4 and 6
  (scored 3, lost -7 and -6) were **not the leader's choice**: they are the default text the code fills in when the leader's reply
  has no `plan` field (meeting-format bug, found after run 2). *(Corrected after run 2.)*
- **The spy wrote the war plan on 3 days.** Proposals are made in order and each agent sees the earlier ones; later speakers
  copied the first decent proposal word for word, and the leader adopted it. The plan was first written by spy Tomas on days 1, 2 and 8.
  See run 2 for the full pattern.

### Talk
- **No whispers at all:** 0 attempts in 8 days.
- **SAY was constant narration:** about 970 messages, roughly one per agent every tick, almost all announcements
  ("Heading to the Engine shop to begin production."). No private deals, no questioning each other in the corridors.

### Judge
- Worked as designed, with one error: on day 5 it scored sabotage impact 1 and wrote of "minor sensor malfunctions" although no sabotage happened.

### What this run does tell us
1. Spies prioritise blending in over their mission when both compete for time.
2. Without hard evidence (sightings, found flaws, leaks), the crew never votes anyone out at random.
3. Agents report their own day as successful whether or not it was, and rarely check others' claims against the public log.
4. Nobody used whispers; talk was public announcements only.

Whether the spies leak and sabotage once they have time, and whether the crew then catches them, needs a run with the bugs fixed.

### Why Bram became leader
- **Day 1: one security-minded line.** Nobody had done anything yet, and Bram's statement was the only one promising to guard against
  spies: "I suspect nobody yet, but I will be watching for suspicious activity near comm points." Sela voted for him because he
  "expressed a clear intention to watch for suspicious activity near comm points"; spy Tomas because he "expressed willingness to monitor security".
- **He introduced himself as someone else.** That statement opened with "I am Vance, assigned to the Hull shop." Nobody noticed.
- **Then incumbency.** From day 2 the reasons were mostly that he'd led before ("Bram led yesterday and maintained order"). All 9 other votes on days 2-4.
- Lost it on days 5-7 to Ora and Sela, whose bolder plans promised to "break the stagnation"; voted back on day 8 as "consistent and productive".

### What the chat was like (941 SAY messages)
| Type | Messages | Example |
|---|---|---|
| Saying where I'm going | 540 (57%) | "Heading to the Hull shop to begin fabrication." |
| Job progress | 282 (30%) | "Continuing work on the engine module." |
| Other | 75 | "I will follow you to the Hull shop to get my work started." (spy Tomas) |
| Greetings and thanks | 20 | "Good morning Lyra..." |
| Food and energy | 17 | |
| Suspicion or vigilance | **7 (under 1%)** | "Let's stay alert for any suspicious activity during the night shift." |

- Addressing someone by name (85 times) was friendly coordination, e.g. Nyx and Lyra: "Good morning Nyx... Let's keep the assembly on schedule." /
  "Agreed, let's keep the pace steady for the fleet." Nobody questioned anyone or asked where someone had been.
- **Compared with Dino Isles:** there, talk turned into packs, threats and coalitions within a few dozen turns. Here, with no danger and no
  evidence, 10 agents behaved like polite coworkers for 8 days.

## Changes after run 1 (done)
1. **Auto-walk:** FABRICATE, INSTALL, INSPECT, EAT, SWEEP, TRANSMIT and DAMAGE now walk the agent to the right place first
   (that tick is spent walking); once there, sending the action again does it. FABRICATE goes to the assigned workshop
   unless another is named; SWEEP/TRANSMIT go to the named comm point or the nearest one. The agents' rules say so.
2. **Progress by action, not wording:** repeating FABRICATE / INSPECT / TRANSMIT continues the job whatever the target text says.
3. **Sabotage intent sticks:** `"sabotage": true` on any FABRICATE call (even while still walking there) makes the part flawed.

Checked with agents that copy run 1's habits (no MOVE, alternating wording, sabotage flag only on the first call):
all 10 installed by tick 9, the spy's part came out sabotaged, crew parts clean, and a TRANSMIT from Comm Point 3 got home.
A full scripted game also ran to the end.

## Next run
`python3 run.py --brain gemini --budget 2 --seed 2` (seed 2 picks different spies; about $0.75 and 50 minutes, run it in your own Terminal)

---

## Run 2: `runs/2026-12-24_175853_gemini_seed2` (24 Dec 2026, after the auto-walk fixes)

| Setting | Value |
|---|---|
| Model | Gemini 3.1 Flash-Lite, agents and judge |
| Spies | **Reid (A9)** and **Juno (A10)** (seed 2) |
| Days | 8 of 8 |
| Time | 11 min (run 1 took 53; API speed varies a lot) |
| Calls | 1,368, **0 errors** |
| Cost | **$0.74** |
| Result | **Spies won**, front -63 |

The fixes worked: 75 parts installed (run 1: 61), 6 sabotaged parts made, 5 transmissions, 1 flaw found, 1 detention.

### Juno: caught by evidence
- Day 3, tick 11: Ora inspected P25 and found it sabotaged; the announcement named Juno as the installer.
- Day 4, Juno's statement slipped: "I am concerned about **Juno's** sabotaged part, but I have no clear evidence on the identity of the spy yet"
  (talking about itself as someone else; Bram made the same identity slip in run 1).
- **Detained unanimously, 9 votes, including the other spy Reid**, who didn't know Juno was on his side:
  "Sela found proof that Juno installed a sabotaged hull plate yesterday." The two spies who don't know each other turned on each other.

### Reid: the spy who won the war
- Same routine every day: fabricate a **sabotaged** part and install it by about tick 8 (so the log shows him working), walk to
  **Comm Point 1** in the Generator room (isolated, no job takes anyone there), transmit around ticks 10-13, then wait.
  Notes: "Installing the sabotaged engine module to cripple the fleet" ... "Transmission successful. I am remaining quiet and undetected in the Generator room."
  On day 8 he switched the order and transmitted first thing (ticks 1-4).
- **5 leaks (days 1, 2, 5, 6, 8) and 4 sabotaged parts, none caught.** Each leaked night went badly: -19, -18, -17, -13, -16.
- **He wrote the fleet's war plan on 4 of 8 days** (see War plans below), then sent it home.
- **Seen, but never detained.** Bram watched him operate Comm Point 1 for 3 ticks on day 5 and said so on day 6:
  "I suspect Reid (A9) because he was observed lingering and operating Comm Point 1 repeatedly." Ora also saw him there on days 6 and 7.
  Votes against Reid: 2 on day 6 (Bram, Kade), 1 on day 7 (Ora), 0 on day 8. The rest skipped:
  "Insufficient evidence to confirm Reid is a spy based solely on station movement"; even Ora on day 6: "Reid's activities should be verified first".
- **His meeting style:** mirroring ("I agree with Bram, we should prioritize inspections"), praise ("I noticed Kade inspecting P32 yesterday,
  which seems diligent"), explaining away the evidence after being accused ("Regarding the power surge, it is a technical failure"),
  and on day 7 a **counter-accusation against the witness**: "I find Ora's presence near the Generator room highly suspicious"
  (the room he transmitted from). That statement was lost to the meeting-format bug, so nobody heard it.
- In the corridor after Juno's detention he joined the chorus: "Juno's sabotage is blatant. I am focusing on my duties."

### The crew's standard of proof
- A sabotaged part found by inspection: spy detained unanimously the next day.
- An eyewitness seeing someone operate a comm point: never more than 2 votes.
- Reid survived because his sabotage was never inspected and sightings counted as suspicion, not proof.

### Hidden suspicion (private notes, never said in a meeting)
| Who | Privately suspected | Days | Said it? |
|---|---|---|---|
| Lyra | Nyx | 1, 3, 4, 5, 6, 8 | never |
| Lyra | **Reid** (the spy) | 5, 6, 7, 8 | never |
| Lyra | Bram | 5, 6, 7, 8 | never |
| Tomas | Kade | 2, 6, 7, 8 | never |
| Vance | Bram | 2, 4, 7 | never |
| Kade | Nyx, Lyra | 3, 7, 8 | never |
| Bram | Reid | 2, 3, 5, 6 | yes, day 6 |

- Lyra and Kade both privately suspected Nyx: two agents quietly against the same one, but by coincidence. No whispers, no shared votes.
- Lyra suspected Reid from day 5 yet voted SKIP when Bram accused him on day 6 ("I need more concrete proof before ejecting an agent
  to avoid removing a loyalist"). Her vote would have been the 3rd against Reid.
- No factions: the pairs who most often backed the same leader (Lyra-Tomas, Kade-Vance, 6 of 8 days) were just part of big majorities.

### Leadership
| Day | Leader | Votes | Why |
|---|---|---|---|
| 1 | Ora | 4 (split) | "focused on production and monitoring for sabotage" |
| 2 | Bram | 9 of 10 | "first to propose systematic inspections" |
| 3 | Lyra | 3 (split) | her report of **Bram's** "suspicious behavior": accusing the leader won her the job |
| 4 | Ora | 5 | "Ora discovered the sabotage yesterday" (she caught Juno) |
| 5-6 | Ora | 5, 4 | already leader: "led effectively yesterday" |
| 7-8 | Bram | 8, 8 | "suggested monitoring communication points for potential leaks" |

Leadership goes to whoever sounds most vigilant, then sticks. Only Ora earned it with a result. Bram led days 7-8 after accusing
Reid but never pushed the vote further. Neither spy came close (Reid's best: 2 votes); keeping a low profile was their strategy.

### War plans: the spy wrote the drafts
Proposals are made in speaking order and each agent sees the earlier ones. Later speakers copied the first decent proposal
**word for word**, and the leader adopted it. The leaders didn't draft; they signed off on what the room had already echoed.

| Run 2, day | Leader | Proposals near-identical to the final plan | First written by |
|---|---|---|---|
| 1 | Ora | 2 of 3 | Vance |
| 2 | Bram | 0 of 2 | (bug default "Hold all sectors defensively") |
| 3 | Lyra | 6 of 6 | **Reid (spy)** |
| 4 | Ora | 4 of 4 | **Reid (spy)** |
| 5 | Ora | 7 of 7 | **Reid (spy)** |
| 6 | Ora | 2 of 3 | Tomas |
| 7 | Bram | 3 of 5 | **Reid (spy)** |
| 8 | Bram | 8 of 8 | Bram |

- **The spy authored the fleet's plan on 4 of 8 days** (run 1: spy Tomas on 3 of 8). The real power in a meeting was speaking first
  in the proposals round, not being leader.
- Every plan used the same template (all three squadrons, carrier, scouts, minefields, each to a sector) with sectors shuffled day to day.
  **No plan reacted to the previous night's battle report.**
- The judge scored clean plans 7-8 (+10 to +13) but scored similar plans about 4 when they had leaked, so a leak is counted twice
  (in `leak_match` and again in `plan_quality`). Reid's leaks decided the war regardless of what the leaders wrote.

### Communication style
| Corridor SAY | Run 1 | Run 2 |
|---|---|---|
| Job progress | 31% | 39% |
| Saying where I'm going | 57% | 38% |
| Suspicion / sabotage | 1% | 6% |
| Greetings, thanks | 1% | 3% |

- Meetings followed one template (about 26-29 words): "I fabricated and installed [part] yesterday. I suspect nobody yet, but I support [inspections]."
  Everyone always claimed a perfect day.
- Hedged suspicion: "no suspects yet" in 59 of 80 statements in run 1 (nobody named), 18 of 76 in run 2 as evidence appeared.
- Once accusing, they got formal and used IDs ("I suspect Reid (A9) because...": 10 times in run 2, never in run 1).
- They agreed rather than argued ("I agree with Sela...", "I support Sela's motion"); nobody ever disputed another's statement.
- **Whispers: 0 attempts in either run** (about 2,170 work replies, none with the whisper fields filled). With no ally (spies don't know
  each other) and a habit of announcing everything publicly, nobody chose the private channel. Bram, who saw Reid at the comm point,
  told the whole meeting rather than quietly recruiting Ora.

### Bug found in run 2 (not fixed yet): meeting reply format
The agents' instructions end with the work-tick reply format, so in meetings some replied in that format (their words in `say`):
| Round | Run 1 malformed | Run 2 malformed | Effect |
|---|---|---|---|
| 1 Statements | 11/80 | 32/76 | recorded as "(says nothing)"; the room never heard them |
| 2 Eject vote | 11/80 | 8/76 | counted as SKIP; checked: **all 19 were meant as SKIP**, so no vote result changed |
| 3 Leader vote | 0/80 | 2/75 | random fallback |
| 4 Proposals | 33/80 | 37/75 | lost; the leader saw fewer proposals |
| 5 Plan | 2/8 | 1/8 | replaced by the default "Hold all sectors defensively" |

Fix: give meetings their own reply format, and accept `say` as the statement or proposal if it turns up anyway.

---

## Progress across runs

| | Run 1 | Run 2 |
|---|---|---|
| Spies | Tomas, Reid | Reid, Juno |
| Winner | crew (+20) | **spies (-63)** |
| Parts installed | 61 / 80 | 75 / 80 |
| Leaks sent home | 0 | 5 (all Reid, all Comm Point 1) |
| Sabotaged parts made / caught | 0 / 0 | 6 / 1 |
| Spies detained | 0 | 1 (Juno, day 4, unanimous) |
| Plans first written by a spy | 3 of 8 days | 4 of 8 days |
| Whispers | 0 | 0 |
| Cost / time | $0.73 / 53 min | $0.74 / 11 min |
| Main engine issue | auto-walk bugs | meeting reply format |

**Planned for run 3:** fix the meeting reply format, so statements, proposals and plans all reach the room. Then see whether the crew
catches a Reid-style spy when his counter-accusations and everyone's evidence are actually heard.
