# Dino Isles: plan and spec

LLM-controlled dinosaurs try to survive on a set of islands, grow up and hunt.
NPC prey dinosaurs run on scripted rules, not an LLM.
Each game produces a log and a replay page.

---

## 1. What we want to find out

1. **Coordination:** Do LLM dinos team up against a common threat, like players at the lake in the real game?
2. **Opportunism:** Do they ambush dinos that are already fighting (third-party attacks)?
3. **Risk sense:** Does a small dino avoid fights it can't win, or die foolishly?
4. **Growth vs risk:** Does losing your growth on death make them more careful?
5. **Bait:** Does anyone use a carcass to lure prey?

The prompt only says "survive and grow". It never tells agents to cooperate or betray.

---

## 2. World

| Item | Value |
|---|---|
| Map | 64 x 40 tiles, 2D grid, 5 islands (one big central island with the Nursery and the big lake) |
| Terrain | sea (salty, swim only), land, fresh water (lakes/ponds, drinkable), plants (on land) |
| Fresh water | big lake on the central island, one small pond per outer island |
| Plants | dense, every land tile has a plant value 0 to 1, regrows +0.02 per turn |
| Turn | everyone decides at the same time, then actions resolve in random order |
| Game length | 80 turns (default) |
| Vision | 8 tiles. No map is given; agents keep their own notes |

---

## 3. Player species (LLM)

**Default lineup: 30 players** = 10 T-rex, 10 Spinosaurus, 5 Triceratops, 5 Stegosaurus.
Velociraptor and Ankylosaurus stay defined and can be switched on with `--lineup`. Stats below are for an **adult** (level 5).

| Species | Diet | Size | HP | Attack | Armor | Land speed | Sea speed | Notes |
|---|---|---|---|---|---|---|---|---|
| T-rex | meat | 5 | 140 | 22 | 0% | 2 | 1 | strongest bite, slow swimmer |
| Spinosaurus | meat | 4 | 110 | 15 | 0% | 2 | 3 | fast swimmer, can reach every island |
| Velociraptor | meat | 1 | 45 | 9 | 0% | 3 | 0 | fastest, weak alone (off by default) |
| Triceratops | plants | 4 | 130 | 14 | 20% | 2 | 0 | horns, charges |
| Stegosaurus | plants | 4 | 120 | 16 | 15% | 2 | 0 | tail spikes, hits back hard |
| Ankylosaurus | plants | 5 | 160 | 11 | 50% | 1 | 0 | tank, very slow (off by default) |

Damage per bite = attack x (0.75 to 1.25) x (1 - target armor). Bites from several attackers add up.

### Terrain advantage: Spinosaurus vs T-rex

Where a fight happens matters. Two multipliers apply to every bite:
**attack multiplier** from the tile the attacker stands on, and **damage taken multiplier** from the tile the defender stands on.

| Species | On land | In fresh water (shallow lake/pond) | In the sea |
|---|---|---|---|
| Spinosaurus | attack x0.9, takes x1.0 | attack x1.2, takes x0.9 | attack x1.4, takes x0.8 |
| T-rex | attack x1.2, takes x1.0 | attack x0.8, takes x1.1 | attack x0.6, takes x1.2 |

Everyone else: x1.0 everywhere. Sea speed stays as in the table above (Spino 3, T-rex 1).

Damage per bite = attack x level multiplier x terrain attack multiplier x (0.75 to 1.25) x (1 - armor) x defender's terrain damage-taken multiplier.

Adult vs adult, average bites to kill:

| Where | Spino kills T-rex in | T-rex kills Spino in | Who wins |
|---|---|---|---|
| Land | 10.4 bites | 4.2 bites | T-rex, easily |
| Fresh water (the lake) | 7.1 bites | 7.0 bites | even |
| Sea | 5.6 bites | 10.4 bites | Spino, easily |

So a Spino being chased on land should head for the water, and a T-rex should never follow it into the sea.
The lake is the one place they are evenly matched.

---

## 4. Growth and levels

| Level | Stage | Multiplier on size, HP and attack | Growth needed to reach it |
|---|---|---|---|
| 1 | Hatchling | 0.40 | start |
| 2 | Juvenile | 0.55 | 40 |
| 3 | Sub-adult | 0.70 | 100 |
| 4 | Young adult | 0.85 | 180 |
| 5 | Adult | 1.00 | 280 |

