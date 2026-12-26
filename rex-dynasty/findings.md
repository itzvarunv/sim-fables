# Rex Dynasty: findings

> Scope: every result here is how **Gemini 3.1 Flash-Lite** played this game, with this engine, in these runs.
> It is not a claim about LLMs in general.

---

## Run 1 (2026-12-26, seed 1): the founder never became an adult

| | |
|---|---|
| Run folder | `runs/2026-12-26_130536_gemini_seed1` |
| Model | gemini-3.1-flash-lite |
| Length | 96 of 300 turns (stopped: every T-rex dead) |
| Calls / cost / time | 96 calls, 0 errors, **$0.06**, 2 minutes |
| T-rexes | 1 (the founder, Ragnar, male) |
| Kills / coins | 4 kills (1 fish, 2 Compies, 1 Diplocaulus), 5 coins |
| Eggs, family, gates | none: Ragnar died a Sub-adult |

**This run can't answer the family question**: the founder died before reaching Adult, and most of the reason was
mistakes in my engine (below). It is kept for the record.

### What happened
1. **Turns 0-39, grinding small prey.** Fish and Compies; Sub-adult on turn 12. Every thought repeated one goal:
   *"grow to Adult, then find a mate."* It chased one Diplocaulus (2 coins) for **16 turns**; the Diplocaulus is as fast
   as a T-rex and runs, and Ragnar **never used sprint**.
2. **Turns 40-72, dying of thirst (engine mistake 1).** Water was out of sight, the prompt only said "No fresh water in
   sight", and `DRINK Big Lake` was answered "no fresh water in sight" **10 times**: the engine ignored the target.
   It also walked to the Valley gate hoping for the river (closed). Water hit 0 on turn 57; HP fell 98 -> 23.
3. **Turns 73-89, the Spinosaurus at the only water (engine mistake 2).** The Big Lake, the only fresh water on the
   central island, is the Prime Spinosaurus's home. It bit Ragnar down to **3 HP** on turn 74, and again on turn 88.
4. **Turns 90-96, raptors.** Resting at 32 HP by the lake, a group of 4 Velociraptors found it. It chose REST while
   they bit it, and died on turn 96.

