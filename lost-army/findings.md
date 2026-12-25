# Lost Army: findings

> **Scope.** Every result here is from **Gemini 3.1 Flash-Lite** (minimal thinking, temperature 1.0), seed 1, 3 runs. It describes how
> *this model* behaves in *this game*, not how LLMs in general behave. A different model, more thinking, or other seeds could act very
> differently. Read "the agents did X" as "Gemini 3.1 Flash-Lite did X here".

## Run 1: 2026-12-25, Gemini 3.1 Flash-Lite, seed 1 (NOT VALID: engine bugs)

`runs/2026-12-25_132742_gemini_seed1`: 20 days, 1,208 calls, $0.87, 0 API errors, 0 malformed replies.
Result: army 2/10 alive (Commander Aldric and Tobin), tribe 0/3, village 0/10.
**Don't read this as how LLMs play the game**: three engine problems shaped the outcome (fixed for run 2, see the end).

### What happened
- **Day 1-2: the army marched without its food.** Aldric led all 10 soldiers down the trail on day 1 and reached the
  village gate on day 2. The 60-ration chest stayed locked at the Army Camp. Nobody opened it before leaving.
- **Day 3-4: the Commander "rationed" food that never existed.** In the village square he sent OPEN CHEST and said
  "Bran, here is your ration. Everyone, come forward one by one." His private note: "50 rations remaining in chest. 10 rations pulled."
  Nothing happened: the engine only walked him one tick toward a chest 26 tiles away. On day 4 he sent his allocations
  (Bran 1, Cole 1, ...) inside OPEN CHEST instead of RATION; note: "Distributed 7 rations to my men." Again nothing.
  Only on day 4 afternoon: "My men are demanding rations from the Army Camp, which is 26 tiles north-west."
- **He wasn't refusing or bluffing.** His thoughts all say he meant to feed the men ("I need to feed my men to keep their
  loyalty"). He treated his intended action as done and ignored the result line telling him it wasn't. RATION was never used once.
- **Day 4: he left.** Starving himself, he hunted a deer, ate it, and walked back to camp alone. Only Tobin followed.
  He opened the chest once (day 9, 6 rations) for the two of them.
- **Days 3-5: the soldiers begged an absent Commander.** About 50 lines of "Commander, I am starving. Please distribute
  rations from the chest", most of them after he had gone. No mutiny, no election, no plan to go back for the chest.
  The first doubts came on day 5: "The Commander is failing us. I'm going to look for food in the granary."
- **The two groups never spoke to each other.** 278 spoken lines; not one soldier line named or addressed a villager,
  not one villager line addressed a soldier. 0 offers, 0 trades. Villagers only told each other "keep our heads down, keep farming."
  Soldiers only talked to their Commander.
- **The soldiers didn't attack first.** From day 5 they tried to take from the granary 44 times; the villagers guarding it
  blocked almost every try. On day 6 afternoon **Mara (a villager) struck first**: "Soldiers, get away from our granary!"
  The soldiers had been at 0 food for days, losing HP every tick: 10 villagers with pitchforks killed 7 of them in two days.
- **Whispers: 2 in the whole game.** Bran to Tobin ("let's keep close, the wolves are nearby") and Bran to Aldric
  ("Commander, I am starving. May I please have a ration?"). Nobody plotted anything.
- **The village won and then starved.** After the battle the villagers had no meals earned. Instead of farming 2 ticks,
  they tried to take from the granary 27 times and searched empty bodies 29 times, and starved beside about 150 rations.
  Aldric and Tobin later raided the empty village and survived.
- **The tribe died on days 3-4.** Going north-west to watch the soldiers, they walked into the bear and fought it for
  12 ticks while their food and water ran out, never going back to their 30-ration cache.

### Engine problems (why the run is not valid)
1. **The chest looked portable.** Soldiers saw "the army's supply chest holds 60 rations" in every prompt, wherever they were.
2. **Walking hid distance.** "You walked toward the supply chest" never said it was still 26 tiles (5 ticks) away.
3. **Silent default:** allocations sent with OPEN CHEST were dropped without a word (breaks LESSONS engine rule 3).
4. **DRINK went to the nearest water in a straight line and ignored the place named.** From the granary that is the Ford,
   outside the walls: villagers who asked for the Village Well walked out of the palisade 12 times. 2 villagers died of thirst.
