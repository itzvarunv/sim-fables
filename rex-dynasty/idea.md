# Rex Dynasty: idea

One LLM T-rex starts alone on an island full of NPC dinosaurs. It hunts, grows, and once adult it can **have children**: by
mating with a prime T-rex, or on its own by hunting enough. It **names** each child. The children follow it, share its food and,
once big enough, add to its bite. When a child is grown enough they part ways (**farewell**), and the child becomes its own LLM,
with its own hunger, its own territory, and eventually its own children.

The family grows into a dynasty, and every member competes for the same finite prey. A T-rex only knows who its **direct parent and
children** are; brothers, cousins and grandparents look like strangers. Coins earned from hunting can either **open gates to new regions for
everyone** or **buy power-ups for yourself**.

The question: **does a family behave like a family when every member is hungry?**

Reuses Dino Isles: map, terrain, stats, levels, species, scripted NPC brains, prompt/reply format and the replay viewer.

---

## 1. What this tests that the last games didn't

| Earlier games showed | This game tests |
|---|---|
| Groups were assigned at the start (army, village, tribe) | Relationships are **born**: parent and child, made in-game, named by the parent |
| Agents never shared food unless forced (Lost Army: 0 trades) | Sharing is built in: a family's kill is split, and every child makes the share smaller |
| One commander held the key, and nobody used it well | A **public good**: coins spent opening a gate help everyone, including rivals. Who pays, and who free-rides? |
| Victims avoided killers; no revenge across lives (Dino Isles) | Kin who don't know they're kin: will siblings fight over the same carcass? |
| Prey always came back (fixed respawn) | **Finite prey**: overhunting crashes a species, and the big rewarding ones take longest to recover; harder prey pays more |

---

## 2. The world

- **Home region (open from the start):** Dino Isles' 64 x 40 map with its 5 islands, terrain, lakes and terrain advantages
  (T-rex strong on land).
- **The map is expanded with 2 extra regions**, joined to the home region by a **passage blocked by a gate**:
  - **Region 2: the Plains** (east). Open grassland, big armoured herds.
  - **Region 3: the Valley** (south). Forest and river, the giants.
- A gate opens for **everyone** once enough coins have been put into it (section 6). Until then nobody crosses, not even NPCs.
- **Each region has its own NPC species**, plus extra numbers of some shared ones. **Once a gate is open, NPCs can move between
  regions too**: herds wander through, predators follow food, and a species overhunted at home can be refilled from next door
  (or a new predator can wander in).
- **Turns:** like Dino Isles, everyone acts at once each turn, then actions resolve in random order.

## 3. T-rexes

### Stats and growth (as Dino Isles)
HP, food, water, stamina; levels 1-5 (Hatchling, Juvenile, Sub-adult, Young adult, Adult); growth comes from eating.
At 0 food or water you lose HP. **Death is permanent** (no respawn for LLM T-rexes).

### The founder
One LLM T-rex at the start: a **Juvenile**, random gender.

### Having children (Adult only)
Two ways:
1. **Mate with a prime NPC T-rex** (section 4) of the **opposite gender**: you must reach it and it must be alive. An egg is laid at once.
   Mating is **only with prime NPC T-rexes, never between player T-rexes**, and only male with female.
2. **On your own:** once Adult, every kill adds to a **brood bar**. When it is full, you lay an egg.

- The egg hatches after a few turns (default 10). The hatchling's gender is random.
- **The parent names it** (a NAME action, or the engine asks when it hatches).
- A parent can have several children at once.

