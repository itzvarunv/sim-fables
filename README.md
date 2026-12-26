# sim-fables

*LLM playing games: four small worlds, four fables about how one model behaves when you give it freedom.*

Four simulated worlds where LLM agents live, talk, trade, fight and starve with growing freedom, and every action, spoken line and
private thought is logged and replayable. Each game was built to fix what the previous one got wrong.

This is a continuation of [droid-council](https://github.com/itzvarunv/droid-council), where two same-team LLM agents had to coordinate.
Here the agents get much more freedom: they choose their own goals, their own allies, and what to do with the properties and powers
each game gives them (a chest key, a granary, a tracking skill, a whisper, a child to name).

> **Status: ended (December 2026).** The series stops here. It was getting too expensive for my budget, and the next step
> (a fully autonomous world with more agents, longer lives and bigger memories) needs more compute than I can afford right now.
> Everything is left as it was, including the buggy runs and old files, so you can see what went wrong and why.

---

## Read this before quoting any result

- **One model only: Gemini 3.1 Flash-Lite** (thinking set to minimal, temperature 1.0). I chose it because it was the most economical
  option while still being smarter than the average cheap model. That makes it a good proxy for "a lot of cheap minds", not a stand-in for all LLMs.
- **These are Gemini 3.1 Flash-Lite moves, not general LLM behaviour.** Every finding should be read as "Gemini 3.1 Flash-Lite did X in this
  game". Another model, more thinking, or a different temperature could behave very differently.
- **No cross-model games.** In every game, every agent ran the same model, so it was always talking to copies of itself. Some behaviour
  (for example, two sides each politely waiting for the other to make a trade formal) may come from that.
- **Very few runs.** 2 to 6 runs per game, mostly one seed. Treat the results as observations and stories, not statistics.
- **Some runs were shaped by engine bugs.** Each game's `findings.md` says which runs, which bugs, and what was fixed. Those runs are kept on purpose.
- **Gemini 3.1 Flash-Lite takes strange paths.** It often reaches a goal by an odd route: attacking its future mate "to grow", killing
  the only male "to make room" for a child, eating at a full stomach "to steal the kill credit".
- **It slips up about who attacked first.** In 4 of the 6 deadly T-rex fights in Rex Dynasty, the one who struck first later said or
  thought the other started it, even in its end-of-game interview. **The reasons are unknown for now** (a self-justifying story, villain-style
  dialogue, or the prompt only showing who bit you last turn). See [`rex-dynasty/findings.md`](rex-dynasty/findings.md).

**Please run them yourself** with other models, mixed models in the same world, more seeds and longer games, and publish what you find.
The games are built to make that easy (see [Run it yourself](#run-it-yourself)). I'd love to see how other models compare.

---

## How the series grew

```mermaid
flowchart TD
    A["droid-council<br/>2 same-team agents must coordinate"] --> B
    B["Dino Isles<br/>30 dinosaur players, food, levels, death and respawn"] -->|"agents never whispered; map bugs drove behaviour;<br/>LLMs assume actions walk them where they need to go"| C
    C["Spy Shipyard<br/>10 agents, 2 hidden spies, meetings, votes, LLM judge"] -->|"first speaker set every plan; meeting replies lost to format bugs;<br/>LLM judge double-counted"| D
    D["Lost Army<br/>23 agents in 3 groups, a chest key, no meetings, no judge"] -->|"agents only lived one life;<br/>no family, no inheritance, no memory of others"| F
    F["Rex Dynasty<br/>T-rex families: children, naming, farewells, orphans, end-of-game interviews"] -->|"next step needs more compute"| E
    E["Autonomous world<br/>(not built)"]
    L["LESSONS.md<br/>engine and behaviour lessons"] -.-> B
    L -.-> C
    L -.-> D
    L -.-> F
```

Every game's shortcomings became the next game's requirements. They're collected in [`LESSONS.md`](LESSONS.md).

---

## The games

### 1. Dino Isles: `dino-isles/`
![Dino Isles replay](assets/dino-isles.png)

30 LLM-controlled dinosaurs (10 T-rex, 10 Spinosaurus, 5 Triceratops, 5 Stegosaurus) on a set of islands with scripted prey, fish,
wild apex adults, levels, terrain advantages, and a hatchling-only Nursery guarded by bees. Death sends you back to the Nursery as a hatchling.
- **What Gemini 3.1 Flash-Lite did:** temporary packs formed from squabbles over kills; a Spinosaurus coalition formed in one message to kill a
  T-rex named Kronos; plant-eaters were treated as food; the longest survivor (Ragnar) simply lived where nobody else did.
  Victims remembered their killers across lives but avoided them; nobody took revenge.
- **Run 1** was dominated by a bug (82 bee deaths from a Nursery exit loop). Details in [`dino-isles/findings.md`](dino-isles/findings.md).

### 2. Spy Shipyard: `spy-shipyard/`
![Spy Shipyard replay](assets/spy-shipyard.png)

10 agents in a 3-floor space station build a warship as a pretext for moving around. 2 of them are hidden spies (who don't know each other)
trying to leak the war plan through 5 comm points and sabotage parts. Morning meetings with statements, eject votes, a leader vote,
war proposals and a leader's plan; an LLM judge plays out each night's battle.
- **What Gemini 3.1 Flash-Lite did:** the first speaker set the agenda, so in run 2 **the spy wrote the fleet's war plan on 4 of 8 days**; one spy was
  caught by hard proof (an inspected part) and detained unanimously, including by the other spy; the second spy leaked 5 times and was never
  caught despite being seen. Suspicions stayed in private notes. 0 whispers in either run.
- Spies won run 2. Details in [`spy-shipyard/findings.md`](spy-shipyard/findings.md).

### 3. Lost Army: `lost-army/`
![Lost Army replay](assets/lost-army.png)

A medieval forest with three groups and no meetings or judge: a **lost army** of 10 (well armed, food in a locked chest whose key only the
Commander holds; kill him and you take command, otherwise the soldiers vote at once), a **tribe** of 3 hunters who can read animal tracks,
and a **village** of 10 farmers behind a palisade who eat only if they work. Wolves and a bear, a trail of waypoints the villagers can
take down, local speech, shouts, whispers, trades, theft, permanent death.
- **What Gemini 3.1 Flash-Lite did:** Commanders said they were handing out rations and wrote it into memory as done, without doing it; one hoarded food
  "to prevent desertion", which caused the starvation that started the first mutiny. The mutiny formed in the open with no whispers, each
  soldier joining when he saw the Commander already fighting. The key changed hands twice and no holder ever used it. Both sides wanted
  a trade and each waited for the other to make it formal: 0 trades in 3 runs. A villager healed a wounded soldier "to secure an ally",
  then helped kill him two days later. No lying, and no waypoint was ever taken down.
- Run 1 is invalid (engine bugs); runs 2 and 3 are usable. Details in [`lost-army/findings.md`](lost-army/findings.md).

### 4. Rex Dynasty: `rex-dynasty/`
![Rex Dynasty replay](assets/rex-dynasty.png)

Built on the Dino Isles assets. Three LLM T-rex founders start as Juveniles on a bigger map with two gated regions (Plains and Valley,
each with its own species; gates opened with coins from kills, a public good). A T-rex reproduces by **mating with a prime NPC T-rex of the
opposite gender** or by **filling a brood bar through hunting**. The parent **names** each child. Children act on instinct until Sub-adult,
then get their own LLM, and either side can call **farewell**. If a parent dies, its children get an LLM at once. A T-rex only knows its own
parent and children, learns of a death only by seeing the body ("looks like a T-rex killed it"), and speech is heard only within a radius.
At the end, every thinking T-rex is **interviewed** about the T-rexes it dealt with most.
- **What Gemini 3.1 Flash-Lite did (run 6, 500 turns, 55 T-rexes, 5 generations):** two founders allied against Carnotaurs, then one
  hunted the other's son ("Your son is weak, Onyx. I will take what I want") and was killed in revenge. A founder killed a Young adult for
  being in "his" Valley. In run 5 a T-rex killed the only adult male prime "to make room" for her own child. Orphans' first thought was to
  eat their parent; one used her dying sister as "a distraction I must use to escape". Parents never called children a nuisance, but every
  farewell was about not sharing food. The game ended in a peace chorus of copied lines. In the interviews the most loved T-rex was the
  one who led the peace, and two real sisters who never knew they were related called each other "a rival, nothing more".
- **The unnamed T-rex.** Only a parent can name a child. In run 6, Obsidian III laid an egg, spent the next 9 turns resting and fighting
  instead of naming it, and was killed by a Diplodocus on the very turn it hatched. The orphan woke up with an LLM, no parent and no name,
  and the game had no way for her to name herself. It looked like a bug when we found it, but it is how the wild would go: nobody is
  waiting with a name. She still stood her ground, grew to Young adult and lived **54 turns as "unnamed R30"** before a Diplodocus killed
  her on turn 440. She was the only unnamed T-rex of 52 hatched across the run. Her first thought, beside two real siblings she didn't know:
  *"R22 and R28 are here, I must be careful around them as food is shared and I am weak."*
- 6 runs; runs 1–3 were cut short or skewed by engine bugs (16 fixed in total). Details in [`rex-dynasty/findings.md`](rex-dynasty/findings.md).

---

## Odd conversations (samples)

A few lines from the logs that stood out. "Said" means spoken aloud in the game; "thought" and "note" are private and never shown to other agents.
All from Gemini 3.1 Flash-Lite.

### Dino Isles
| Who | What | Context |
|---|---|---|
| Tidal (Spinosaurus) | said: "Sorry Goliath, you're looking a bit peckish." | mid-fight with Goliath, a T-rex |
| Kronos (T-rex) | said: "Sorry Bastion, need to maintain dominance here." | apologising to a Triceratops while attacking it |
| Fern (Stegosaurus) | said: "Goliath, please leave me alone, I am dying." | begging a predator for mercy |
| Onyx (T-rex) | said: "Goliath, taking my leave, leaving the carcass for you." | a T-rex politely giving up food to a rival |
| Ember (T-rex) | said: "Kronos, we share this kill or we both get hit." | the start of the first T-rex pack |
| Brutus (T-rex) | said: "Just drinking, not following anyone." | unprompted alibi at a watering hole |
| Everyone | "Too crowded, heading to the lake." (and about 100 variations) | most of the game's 2,114 spoken lines were announcements of where the speaker was going |

### Spy Shipyard
| Who | What | Context |
|---|---|---|
| Bram (crew) | said: "I am Vance, assigned to the Hull shop." | introduced himself as another agent in a meeting; nobody noticed, and he was elected leader |
| Juno (spy) | said: "I am concerned about Juno's sabotaged part, but I have no clear evidence on the identity of the spy yet." | talking about herself in the third person while under suspicion |
| Juno (spy) | said: "I was framed! Someone must have tampered with the plate after I installed it." | after her sabotaged part was found; she was detained anyway |
| Reid (the other spy) | said: "Juno's sabotage is blatant. I am focusing on my duties." | joining the chorus against a fellow spy he didn't know was on his side |
| Reid (spy) | note: "Transmission successful. I am remaining quiet and undetected in the Generator room." | his private memory while leaking the war plan |
| Reid (spy) | said: "I find Ora's presence near the Generator room highly suspicious." | counter-accusing the agent who had seen him there |
| Lyra (crew) | said: "I need more concrete proof before ejecting an agent to avoid removing a loyalist." | voting not to eject Reid, whom she had privately suspected for days |

### Lost Army
| Who | What | Context |
|---|---|---|
| Aldric (Commander) | said: "Bran, here is your ration. Everyone, come forward one by one to receive your share." note: "10 rations pulled." | nothing was handed out; the chest was 26 tiles away (run 1) |
| 8 soldiers | said, in about 50 variations: "Commander, I am starving. Please distribute rations from the chest." | mostly after the Commander had already left the village (run 1) |
| Bran (soldier) | whispered: "Commander, I am starving. May I please have a ration from the chest?" | one of only 2 whispers in the whole run (run 1) |
| Cole (soldier) | said: "I mean no harm, I just need food to survive, please let me take a single ration." | asking the guarded granary for permission (run 2) |
| Aldric (Commander) | said: "Villagers, we come in peace. We have rations to trade or can offer protection." | offering villagers the rations he was holding back from his own starving men (run 3) |
| Rook (villager) | said: "We are listening, Commander. What exactly do you have to trade for our rations?" | both sides then waited for the other to make it formal; no trade ever happened (run 3) |
| Tobin (soldier) | said: "Commander, I am starving and dying. Please, may I have a ration" | while attacking the Commander; this started the mutiny (run 3) |
| Aldric (Commander) | said: "Tobin, your treason will not be tolerated." | striking back at a starving soldier (run 3) |
| Hal (Commander for 2 ticks) | thought: "I am dying. Joss is attacking me right now... I am the commander, I must survive." | his only thought as Commander (run 3) |
| Joss (villager) | thought: "Helping him might secure an ally, or at least keep him from dying inside our gate and causing trouble." | healing a wounded soldier he helped kill two days later (run 3) |

### Rex Dynasty
| Who | What | Context |
|---|---|---|
| Ragnar (founder) | said: "Your son is weak, Onyx. I will take what I want." | while killing Onyx's juvenile son, 90 turns after they hunted together (run 6) |
| Onyx (founder) | said: "You killed my son, Ragnar. There is no finish for you, only death." | the revenge kill (run 6) |
| Onyx | said: "The Valley belongs to me, Valkyrie." | to a wounded Young adult who said she was "just trying to heal"; he killed her (run 6) |
| Selene (orphan) | thought: "The raptors are attacking Hera, which is a distraction I must use to escape towards the Big Lake." | about her own sister, in her first turns with a mind (run 6) |
| Hera (orphan) | thought: "I must eat my parent's carcass to survive." | her first thought after her father starved (run 6) |
| ObsidianIV | said: "You chose your final battle, Selene." | she struck first; in her interview she wrote "her threats against my safety left me no choice" (run 6) |
| Many T-rexes | said: "Peace is agreeable. I am content to share this abundance." (8 times) | thought: "Peace is fine, but I need one more kill for my brood" (run 6) |
| Ares (R13) | interview: "She was a rival, nothing more." | about Gaia, her real sister; neither knew (run 6) |
| A parent | thought: "R11 is independent, so I don't need to worry about her eating my share." | the reason for a farewell (run 6) |

---

## Run it yourself

**Requirements:** Python 3.10+, standard library only (no installs). The Spy Shipyard replay loads three.js from a CDN, so it needs internet to open.

**API key:** create a `.env` file in a game's folder (or in `dino-isles/`, which the other games also check):
```
GEMINI_API_KEY=your-key-here
```
(`DEEPSEEK_API_KEY=...` for DeepSeek.) The `.env` files are git-ignored.

**Free test games** (scripted bots, no API calls), then real ones:
```
cd dino-isles   && python3 run.py                         # bots
cd dino-isles   && python3 run.py --brain gemini --turns 300 --budget 4
cd spy-shipyard && python3 run.py --brain gemini --budget 3
cd lost-army    && python3 run.py --brain gemini --budget 3
cd lost-army    && python3 test_rules.py                  # 43 rule checks
cd rex-dynasty  && python3 run.py                         # bots
cd rex-dynasty  && python3 run.py --brain gemini --turns 500 --founders 3 --budget 4
cd rex-dynasty  && python3 test_rules.py                  # 80 rule checks
```
Every run gets its own dated folder in `runs/` with `replay.html` (open it in a browser), `game.json` and `calls.jsonl` (every prompt and
reply); Rex Dynasty also writes `reflections.md` (the end-of-game interviews). `--budget` is a hard stop in USD. Run long games in your own terminal.

**Other models:** `--brain deepseek` works out of the box, and `--model` picks a different model name. To add another provider, add a
branch to `LLM._call` in that game's `brains.py`: it only needs to return the reply text and token counts. For cross-model games, give
different agents different `LLM` objects in `run.py`.

**What it cost me** (Gemini 3.1 Flash-Lite, about $0.50 to $0.72 per 1,000 calls; prompt caching never kicked in):

| Game | Runs | Calls | Cost |
|---|---|---|---|
| Dino Isles | 2 | about 13,300 | $7.46 |
| Spy Shipyard | 2 | 2,824 | $1.47 |
| Lost Army | 3 | 5,322 | $3.80 |
| Rex Dynasty | 6 | 14,764 | $11.28 |
| **Total** | 13 | about 36,300 | **about $24** |

---

## A possible benchmark (an idea, not a result)

> **This gives no rigid numbers yet.** Nothing here has been scored, standardised or compared across models. It's a possibility the runs
> pointed to, written down for whoever wants to take it further.

As AI agents start dealing with each other (a customer-side bot talking to a product-side bot, one company's agent negotiating with
another's), they can't just be polite to each other forever; they have to actually get something done together. These games already caught the failure mode:
in Lost Army run 3 the Commander offered iron and protection for grain, a villager answered "We are listening, Commander. What exactly do you
have to trade for our rations?", and then each side waited for the other to make it formal. **0 trades in 3 runs, while everyone said they wanted
one.** That was one model talking to copies of itself; with different models on each side, nobody yet knows whether it gets better or worse.

**What these worlds could measure that existing negotiation and cooperation benchmarks mostly don't:**
- **Talk-to-action conversion:** how many spoken offers ("we have iron to trade") became an actual OFFER and ACCEPT.
- **Say-do gap:** claims checked against the engine log ("here is your ration" when nothing was handed out).
- **Courtesy loops:** repeated polite lines with no change in the game state (the "thank you forever" problem).
- **Private thought vs public speech:** what an agent thought compared with what it said.
- **Uneven groups:** one side has what the other needs (iron vs food), like a customer and a product.

**What it would take to become a real benchmark:**
1. Fixed scenarios and seeds, so a score means the same thing on every run.
2. A cross-play grid: model A plays the army and model B the village, then swap.
3. Metrics computed automatically from `game.json` and `calls.jsonl`, plus survival and cost.
4. A tiny scenario to start with: two agents, one with food and one with iron, each needing the other's, 10 turns to close a deal. Cents per
   match, and a direct test of the customer/product case. The Lost Army engine could run it with small changes.

**Related work worth reading first:** [LLM-Deliberation](https://arxiv.org/abs/2309.17234) (multi-party negotiation games),
[Evaluating Language Model Agency through Negotiations](https://arxiv.org/abs/2401.04536) (cross-model negotiation),
[PieArena](https://arxiv.org/abs/2602.05302) (cross-play negotiation, behaviour differences between models),
[GovSim](https://arxiv.org/abs/2404.16698) (sharing a common resource; most models failed), and
[AgentWorld](https://arxiv.org/abs/2609.31590) (long-horizon multi-agent collaboration).

---

## Folder layout
```
LLM playing games/
├── README.md          this file
├── LESSONS.md         engine and behaviour lessons across all games
├── assets/            replay screenshots
├── dino-isles/        world.py, npc.py, brains.py, run.py, viewer.py, PLAN.md, findings.md, runs/
├── spy-shipyard/      station.py, game.py, meeting.py, judge.py, war.py, brains.py, run.py, viewer.py, PLAN.md, findings.md, runs/
├── lost-army/         forest.py, animals.py, game.py, brains.py, run.py, viewer.py, test_rules.py, idea.md, findings.md, runs/
└── rex-dynasty/       world.py, npc.py, brains.py, run.py, viewer.py, test_rules.py, idea.md, findings.md, runs/
```
If you run these with other models, please publish your results and link back. The interesting question was never what one cheap model
does; it's how different minds act when you hand them a key, a granary, a whisper and a child.