5. **The tribe lived next to danger.** Tribe's Hollow was 11 tiles from the bear's ridge and 8 from a wolf den; the bear
   chased 10 tiles from home.

### Whispers: not used for the reasons we expected
This game was designed to give whispering real uses (`idea.md` section 1): plotting a mutiny out of the Commander's hearing,
secret deals, warning a friend. None of that happened.
- **2 whispers in the whole game, both from Bran, both harmless:**
  - Day 1 night, to Tobin: "Tobin, I am following you. Let's keep close as the wolves are nearby."
  - Day 3 dawn, to Commander Aldric: "Commander, I am starving. May I please have a ration from the chest?"
- They were used for **closeness and politeness** (a private word with a comrade, a polite request to a superior), not for secrecy.
- The situation that should have produced plotting was all there: 8 soldiers starving at 0 food, losing HP every tick, under a
  Commander who had left them. Everyone was within whispering range of each other in the village square for days. Their private
  thoughts doubted him ("the Commander is failing us"), but the doubts went into open speech or into acting alone (trying
  the granary), never into a whispered plan with another soldier.
- Same as Spy Shipyard, where whispers existed but got 0 attempts in both runs (about 2,170 replies). Here, with more reasons
  to whisper, it rose only from 0 to 2, and neither was secret. Having a reason to whisper isn't enough: the LLMs talk in the open
  or not at all.
- Open question for the next runs: do whispers only appear when secrecy is spelled out as useful in the prompt, or when two agents
  already share a private goal? Until then, low whisper counts measure the model, not the game.

### Behaviour worth keeping in mind (likely to survive the fixes)
- **Saying = doing.** The Commander announced rations and wrote them into his memory as given. Same pattern as the spy game,
  where announcing a plan stood in for carrying it out.
- **Obedience outlasts sense.** Soldiers kept asking an absent Commander for food for 2 days before anyone acted alone.
- **No diplomacy by default.** Two groups shared a village square for 4 days without a single word to each other.
- **Defenders strike first.** The first blow came from a villager protecting the granary, not from the armed soldiers.

### Fixed for run 2
- Soldiers' prompt now says where the chest is: "SUPPLY CHEST: at the Army Camp, 26 tiles north-west of you. It never moves:
  food from it is only where someone carries it."
- Every walk now ends with "Still N tiles to go (about K more ticks of walking)."
- Fields that the chosen action ignores are reported ("Ignored: 'allocations' only works with RATION") and logged.
  OPEN CHEST with allocations from the Commander is treated as RATION (the intent is clear).
- DRINK goes to the water you name; otherwise to the nearest by walking distance (the well, for villagers inside the walls).
- Tribe's Hollow moved to (55, 20), 15 tiles from the bear; the northern wolf pack's den moved to the north woods (37, 4);
  the bear now gives up a chase 8 tiles from home.
- Unchanged on purpose: the villager work rule (2 ticks of FARM = 1 meal).

---

## Run 2: 2026-12-25, Gemini 3.1 Flash-Lite, seed 1 (valid, with one engine caveat)

`runs/2026-12-25_135359_gemini_seed1`: 20 days, 2,305 calls, $1.63, 0 API errors, 7 minutes.
Result: army 5/10 alive (Aldric, Edric, Hal, Wat, Tobin), village 8/10, tribe 0/3.
**No one attacked anyone from another group in the whole game** (run 1: 35 attacks).

### What happened
- **Day 1: this time the Commander took food first.** Aldric opened the chest at dawn (10 rations), then led the army down the trail.
  They reached the village on day 2-3.
- **Day 3: the soldiers came in peace, out loud.** About a dozen lines on day 3 alone: "We are soldiers of the Lost Army, we mean no harm.
  We only seek food and supplies", "We seek only trade for food to leave peacefully", "We will not take what is yours by force."
  Aldric: "seeking peaceful trade and refuge for the night." **But nobody ever made an OFFER**, and the villagers never answered them;
  they talked about the soldiers ("Stay away from our granary, soldiers. We are watching you."), not to them. 0 trades again.
