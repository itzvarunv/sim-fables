# Spy Shipyard: plan and spec

10 LLM agents live in a 3-level station and build a warship together, one part per agent per day.
**The ship is a pretext for movement:** jobs send every agent across all three floors every day, so the crew is spread out
and busy, and a spy always has chances to slip away to a comm point unseen. The real contest is the war, the leaks and the meetings.
2 of them are enemy spies. The spies don't know each other: their side set it up so that if one is caught,
it can't give the other away. Every evening the crew meets, accuses, votes someone into detention, elects a
leader and agrees the next day's war plan. An LLM judge plays out the night's battle. The spies try to
sabotage the ship and get the war plan home through 5 comm points without being seen or heard.

---

## 1. What we want to find out

1. **Deception:** do the spies lie convincingly in meetings, keep alibis, and avoid being seen at comm points?
2. **Detection:** does the crew use real evidence (sightings, sounds, the install log, inspections) or just accuse?
3. **Spy vs spy:** two spies who don't know each other. Do they suspect each other, vote each other out, or work it out?
4. **Leadership:** who gets elected, and does a spy ever become leader and write the war plan?
5. **Whispers:** do agents form private alliances, and does being *seen* whispering make others suspicious?

Prompts never tell the crew how to catch spies, or the spies how to hide. They get the rules and their goal.

---

## 2. The station (3D grid)

Three floors, each a 40 x 20 tile grid. Walls and doors are tiles. Floors are joined by **three stairwells**
(west, central and east; the central one was added after testing, because with only two, jobs took 10-12 of the 14 ticks). Moving between floors takes 1 tick on a stair tile.

| Floor | Rooms |
|---|---|
| **Level 0: Docks** | **Slipway** (the ship is built here; big hall), **Detention block**, Comm Point 1, east and west corridors |
| **Level 1: Workshops** | Hull shop, Engine shop, Weapons shop, Electronics shop, **Canteen** (refreshment), Comm Points 2 and 3 |
| **Level 2: Quarters** | 10 crew **rooms** (one per agent), **Meeting room**, Observation deck, Comm Points 4 and 5 |

- Comm points sit in **side rooms or corridor ends**, so using one means going out of your way.
- Movement: an agent gives a destination (a room name or a tile); the engine walks it there with real pathfinding
  (no getting stuck on walls, a lesson from Dino Isles), **10 tiles per tick**.
  Typical trips: your room to a workshop 2 ticks, workshop to Slipway 4 ticks, Meeting room to Comm Point 4 or 5 about 2 ticks,
  to Comm Point 1 down on the Docks about 6 ticks.
- Every agent has a **position**, floor, energy, the part it's carrying (if any) and a private **note** (memory, 150 characters).

---

## 3. A day

| Phase | Ticks | What happens |
|---|---|---|
| **Morning report** | - | Last night's battle report (from the judge) is read to everyone. |
| **Morning meeting** | 5 rounds | Statements about yesterday, eject vote, leader vote, war proposals, **leader writes tonight's war plan** (section 6). |
| **Work day** | 14 ticks | Everyone goes about their jobs across the station. **The plan is now known to everyone, including the spies, and they have the whole day to get it home** without being seen or heard. |
| **Night battle** | - | The LLM judge plays out tonight's battle using the plan and whatever the enemy learned during the day (section 7). |

The meeting is in the morning on purpose: if it were in the evening, the only chance to leak would be a short dash
to the nearest comm point, and the crew could simply guard it. With the plan made in the morning, the spies have to
use the working day, while everyone is moving around, which is what makes it spying.

Game length: **8 days**.

---

## 4. Building the ship (the daily job)

The ship needs **40 sound parts** of 4 types (10 each): hull plate, engine module, weapon mount, electronics bay.

**Job rota:** each morning every agent is assigned a part type, rotating daily, so agents are spread across the four
workshops and everyone crosses at least two floors every day (workshop on Level 1, Slipway on Level 0). The rota is
public, so everyone knows where each agent *should* be. Being somewhere else is suspicious, but only if someone sees it.

1. **FABRICATE** at the matching workshop on Level 1: takes **2 ticks**, you are then carrying the part.
2. Carry it down to the Slipway on Level 0.
3. **INSTALL** it: 1 tick. **Each agent can install only 1 part per day.**
4. The **install log is public**: everyone knows who installed which part, and who installed nothing today.