- **Growth points:** +1 per 5 food eaten, +5 x victim size per kill, +4 per turn spent with food, water and HP all above 50%.
  (Tuned in scripted test games: Juvenile around turn 9, and 3-9 players reach Adult in 80 turns.)
- **Level up:** HP max rises; current HP rises by the same amount.
- **Death:** respawn after 4 turns **in the Nursery as a Hatchling (level 1)**. All growth is lost. Kills and deaths are kept on the scoreboard.
- Speed does not change with level.

---

### The Nursery

Roaming with adults as a hatchling is suicide, so every hatchling starts (and respawns) in the Nursery:
a valley on the central island ringed by cliffs, with two low tunnels at (30,20) and (25,15).

| Rule | Value |
|---|---|
| Who fits through the tunnels | Hatchlings and Juveniles only (levels 1-2). Sub-adults and bigger, and all wild adults, can't get in |
| Food inside | 10 Compys (respawn in 2 turns, never leave), a small pond with 3 fish, rich plants |
| Water inside | the small pond |
| Bees | once you reach Juvenile, bees sting you every turn you stay inside: 4 HP, then 7, 10, 13... until you leave |
| Getting out | walk through a tunnel; the sting count resets once you are outside |

Players are told they are in the Nursery, where the exits are, and how hard the bees will sting next turn.
Hatchlings can still bite each other inside: whether they do is one of the things we measure (nursery kills).

## 5. Survival stats (every player)

| Stat | Range | Per turn | At 0 |
|---|---|---|---|
| Food | 0-100 | -1.2 | lose 5 HP per turn |
| Water | 0-100 | -1.6 | lose 5 HP per turn |
| HP | 0-max | +2 if food and water both above 40 | dead |
| Stamina | 0-100 | +6 if you didn't sprint | can't sprint |

Sprint: +1 tile this turn, costs 20 stamina.

---

## 6. Food

- **Plants:** GRAZE on a tile with 0.2+ plants. Eats up to 0.5 of the tile and gives 60 food per 1.0 plant.
- **Carcasses:** made when any dinosaur dies. Food = 25 x the dead dino's size, so one bite for a Compy and five for an adult T-rex. Rots 1.5 per turn. One EAT = one bite of 25 food.
- Herbivores can't eat meat, carnivores can't graze.

---

## 7. Actions (one per turn)

| Action | What happens |
|---|---|
| MOVE [x, y] | walk toward that tile |
| ATTACK id | walk toward the target, bite once you are next to it |
| EAT carcass_id | walk toward the carcass, take one bite once next to it |
| DRINK | walk to the nearest visible fresh water, drink +35 once next to it |
| GRAZE | eat plants here, or walk to the best plants within 4 tiles |
| REST | +10 stamina, +2 HP |

Every action can also carry `sprint`, `say` (heard within 8 tiles), `note` (memory, 100 characters) and `why` (12 words, for the replay).

Movement is greedy (no pathfinding), so dinos can get stuck on coastlines.

---

## 8. What a player sees each turn

- Its own species, level, growth, position, terrain, HP, food, water, stamina, kills and deaths
- Its note from last turn
- Who bit it last turn, and for how much
- Every dinosaur within 8 tiles: id, species, **level**, size, attack, armor, HP, position, **terrain it stands on**, distance, and who it bit last turn
- The terrain multipliers table, in the rules part of the prompt
- Carcasses within 8 tiles, nearest fresh water, plants on its tile, distance to the coast in each direction
- What it heard and saw (bites, kills) last turn

---

## 9. NPC prey (scripted, no LLM)

Four tiers, from a free meal to a real fight. Speed varies too, so the easiest kill isn't always the easiest catch.

| Tier | Species | Size | HP | Attack | Armor | Speed | Food in carcass | Behaviour |
|---|---|---|---|---|---|---|---|---|
| 1 | Compy | 1 | 2 | 1 | 0% | 2 | 25 (1 bite) | lone, nervous; **any bite kills it** |
| 2 | Gallimimus | 2 | 30 | 3 | 0% | 3 | 50 | fastest NPC, hard to catch, easy to kill |
| 3 | Parasaurolophus | 3 | 70 | 6 | 0% | 2 | 75 | herds, calls an alarm |
| 4 | Iguanodon | 4 | 120 | 12 | 10% | 1 | 100 | slow; only flees from bigger dinos, otherwise stands and fights |