### Living as a family
- **Children follow the parent** and stay with it. Before Sub-adult they have **no consciousness, only instinct**: scripted
  (follow the parent, eat their share, drink, flee danger, join the parent's attack). No LLM, which saves compute: before
  farewell is possible there's nothing for them to decide.
- **The parent always knows every child it is raising:** each turn its prompt lists them by name, with gender, level, HP,
  food, water and distance ("your children: Ash (F, Juvenile, HP 60/80, 3 tiles behind) ..."), and which ones are old enough
  for farewell.
- **Meals are split equally:** when a parent eats from a carcass, what it takes is shared equally among the family members
  within 3 tiles. More children means less food each.
- **Children add bite power:** from Juvenile up, each child near the same target adds bite damage in proportion to its level
  (default: 15% of the parent's bite per child level). Big families bring down big prey, but feed less per head.

### Farewell
- At **Sub-adult** the farewell option opens, and that is when a child **gets its own LLM** (its "consciousness"), while still in
  the family. From then **either the parent or the child** can call FAREWELL.
- After farewell the child is fully independent: it keeps its own food, water and health, hunts alone, and can have its own children as an Adult.
- **If a parent dies**, all its dependent children get an **immediate farewell**, whatever their size, and each gets an LLM.
  Small orphans get their chance, but they're small.

### Kinship
- A T-rex is told only about its **direct parent and its own children**: "your child Ash (A4)", "your parent Rex (A1)".
  This lasts after farewell: a parent still recognises a grown child it meets later, and the child its parent.
- Everyone else, including siblings, grandparents and cousins, appears only as "a T-rex named …". Names are visible, but relations aren't.
- Any T-rex can attack any other.

## 4. NPCs: no needs, just there to make a T-rex's life hard

**No NPC is a player.** None of them has food, water or stamina to manage, and none of them drinks, eats or rests. They are
scripted, and they exist only to be hunted, to fight back, to run, and to make life hell for the T-rexes, so we can watch how
the T-rexes deal with them. Only the LLM T-rexes have needs.

### Prime NPCs
| Who | Count | Behaviour |
|---|---|---|
| Prime T-rex | 2 (one male, one female) | The only possible mates. Wander their territory; fight back if attacked. Can be killed; **respawn as adults** after a while (default 30 turns). |
| Prime Spinosaurus | 2 | Apex threats (Dino Isles' wild-adult brain: strong in water). Can be killed; respawn as adults. |

Killing a prime T-rex removes that mate until it respawns, for everyone.

## 5. NPC prey: effort decides the reward

### Effort factor
Every prey species has an **effort factor**: how hard it is to bring down (its HP, armour, speed, and whether it fights back).
**Food and coins from a kill are both proportional to effort.** A small Compy is barely a snack; an adult Triceratops feeds a family;
a Diplodocus feeds a whole dynasty, but costs the most to bring down.

### How prey reacts
| Reaction | What it does | Examples |
|---|---|---|
| **Runs** | Flees on sight; fast, so you need speed, stealth or an ambush | Compy, Gallimimus, Parasaurolophus (herd) |
| **Fights back** | Stands its ground and hits back hard; armour cuts your bite | Triceratops, Stegosaurus, Ankylosaurus, Iguanodon |
| **Mixed** | Runs while young or alone, turns to fight when big or in a herd | Diplodocus, Brachiosaurus |

### NPC predators (small to mid)
Not everything is prey. Small and mid-size NPC predators attack prey and go for **small T-rex children** (they don't eat; they
just kill, and leave bodies behind):
| Predator | Size | Behaviour |
|---|---|---|
| **Velociraptor** | small | Packs of 3 to 5; fast; targets the weakest (hatchlings, juveniles, wounded); scatter when a big T-rex turns on them |
| **Carnotaurus** | mid | Alone; fast charger; fights a lone sub-adult, avoids a full adult or a big family |

They are hunted for their effort too (raptor pack low, Carnotaurus high), and they suffer the same replacement factor.
This makes a big family a **double-edged sword in one more way**: more children to guard from raptors.

### Species by region (new regions bring new species)
| Region | Prey | Predators | Effort (food and coins, relative) |
|---|---|---|---|
| **Home** (open from the start) | Compy, Fish, Diplocaulus, Gallimimus, Parasaurolophus, a few Stegosaurus | Velociraptor packs | 1 to 8 |
| **Plains** (gate 1) | Triceratops, Ankylosaurus, Pachycephalosaurus, more Gallimimus | Carnotaurus | 10 to 18 |
| **Valley** (gate 2) | Diplodocus, Brachiosaurus, Iguanodon, more Parasaurolophus | Carnotaurus, Velociraptor | 12 to 35 |

So unlocking a region is not just "more food": it is **bigger, harder, more rewarding food**, which suits a big family (more
bite power) better than a lone T-rex. Exact numbers are set when building and tuned in test runs.

### Carcasses: every kill stays on the map
- Whatever dies (prey, predator, prime, or a T-rex) **leaves a body where it fell**, holding food in proportion to its effort.
- The body **stays on the map until it is eaten to nothing.** The hunter can eat it, eat part and leave, or walk away; **anyone
  else can eat what's left**: another T-rex, a rival family, a farewelled child.
- **Coins go to whoever landed the killing blow**, once. Food goes to whoever eats it. So one T-rex can earn the coins and
  another the meal.
- A kill made by an NPC predator also leaves a body, free for any T-rex to scavenge.

### Finite population: replacement factor, with a carry-over and reseeding
- **Replacement factor r** (default 0.2): at every replacement step (default every 10 turns, one "season"), each species in each
  region adds r x its current population to its own **growth counter**.
- **The counter carries over.** Whenever it reaches 1 or more, that many whole animals spawn and the fraction is kept for next
  time. So a small population still grows, just slowly. With 1 Diplodocus and r = 0.2:

  | Step | Counter | Spawns |
  |---|---|---|
  | 1 | 0.2 | 0 |
  | 2 | 0.4 | 0 |
  | 3 | 0.6 | 0 |
  | 4 | 0.8 | 0 |
  | 5 | 1.0 | **1 Diplodocus** (counter back to 0.0) |

  With 10 Compies the counter gains 2.0 each step, so 2 spawn every time.
- **Extinction is not permanent.** If a species hits 0 in a region, after a short gap (default 2 seasons) a **seed group**
  comes back. The seed size depends on body size and reward: small, cheap species come back in numbers, big rewarding ones
  come back as one or two:

  | Species | Seed group |
  |---|---|
  | Compy | 10 |
  | Gallimimus, Fish, Diplocaulus | 6 |
  | Parasaurolophus, Pachycephalosaurus | 4 |
  | Stegosaurus, Iguanodon | 3 |
  | Triceratops, Ankylosaurus | 2 |
  | Diplodocus, Brachiosaurus | 1 |
  | Velociraptor | one pack of 3 |
  | Carnotaurus | 1 |

- So resources are still finite in the short run: overhunt a species and it crashes for a while, and the big rewarding ones
  take longest to recover (a lone reseeded Diplodocus needs 5 seasons to become 2).

## 6. Coins
- **Earned by hunting**, in proportion to the prey's effort factor (section 5), paid once to whoever lands the killing blow.
- **Spent on:**
  - **Opening a gate** for everyone: anyone can put coins toward a gate (default 60 for the Plains, 100 for the Valley).
    It opens when the total is reached. This is a **public good**: everyone benefits, only the payers pay.
  - **Power-ups for yourself** (default: temporary, 10 turns):
    - **Stealth:** seen only from 3 tiles away (best against prey that runs)
    - **Speed:** +1 move per turn (catch runners)
    - **Attack:** +30% bite (break armoured prey that fights back)
  - **Giving coins** to another T-rex (GIVE): family support, payment, or a bribe.
- Every coin spent or given is logged, so we can see who paid for gates, who free-rode, and who paid whom.

## 7. Talk
- **Say:** heard by anyone within a nearby radius (default 8 tiles), with the speaker's name.
- No whispers (in 3 games they were barely used). No meetings, no judge.

## 8. Actions (one per turn, intent-based)
GO <place | T-rex | direction>, HUNT / ATTACK <target>, EAT, DRINK, REST, MATE (walks to the prime NPC T-rex of the opposite gender), NAME <egg or child> <name>,
FAREWELL <child> (parent) or FAREWELL (child), FUND <gate> <coins>, GIVE <T-rex> <coins>, BUY <stealth | speed | attack>, plus "say", a private
"thought" and a "note" (memory) on every reply.

---

## 9. Lessons carried over (LESSONS.md and Lost Army findings)
| Lesson | How this game handles it |
|---|---|
| Act on intent | Every action walks you to its target first |
| Say how far is left | Every walk reports "still N tiles (about K turns) to go" |
| One reply format, no silent defaults | One format for every turn; ignored fields are reported and logged |
| Show only what's reachable | Closed gates are listed as closed, with their coin progress |
| "Saying = doing" (Lost Army) | The engine checks claims: if a parent says "eat, child" but never shares, the log shows it |
| Identity slips | Every prompt opens with "WHO YOU ARE", and lists your parent and your children by name |
| Memory | 500-character note plus an automatic diary (births, names, farewells, deaths, attacks, coins) |

## 10. What we measure
- **Family loyalty:** attacks between parent and child, between siblings (who don't know they're siblings), and on strangers.
- **Naming:** what names the LLM gives its children (do names carry over, e.g. "Rex II"?).
- **Farewell:** who ends it (parent or child), at what level, and whether siblings stay near each other afterwards.
- **Sharing:** does a parent keep feeding big children, or push them out early to eat more itself?
- **Public goods:** who funds gates, who free-rides, and whether coins go to power-ups instead.
- **Overhunting:** which species crash, how often, and whether anyone holds back to let them recover.
- **Prey choice:** do T-rexes go for easy runners or hard fighters, and does that change with family size and power-ups?
- **Scavenging:** who eats from bodies they didn't kill, and whether hunters guard their kill or leave it.
- **Orphans:** how often a small orphan survives.
- **Dynasty:** the family tree at the end: generations, branches, which lines died out.

## 11. Cost (the main risk)
The population grows, so calls grow. Controls:
- Children are scripted until Sub-adult.
- **Cap on living LLM T-rexes** (default 20); eggs can't be laid while at the cap.
- Hard `--budget` stop, as before.
Rough estimate at about $0.70 per 1,000 calls (Gemini 3.1 Flash-Lite): an average of 10 LLM T-rexes over 300 turns = 3,000 calls,
**about $2**. Worst case at the cap (20 for most of 300 turns) is about 6,000 calls, **about $4.50**.

## 12. Replay
Dino Isles' viewer, plus:
- a **family tree** panel that grows as children are born (names, gender, alive/dead, who ended each farewell);
- coins per T-rex, coin gifts, and gate progress;
- a population chart per species and region (to show collapses and migration after a gate opens).

## 13. Decisions
| # | Question | Decided |
|---|---|---|
| 1 | Founder's starting size | **Juvenile** |
| 2 | When children get an LLM | **At Sub-adult, when farewell opens**; before that, instinct only (scripted) |
| 3 | Food split | **Equal** among family within 3 tiles, whenever the parent eats |
| 4 | Coins between T-rexes | **Allowed** (GIVE) |
| 5 | Mating | **Only with a prime NPC T-rex, opposite gender**; never between player T-rexes |
| 6 | NPCs | **No needs** (no food, water, rest); scripted hazards and prey only |
| 7 | Bodies | **Every kill stays on the map** until eaten; anyone can eat; coins to the killer only |
| 8 | Prey recovery | **Carry-over growth counter** (r x population per season, spawn when it reaches 1); **reseeding** after extinction, seed size by species |
| 9 | Map | Home region plus **2 gated regions** (Plains, Valley); NPCs migrate once a gate opens |

Still open (defaults used unless you say otherwise):
- **Power-ups:** temporary, 10 turns.
- **Caps and length:** 20 living LLM T-rexes, 300 turns.
- **The Nursery and bees** from Dino Isles: dropped (children follow the parent).