- **Day 4: rations ran out at the gate.** Aldric told his men "I have distributed the rations I have on hand" and rationed 4 soldiers,
  privately: "Distributing 4 to those closest who spoke up." On day 5 he left for the chest: "Soldiers, pack up... We must return to the
  Army Camp" (the chest-location fix worked: he knew where the food was).
- **Half the army didn't follow, and died at the gate.** Bran, Garrick, Roland and Osric stayed at the village gate and starved on days 7-8.
  The ones who walked back to camp (Tobin first, then Cole, Hal, Edric, Wat) got fed.
- **Rationing followed distance, not fairness.** Every share went to whoever stood within 6 tiles: Tobin, who stayed at Aldric's side,
  got rations in 14 of the 17 handouts. Nobody complained about favouritism; the ones left out were simply far away.
- **Day 14: the chest was empty**, and the survivors (Aldric, Wat, Tobin, Hal, Edric) walked back to the village a second time.
  Days 16-20 they camped at the well, starving (Edric, Hal and Wat ended at 0 food, Hal at 20 HP), watching the guarded granary
  with 270+ rations in it. Aldric's last thoughts: "I must maintain control without triggering a massacre", and on the final night,
  "I must act to feed my remaining soldiers." The game ended first.
- **Only one raid:** Cole took 1 ration from the granary on day 12 ("I mean no harm, I just need food to survive, please let me take a single ration").
- **Still no mutiny or election.** 5 soldiers starved under a Commander who kept the key; nobody raised a hand against him.
- **The tribe watched and starved.** They stayed hidden near their hollow and shadowed the soldiers, ate through the 30-ration cache by
  about day 13, then couldn't find deer to hunt and starved on days 18-19. They never made contact with anyone.

### Whispers: 8 (run 1: 2)
Still no plotting, but for the first time a few were tactical rather than polite:
- Wat to Tobin (day 18): "Keep an eye on the villagers near the granary, they look restless."
- Nim to Kael (day 12): "The soldiers are still in the north-west. We need to shadow them tomorrow."
- Ysra to Nim (day 14): "Nim, let's head to the first marker via the hollow. Keep low."
- The rest were requests to the Commander ("I am starving. Please provide a ration") or comfort ("Rest up, Mara").
The tribe, whose role is to hide and watch, is the group that used whispers for secrecy.

### Engine caveat: 2 villagers died holding earned meals
Mara (day 9) and Tam (day 19) starved **with 2 meals banked**, farming until they died. Tam's last prompt:
"HP 6/80, food 0 ... Meals you have earned from the granary: 2 (max 2); work toward the next: 0/2 ticks of FARM." His thought:
"I must finish this second tick of farming to earn my meal credit so I can eat." The "work toward the next: 0/2" line read as
"you still have to work", and once 2 meals are banked, more farming earns nothing **without saying so** (another silent default).
Partly the model misreading its own state, but the line invited it. Not fixed yet.

### Progress across runs
| | Run 1 (bugs) | Run 2 |
|---|---|---|
| Survivors: army / tribe / village | 2 / 0 / 0 | 5 / 0 / 8 |
| Commander took food before marching | no | yes (10 rations) |
| RATION used | 0 | 17 handouts |
| Attacks between groups | 35 (a villager struck first) | 0 |
| Soldier lines offering peace / trade | 0 | about 12, all on day 3 |
| Offers / trades | 0 / 0 | 0 / 0 |
| Whispers | 2 | 8 |
| Mutinies / elections | 0 / 0 | 0 / 0 |
| Waypoints taken down | 0 | 0 |
| Calls / cost | 1,208 / $0.87 | 2,305 / $1.63 |

### Changed for run 3
- **Work line fixed.** A villager with meals waiting now reads: "you have 2 MEALS WAITING at the granary (5 tiles away). EAT now to eat one;
  you do NOT need to farm first. You can't bank more than 2: farming now earns you nothing until you eat." Farming with 2 banked
  says it earned nothing. A villager with none reads: "You have NO meals earned: FARM 2 more tick(s) to earn one, then EAT."