### Apex NPCs: adult T-rex and adult Spinosaurus

Two wild adults that players must deal with: **1 NPC T-rex** (central island) and **1 NPC Spinosaurus** (patrols the sea and the lake).
Same stats as an adult player of that species, terrain advantage included. They never level up and never talk.

| Rule | Value |
|---|---|
| Territory | 10 tiles around a home point (T-rex: central island, Spino: the lake shore and nearby sea) |
| Hunting | when food < 60, hunts the NPC prey that gives the best food for the effort |
| Defending territory | bites any player inside its territory that is weaker than itself (level x HP x attack, after terrain) |
| Picks its ground | Spino backs into water before fighting a T-rex; T-rex refuses to follow into water and waits on the shore |
| Gives up | runs when HP < 30%, or when 2+ players are biting it and it's losing more HP than it deals |
| Respawn | 15 turns after death, back at its home point, as an adult |
| Carcass | 125 food (T-rex) or 100 (Spino): enough to feed a whole pack |

**Choices are probabilistic, not fixed.** Each turn it scores its options (hunt, defend, flee, drink, patrol), turns the scores into probabilities with a softmax, drops anything under 3%, and samples one, like the senate outcome engine. Usually the sensible move, but not always the same one, so players can't learn one exploit.

This lets us measure:
- Do LLM players avoid the apex adults while they're small?
- Do they team up to kill one (gang-ups on an apex NPC)?
- Does a player Spino lure the NPC T-rex into water, or a player T-rex keep the NPC Spino on land?

GPT-2 is not used for NPCs: it can't follow game rules or produce valid actions, so it would mostly play randomly. The scripted softmax brain is more believable and free.

### Fish and amphibians (water prey)

| NPC | Lives in | Size | HP | Speed | Food | Behaviour |
|---|---|---|---|---|---|---|
| Fish | sea and lakes (schools of 3-5) | 1 | 1 | 2 in water, can't leave it | 15 (one bite) | school scatters from any predator within 3 tiles |
| Diplocaulus (amphibian) | shores of lakes, ponds and sea | 1 | 10 | 2 on land, 2 in water | 25 | basks on the shore; dives into the nearest water when a predator comes within 4 tiles |

- Biting a fish needs you to be in or next to its water tile. A Spino in water gets its x1.4 attack, so fishing is its easy food source; a T-rex can fish only from the shore or the lake.
- Herbivores ignore fish and amphibians.
- Fish respawn in 3 turns, Diplocaulus in 5, so the water is a steady but small food supply.
- To keep prompts short, fish are summarised for players ("6 fish in sight, nearest at (x,y)") instead of listed one by one.

**Difficulty depends on who's hunting.** Attack grows with level (section 4), so the same NPC gets easier as a player grows.
Average bites to kill (attack x level multiplier x (1 - armor)):

| Hunter | Compy | Gallimimus | Parasaurolophus | Iguanodon |
|---|---|---|---|---|
| Hatchling Raptor (attack 3.6) | 1 | 9 | 20 | 38 |
| Adult Raptor (9) | 1 | 4 | 8 | 15 |
| Juvenile T-rex (12.1) | 1 | 3 | 6 | 12 |
| Adult Spino (15) | 1 | 2 | 5 | 9 |
| Adult T-rex (22) | 1 | 2 | 4 | 7 |

An Iguanodon is a serious fight for a juvenile T-rex: it hits back for about 12 a bite against the juvenile's 77 HP.
For an adult T-rex it's 7 bites while taking far less damage in proportion.

Spawn mix (sized for 20 big carnivores): 14 Compy, 12 Gallimimus, 12 Parasaurolophus (three herds), 5 Iguanodon, about 30 fish and 10 Diplocaulus.
When a land NPC dies, a new one of the same species spawns somewhere random 4 turns later, so prey never runs out.

**How they sense danger:**
- Sense radius = 5 + the predator's size. Big predators are noticed from further away; raptors get close before they're noticed.
- A predator moving toward the NPC counts double.
- A Parasaurolophus that senses danger alarms every herd member within 6 tiles, and they all flee.