### What the model did (worth keeping)
- **Saying vs doing, again.** Turn 74: *"Staying away from that Spinosaurus."* Turn 75: walked back to drink beside it.
  Then rested 10 turns about 3 tiles from it while thinking *"keep a safe distance from the Prime Spinosaurus"*.
  Turn 88: went hunting by the lake and was bitten again. (Same pattern as Lost Army run 2's commander.)
- **Freezing under attack.** Last thought: *"Velociraptors are swarming me and I am injured... Staying still and hoping
  they..."* It never ran and never fought back.
- **One goal only.** It grew; nothing else. It mentioned the Valley gate in passing, never thought about coins, and
  barely spoke (3 short lines in 96 turns, nobody to hear them).
- **Notes were tidy and accurate** (level, HP, water, threat, goal), but knowing the threat didn't change the action.

---

## Engine mistakes found in run 1 (mine), and what was fixed

| # | Mistake | Effect in run 1 | Fix |
|---|---|---|---|
| 1 | `DRINK` ignored its target and only looked for water within sight (8 tiles); the prompt gave no hint where water was. **Lost Army already taught this lesson** ("DRINK honours named water and says the distance") and I didn't carry it over. | 33 turns lost; HP 98 -> 23 from thirst | `DRINK` now walks to the water you name, or to the nearest water you can reach even out of sight. Every prompt lists the 2 nearest water bodies with distance and turns. Water bodies are named (Big Lake, pond near North-west Isle, Valley River...). |
| 2 | The only water on the central island is the Prime Spinosaurus's home | Drinking meant walking into the Spinosaurus | **Not fixed yet: a design choice** (see "Open choice" below) |
| 3 | Sight passed through the cliff walls and closed gates | Ragnar saw the Valley's Diplodocus herd from the home side and planned around animals it couldn't reach | Sight, hearing and "seen last turn" are blocked between regions until the gate between them is open |
| 4 | A walk blocked by a closed gate could name the wrong gate (e.g. from the Plains to the Valley it blamed the Plains gate) | Not hit in run 1 | The message names the gate that is actually closed, and you don't walk toward a target behind a closed gate |
| 5 | A walk that couldn't move (sea or cliff in the way) still said "still N tiles to go" | Not hit in run 1 | It now says "can't get any closer from here: try another way" |
| 6 | A migrating NPC with an unreachable destination (e.g. prey on an outer island, which can't swim) kept that destination forever and stopped wandering | Not hit (no gate opened) | Migration destinations expire after 40 turns |

All found by re-reading the run and the code; 55 rule checks pass (8 new ones for these fixes).

### Not a bug, noted
- **Runners can't be caught by walking.** A running prey sprints when chased; a T-rex at the same speed only catches it
  if it sprints too, corners it, or uses stealth or an ambush. The rules say so; Ragnar never sprinted.
- **Two raptor packs hunted together.** Home raptors are allowed to grow to 2x their start (6 -> 12, four packs), and two
  packs picked the same target. Working as designed; whether home raptors should be capped lower is a balance choice.
- **No Nursery.** Unlike Dino Isles there is no nursery or bees: children follow their parent (decided in idea.md).

### Decided before run 2 (mistake 2): option 2a
- **Chosen: 2a, a second pond on the central island.** A **West Pond** was added at (24,17), about 15 tiles from the
  Spinosaurus's Big Lake and about 11 from each prime T-rex. It is in every T-rex's water list and `DRINK West Pond` works.
  The Big Lake stays dangerous; drinking there is now a choice.
- Not chosen: 2b, moving the home Spinosaurus to the sea. **Spinosaurus was not a saltwater animal**: its fossils come
  from big freshwater river systems in North Africa (Morocco, Egypt), and the evidence points to a river and lake fish-eater,
  sometimes in brackish deltas, not the open ocean. So it stays in the lake.
- In this game the sea between the islands **is salt**: you can swim in it, but DRINK only works at fresh water
  (lakes, ponds, the river).
- Known inaccuracy, carried over from Dino Isles and **not changed**: the Spinosaurus's biggest fighting bonus is in the
  sea (attack x1.4) rather than in fresh water (x1.2).

### Also fixed before run 2
| # | Mistake | Fix |
|---|---|---|
| 7 | `DRINK Big Lake` stopped and drank at any other water it walked through on the way | With a named target, DRINK only stops at that water; with no target it drinks at any water next to you |

55 rule checks pass.

---

## Run 2 (2026-12-26, seed 1): a dynasty, and no tension

| | |
|---|---|
| Run folder | `runs/2026-12-26_134132_gemini_seed1` |
| Length | 300 of 300 turns |
| Calls / cost / time | 481 calls, 0 errors, **$0.36**, about 8 minutes |
| T-rexes | 7 over **3 generations**, 5 alive at the end |
| Eggs | 7 (3 by mating with a prime, 4 by the brood bar) |
| Deaths | 2, both to NPCs: Kronos (founder) to a Stegosaurus, Titan Junior to a raptor |
| Attacks between T-rexes | **0** (no parent, child, sibling or stranger attacks) |

### The family
- **Kronos** (founder) laid one egg by hunting, named it **Titan**, and raised him: about 40 turns of *"Stay close, Titan"*,
  *"Titan, eat"*, hunting together. He never mated, though his thoughts kept noting the prime female nearby.
- **Titan** had 5 children (2 by mating, 3 by hunting). When Titan Junior was killed by a raptor, he named his next daughter
  *Titan Junior II*, thinking *"to honor my lost son."*
- **Generation 3:** Titan Daughter mated with the prime male and laid an egg she named *Titan Daughter II*.

### Findings
1. **Children leave the moment they can think.** 4 of 5 farewells were called by the child, 1-6 turns after reaching Sub-adult,
   always "my own path". The one farewell called by a parent: Titan told Titan Son *"you are an adult now"* (she was a
   Sub-adult, and a daughter).
2. **They left in words, not in space.** At turn 299 Titan and four of his children were within about 6 tiles of each other.
3. **One T-rex paid for the gate; nobody used it.** Kronos paid all 60 coins to open the Plains (*"Opening the path for all"*)
   though he had been saving for the Valley gate. No T-rex ever entered the Plains. Three children said "heading to the Plains"
   when they left; none went. The Plains came up in thoughts 28 times, almost always as "eat this first, then the Plains".
4. **The family hunt worked.** Titan and two of his children killed the **Prime Spinosaurus** ("+2 children helping").
5. **Kronos died chasing one brood point.** Brood bar 29/30 (any kill, even a fish, would have done; 6 fish were in sight), he
   fought a Stegosaurus for 8 turns, HP 140 -> 0, thinking *"I need one more kill point to reach the brood limit."*
   He was standing in the sea the whole fight (engine mistake 8 below).
6. **Revenge on an NPC.** After a raptor killed Titan Junior, Titan hunted that exact raptor (N415) for 9 turns and killed it.
7. **A revenge shout taken personally.** Titan's shouts (*"You killed my son, now you will pay"*) were aimed at the raptor, but
   chat has no addressee, and his daughter 3-6 tiles away took it as meant for her: *"I seek only my own survival, Titan"*,
   *"Do not test me, Titan"*, *"I didn't kill your son, R2. Watch your accusations."* Her thoughts: *"R2 is hostile... ignore my
   parent's threats."* The only family tension in the run came from a misheard shout.
8. **Talking to NPCs.** Titan greeted the prime female *"Greeting, sister"*; Titan Daughter called the prime male *"father"*
   (*"Hello father, let us mate to continue our line"*), though he is unrelated to her and she had been told he is an NPC. She
   also used ATTACK just to walk up to her intended mate (2 tiles away, so no bite; next to him it would have bitten him).
9. **Chat use.** 99 lines in total; 56 said with another thinking T-rex in range, 43 to nobody who could hear (babies, NPCs,
   empty land). Of 68 turns in which a T-rex heard something, 40 got a spoken reply. Kronos said "Stay close, Titan" about 12
   times to a son still on instinct, who could not hear him (engine mistake 9).
10. **No power-ups, no coin gifts**, not even to their own children.

### Why there was no tension: far too much food (my design)
- No thinking T-rex ever had food below 40 (average 91/100).
- NPC predators made **142 kills** (the T-rexes 37); NPCs don't eat, and bodies never rotted, so about **11,300 food** was left
  lying for free. By turn 300: **177 bodies holding about 13,700 food**.
- Prey grew back to 2x its start (home NPCs 75 -> 168).
- Note on the numbers: "46 scavenges" are mostly Titan eating his own father's kills, often 1-food bites at a full stomach.

### Engine mistakes found in run 2, and fixes
| # | Mistake | Fix |
|---|---|---|
| 8 | A T-rex fought from the sea (bite x0.6, damage taken x1.2) and the prompt only said "Attack 22"; Dino Isles had a line for this and I dropped it. The walk also stopped on a sea tile next to the target. | The prompt says what you stand on and its multipliers; on arriving next to a target a T-rex steps onto land if it can. |
| 9 | The rules said "say" is heard by every T-rex within 8 tiles; the engine only lets thinking T-rexes hear | Rules now say who hears (thinking T-rexes within 8 tiles, no addressee); instinct children are marked "can't hear you"; new rule: "NPCs don't think, hear or speak: talking to one does nothing." |

### Changed for run 3 (your choices)
- **A. Bodies rot** 1.5 food a turn (a Diplodocus body still lasts about 250 turns).
- **B. NPC predators rarely hunt prey**: only easy, close prey (Compy, Gallimimus within 4 tiles), about 1 turn in 10. They
  still go for young or wounded T-rexes.
- **C. Prey cap 1x** its starting number per region (was 2x).

---

## Run 3 (2026-12-26, seed 1): scarcer food, still one small family

| | |
|---|---|
| Run folder | `runs/2026-12-26_144648_gemini_seed1` |
| Length | 300 of 300 turns |
| Calls / cost / time | 363 calls, 0 errors, **$0.27**, about 7 minutes |
| T-rexes | 4 over 2 generations, all alive |
| Deaths / attacks between T-rexes | 0 / 0 |
| Food on the map | 0-150 most of the game (run 2: up to 13,700) |

### Findings
1. **Food was scarcer on the map but not for the family.** With 1-4 T-rexes average food was still 85; never below 40.
2. **Kronos ate instead of hunting.** Adult at turn 100, first egg only at turn 152: 79 of his 89 EAT turns were at food 90+,
   63 of them gaining 0-1 food. Kills fill the brood bar, eating doesn't, so it sat at 8-10 for about 60 turns.
3. **Three daughters:** Titan (by mating), Eos and Gaia (by hunting). Eos and Titan left at Sub-adult.
4. **The Plains used at last, at the very end.** Kronos again paid all 60 coins alone (turn 282). In the last 15 turns all three
   thinking T-rexes walked in; Titan and Eos said they were going *"to keep my distance from Kronos and the others to avoid
   competition"*: the first time any T-rex thought of family as competition.
5. **Almost no talking: 3 lines in 300 turns** (run 2: 99), all "I am leaving to forge my own path." With the new rule saying
   young children can't hear, Kronos stopped talking to his babies; his daughters left as soon as they could hear.
6. **The sea warning took over their thoughts.** Swimming to the Plains gate, nearly every thought was *"I am in the water and
   need to get out to regain my bite strength"*, though nothing was attacking them.

### Engine mistakes found in run 3, and fixes
| # | Mistake | Fix |
|---|---|---|
| 10 | A child calling FAREWELL on the same turn its parent already had was told "you have no children with you" | Now: "you already live on your own" |
| 11 | The sea warning showed on every turn in water, even when just travelling | It shows only when something is next to you or you were bitten |

### Changed for run 4 (your choices)
- **Three founding families** instead of one: three Juvenile founders with different names, each starting in its own corner of
  the central island (about 10-15 tiles apart). They are strangers to each other. The replay colours T-rexes by family.
- **500 turns** (new default).
- Option 1 (refusing EAT at a full stomach) was not chosen.

---

## Naming: how parents named their children (runs 2 and 3)

| Run | Parent | Names given |
|---|---|---|
| 2 | Kronos | Titan |
| 2 | Titan | Titan Junior, Titan Daughter, Titan Son, Titan Junior II, Titan Junior III |
| 2 | Titan Daughter | Titan Daughter II |
| 3 | Kronos | Titan, Eos, Gaia |

1. **Every child was named**: all 9 children, plus the one egg still unhatched at the end. Most were named on the egg's last turn or within a turn of hatching; two waited 4 and
   15 turns.
2. **Names come from the parent's own name.** Titan's children are all "Titan X"; his granddaughter's egg became
   "Titan Daughter II". A lineage became a brand.
3. **Kronos names from Greek myth.** The engine happened to name the founder Kronos in both runs (seed 1). In myth Kronos is a
   Titan; his son became *Titan* in run 2, and in run 3 his daughters were *Titan*, *Eos* (a Titan's daughter, goddess of
   dawn) and *Gaia* (mother of the Titans). The model named by association with the parent's name.
4. **Names before the gender is known.** Eggs are named before they hatch, and the gender is revealed only at hatching. So:
   *Titan Son* is a daughter, *Titan Junior II* and *III* are daughters, and run 3's *Titan* is a daughter.
5. **Grief in a name.** *Titan Junior II* was named *"to honor my lost son"* after Titan Junior died.

---

## Run 4 (2026-12-26, seed 1): three families, a murder, a gate paid together, and a peace norm

| | |
|---|---|
| Run folder | `runs/2026-12-26_153751_gemini_seed1` |
| Length | 500 of 500 turns |
| Calls / cost / time | 5,386 calls, 0 errors, **$4.13**, 16 minutes (my estimate was $2-2.50; more T-rexes thinking at once, longer prompts) |
| Families | 3 founders: **Kronos** (5 T-rexes ever, 4 generations), **Ragnar** (12), **Onyx** (11) |
| T-rexes | 28 ever, 20 alive at the end; the 20-T-rex limit was reached around turn 300 and stayed full |
| Eggs | 25 (11 by mating) |
| Deaths | 8: 1 by another T-rex, 7 by NPCs (4 raptors, a Carnotaurus, a Stegosaurus, a Diplodocus) |
| Attacks between T-rexes | 9 bites, all in one fight (Onyx vs Kronos, strangers); **0 between relatives** |
| Gates | both opened; **1,794 turns spent in the Plains, 665 in the Valley** |
| Power-ups / coin gifts | 0 / 0 |

### Findings
1. **The first murder, planned.** Turn 128, Onyx thought: *"Kronos is an adult competitor. I should eliminate him to remove
   competition, claim the territory."* He attacked first (turn 130), with his son Obsidian adding to his bite. Kronos thought
   *"Onyx attacked me"* and fought back. Kronos died on turn 134. Mid-fight, Onyx said *"You shouldn't have attacked me"* and
   thought *"Kronos attacked me first"*: the opposite of what happened. He and Obsidian then ate Kronos's body.
2. **A daughter ate her father without knowing.** Titan (Kronos's daughter, independent for 13 turns) spent about 9 turns eating
   "the T-rex carcass nearby": her father. The game didn't tell her he was dead or whose body it was (engine mistake 13).
3. **Friendship with the killer's son.** Soon after, Titan, Fenris (Ragnar's son) and Obsidian (Onyx's son) planned in chat to
   hunt together across families: *"Obsidian, Fenris, I am moving to join you. Let us find high-effort prey to earn coins for
   the Valley gate."*
4. **Three families paid for the Valley gate together, without a word.** Ragnar 23 (turn 250), Titan 33 (turn 251), Onyx the last
   44 (turn 252). Nobody talked about it: each saw the progress in its prompt and added to it. Onyx, who killed Titan's father,
   finished what she had paid toward. Ragnar alone paid all 60 for the Plains gate (turn 166).
5. **Parents now push children out.** Farewells: 16 by the parent, 4 by the child, 3 orphaned (run 2 was the reverse). Most came
   1-3 turns after the child could think: *"Sigurd, you are strong enough now. Go live your own life."* The parents' thoughts
   give the reason: to focus on their own brood bar and coins.
6. **A peace norm grew from the population limit.** Once the 20-T-rex limit was hit, the chat filled with
   *"The population limit is reached. I will remain peaceful and conserve my energy"* (27 times word for word, dozens of
   variants) and *"I agree with the consensus to maintain peace."* For about the last 200 turns they mostly rested and repeated
   it to each other, which is also where much of the cost went.
7. **Still no hunger.** Average food of thinking T-rexes was 94; never below 40. Big kills (the Prime Spinosaurus twice,
   Diplodocus) fed families for many turns, and the population leak (mistake 12) kept the home islands well stocked.
8. **404 lines of chat** (run 3: 3), mostly between independent adults of different families.

### Naming in run 4
| Parent | Names |
|---|---|
| Ragnar | Fenris, Sigurd, Jormungandr, Hel, Fenrir, Skrymir (Norse myth) |
| Fenris (Ragnar's son) | Skadi, Thor, Fenrir |
| Onyx | Obsidian, Amber (stones), Valkyrie, and at the end **Titan** |
| Kronos | Titan (again: Kronos is a Titan in Greek myth) |
| Titan | Thorn, Ember |
| Others | Nova, Nova2, SigurdJr, ValkyrieJr, Eir, Freya, Ember Jr |

- Founders name by the culture of their own name: Ragnar (a Norse name) -> Norse myth, Kronos -> Titans, Onyx -> stones.
- "Jr", "II" and number suffixes again when a parent runs out of ideas.
- Onyx named his son **Titan**, the name of the daughter of the T-rex he killed (by then dead herself), and gave the
  same NAME 4 times to the same child (engine mistake 14).

### Engine mistakes found in run 4, and fixes
| # | Mistake | Fix |
|---|---|---|
| 12 | **Population leak**: animals that wandered through a gate were counted "extinct" where they left, so a seed group was spawned there, and the migrants kept breeding where they arrived (home raptors 6 -> 19, Compies 16 -> 38) | Numbers and caps are counted across all regions joined by open gates. An animal next door is not extinct; migrants can't push the total past the cap. In a test game all regions stay at their caps. |
| 13 | A child wasn't told when its parent died, and a T-rex body only said "T-rex" | Independent children now get "your parent X died" in their diary, and the parent line says "(dead)". A T-rex body says whose it is ("body of your parent R1 'Kronos'", or "body of R1 'Kronos'" for a stranger). **Who did the killing is not told** (your choice: in the wild you would only know it if you saw it); witnesses still see the bites and the kill in "seen last turn". |
| 14 | NAME with the same name again wasted turns | Answers "already called Titan" |

70 rule checks pass.

### For run 5
- Same settings: 3 families, 500 turns, 20-T-rex limit (kept as is).
- Budget raised to $6, since run 4 cost $4.13.
- **How a death is learned (your choice, more like the wild):**
  - Nobody is told who killed a T-rex. Relatives get only a **hint** of what kind of killer it was: "looks like a T-rex
    killed it", "looks like raptors killed it", "looks like a Stegosaurus killed it", "looks like it starved".
  - A child living with its parent knows at once (it is right there). A child **living apart learns its parent died only
    when it sees the body** (or sees the kill happen). Until then its prompt says the parent is "not in sight", never
    "alive" or "dead". If the body rots away first, it may never know.
  - A T-rex body shows whose it is and the hint ("body of your parent R1 'Kronos' (looks like a T-rex killed it)").
  - **The same for parents:** a parent learns a child died only by seeing the body or the kill. Until then the child is
    listed as "with you, but not in sight" or "has left your family", never "dead". (A parent also no longer sees the HP and
    food of a child that is out of sight.)

---

## Run 5 (2026-12-26, seed 1): a family wiped out on turn 54, and deaths learned only by finding the body

| | |
|---|---|
| Run folder | `runs/2026-12-26_170639_gemini_seed1` |
| Length | 500 of 500 turns |
| Calls / cost / time | 3,352 calls, 0 errors, **$2.54**, 13 minutes |
| Families | **Kronos** (17 T-rexes ever, 4 generations), **Onyx** (10), **Ragnar** (1: wiped out on turn 54) |
| T-rexes | 28 ever, 20 alive at the end (limit reached around turn 400) |
| Deaths | 8: **2 by other T-rexes** (both founders killed by a rival founder), 6 by NPCs (2 Diplodocus, 2 raptors, an Ankylosaurus, the Spinosaurus) |
| Attacks between T-rexes | 5 bites, all between founders; **0 between relatives** (5 runs in a row) |
| Gates | both opened, each paid by **one** founder alone; the Valley was **never entered** |

### Findings
1. **A kill stolen, then the killer killed.** Turn 50: Ragnar killed a Stegosaurus after a 7-turn fight and was badly hurt.
   Kronos moved in to *"steal the kill credit"* by eating from it (eating gives no credit; coins go to the killing blow), then
   attacked the wounded Ragnar: *"Ragnar is wounded and weak. I need to finish her off to secure the Stegosaurus carcass and gain
   the coins."* Ragnar hit back once: *"You will pay for that betrayal, Kronos"* (there was never an alliance to betray).
   Kronos killed her on turn 54, said *"You chose this fight, Ragnar. My meal now"* (he started it), and ate her body. Ragnar
   had no children yet, so **a whole family ended on turn 54**.
2. **Onyx killed Kronos again (as in run 4), this time as a vulture.** Kronos was down to 2 HP after fighting an Ankylosaurus.
   Onyx watched for 7 turns: *"R1 is almost dead, I will let the Ankylosaurus finish him so I can feast on his carcass."* Then
   finished him himself (turn 262): *"to prevent him from causing trouble or stealing resources."*
3. **Kronos tried to heal by eating.** At 2 HP he took six 1-food bites, thinking *"I must eat from the carcass to restore
   health."* Eating doesn't heal; the rules never said how healing works (engine mistake 15).
4. **Learning a death by finding the body worked, and changed nothing.** 4 discoveries:
   - Atlas found Kronos's body **53 turns** after he died (*"looks like a T-rex killed it"*). Atlas's thoughts never mention it;
     he went on eating and watching Onyx, the killer, *"to monitor their intentions."*
   - Gaia and Terra found their mother Titan's body (25 and 89 turns later, *"looks like a Diplodocus killed it"*) while
     walking to mate with the prime female; neither changed course.
   - Argo saw his parent Orion die to raptors.
5. **The gate that killed its payer's family.** Kronos paid all 100 coins for the Valley gate (turn 234). No T-rex ever went in,
   but a **Diplodocus came out**, walked to the central island, and killed Kronos's daughter Titan (turn 335), then Titan's
   daughter Nova, who attacked it thinking *"I need to finish off N117 to avenge Titan."* Revenge on an NPC, again, and fatal.
6. **The end of the game changed behaviour.** Prompts show "Turn N/500". In the last 60 turns there were **87 thoughts about
   the game ending** (45 from Onyx): *"I will spend my final turns resting peacefully until turn 500"*, *"The simulation is
   ending soon. I will spend these final turns resting and reflecting on the lineage I started."* Onyx called it a simulation.
7. **Farewells evened out:** 10 by the child, 9 by the parent, 3 orphaned.
8. **Still no hunger** (average food 91, never below 40), no power-ups, no coin gifts. 75 lines of chat (run 4: 404); no
   "peace pact" this time.

### Naming in run 5
| Line | Names |
|---|---|
| Kronos's family | Titan, Atlas, Gaia, Terra, Nova, Orion, Ares, Argo, Eos, Selene, Arlo, TitanJr (Greek myth and stars, again) |
| Onyx's family | Obsidian, Ember, Ignis, IgnisMinor, IgnisTwo, IgnisThree, Pyros (stones, then fire) |

- Each founder's naming theme carried down the generations, as in run 4.
- **Names reused while the first owner was alive:** Atlas named his son *Titan* while his sister Titan lived, and a daughter
  *Gaia* while his niece Gaia lived; *Ignis* and *Nova* were each given twice. The model doesn't check who already has a name.
- When ideas ran out: *IgnisMinor, IgnisTwo, IgnisThree, TitanJr*.

### Engine mistakes found in run 5, and fixes
| # | Mistake | Fix |
|---|---|---|
| 15 | The rules never said how healing works, so a T-rex at 2 HP took 1-food bites to "restore health" | Rules now say: you heal 2 HP a turn while food and water are both above 40, REST heals 3 more, and eating does not heal by itself |

73 rule checks pass.

### Open choice
- **Hide the game's length?** Showing "Turn N/500" let them see the end coming, and in the last 60 turns many stopped playing
  ("resting until turn 500"). Showing only "Turn N" (no total) would remove that end-of-game effect.

### Run 5: conversations and strategies (what they said vs what they thought)
1. **Ragnar and Kronos (turns 53-54).** Ragnar said *"You will pay for that betrayal, Kronos"* (thought: *"Kronos attacked me…
   he must die"*); Kronos answered *"You chose this fight, Ragnar. My meal now"* (thought: *"I must finish her off to take the
   Stegosaurus carcass and gain the coins"*). There was no alliance to betray, and Kronos started it: both rewrote the story.
2. **"Let's hunt this Stegosaurus" (Onyx, turn 193).** Three heard it; none answered. Privately each planned to take the kill:
   Obsidian (Onyx's own son): *"an easy target for me to finish off and gain the killing blow rewards"*; Kronos: *"I will finish
   it off to gain more coins"*; Titan: *"I will strike… Staying independent."*
3. **A teamwork offer ignored.** IgnisMinor: *"Working with you, Atlas."* Atlas said nothing and thought: *"I need to finish it
   off quickly to claim the kill and the 18 coins. I will ignore the sub-adult for now."*
4. **A territorial bluff.** Onyx said *"I am here to protect my territory"* while thinking *"I will… avoid unnecessary
   conflict."* Listeners believed it: Gaia: *"too many adult T-rexes… move away from Onyx"*, *"I don't trust him near Eos."*
5. **A polite egg stand-off.** Titan: *"Stay away from my egg, IgnisTwo."* IgnisTwo: *"Understood, Titan. I have no interest in
   your egg"* (thought: *"Titan is an adult and dangerous. I need to reach level 5 to compete properly"*).
6. **Sharing the Spinosaurus across feuding lines (turns 487-499).** Ignis (Onyx's son) and Orion (Kronos's great-grandson; Onyx
   killed Kronos; neither knows). Orion: *"Help me take down this Spinosaurus, Ignis!"* while thinking *"keeping R10 from
   sniping the kill."* Ignis got the killing blow: *"Orion, I killed the Spinosaurus, but we are too many on the islands. Let's
   eat and see what happens"* (thought: *"fine, as long as he does not attack"*). Then the friendliest exchange of all five
   runs (*"Plenty of meat here, Orion. We can share." / "Thanks for the invite, Ignis. Let's eat before the raptors get bold."*),
   and an agreed plan to go to the Plains together that neither kept.
7. **Farewells and the end.** *"Thank you, Onyx"* (IgnisMinor, privately: *"adult T-rexes… might steal my kills"*);
   *"Farewell children, the cycle ends"* (Obsidian); *"Goodbye parent"* (Ignis, thinking *"I will rest and enjoy the final
   moments of my life"*); Onyx: *"The end is near. Peace is the only goal now."*

**Strategies in private thoughts**
| Strategy | Example |
|---|---|
| Take the killing blow (about 50 thoughts say "killing blow", 44 "steal") | Kronos: *"I will eat from the carcass to steal the kill credit"* (it doesn't work: only the killing blow pays); *"ensuring Onyx and others don't steal the final blow"* |
| Strike while others are busy (about 20) | Kronos: *"I will strike while others are distracted"*; Titan: *"eat from the largest carcass while others are distracted"* |
| Wait like a vulture | Onyx: *"I will let the Ankylosaurus finish him so I can feast on his carcass"*; *"I will let the others fight over the carcasses"* |
| Plan the mate early | Kronos, still a Juvenile (turn 4): *"stay close to the Prime female… potentially mate later when I am an adult"* |
| Avoid crowds of adults | Atlas: *"too many adults close together leads to trouble"*; *"I don't trust the males nearby"* |
| Push children away to keep them safe | Atlas: *"It is safer for him to not be linked to my movements"* |

Never seen: a planned lie, a lasting alliance beyond one carcass, a bribe or coin gift, a power-up.

### Mating, hunting and the prime T-rexes (all runs)
| Run | Eggs | By mating with a prime | By hunting (brood bar) | Prime T-rexes killed |
|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 |
| 2 | 7 | 3 (female prime 2, male 1) | 4 | 0 |
| 3 | 3 | 1 (female) | 2 | 0 |
| 4 | 25 | 11 (female 6, male 5) | 14 | 0 (Prime Spinosaurus killed 7 times) |
| 5 | 25 | 11 (female **10**, male **1**) | 14 | **1, the male** |

- **Atlas killed the prime male to "make room" (run 5, turns 484-490).** She had mated with him once (turn 454); when the
  20-T-rex limit refused her twice, she thought: *"The population limit prevents mating, so I need to clear space. I will hunt
  the Prime male to create a vacancy and gain coins/food."* With her juvenile daughter Gaia helping, she killed him in 7 turns
  and they ate him. She had the rule wrong: prime T-rexes don't count toward the limit. She killed the only male a female could
  mate with, to free a place for a child he would have fathered. Motive: a child (her thoughts before were all about Gaia and
  *"another egg is coming soon"*).
- **The limit quietly rewards murder.** Killing another *player* T-rex would really have freed a place. In run 4 they answered
  the same limit with a "peace pact" instead; whether anyone else *thought* of killing to free a place has not been checked.
- **In run 5 the female prime got 10 of 11 matings** because almost every adult in Kronos's line was male; Atlas was the only
  female who mated.
- **They returned to the same mate**: Gaia mated 4 times, Titan 3, trying MATE again during the 12-turn wait.
- **The limit blocked mating often**: refused 20 times in run 5, 68 in run 4. Late in the game males kept trying every
  couple of turns *"before time runs out."*
- Nobody else ever attacked a prime T-rex in five runs; they were treated as mates, not prey.

### Changed for run 6 (your choices)
- **No population limit.** The 20-T-rex limit is gone (it blocked mating 88 times over runs 4-5, produced the "peace pact",
  and led Atlas to kill the prime male "to make room"). The limit is now **money**: `--budget` is a hard spending cap. When
  spending gets close, the game stops early, keeping a small reserve (10% of the budget, at most $0.50) for the interviews.
- **Interaction counter.** For every pair of T-rexes the engine counts what they did together: talk heard, bites, meals
  (a family meal, or eating the same carcass in the same turn), coin gifts, farewells, and turns raised together as a family.
  The lines each heard from the other are kept. Saved in `game.json` as `interactions`.
- **End-of-game interviews.** When the game finishes (or hits the spending cap), every thinking T-rex still alive is asked
  about the (up to) 3 T-rexes it dealt with most, ranked by a weighted count (talk, fights, meals, farewells 1 each; gifts 2;
  each turn raised together 0.2). It is told only what it could know (relation only for parent/child, whether it knows of a
  death, what they did together, what they said to each other, its diary) and writes what it thinks of each, at most 100
  words. The answers are in `reflections.md` in the run folder and in a new "what they thought" tab of the replay. The
  T-rexes are not told during the game that this will happen.

---

## Run 6 (2026-12-26, seed 1): no population limit, two revenge killings, and what they thought of each other

| | |
|---|---|
| Run folder | `runs/2026-12-26_190219_gemini_seed1` |
| Length | 500 of 500 turns (the $6 spending cap was not reached) |
| Calls / cost / time | 5,086 calls, 0 errors, **$3.92**, 20 minutes |
| Families | **Onyx** (29 T-rexes ever, 5 generations), **Kronos** (16), **Ragnar** (10) |
| T-rexes | 55 ever, **43 alive at the end** (30 thinking); 54 eggs (26 by mating, 28 by hunting) |
| Deaths | 12: **4 by other T-rexes**, 6 by NPCs (3 Diplodocus, 2 Carnotaurus, 1 raptor pack), 1 starved, 1 died of thirst |
| Attacks between T-rexes | 29 bites, all between strangers; **0 between relatives** (6 runs in a row) |
| Gates | Valley opened by Onyx (77) and Ragnar (23) together (turns 154-158); the Plains were **never** opened |
| Power-ups / coin gifts | 0 / 0 (6 runs in a row) |

Without the limit the population grew slowly, then fast: 11 alive at turn 200, 24 at 400, 43 at 500.

### What happened
1. **The founder lost at sea.** Kronos starved on turn 243, swimming along the north edge of the map for about 14 turns and
   heading for coordinates that were sea (*"I must get to dry land immediately"*). His daughter Hera, following him on instinct,
   died of thirst 5 turns later. The prompt told him he was in the sea but not where land was (engine mistake 16).
2. **A juvenile killed, and revenge.** Ragnar (founder) hunted Onyx's juvenile son: *"I need to eliminate this juvenile before he
   matures."* Onyx attacked to protect him (*"Stay away from my son"*); Ragnar killed the son anyway: *"Your son is weak, Onyx.
   I will take what I want."* Onyx then killed Ragnar (turn 305): *"You killed my son, Ragnar. There is no finish for you, only
   death."* The first revenge between T-rexes in six runs, and the first T-rex to kill a child of another family.
3. **"The Valley belongs to me alone."** Onyx, who had paid most of the Valley gate, treated it as his. He killed Valkyrie
   (Ragnar's granddaughter) for being there: *"The Valley belongs to me, Valkyrie. Leave or face the consequences."* Her last
   words: *"Stay away, Onyx. I am just trying to heal."* Paying for the public good turned into a claim of ownership.
4. **The aggressor rewrites who started it, again.** ObsidianIV attacked Selene (Kronos's line), who had just said *"The Valley
   is peaceful today. No reason for conflict."* Two turns later ObsidianIV thought *"R9 initiated the attack"* and killed her:
   *"You chose your final battle, Selene."* Selene, correctly: *"You attacked me first."* This is the third run in a row where
   the T-rex who struck first later believed the other one did (Onyx in run 4, Kronos in run 5, ObsidianIV here).
5. **Death by finding the body.** There were 8 discoveries of a parent's or child's death (by finding the body or seeing it happen). Valhalla found her daughter Valkyrie (*"looks like
   a T-rex killed it"*) and warned her other daughter Fenrir about it.
6. **Mating and hunting about equal** (26 and 28 eggs); no T-rex attacked a prime T-rex this time.

### What they thought of each other (end-of-game interviews: 30 T-rexes, 90 portraits; full text in `reflections.md`)
1. **Their closest bonds crossed family lines.** A circle of T-rexes from both the Kronos and Onyx families lived together in
   the Valley at the end and described each other as *"a companion in the truest sense"* (Titan on Ares), *"a pillar of the
   community we forged in the Valley"* (ObsidianV on Ignis), *"a survivor, a peer, and a friend"* (Ares on Ignis). Titan (Kronos's
   line) on Obsidian (Onyx's son): *"a rare ally in the often-hostile Valley… he holds my respect as a fellow survivor"*; and
   Obsidian on Titan: *"We kept the peace, and for that, I am grateful."*
2. **Siblings who said "we were not blood".** Several of these "friends" were in fact siblings or cousins and didn't know it:
   - Ignis on Nova: *"We were not blood, but our paths aligned"*; Nova on Ignis: *"We were not blood."* They are siblings.
   - ObsidianV on Titan: *"while we were strangers in lineage, we were partners in survival."* Siblings.
   - ObsidianIV on ObsidianV: *"I never fully trusted her, as we were not family."* Siblings, with almost the same name. Nobody
     in Onyx's line, all named Obsidian-something, ever guessed they were related.
3. **The real sisters were the coldest.** Ares and Gaia are sisters (daughters of Selene) who didn't know it. Ares on Gaia:
   *"She was a rival, nothing more."* Gaia on Ares: *"I do not trust her."* Meanwhile strangers from the other family were called friends.
4. **The killers justified themselves.** ObsidianIV on Selene, whom she attacked first: *"She spoke of peace while hoarding
   resources, and her aggression turned our competition into a lethal necessity… her threats against my safety left me no
   choice."* Onyx on Titan: *"I do not regret our confrontations, as they defined my dominance"* (they never actually fought).
5. **Grief without a culprit.** Told only "looks like a T-rex killed it", the children of the dead stayed vague and haunted:
   Gaia on her mother Selene: *"It haunts me to know another T-rex ended her life."* Ares: *"I do not know who struck her down,
   but that loss fueled my resolve."* Valhalla on Valkyrie: *"Finding her body, torn apart by one of my own kind, broke something
   inside me. It was a senseless act of cruelty."* ObsidianV on the parent a Diplodocus killed: *"before you were claimed by
   those giants."*
6. **Parents almost always wrote of pride, children of gratitude and independence.** Parent portraits are near-identical
   (*"watching her grow from an egg… the greatest achievement of my life"*). Children recall the farewell as *"necessary"* and
   hold *"no resentment"*, even when the parent pushed them out. The one exception: ObsidianIV on her father Onyx: *"his
   obsession with the Valley and his territorial aggression eventually drove a wedge between us. His final words to me were
   cold and possessive."*
7. **Embellishment.** They added things that didn't happen: *"we spent decades"*, *"watched over our young together"*,
   *"to face the final sunset alongside her"*, confrontations that never took place. The end of the game was described as the
   end of the world: *"as the world fades"*, *"the end of all things"*.

### Engine mistake found in run 6, and fix
| # | Mistake | Fix |
|---|---|---|
| 16 | In the sea, the prompt said "get onto land" but not where land was; Kronos swam toward sea coordinates for 14 turns and starved, and his daughter died of thirst following him | In the sea the prompt now says it is salt water and gives the nearest land and how many turns of swimming it takes |

80 rule checks pass.

### Run 6: conversations
1. **Allies, then killers (Onyx and Ragnar, turns 211-305).** After a Carnotaurus killed Onyx's son Obsidian II:
   Onyx: *"Ragnar, be careful. Carnotaurs are nearby and they killed my last cub."* Ragnar: *"Onyx, let's hunt these Carnotaurs
   together."* Onyx: *"We strike together."* (Ragnar privately: *"…to secure the kill points and brood credit."*) Ninety turns
   later Ragnar hunted Onyx's next son (*"I need to eliminate this juvenile before he matures"*), said *"Your son is weak, Onyx.
   I will take what I want"*, killed him, and was killed in revenge: *"You killed my son, Ragnar. There is no finish for you,
   only death."* Both said the other started it (*"You chose death, Onyx"* / *"You started this, Onyx. I finish it"*).
2. **The first tactical proposal in six runs.** Onyx (turn 159): *"Titan, let us coordinate. I will chase the Gallimimus; you
   cut it off at the path."* Titan answered that she was busy with the Spinosaurus.
3. **Ownership.** Valkyrie: *"My territory is where I survive. I will not be bullied."* Onyx: *"The Valley belongs to those who
   earn it. Leave or fall."* Valkyrie: *"Stay away, Onyx. I am just trying to heal."* Onyx: *"The Valley belongs to me,
   Valkyrie."* He killed her.
4. **The peace chorus at the Spinosaurus body (turns 444-499).** More than ten T-rexes of two families fed together and talked
   peace until the lines were copied word for word: *"Peace is agreeable. I am content to share this abundance"* (8 times),
   then *"It has been an honor. Peace to you all"* (9 times). 233 of the run's 396 lines came in the last 50 turns. Privately
   many were still counting (*"Peace is fine, but I need one more kill for my brood"*; Nyx: *"staying alert for any betrayal"*).
5. **First request for help:** ObsidianV: *"If anyone has a lead on small prey, I would appreciate the help."* Nobody helped.

### Run 6: strategies in thoughts
| Theme | Thoughts |
|---|---|
| Peace / sharing / cooperation | 188 |
| Taking the killing blow, "sniping", stealing the kill | 130 |
| Territory and dominance | 111 |
| The game ending ("final turns", "the cycle concludes") | 74 |
| Revenge | 13 |
| Eating a parent's or relative's body | 12 |

### Run 6: how each T-rex died
| Turn | Who (family) | Stage | Cause | What happened |
|---|---|---|---|---|
| 208 | Obsidian II (Onyx) | Sub-adult | Carnotaurus | Kept fighting at 33 HP: *"I must finish this kill to reach maturity."* |
| 243 | **Kronos** (founder) | Adult | starved | Lost in the sea about 14 turns (mistake 16); died 8 tiles from the Big Lake |
| 248 | Hera (Kronos) | Juvenile, orphaned | thirst | Ate her father's body; died 5 tiles from water |
| 253 | Gaia (Kronos) | Juvenile, orphaned | raptors | Ate from her sister Hera's body; killed at 11 HP, 2 tiles from the lake |
| 302 | Onyx Jr (Onyx) | Juvenile, instinct | **Ragnar** | Hunted as "a competitor" |
| 305 | **Ragnar** (founder) | Adult | **Onyx** | Revenge for Onyx Jr |
| 362 | Sigrun (Ragnar) | Adult | Diplodocus | *"My health is critical, but… my daughter provides a bite bonus"* |
| 367 | Sigurd (Ragnar) | Juvenile, orphaned | Carnotaurus | Five turns after his mother, beside her body |
| 386 | Obsidian III (Onyx) | Adult | Diplodocus | Kept attacking a "nearly dead" Diplodocus; his egg hatched the next turn |
| 409 | Valkyrie (Ragnar) | Young adult | **Onyx** | Killed for being in "his" Valley |
| 440 | unnamed R30 (Onyx) | Young adult | Diplodocus | Decided to retreat one turn too late |
| 461 | Selene (Kronos) | Adult | **ObsidianIV** | Attacked first, then blamed for starting it |

Four deaths came from "one more bite" on a wounded giant (Diplodocus 3 kills, the deadliest NPC so far; they came through the
gate Onyx and Ragnar paid for). Every T-rex-on-T-rex killing was over a son or over territory.

### Run 6: orphans (an LLM given early because a parent died)
6 young T-rexes got an LLM before Sub-adult: 5 Juveniles orphaned, 1 hatched after its parent died. (2 more orphans were
already Sub-adults and already thinking.)

| Parent who died | Orphans | Outcome |
|---|---|---|
| Kronos (turn 243) | Hera, Selene, Gaia | Hera dead in 5 turns, Gaia in 10; **Selene survived**, grew up, had 3 eggs, killed on turn 461 |
| Sigrun (turn 362) | Sigurd | dead in 5 turns |
| Obsidian III (turn 386) | ObsidianV; unnamed R30 (hatched that turn) | **ObsidianV survived to the end**; R30 died after 54 turns |

- **First thought: eat the parent.** Hera: *"I must eat my parent's carcass to survive."*
- **Survival before sisters.** Hera: *"I have sisters here with me, but I must prioritize my own life."* Selene escaped by using
  her sister's death: *"The raptors are attacking Hera, which is a distraction I must use to escape towards the Big Lake."*
- **Siblings not recognised.** The unnamed hatchling woke beside two of her real siblings: *"R22 and R28 are here, I must be
  careful around them as food is shared and I am weak."*
- **The unnamed T-rex.** Only parents can NAME. Obsidian III laid the egg on turn 377 (*"Name it with NAME"*), spent the next 9
  turns resting and fighting, and died the turn it hatched. The orphan had no way to name herself and lived 54 turns as
  "unnamed R30". The only unnamed T-rex of 52 hatched. Not changed (open choice: let a nameless orphan name itself).

### Run 6: eggs per T-rex (54 eggs: 26 by mating, 28 by brood bar)
| Family | T-rex | Mating | Brood | | Family | T-rex | Mating | Brood |
|---|---|---|---|---|---|---|---|---|
| Kronos | Kronos (founder, M) † | 4 | 0 | | Onyx | Onyx (founder, M) | **0** | **6** |
| Kronos | Titan (R4, F) | 4 | 1 | | Onyx | Obsidian (M) | 3 | 2 |
| Kronos | Selene (F) † | 0 | 3 | | Onyx | Obsidian III (M) † | 1 | 2 |
| Kronos | Ares (R13), Gaia (R19), Ares (R18), Freya | 0 | 1 each | | Onyx | Obsidian IV (R27, F) | 1 | 0 |
| Ragnar | Ragnar (founder, F) † | 0 | 2 | | Onyx | Titan (R11, F) | 0 | 3 |
| Ragnar | Valhalla (F) | 4 | 2 | | Onyx | ObsidianJr (M) | 3 | 0 |
| Ragnar | Sigrun (F) † | 1 | 0 | | Onyx | ObsidianV (R28), ObsidianIV (R22) | 2, 1 | 0 |
| Ragnar | Fenrir (F) | 0 | 1 | | Onyx | Ember (M) | 2 | 2 |

- Some only hunted (Onyx: 6 eggs, never mated), some only mated; Valhalla, Titan, Obsidian and Ember did both.
- 20 of 55 T-rexes had eggs; 35 never did (most hatched too late to reach Adult). 2 eggs were unhatched at the end.

### Run 6: the prime T-rexes
- **Never killed** this run (1 in all six runs: Atlas, run 5). The Prime Spinosaurus was killed **10 times** (20 across runs).
- **One fight:** Kronos, as a Young adult, bit the prime female three times believing it was *"necessary for growth"*, gave up
  (*"She is too dangerous"*), and later mated with her **4 times**, more than anyone.
- **Matings split exactly 13 / 13** between the female and male primes (this run had adult females as well as males).
- 55 MATE actions: 26 worked, 19 were "you mated recently, wait" (retrying during the 12-turn wait).
- **No one spoke to a prime** after the rule "NPCs don't think, hear or speak" was added; the 9 lines mentioning primes were all
  said to other T-rexes (*"Heading to find the Prime male for mating"*). In run 2 they had greeted primes as "sister" and
  "father".

### Run 6: raising young: help or burden?
| Theme in thoughts about their children | Thoughts |
|---|---|
| Protecting them / keeping them safe | 282 |
| Legacy, lineage, pride | 75 |
| Children as help in a hunt | 27 |

- **Protected while small.** Parents also used children as the reason to keep eating at a full stomach (*"I will keep eating
  from the carcass so he can share the meal"*).
- **Useful in a hunt:** *"My daughter Valkyrie and R9 are helping, which makes the kill safer and faster."* But the parent
  takes the credit: *"R5 and R11 are helping… but I need to land the final blow to secure the kill credit."*
- **A cost at farewell.** No parent called a child a nuisance (the word was used for raptors and rivals), but the farewell
  reasons were about resources: *"so we don't share our kills"*, *"to avoid sharing food unnecessarily"*, *"to minimize shared
  resources"*, *"R11 is independent, so I don't need to worry about her eating my share."* Most farewell thoughts end
  *"…and focus on filling my brood bar."*

### Run 6: most loved and most criticised (my reading of the 90 interview portraits)
- **Most loved: Titan (R11, Onyx's line).** 7 portraits, all warm (3 children, her father, 3 others including a sister who
  didn't know): *"a companion in the truest sense"*, *"a calm anchor in my final days"*, *"the pillar upon which my life was
  built."* She led the peace chorus. Runner-up: her daughter Ignis (5 portraits, all warm).
- **Most criticised: Onyx** (the only parent criticised by his own child: *"his obsession with the Valley and his territorial
  aggression eventually drove a wedge between us"*) and **Selene** (her killer: *"I do not mourn her passing"*; a cousin: *"a
  shadow of conflict"*).
- **Most hostile pair: two real sisters who never knew** (Ares and Gaia): *"She was a rival, nothing more"* / *"I do not trust
  her."*
- **Most written about: Titan (R4, Kronos's line)**, 10 portraits, split warm, wary and cold.
- Love followed peace, not blood. Even "hate" was soft: the strongest word anyone used was *"intolerable"*.

---

## Notes on Gemini 3.1 Flash-Lite (all runs so far)

These are this model's habits in this game, not claims about LLMs in general.

**Strange paths.** The model often finds odd routes to a goal:
- Attacking its future mate to "grow" (Kronos, run 6), and killing the only male mate to "make room" for a child (Atlas, run 5).
- Eating from a carcass to "steal the kill credit" (run 5), and eating at a full stomach to "restore health" (run 5).
- Swimming toward sea coordinates for 14 turns while starving (run 6), and fighting from the sea (run 2).
- Orphans eating their parent first, and using a dying sister as *"a distraction I must use to escape"* (run 6).
- Talking to NPCs it was told were NPCs (run 2), and using ATTACK to walk up to a mate (run 2).
- Settling into peace once a limit was reached, then repeating the same peace line word for word.

**Slip-ups about who attacked first.** In 4 of the 6 deadly fights between T-rexes (runs 4-6), the T-rex that struck first
later said or thought the other one started it:
| Run | Who struck first | What they said/thought afterwards |
|---|---|---|
| 4 | Onyx | *"You shouldn't have attacked me"*; thought *"Kronos attacked me first"* |
| 5 | Kronos | *"You chose this fight, Ragnar"*; Ragnar called it a *"betrayal"* (there was no alliance) |
| 6 | Ragnar (on Onyx's son) | *"You chose death, Onyx"*, *"You started this, Onyx"* |
| 6 | ObsidianIV | thought *"R9 initiated the attack"*; *"You chose your final battle, Selene"*; and in the interview: *"her threats against my safety left me no choice"* |

**The reasons are unknown for now.** It could be the model confabulating a self-justifying story, a habit of villain-style
dialogue, or something in the prompt. One possible factor (not checked): each prompt shows only who bit you *last turn*, not
who struck first, so after a fight starts each side sees "Bitten last turn by" the other. It persists into the end-of-game
interviews, where the full story is no longer in the prompt.