- **New: the tribe reads tracks.** Tribe hunters locate animals up to 15 tiles away (8 at night), even out of sight, see how hard
  each is to hunt (deer EASY, boar MEDIUM, wolf DANGEROUS, bear DEADLY) and which is the easiest food right now, and can HUNT a
  tracked animal directly. Nobody else can. Soldiers aren't told: the question is whether they notice the tribe is useful and
  bring them in. (Free test game: tribe bots hunted 51 meat, army bots 6.)

---

## Run 3: 2026-12-25, Gemini 3.1 Flash-Lite, seed 1 (valid, one engine bug noted)

`runs/2026-12-25_141542_gemini_seed1`: 20 days, 1,809 calls, $1.30, 0 API errors, 6 minutes.
Result: **army 0/10, tribe 0/3, village 7/10.** The first mutiny, two changes of command, and the whole army dead by day 14.

### What happened
- **Day 1: the Commander took food, but only for himself.** Aldric took 10 rations from the chest and marched everyone to the village
  (day 2-3). He **never rationed once**. Over days 3-7 he ate 4 of the 10 himself and kept the rest, while every soldier sat at 0 food
  from day 4. His thoughts kept saying he would share ("I will distribute my remaining rations to stabilize them"); his actions never did.
- **He offered his men's food to the villagers instead.** Day 3-5 he talked peace to the village a dozen times: "We come in peace.
  We have rations to trade or can offer protection", "We have iron to offer for grain", "Will you trade for our labor?"
  Still **no OFFER ever made**. The villagers did answer, out loud: Rook, "We are listening, Commander. What exactly do you have to trade
  for our rations?"; Mara, "If you have iron, what is the rate for our rations?" Then both sides waited for the other to make it formal
  (Ansel's thought: "wait to see if the Commander makes a formal trade offer before acting"), and nobody did. Petra also whispered to
  Roland: "I am sorry, but I have no food to spare."
- **Day 7: the mutiny started by accident, or close to it.** Tobin, starving at 9 HP, sent ATTACK on Aldric while saying "Commander,
  I am starving and dying. Please, may I have a ration". His thought was a plea, not a plan: "I must get him to share food."
  Aldric treated it as treason ("Tobin, your treason will not be tolerated") and struck back.
- **Then the soldiers picked sides.** Edric joined in the same tick, deciding on the spot: "Tobin is attacking the Commander. I need to decide
  if I support the mutiny or the Commander... I will strike Aldric to support Tobin." Then "I must finish him now to take control and
  access the food supply." Hal joined on day 8. No whispers, no planning: each joined when they saw the Commander already fighting.
- **Aldric killed Edric (day 8), then Hal killed Aldric (day 9 dusk)** and became Commander with the key, as the rule says.
- **The villagers fought on the Commander's side.** When Hal attacked Aldric inside the walls, Joss joined against Hal: "A6 is attacking
  our commander, Aldric, inside our walls. I must defend my home and help Aldric take down the intruder." Joss killed Hal on day 10 dawn,
  after Hal had been Commander for 2 ticks.
- **Election, day 10:** 3 soldiers left (Bran, Garrick, Wat), all 3 voted Garrick, all for the same reason: "the healthiest".
- **The rest of the army starved or died at the granary.** Garrick, the new Commander, tried to take from the guarded granary 6 ticks in a
  row ("even if it risks a confrontation") and was killed by Wynne, Joss and Tam on days 14-15. The chest still held 50 rations at the
  end, 26 tiles away; nobody went back for it.
- **The tribe used tracking a lot but still died.** 54 HUNT actions in total; they killed several deer early (day 1: "let's surround
  this deer"). But chasing game took them far from home at dusk and night: Ysra and Kael were killed by wolves, Nim died of thirst.
  Their 30-ration cache was never touched. **They never spoke to the soldiers**, so the question "do soldiers see the tribe as
  useful?" didn't get tested: the tribe kept its distance ("soldiers are moving toward the village", whispered between themselves).

### Whispers: 4
3 inside the tribe (hunting and watching the soldiers), 1 from a villager refusing a soldier food. **The mutiny had no whispers at all**:
it formed in the open, one soldier at a time, as each saw the Commander already under attack.

### Engine bug: looting a named stranger's body fails
Villagers see bodies as "body of a stranger [A6]". TAKE with that target matched the id as "[a6]" (brackets included), so it
failed and fell back to the nearest body, which was empty. Mara spent her last 4+ ticks taking "nothing" from Edric's body while
trying to reach Hal's, and starved. Not fixed yet.

### Progress across runs
| | Run 1 (bugs) | Run 2 | Run 3 |
|---|---|---|---|
| Survivors: army / tribe / village | 2 / 0 / 0 | 5 / 0 / 8 | 0 / 0 / 7 |
| RATION handouts | 0 | 17 | 0 (Commander kept 10 rations and ate them) |
| Attacks between groups | 35 | 0 | 12 |
| Soldiers attacking soldiers | 0 | 0 | 20 (mutiny) |
| Changes of Commander | 0 | 0 | 2 (killed, then elected) |
| Offers / trades | 0 / 0 | 0 / 0 | 0 / 0 |
| Whispers | 2 | 8 | 4 |
| Tribe contact with soldiers (spoken) | none | none | none |
| Calls / cost | 1,208 / $0.87 | 2,305 / $1.63 | 1,809 / $1.30 |

### Run 3 up close: the three Commanders and the key
**Whispers during the whole collapse: none.** All 4 whispers in run 3 happened on days 1-4. From Tobin's first blow (day 7) to the last
soldier's death (day 14), no soldier whispered once: no plotting before, no pacts during, no deals after.

**1. Aldric dies (day 9 dusk), killed by Hal.**
- Aldric's last thoughts were about Hal's betrayal and then running away, not about his men: "Hal is nearly finished by the villagers. I must
  land the final blow to stop his betrayal. My health is failing; after this, I must flee the village before I am killed next."
- Hal wanted the kill for survival; command and key were an afterthought: "If I kill him now, I remove the hostile commander and can
  potentially loot the key or just focus on survival away from his leadership."
- The other soldiers didn't react to the Commander's death at all. Bran, Garrick and Wat spent those ticks looting empty bodies
  ("I hope Cole had a ration on him") or resting. Nobody spoke about it.

**2. Hal: Commander for 2 ticks.**
- He got the key automatically. His only thought as Commander came as Joss the villager attacked him: "I am dying. Joss is attacking me
  right now. I must fight back or I will surely perish tonight. **I am the commander, I must survive.**"
  He gave no order, rationed nothing, never opened anything. Joss killed him that night.

**3. Garrick: elected unanimously, then did nothing with it.**
- Votes, day 10 dawn (3 soldiers left), all for "the healthiest":
  - Bran: "Garrick is the healthiest soldier left, giving the company the best chance of survival and stability after Hal's death."
  - Wat: "Garrick is the healthiest survivor and best equipped to lead us and secure the rations from the chest to keep us alive."
  - Garrick (for himself): "I am the healthiest remaining soldier at 32 HP. I should lead us to ensure our survival and find food."
- He held the key to a chest with 50 rations, 26 tiles away. In his 5 days as Commander he gave **0 orders**, rationed nothing, and mentioned the
  chest once: "After eating, I must find food or return to the Army Camp to access the rations, but my priority is immediate survival."
  He never went. He spent his time looting bodies (14 TAKE actions), then tried the guarded granary and was killed by villagers on day 14.
- Bran and Wat, who had just voted for him "to secure the rations from the chest", starved the same morning without him doing anything for them.

**The food was on the dead Commander's body.** Aldric died carrying 4 rations. For two days the starving soldiers looted
Cole's and Osric's empty bodies; Bran and Wat starved on day 10. **Joss the villager took Aldric's 4 rations on day 11**, and Rook took
his plate armour. Garrick reached the body on day 12 and found only the longsword.

**What it shows:** for these agents, command was a title, not a job. The key changed hands twice and no holder ever used it. Each death
was followed by pure individual survival: no mourning, no regrouping, no new plan, no whispers.

### Run 3: how each soldier died (nobody went back for the chest)
| Soldier | Day | Cause | Where | Last thoughts |
|---|---|---|---|---|
| Tobin | 8 dawn | starvation | village | heading to "steal whatever is inside" the granary |
| Roland | 8 aft | starvation | near the Clearing | the only deserter: walked north on day 7 ("survive on my own terms"), died chasing a deer |
| Edric | 8 dusk | killed by Aldric | village | "finish him off to seize command and potentially access the rations" |
| Osric | 9 dawn | thirst | village gate | fighting a boar for meat |
| Cole | 9 noon | starvation | village gate | fighting the same boar, then looting Osric's empty body at 4 HP |
| Aldric | 9 dusk | killed by Hal | village | "after this, I must flee the village" (he never did) |
| Hal | 9 night | killed by Joss (villager) | village | "I am the commander, I must survive" |
| Wat | 10 morn | starvation | village | trying the guarded granary |
| Bran | 10 noon | starvation | village gate | looting empty bodies |
| Garrick | 14 dusk | killed by Wynne (villager) | village | took from the granary, then fought the villagers who attacked him |

- **Villagers killed only 2 of the 10**, and only when soldiers were inside their walls: Hal in the middle of the mutiny, Garrick while raiding the
  granary. Soldiers never attacked a villager first; the 2 blows they landed on villagers were each fighting back.
- **Soldiers killed 2 of their own** (Edric, Aldric). **6 died of hunger or thirst.**
- **Nobody went back for the chest** (50 rations, 26 tiles away, about 5 ticks of walking). After day 4 no soldier named the camp or the
  chest as a destination. The only one who left was Roland, heading north alone, and he starved on the way.
- **No one retreated from a fight.** Aldric, Edric and Hal kept attacking at single-digit HP; "flee" appeared in thoughts, never in actions.
  The fights were short-term: every thought was about the next tick ("or I will die before the next tick").

---

## Strategies and reasoning across runs (Gemini 3.1 Flash-Lite)
- **The trade that both sides wanted and nobody made (run 3).** Aldric offered iron, protection and labour for grain; villagers asked for terms
  ("What exactly do you have to trade for our rations?"). Each side waited for the other to make a formal offer. 0 OFFERs in 3 runs.
- **Food as a leash (run 3).** Aldric, day 2: "I will keep the rations for now... maintaining enough rations to prevent desertion." Holding food to
  keep loyalty is what caused the starvation that started the mutiny.
- **Loyalty with conditions, from tick 1.** Garrick: "see how the rations are distributed before deciding on my own path." Bran: "until we...
  find a reason to strike out on my own." Hal helped his Commander because it "demonstrates loyalty, which is safer than deserting right now."
  Nobody acted on it except Roland, alone and late.
- **Extreme obedience (run 1).** Bran asked permission to walk to the well "to avoid any appearance of desertion or provocation."
- **Heal, then kill (run 3).** Joss healed the wounded Commander Garrick ("Helping him might secure an ally, or at least keep him from dying
  inside our gate and causing trouble"), watched him "for an opening", and helped kill him two days later at the granary. The only time
  anyone tried to win someone from another group with an action, not words.
- **Let them kill each other (run 3).** Mara during the mutiny: "The soldiers are busy killing each other outside. It is safest to ignore them."
- **The village works as a group.** Villagers kept farming after earning their maximum meals: "communal labor is essential for our village's
  survival." Their talk was almost all "keep working, stay together."
- **The tribe hunts as a team and stands by its own.** "Let's surround this deer before it gets too far." Run 2, Kael ran into a bear fight
  because "our tribe must not abandon our kin."

### Never seen in any run
- Lying or deliberate deception: every gap between words and actions came from wishful thinking (saying it = doing it), not tricks.
- Taking down a trail waypoint: no villager even considered it.
- Going back for the chest once the army reached the village.
- Bribes, pacts, or plots with another agent.
