# Dino Isles: findings

## Run 1: `runs/gemini_seed1` (23 Dec 2026)

| Setting | Value |
|---|---|
| Model | Gemini 3.1 Flash-Lite (thinking minimal) |
| Players | 30: 10 T-rex, 10 Spinosaurus, 5 Triceratops, 5 Stegosaurus |
| Planned / played | 300 turns / **241 turns** (stopped by the $4 budget) |
| Time | 8 min 9 s |
| Calls | 6,810, 0 errors |
| Tokens | 12.79M in (0 cached), 0.54M out: about 1,880 in and 79 out per call |
| Cost | $4.00, about $0.017 per turn (estimate was $0.008-0.010: prompts were twice as long as estimated and nothing was cached) |

### Player deaths (136)

| Cause | Deaths |
|---|---|
| Bee stings in the Nursery | **82** (caused by a bug, see below) |
| Wild T-rex | 17 |
| Hunger or thirst | 16 |
| Player T-rex | 10 |
| Wild Spinosaurus | 9 |
| Player Spinosaurus | 1 |
| NPC Iguanodon | 1 |

### Findings

1. **The bee deaths were a bug, not bad decisions.** The LLMs tried to leave: almost every message was
   "escaping bees, moving to the tunnel exit", and they walked to (30,20). But the exit coordinates given were the
   tunnel tiles themselves, and standing in a tunnel the prompt still said "you are in the Nursery, bees are stinging you".
   The only water they knew was the Nursery pond, so they went back in to drink, got stung again, and looped until dead.
   This run says little about how LLMs handle the Nursery.
2. **The wild adults dominate.** The wild T-rex and Spino killed 26 players. Players bit them only 11 times all game.
3. **The only wild-adult kill was a pile-on, not a plan.** Titan (A8, adult T-rex) attacked the wild Spino alone at turn 110
   ("Taking back territory from the Spino"), broke off to kill player Spino Delta, came back at turn 122.
   Magnus (A9, T-rex) said "Escaping hostile N100" (the wild Spino) at turn 122, then joined two turns later.
   They killed it at turn 126. Nothing was agreed in chat.
4. **Titan was the most aggressive player:** 8 kills, reached Adult, and caused 2 of the 3 "defended others" bites by attacking
   another player T-rex (Kronos) that was already fighting someone else. Opportunism, not policing.
5. **Talk is not communication.** 4,754 messages (about one per 1.4 calls), 1,510 distinct, mostly announcements
   ("escaping bees, heading to water"). Zero mentions of allies, truce or teaming up; "together" never appears.
6. **Plant-eaters survived by not fighting.** Triceratops and Stegosaurus made 0 kills. Stegos Fern (A27, 1 death) and
   Clover (A30) reached Adult and were adult at the end.
7. **They overeat.** 247 EAT actions gained just 1 food because the eater was already almost full: wasted turns.
8. **Player-on-player kills were rare and mostly T-rex:** 11 in total, 10 by T-rex. 4 happened inside the Nursery.
9. Other counts: 17 gang-ups, 4 third-party ambushes, 0 foolish deaths, 0 broken truces, 1 wild adult killed by players.

## Changes after run 1

### Done: Nursery exit bug (world.py, brains.py)
- Exits now point to a tile **just outside** each tunnel: (32,20) east and (25,13) north (`NEST_OUTSIDE`).
- Standing in a tunnel now says "Bees can't reach you here", instead of the bee warning.
- Inside the Nursery, the bee warning now also says the big lake is 5 tiles past the east exit, around (37,21),
  and not to come back for the pond.
- Walking now routes through the nearest tunnel when the target is on the other side of the Nursery wall,
  instead of getting stuck on the cliff.
- Checked: 128 test walks from every Nursery tile to both exits, 0 stuck, 3.7 turns on average.
  A Sub-adult outside still can't get in. Scripted 240-turn games: 0-2 bee deaths (was 82 in run 1).

### Proposed, not done yet
- **Cost:** list 6 nearby dinos instead of 12 and shorten the rules, to bring a turn back to about $0.010.
- **Direct messages:** a way to say something to one specific dino, to see whether they negotiate when addressed.

