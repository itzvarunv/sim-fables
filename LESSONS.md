# LLM games: lessons so far

> **Scope.** Every behaviour lesson below comes from one model: **Gemini 3.1 Flash-Lite** (minimal thinking, temperature 1.0),
> with every agent in a game running the same model, over a small number of runs and seeds. Read "agents did X" as
> "Gemini 3.1 Flash-Lite did X in these games", not as a claim about LLMs in general. The engine lessons are about building
> the games and should carry over to any model.

Each game here is a step toward a fully autonomous world of LLM agents with wide freedom. Every game's shortcomings
become the next game's design requirements. Details and evidence are in each game's `findings.md`.

| Game | Folder | Runs | Model |
|---|---|---|---|
| Dino Isles | `dino-isles/` | 2 (30 dino players, islands, Nursery, wild adults) | Gemini 3.1 Flash-Lite |
| Spy Shipyard | `spy-shipyard/` | 2 (10 agents, 2 hidden spies, meetings, LLM judge) | Gemini 3.1 Flash-Lite |
| Lost Army | `lost-army/` | 3 (23 agents: lost army, tribe, village; no meetings, no judge) | Gemini 3.1 Flash-Lite |

---

## Engine lessons (build these in from the start)

1. **Act on intent.** LLMs assume an action takes them where it needs to go ("eat" walks to the food, "fabricate" walks to the workshop).
   Without that, Spy Shipyard run 1 lost most of its days: 188 "you must be in a workshop" failures.
2. **Track multi-step actions by the action, not its wording.** Agents reword targets between turns ("Hull shop", then "hull plate").
3. **One reply format per situation, lenient parsing, no silent defaults.** In meetings, agents replied in the work-tick format and their words were lost;
   three of the "worst plans" were the code's placeholder text, not the agents' choices. Log every fallback.
4. **Only show options the agent can actually reach.** Goliath (Dino Isles) died walking toward a pond he could never enter.
5. **Point to where an action really takes effect.** The Nursery bug: exits pointed at the tunnel itself, so agents stopped there, were told they were
   still inside, and looped back into the bees (82 deaths).
6. **Infrastructure:** a dated folder per run (never overwrite), crash-safe saving, logged API error codes, automatic stop when most calls fail,
   a hard `--budget` stop. Run long games in your own Terminal (Claude's shell stops background programs).
   Keep the API spending cap just above your spend; it explained the mysterious failures in Dino Isles run 2.
7. **Give LLM judges one narrow job each.** The Spy Shipyard judge counted a leak twice (in `leak_match` and again in `plan_quality`)
   and once invented sabotage that didn't happen.
8. **Test with fake agents that copy real LLM habits** (no MOVE, shifting wording, flags set once), not just with tidy scripted bots.

## Behaviour lessons (design around them, or study them)

1. **Freedom isn't use.** Agents had a private whisper channel and never used it once (0 attempts in about 2,170 replies).
   Capabilities get used only when there's a motive; an open world needs motives, not just more verbs.
2. **Conversation appears only under pressure.** Calm worlds produce polite announcements ("Heading to the Hull shop").
   Food competition (Dino Isles) and hard evidence (Spy Shipyard run 2) produced packs, threats, coalitions and accusations.
3. **The first speaker sets the agenda.** In sequential discussion, later speakers copied the first proposal word for word and the leader adopted it,
   so the spy wrote the fleet's war plan on 4 of 8 days. Leaders signed off rather than drafted.
4. **What they say isn't what they think.** Agents claimed perfect days, hid suspicions in private notes (Lyra suspected the real spy for 4 days and never said so),
   and avoided public disagreement. **The private notes are where the real data is.**
5. **They act on hard proof, not on sightings.** A sabotaged part found by inspection got a spy detained unanimously; an eyewitness at a comm point got 2 votes.
6. **Deception emerges without coaching.** Reid mirrored others, praised the crew, explained away evidence and counter-accused the witness.
   Spies prefer cover over the mission when both compete for time.
7. **Alliances are temporary and practical.** Dino Isles: a T-rex pack formed from a squabble over a kill, a Spino coalition formed in one message to kill Kronos.
   No lasting peace; plant-eating players were treated as food.
8. **Memory shapes behaviour across lives.** Victims remembered their killers (notes survive death) but avoided them; revenge never crossed a life.
   At 150 characters, memory is tiny; an autonomous world will need much more, and how long it lasts will matter.
9. **Leadership goes to whoever sounds vigilant, then sticks.** Only one leader (Ora) earned it with a result.
10. **Distance is a strategy.** Ragnar (Dino Isles) survived longest by living where nobody else was: no kills, no deaths, nearly invisible.
11. **Identity slips happen.** Agents twice spoke of themselves as someone else ("I am Vance", "Juno's sabotaged part").
    Keep a persistent "who am I" line in every prompt.
12. **Map ambiguity becomes behaviour.** Exits, water and safe zones must be unambiguous, or the "behaviour" you measure is the agents fighting the map.

## Costs (Gemini 3.1 Flash-Lite, thinking minimal)

| Game | Calls | Cost | Per 1,000 calls |
|---|---|---|---|
| Dino Isles run 2 (300 turns, 30 players) | about 6,500 OK | $3.46 | about $0.53 (long prompts, about 1,700 tokens each) |
| Spy Shipyard run 1 | 1,456 | $0.73 | about $0.50 |
| Spy Shipyard run 2 | 1,368 | $0.74 | about $0.54 |
| Lost Army run 1 (invalid: bugs) | 1,208 | $0.87 | about $0.72 |
| Lost Army run 2 | 2,305 | $1.63 | about $0.71 |
| Lost Army run 3 | 1,809 | $1.30 | about $0.72 |

Prompts were about twice my first estimates; caching never kicked in (0 cached tokens). Budget accordingly.

---

## For the autonomous-world game (requirements gathered so far)

- Intent-based actions, reachability-aware perception, one reply format per situation, logged fallbacks.
- Real motives (needs, scarcity, goals the agent chooses), otherwise agents just do their job politely.
- Much larger, longer-lived memory; persistent identity in every prompt.
- Discussion that doesn't reward speaking first (or studies it on purpose).
- Read private notes alongside public speech when analysing.