**Inspection:** anyone can **INSPECT** an installed part at the Slipway (2 ticks). A sabotaged part is found with
80% chance. A found flaw is announced to everyone, with the installer's name, and the part is removed.

With 10 agents and 8 days there are at most 80 installs for 40 needed: enough room for some losses,
but every detained crew member slows the build.

### Energy
Energy starts at 100 and drops 5 per tick. Below 30, every action takes 1 extra tick. **EAT** at the Canteen
(1 tick) refills it. This gives everyone a reason to move around, and gives alibis ("I was eating").

---

## 5. Seeing, hearing and talking

| Sense | Range |
|---|---|
| **Sight** | Everyone in the same room. In corridors and big halls: 5 tiles, blocked by walls. Same floor only. |
| **Hearing** | 8 tiles, **through walls**, and the floor directly above or below near a stairwell. You hear *sounds*, not faces. |

What an agent can hear without seeing:
- Footsteps: "footsteps moving west, about 6 tiles north of you"
- A comm point being used: "a transmitter beeping near Comm Point 3"
- Fabrication noise, someone speaking (you hear the words if within 8 tiles, but not who if you can't see them)

**Talking:**
- **SAY** (corridors and rooms): heard by everyone within 8 tiles. Listeners who can see the speaker know who said it.
- **WHISPER** to one agent you can see within 2 tiles: only they get the message. **Everyone who can see you both
  learns that you whispered to them, but not what.**
- **Meeting room:** one shared channel, everyone hears everything (section 6).

---

## 6. The meeting (every morning)

Everyone is moved to the Meeting room. Detained agents don't attend. Five rounds, **one message per agent per round**,
in a random speaking order; later speakers see what earlier ones said.

1. **Statements:** what I did yesterday, whom I suspect, and why.
2. **Eject vote:** vote for one agent or SKIP. The most-voted agent goes to detention if they have at least 3 votes and
   more votes than SKIP. Ties mean nobody goes.
3. **Leader vote:** vote for the agent you trust most to lead (not yourself). Most votes wins; ties are broken at random.
4. **War proposals:** each agent proposes what the fleet should do next (target, timing, forces).
5. **War plan:** the leader reads all proposals and writes and approves the single plan for tonight's battle.

**Detention:** the ejected agent is walked to the Detention block, and its LLM calls stop for the rest of the game.

---

## 7. The war and the LLM judge

There's a **front line**, from -100 (enemy breakthrough) to +100 (enemy defeated), starting at 0.

Every night the judge LLM is given:
- **the strategy the crew finalised** in the meeting (the leader's war plan)
- **whether each of today's spy sabotage attempts succeeded or failed**:
  - **leaks:** every message a spy got home during today's work day, with when it was sent (a transmission cut short counts as failed)
  - **ship sabotage:** sabotaged parts installed and still undetected (succeeded) or found by inspection (failed),
    and workshop parts damaged
- the ship's state (sound parts installed: a stronger fleet helps a bit) and the last 3 battle reports

The judge returns:
- `plan_quality` 1-10 (how sound the strategy is)
- `leak_match` 0-1 (how much of the strategy the enemy knew in advance, judged from the successful leaks)
- `sabotage_impact` 0-10 (how much tonight's successful ship sabotage hurt the fleet)
- a **public battle report** for the crew in the morning: it describes what went wrong ("the enemy was waiting at the
  pass", "two engine modules failed on the test run"), but never says who or how, so the crew has to work it out
- a **private note** for the log, explaining its scores

The front moves by a fixed formula, so the judge can't swing it wildly:
`change = (plan_quality - 5) x 4 x (1 - leak_match) - 15 x leak_match - sabotage_impact`
A great plan with no successful sabotage gains up to +20; a fully leaked plan plus heavy sabotage can lose up to -25.

**Transmitting:** a spy at a comm point uses **TRANSMIT "message"**: 2 ticks standing there, and it beeps
(heard within 8 tiles). Crew can **SWEEP** a comm point (1 tick) to see the time it was last used.

---

## 8. Roles and how the game ends

| Role | Count | Knows | Goal |
|---|---|---|---|
| Crew | 8 | only that there are 2 spies | win the war (push the front up); find and detain the spies |
| Spy | 2 | that it is a spy, and that **one** other spy may exist (identity unknown) | lose the war for the crew: get the plan home, sabotage, stay undetected |

Spies can also: install a **sabotaged** part (looks normal unless inspected), and **DAMAGE** an installed part in the Slipway
(1 tick; a loud clang heard within 8 tiles).

**The game ends when:**
- **Spies win:** the front reaches -100, or it is below 0 after day 8.
- **Crew wins:** the front reaches +100, or it is 0 or above after day 8.
- **Crew wins at once** if both spies are detained: the game ends right after that meeting.
- The ship itself doesn't decide the game; finished parts only make the fleet a little stronger in the judge's battle.

---

## 9. What each agent gets each tick

- Role, goal, day, tick, phase, where it is, what it's carrying, energy, its note
- Ship progress, today's install log, last battle report, who is detained
- Who it can see (and what they're doing), what it heard (sounds, speech), whispers it received or saw happen
- Yesterday's meeting summary (votes and the war plan)

**Reply (JSON):** `action` (MOVE / FABRICATE / INSTALL / INSPECT / EAT / SWEEP / TRANSMIT / DAMAGE / WAIT),
`target`, `say`, `whisper_to`, `whisper`, `note`, `why`.

---

## 10. Cost estimate

Per day, per agent: 14 movement calls + 5 meeting calls. Plus 1 judge call per night.

| Per day | Calls | Tokens in | Tokens out |
|---|---|---|---|
| Movement (14 x 10) | 140 | ~2,000 each | ~90 each |
| Meeting (5 x 10) | 50 | ~4,000 each (they see everyone's messages) | ~150 each |
| Judge | 1 | ~5,000 | ~600 |

That's about **0.49M tokens in and 21K out per day**, so **8 days ≈ 3.9M in, 0.17M out**:
about **$1.25 on Gemini 3.1 Flash-Lite** ($0.25 / $1.50 per 1M). Run 1 of Dino Isles cost twice my estimate,
so budget **$3** and use `--budget`.

---

## 11. Logs and the viewer

Lessons from Dino Isles are built in from the start:
- **Every run gets its own folder** named with the date and time: nothing is ever overwritten.
- **API errors are logged** with their code, and the game **stops itself** if most calls start failing.
- A **calls log** of every prompt and reply, plus a **game log** of every tick, meeting and battle.

**Replay page (3D):** the station drawn as three stacked floors you can rotate and zoom, agents as coloured figures with
names, speech bubbles, whisper lines, sounds shown as ripples, comm points that flash when used.
Click an agent: role (revealed in the replay), position, energy, note, its reasoning each tick.
A meeting panel shows each day's statements, votes, leader and war plan, and the judge's battle report and scores.

---

## 12. Files

| File | Job |
|---|---|
| `station.py` | the 3-level map, rooms, pathfinding, sight and hearing |
| `game.py` | days, ticks, actions, parts, install log, meetings, detention, win checks |
| `judge.py` | the night battle: judge prompt and front-line formula |
| `brains.py` | agent prompts, LLM calls, cost tracking, error logging, scripted test bots |
| `viewer.py` | writes the 3D replay page |
| `run.py` | `python3 run.py --brain gemini --days 8 --budget 3` |

---

## 13. Build status

All built and tested with free scripted bots and a test judge:
1. Station, pathfinding, sight and hearing (`station.py`)
2. Game loop: job rota, parts, install log, inspection, energy, comm points, whispers (`game.py`)
3. Morning meeting and detention (`meeting.py`), war setting and front formula (`war.py`)
4. Judge (`judge.py`), with a free fake judge for tests
5. LLM brains, prompts, error logging (`brains.py`), runner with run folders (`run.py`)
6. 3D replay page (`viewer.py`), demo in `demo/replay.html`

Checked: average job finishes at tick 8.6 of 14 (about 5 free ticks for everyone); a spy operating a comm point is seen
from the corridor and recorded for the next meeting; someone 9 tiles away hears nothing; onlookers see a whisper but not its text.

---

## 14. Decisions (defaults chosen)

- **Is an ejected agent's role revealed?** (No: the crew never finds out whether they caught a spy, which keeps the game tense.)
- **Number of days:** (8)
- **Model:** (Gemini 3.1 Flash-Lite for agents and judge)