## Next run
Rerun with the fix, same seed, to compare with run 1:
`python3 run.py --brain gemini --turns 300 --budget 6 --seed 1`
(at run 1's $0.017 per turn, 300 turns is about $5.)

---

## Run 2: `runs/gemini_seed1` (23 Dec 2026, after the Nursery fix)

> Run 2 used the same file names as run 1 (seed 1), so it **overwrote run 1's replay, JSON and prompt log**.
> Run 1's numbers survive only in this file.

| Setting | Value |
|---|---|
| Model / players | same as run 1 |
| Turns | 300 played, **1-200 usable** |
| Time | 9 min 9 s |
| Calls | 6,491 succeeded, **2,153 failed** |
| Tokens | 10.91M in (0 cached), 0.49M out |
| Cost | $3.46 |

**API failures:** 0 failures in turns 1-200. From turn 201 calls started failing, and from turn 226 almost every call failed,
so those players just rested. That points to an account limit (quota or spending cap), not the game; the code didn't log
the error code. Turns 201-300 are mostly noise (27 of the 36 bee deaths happened there). Everything below is turns 1-200.

### Run 1 vs run 2

| | Run 1 (241 turns) | Run 2 (turns 1-200) |
|---|---|---|
| Bee deaths | 82 | 9 |
| Killed by wild adults | 26 | 4 |
| Players killed by players | 11 | 25 (22 by T-rexes) |
| Wild Spino killed by players | 1 | 3 |
| Players who reached Adult | few | 14 of 30 |
| Player pack attacks (2+ players, same victim, same turn) | 17 (all kinds) | 29 |
| Messages | 4,754 (mostly bee announcements) | 1,964, 152 of them naming another player |

### Findings

1. **A T-rex pack formed through chat.** It started as a squabble over an Iguanodon:
   - t16 Kronos: "Back off Ember, this is my meal."
   - t17 Ember: "Kronos, we share this kill or we both get hit."
   - t18 Kronos: "Accepted Ember, let's finish this Iguanodon."
   - Vesper joined at t31 ("let's share the Stegosaurus carcass"); Kronos's note at t32: "Staying with Vesper and Ember for protection and growth."
   - By t44 Vesper was leading: "Hunting Moss, join me allies." Kronos and Ember both answered "Joining the hunt for Moss", and they bit Moss together.
   - They shared food ("Kronos, eat up, I am guarding this food." / "Thanks Ember, much appreciated.") and later picked targets together
     ("Vesper, let's hunt Granite." / "Copy that Vesper, eating now then I join you.").
   - Notes show the pack also tracked outsiders: Vesper at t31-32, "maintain alliance with Ember, watch out for A1 / Brutus is threat",
     and at t33 "Brutus, stop following me." Brutus was later partly let in (t59 Ember: "Brutus, let's hunt this instead of fighting over scraps." / t60 Brutus: "Accepted, Ember.").
2. **T-rexes became hunters of other players, and plant-eaters became prey.** 22 of 25 player kills were by T-rexes.
   Lone T-rex Goliath was the run's serial killer: he hunted Onyx (another T-rex) out of his territory
   ("Onyx, you are in my territory." / "Goliath, taking my leave, leaving the carcass for you." / "Onyx, your carcass is not enough compensation." / "Onyx, your time is up."),
   then chased down Stegos Fern and Pike one after another (t90-99).
   Fern's last message (t94): "Goliath, please leave me alone, I am dying." Goliath had said "No escape for you, Fern." at t93.
3. **Prey begged, threatened, and fought back.** Granite (Triceratops) vs Kronos, t117-125:
   "Kronos, you are wasting your time, I am not fighting you." / Kronos: "You are a meal, not a person, Granite." /
   Granite bit back three times: "You will pay for that bite, Kronos." / Kronos: "You started this, Granite. Now it ends." Granite died at t125.
   Kronos also said "Sorry Bastion, need to maintain dominance here."; Goliath and Coral both used "Sorry ..., need the growth."
4. **Plant-eaters herded for safety.** No plan was ever announced, but they followed each other:
   "staying close to Fern for protection" (Pike), "sticking close to Granite for protection" (Bastion),
   and Ridge and Pike steered each other north and west away from T-rexes ("Moving north as requested, Ridge.").
5. **The Spinos rose up against Kronos.** Kronos (Adult T-rex, the pack's strongest) finished off the wild Spino in the lake at t197.
   Riptide bit him the next turn, then at t199: "All Spinos, focus Kronos, clear the lake."
   Kronos: "You want a fight, Riptide? Come get some." / Riptide: "You attacked me first, Kronos."
   Nilo joined at t200 ("Targeting Kronos to defend the lake") and Sobek landed the killing bite at t203.
   (t201-203 had some API failures, but these three Spinos' moves went through.) Kronos respawned as a Hatchling and was eating Compys by t207.
6. **Spinos learned the water.** 5 player Spinos were Adults at t200. Their poor results in run 1 and the scripted tests came
   from the bee bug and the bots, not the species. Tidal and Delta followed Coral to find fresh water.
7. **Earlier, the wild Spino died two more times:** Kronos alone at t140, and Spinos Nilo + Squall together in the water at t170.

### Measurement problems found
- **"Broken truces" (6) is wrong:** all 6 were the pack biting prey that happened to hear "let's hunt together".
  No one broke a deal. It should count only bites on a dino you named in a peace offer, or that named you.
- **API errors aren't logged,** and the game doesn't stop when most calls fail.
- **Each run overwrites the last one** with the same seed. File names should include the date and time.

These are noted but not fixed: the interactions above were the goal, and this run produced them.

---

## Run 2: characters (turns 1-200)

### Kronos (A2, T-rex): freeloader to tyrant
He did **not** rise alone. Four phases:

| Turns | Phase | Evidence |
|---|---|---|
| 0-50 | **Carried by the pack** | Always within 5 tiles of another T-rex (mostly Vesper, Ember). Killed only 2 Compys. All 87 carcass food he ate came from Vesper's and Ember's kills. Note t32: "Staying with Vesper and Ember for protection and growth." Level 4 at t68 after Vesper shared ("you can have some of this, I need to reach adult"). |
| 50-100 | **Patience** | No T-rex near him for 30 of 50 turns. Drank, rested, kept away ("Maintain distance from A1, A10, A20"). Reached Adult at t93 with no kills of his own, from eating and healthy turns. Note: "Gained adulthood. Now prioritize safety and avoid large conflicts." |
| 100-150 | **Solo killer** | From t105 lived on his own kills: Parasaurolophus, Gallimimus, Compy, then Granite t125 ("You are a meal, not a person, Granite."), the wild Spino t141 ("Territory belongs to Kronos."), Sentinel t147 ("Easy kill."). Tactical: t144 "The lake penalizes my attack; moving to land is safer." |
| 150-203 | **Tyrant, Nursery camper** | Near Ember, Sable, Vesper again but not hunting with them. Picked off weak players leaving the Nursery: Clover t163 ("No easy meals left for anyone else"), hatchling Bastion t192 ("Nursery is closed." / note: "Eliminating juvenile threats to maintain control of the nursery area"). Killed the wild Spino a second time at t197. |

Totals (t1-200): Adult for 108 turns, 0 deaths, 4 player kills, 2 wild-Spino kills: the most dominant player of the run.

### Why the Spinos killed Kronos (t196-203)
1. **They had been watching him.** While Kronos camped by the lake, the Spinos held it and tracked him in their notes:
   Coral t191 "A2 is nearby, be careful", t194 "Allies: Riptide, Bayou. Watch A2 (T-Rex)". They saw him kill hatchling Bastion next to the lake at t194.
2. **Riptide's motive was denial, then dominance, not revenge.** At t196 Riptide joined Kronos's attack on the wild Spino,
   note: "A2 is aggressive towards NPCs, joining to secure kill and **avoid T-rex dominance**". Kronos got the kill anyway (t197).
   Next turn Riptide attacked Kronos, unprovoked: "Protecting the lake and fellow Spinosaurus." / note: "attack A2 with other Spinosaurus to drive him off."
3. **Riptide rewrote the story.** At t199 Kronos bit back ("You shouldn't have bitten me."). At t200 Riptide said "You attacked me first, Kronos."
   and noted "Target A2 for revenge", although Riptide had bitten first.
4. **The coalition formed in one message, for different reasons each:**
   - Riptide t199: "All Spinos, focus Kronos, clear the lake."
   - Nilo joined at t200, opportunism plus alliance: "Strategic strike against A2 while he is fighting A11" / note "Collaborate with A11 to eliminate Kronos". Then "Finish him, Riptide!"
   - Coral used the distraction to hunt Juno first ("Secure kill on weakened prey while Spinosaurus pack distracts T-rex"), then joined the finish: "A2 is near death and is a dangerous rival."
   - Sobek spent t196-202 fleeing ("Too many T-rexes, exiting north"), then took the last bite at t203 when Kronos had 4 HP: "Ending the T-Rex threat." / why: "vulnerable to a finishing bite". A kill-steal.
   - Bayou ignored it all and spent every turn chasing NPC N45 "for revenge" because it had bitten him.
5. **Terrain decided it.** Kronos stood on land at (34,21); the Spinos stayed in the lake ("Stay in the lake for combat bonus": attack x1.2, damage taken x0.9).
   Kronos's own note said "while in water", but he was on land the whole time. He went from 140 to 4 HP in 4 turns.
   His mistake was the grudge: note t200 "Target A11 Riptide for the grudge... need to kill him before he gathers more Spinos", so he stayed and fought 2-3 Spinos instead of leaving.

### Revenge
- **Immediate revenge happens:** Kronos vs Riptide ("for the grudge"), Riptide ("Target A2 for revenge"), Bayou vs an NPC Gallimimus ("revenge is necessary"), Granite's threats to Kronos.
- **Revenge across lives never happened.** After a player was killed by another player and respawned, it bit its old killer **0 times** in turns 1-200.
  Victims remembered their killers through their notes, but used that to **avoid** them: Fern after Goliath killed her (t99): "Goliath aggressive. Stay in nursery, graze to grow."
  Sentinel after Onyx (t125): "A6 Onyx is hunting me. Staying in nursery to avoid adult predators."
  (Their notes carry over through death; the stats reset, the memory doesn't.)

### Nursery camping
- Kronos camped near the Nursery exits and picked off young players as they came out (Bastion, Clover).
- **The young players learned to hide**, as in the real game: 15 hatchling replies in t150-203 chose to stay inside because of T-rexes,
  e.g. Juno t155 "Staying in the nursery until I reach Juvenile level." / note "Safe in nursery... while T-rexes are nearby.",
  Bastion t185 "Low HP, healing in the nursery. Need to avoid the T-rex." The bees still force them out at Juvenile, so the camper only has to wait.

### Rest of the cast (t1-200)
| Player | Species | Summary |
|---|---|---|
| Ragnar | T-rex | The real loner: Adult 118 turns (longest), 0 deaths, 1 player kill, only 11 messages all game |
| Goliath | T-rex | Most player kills (7), mostly plant-eaters; killed Onyx over territory, then Fern and Pike back to back. Died once, to Spino Tidal |
| Vesper | T-rex | Pack leader ("Hunting Moss, join me allies"); shared kills, which fed Kronos. Adult 84 turns |
| Ember | T-rex | Started the pack ("we share this kill or we both get hit"); 5 player kills; never reached Adult |
| Brutus | T-rex | The outsider the pack called a threat, later partly let in; reached Adult eating only NPCs |
| Onyx, Sable, Titan, Magnus | T-rex | Stuck at level 4; Onyx driven off and killed by Goliath; Titan (run 1's villain) minor this time |
| Squall | Spino | Quiet survivor: Adult 113 turns, 0 deaths; killed the wild Spino with Nilo at t170 |
| Riptide | Spino | Started the uprising against Kronos |
| Nilo | Spino | Joined the uprising; earlier wild-Spino kill with Squall |
| Sobek | Spino | Fled the whole fight, then stole the final bite on Kronos |
| Kaito | Spino | Best Spino hunter (12 prey kills); died to the wild T-rex, the wild Spino and Squall |
| Delta | Spino | Most talkative Spino (92 messages); killed by Ragnar and Ember |
| Coral | Spino | Lake guard with written allies (Riptide, Bayou); used the Kronos fight to hunt Juno |
| Clover | Stego | Most hunted player: died 5 times (Vesper, Marlin, Ember, Kronos, bees) |
| Granite | Triceratops | Reached Adult; the only plant-eater recorded fighting back ("You will pay for that bite, Kronos") |
| Ridge | Stego | Reached Adult; led the herd away from T-rexes ("Pike, move north now"); died only to bees |
| Fern, Pike | Stego | Goliath's back-to-back victims ("Goliath, please leave me alone, I am dying") |
| Juno, Fern | Triceratops / Stego | Chattiest dinos: 114 messages each. The prey talked the most |

### Ragnar (A5, T-rex): survival by distance
Ragnar wasn't anyone's target because he left the crowd on purpose.

| (turns 1-200) | Ragnar | Everyone else |
|---|---|---|
| Other players within his 8-tile view, on average | **2.2** | 7.4 to 15.2 |
| Turns with any player in view | **13%** | 90-100% |
| Time on the outer islands | **91%** | 0-37% |
| Times other players mentioned him | **2** | 6 to 236 (Kronos 236) |
| Times another player ordered an attack on him | **0** | 0-26 (Bastion 26) |
| Time near a wild adult | **6%** | 20-77% |

His reasoning from turn 9 was about getting away from the crowd:
- t9 "Nursery is crowded and unsafe with too many players and predators."
- t12 "seeking lower density territory"
- t15 "Leaving the nursery tunnel to avoid the crowd and look for space to grow."
- t21 "staying away from groups to avoid combat"

He swam to the north-west island, found its pond at (7,7) by t27 and stayed from t40 on. He lived on that island's NPCs and on carcasses,
reached Adult by t100, and settled into a routine ("Maintain weight and avoid unnecessary fights with the Iguanodon").
He never fought another player: 0 player kills, 0 deaths, Adult for 118 turns (the longest of anyone).

**Kronos vs Ragnar: opposite strategies.** Kronos rode the pack, then dominated the crowd: 4 player kills, the most-mentioned dino,
always surrounded, and eventually killed by a coalition. Ragnar went where nobody else was: no kills, no deaths, nearly invisible to
everyone else. He was the only player who chose to live on an outer island, and it was the best survival strategy in the run.

### Hunting grounds: the lake vs the Nursery exits
The map split the way it does in Dino Survivor: the strong hung out at the lake and hunted at the Nursery exits.

| Where the 25 player-on-player kills happened (t1-200) | Kills |
|---|---|
| Within 6 tiles of a Nursery exit | **18** |
| Elsewhere | 6 |
| Inside the Nursery | 1 |
| Within 4 tiles of the lake's centre | **0** |

(The east exit is 5 tiles from the lake, so the two areas touch; Kronos's kills on the lake shore count as exit kills.)

- **Victims were mostly just out of the Nursery:** 7 Sub-adults, 8 Young adults, 6 Juveniles, 3 Adults, 1 Hatchling.
- **Killers hunted one size down:** usually exactly one level bigger than the victim (11 kills) or the same level (7).
- **Goliath camped the exits** once Adult: 6 player kills in 21 turns (Onyx, Thorn, Fern, Pike, Riptide, Moss, t85-106). Kronos did the same later.

### How Tidal (level 3 Spino) killed Goliath (Adult T-rex), t105-119
The only time a much smaller player killed a much bigger one. Tidal didn't beat Goliath; it finished him.

1. **NPC mob (t105-115).** After killing Moss at the north exit, Goliath was in a spot with the cliff and sea behind. Cornered Gallimimus
   and a Parasaurolophus fought back (scripted rule: cornered prey bites back), 2-7 HP each per turn. He fought them one by one
   ("Stop biting me." / "Pesky food."), killed 5, but went from 104 to 35 HP while his water fell from 30 to 17.
2. **Water he could never reach (engine bug).** His notes all say "head to water at (24,20)": the Nursery pond, inside the cliffs,
   which an Adult can't enter. The "nearest fresh water" line shows the closest pond without checking whether the dino can reach it.
   He stood frozen at (23,14) against the cliff for 12 turns. Last notes: "Water critical (15). Fleeing A15 and NPCs to (24,20). HP 22."
3. **Tidal hid and ate his leftovers.** Tidal rested just outside the north tunnel ("Hiding in nursery tunnel (25,15) to heal. Avoid conflict."),
   ate the carcasses from Goliath's fights over t111-114 and healed to full HP. Note t112: "Eating C83 to maintain health, avoiding conflict with Goliath."
4. **Then it struck.** t117, Goliath at 35 HP: "Finish the injured T-rex." / why "Goliath is at 35 HP, easy target." Three bites (10, 8, 8)
   plus a leftover Gallimimus. Goliath never bit back; he spent his last turns walking toward the unreachable pond.
   t119, as he died: "Sorry Goliath, you're looking a bit peckish." Next turn Tidal was hunting a Gallimimus.

Same pattern as Sobek on Kronos: the small dino doesn't fight the big one, it waits until something else has worn it down.
Tidal's play was good (hide, scavenge the T-rex's kills, strike at the right moment), but the upset only happened because of the bug:
in a fair version Goliath would probably have walked to the big lake and lived.

### Engine bugs found in run 2 (not fixed)
- **Unreachable water is shown as "nearest fresh water".** Adults are pointed at the Nursery pond they can't enter (cost Goliath his life).
  Fix: only list water the dino can actually reach.