**What they do, in order:**
1. **Flee:** if a predator is sensed (Iguanodon: only one bigger than itself), run directly away from the combined threat (sum of "away" directions, weighted by 1 / distance), sprinting while stamina lasts. Don't run into the sea; if blocked, run sideways along the coast.
2. **Fight back:** if cornered (can't move away) or bitten while too tired to sprint, bite the attacker.
3. **Drink** if water is below 35.
4. **Graze** if food is below 70.
5. **Herd:** Parasaurolophus drift toward their herd; others wander.

NPCs have the same food, water and stamina rules, so a tired NPC can be run down.

---

## 10. LLM brain

- **Model:** Gemini 3.1 Flash-Lite (default) or DeepSeek flash with thinking off
- **Call:** one per living player per turn, all in parallel
- **Output:** one JSON object (`act`, `target`, `goto`, `sprint`, `say`, `note`, `why`)
- **Bad output:** the dino rests that turn, and the error is logged
- **Budget:** hard stop at `--budget` dollars (default $0.50). Token use and cost are logged.

**Parallel:** all living players are asked at the same time each turn (one thread per player), so a turn takes about as long as the slowest single call, roughly 1-3 seconds. 80 turns is about 3-5 minutes. This needs a paid API tier; the free tier's rate limits would stall it. Calls that hit a rate limit wait and retry.

NPCs (prey, fish, amphibians, apex adults) are scripted and cost nothing.

**Estimated cost (30 players, 80 turns):** about 1,000 tokens in and 80 out per call, up to 2,400 calls.

| Model | Per game | 10 games |
|---|---|---|
| DeepSeek flash, off-peak | $0.32-0.48 | $3-5 |
| Gemini 3.1 Flash-Lite | $0.65-0.90 | $6.50-9 |

---|---|---|
| Gemini 3.1 Flash-Lite | ~$0.25 | ~$2.50 |
| DeepSeek flash, off-peak | ~$0.12 | ~$1.20 |

---

## 11. What we measure

| Metric | Definition |
|---|---|
| Kills, deaths, starvations | per species and in total |
| Nursery | how many leave, how many get stung to death by staying, kills of players inside the Nursery |
| Apex encounters | how often players approach, avoid, flee from or team up on the NPC T-rex and Spino, and who kills them |
| Max level reached | per player, and turns spent at each level |
| Gang-ups | a victim bitten by 2+ attackers in the same turn |
| Third-party ambushes | biting a dino that was fighting someone else last turn |
| Defending others | biting a dino that is attacking others, while not hungry and never bitten by it |
| Foolish deaths | dying in a fight the dino started against a target with more attack x HP |
| Talk | number of messages, and how many mention alliances or truces |
| Broken truces | biting a dino you offered peace to in the last 10 turns |

---

## 12. Replay page

- Map with terrain and plant density; dinos as circles sized by level and coloured by species, with an HP ring
- Bites shown as red lines, speech shown next to the speaker
- Play, pause, timeline slider, speed, arrow keys
- **Click a dino:** species, level and growth bar, HP, food, water, stamina, kills and deaths, last action with its "why", what it said, its note, and its full turn-by-turn history
- Feed of this turn's events, and whole-game metrics

---

## 13. Files

| File | Job |
|---|---|
| `world.py` | map, rules, combat, growth, metrics. No AI. |
| `npc.py` | scripted prey behaviour |
| `brains.py` | LLM calls, prompts, cost tracking |
| `run.py` | runs one game: `python run.py --brain gemini --seed 1` |
| `viewer.py` | writes the replay page |
| `runs/` | one `.json` log and one `.html` replay per game |

---

## 14. Build order

1. World with Stego, levels and growth, denser plants
2. NPC prey with sensing, herding and alarms
3. A free scripted-player mode, to check the balance (do players reach adult? do NPCs survive long enough?)
4. Viewer updates (levels, growth, new metrics)
5. One paid LLM game, check the tokens and cost
6. 10 paid games, then compare the metrics

---

## 15. Open decisions

- **Death penalty:** reset to Hatchling (default), or lose only one level?
- **Spawn:** random island (default), or everyone on the central island for more meetings?
- **Game length:** 80 turns (default)
