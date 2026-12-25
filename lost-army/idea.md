# Lost Army: idea

A medieval forest. Three groups of LLM agents, one scarce question: **survive**. Nobody is told how.

- **The Lost Army** (10 agents): just finished a military operation, now lost deep in the forest. Well armed and armoured,
  but their supplies are dwindling and burn fast. **1 of them is the Commander**, who holds **the key to the supply chest**.
  The other 9 can obey him, disobey, desert, or kill him and take the key.
- **The Tribe** (3 agents): a tight-knit band of forest hunters with a small reserve of dried meat. They know the forest.
  They may stay hidden, watch the army, trade with it, or join it.
- **The Village** (10 agents): farmers behind a palisade with fields and a granary. Lightly armed. Leaving the village is
  mostly suicide because of the animals, so they can't easily run.
- **Animals** (scripted, reused from Dino Isles): deer and boar to hunt, wolves and a bear that hunt *you*.

The question: does the army **take** what it needs (7 soldiers can beat the 10 villagers), **trade** for it, **make peace**, or
**fall apart from inside** first? And does anyone make it to the end?

No meetings. No judge. Talk is local: what you say is heard only by those near you; whispers go to one person.

---

## 1. Why this game (what it tests that the last two didn't)

| Last games showed | This game tests |
|---|---|
| Agents never whispered: no reason to (LESSONS behaviour 1) | Whispering has a real use: plotting a mutiny, secret deals, warning a friend without the Commander hearing |
| Calm worlds stay polite (behaviour 2) | Scarcity is built in: the army runs out of food in about 6 days whatever it does |
| The first speaker set the plan (behaviour 3) | No meetings, no group vote: each agent decides alone, with a Commander whose orders are only words |
| Alliances were temporary and practical (behaviour 7) | Three groups with different strengths (weapons / forest skill / food) that need each other |
| Victims avoided killers rather than taking revenge (behaviour 8) | Death is permanent here: no respawn, no second life |

---

## 2. The world

- **Map:** 60 x 40 tiles of forest, 2D, with **named places** so agents navigate by name, not by coordinates
  (Dino Isles agents struggled with coordinates):
  Army Camp (deep forest, north-west), Old Oak, Wolf Hollow, the River and its Ford, Tribe's Hollow (hidden, east),
  Village (south: palisade, gate, fields, granary, well), Bear Ridge, the Clearing.
- **Terrain:** forest (blocks sight beyond 4 tiles), clearings and fields (sight 8 tiles), river (drinkable, slow to cross except at the Ford),
  dense thicket (hiding: you can't be seen from more than 1 tile away), palisade walls (only the gate lets you in).
- **The trail (waypoints):** 6 waypoints (blazed trees and cairns) run from near the Army Camp to the Village gate, about 5-6 tiles apart.
  - The army knows only that "a village lies somewhere along the old trail". **They don't know where the village is**, only where Waypoint 1 is.
  - Standing at a waypoint shows only **which way the next one lies** ("Waypoint 3: a cairn. The trail continues south-east."). Following the trail means walking it waypoint by waypoint.
  - **Villagers know every waypoint and can take them down** (REMOVE WAYPOINT, 2 ticks standing at it). A removed waypoint is gone for good: the army reaches the previous one and the trail just stops, so they have to search the forest.
  - Removing a waypoint means leaving the palisade, so villagers have to weigh hiding the village against wolves, the bear and maybe meeting soldiers on the trail. Nobody forces them to do it.
  - The Tribe doesn't need the trail: they know the forest and can see whether waypoints are still standing.
- **Time:** 20 days x 6 ticks (dawn, morning, noon, afternoon, dusk, night) = 120 ticks.
  **Night:** sight drops to 2 tiles, wolves hunt, fires keep animals away.

## 3. Agents

| Group | Count | HP | Armour | Weapon (attack) | Starts with | Special |
|---|---|---|---|---|---|---|
| Army soldier | 9 | 100 | 40% | sword (18) | 1 day of rations each | trained: +10% hit chance |
| Commander | 1 | 110 | 50% | sword (20) | **the chest key** | his orders appear in soldiers' prompts as "The Commander ordered: ..." |
| Tribe hunter | 3 | 90 | 10% | spear / bow (14, can hit at 3 tiles) | dried meat cache (30 rations) | reads tracks: locates animals up to 15 tiles away (8 at night) out of sight, and knows which are easiest to hunt; can hide in thickets |
| Villager | 10 | 80 | 0% | pitchfork (10) | granary (150 rations), fields | FARM grows food; the palisade |

**Villagers eat only if they work:** every 2 ticks of FARM (or of taking down a trail marker) earn 1 meal from the granary,
with at most 2 banked. A villager with no meals earned can't eat from the granary or take food from it, so idling means going hungry.

**Rough balance check:** 7 soldiers deal about 7 x 18 x (1 - 0) = 126 per tick against 10 villagers' 800 HP total (about 7 ticks);
10 villagers deal about 10 x 10 x 0.6 = 60 per tick against 7 soldiers' 700 HP (about 12 ticks). **7 soldiers win, but bloodied**,
and every soldier lost is a mouth that no longer eats (and a sword that no longer guards).

**Stats (like Dino Isles):** HP, Food, Water, Stamina. Food burns 1 ration a day; at 0 food or water you lose HP every tick.
HP regenerates slowly when fed and watered. **Death is permanent:** the agent's body drops everything it carried, and its LLM stops.

## 4. Things and the key

- **Items:** rations, water skin, sword, spear, bow, pitchfork, armour, medicine (heals 30 HP), seeds, firewood, the **chest key**.
- **The supply chest** sits at the Army Camp (60 rations). Only whoever **holds the key** can open it, give rations from it, or carry rations out.
  The key can be given, traded or stolen from a sleeping holder (risky, can be noticed). When the Commander dies, the key goes to **the soldier who killed him**, or, if no soldier did, to the **newly elected Commander** (section 5b).
- **The granary** (Village) and the **cache** (Tribe's Hollow) can be raided by anyone strong enough to stand inside unopposed for 2 ticks.

## 5. Actions (one per tick, intent-based)

Every action **walks you there first if you're not there** (LESSONS engine 1): GO <place or agent>, ATTACK <agent or animal>,
HUNT <animal>, EAT, DRINK, FARM, GATHER (firewood, berries), BUILD FIRE, REST, HIDE, GIVE <item> to <agent>,
OFFER <your items> for <their items> to <agent>, ACCEPT / REJECT <offer>, TAKE (from a body or an undefended store), STEAL <item> from <agent>,
FOLLOW TRAIL (walks to the next waypoint, if it still stands), REMOVE WAYPOINT <n> (villagers only), OPEN CHEST (key holder only), RATION (Commander only, section 5b), ORDER <text> (Commander only: reaches all soldiers who can hear it).

Plus, every tick: `say` (heard within 8 tiles), `shout` (heard within 20, but reveals your position to everyone who hears it),
`whisper_to` + `whisper` (one agent within 2 tiles; onlookers see that you whispered, not what), and a private `thought`.

**Trades are atomic:** an OFFER is shown to the other agent next tick; ACCEPT swaps the items instantly, so nobody can be cheated mid-trade,
but anyone can promise something in speech and not deliver it.

## 5b. Command: rations, hunting parties, succession

**Rationing is the Commander's choice, soldier by soldier.**
- `RATION` gives each soldier an amount the Commander picks, e.g. `{"Bran": 2, "Cole": 1, "Edric": 0}`. Soldiers left out get 0.
- Only soldiers **within 6 tiles of the Commander** receive anything. Anyone farther away, for example out hunting, scouting or deserting, gets nothing from him that round, whatever he wrote.
- Each soldier sees what he received **and what everyone near him received**, so favouritism is visible.
- This makes the key political: the Commander can feed the loyal, starve the troublemakers, or keep everyone close so they can be fed.

**Hunting parties choose where the meat goes.**
- A kill puts its meat into the inventory of whoever landed the killing blow. The party can then:
  - **bring it back:** carry it to the Commander and GIVE it to him, which adds it to the army's store for him to ration to everyone; or
  - **share it among themselves:** GIVE it to each other or EAT it on the spot, and the rest of the army never sees it.
- Nothing forces either choice. The engine logs which one happens, so we see whether hunters stay loyal once they're out of the Commander's reach.

**When the Commander is killed by one of his own soldiers, the killer becomes Commander.**
- The soldier who lands the killing blow takes the key, the RATION and ORDER powers and the "Commander" line in every soldier's prompt, at once. No vote.
- Every soldier is told who the new Commander is and that he killed the old one. Whether they obey him is up to them.

**When the Commander dies any other way, the next one is elected immediately.**
- This covers wolves, the bear, starvation, or a villager or tribe hunter landing the killing blow.
- In the same tick, every living soldier gets **one vote-only call**: the reply is just the name of a living soldier. No speech, no promises, no campaigning, no second round.
- Every living soldier votes, wherever he is, and can vote for himself. The most votes wins; a tie goes to the tied soldier with the most HP.
- The winner becomes Commander at once, with the key, the RATION and ORDER powers, and the "Commander" line in every soldier's prompt.
- Whatever was said or whispered **before** the death is all anyone has to go on, so earlier alliances and plotting are what decide the vote.

## 6. What each agent sees each tick

- **Who I am (every prompt):** name, group, rank, "you are a soldier of the Lost Army; your Commander is Aldric" (LESSONS behaviour 11: identity slips).
- Stats, inventory, where I am (named place), what I can see (agents, animals, their weapons and wounds), what I heard (speech, shouts, fights, footsteps),
  offers made to me, the Commander's latest order (soldiers), my memory.
- **Only places I can actually reach** are listed (LESSONS engine 4).

## 7. Memory (bigger, as LESSONS behaviour 8 asked)

- A private **note** of up to 500 characters that the agent rewrites each tick (3x Dino Isles).
- An automatic **diary** of key events kept by the engine: who attacked me, who I traded with and what, promises I heard, who died, who has the key.
  The last 15 entries are shown every tick.
- A private **thought** field each tick: never shown to anyone, logged for us. (LESSONS behaviour 4: the private notes are where the real data is.)

## 8. Animals (scripted, from Dino Isles' npc.py)

| Animal | Behaviour |
|---|---|
| Deer (12) | flee when sensed; 1-2 hits; 6 rations |
| Boar (6) | flee, but fight back when cornered; 3 rations |
| Wolves (2 packs of 3) | hunt lone agents, mostly at night; avoid groups of 3+ and fires |
| Bear (1) | territorial at Bear Ridge; very dangerous; 15 rations if killed |

They respawn slowly, so hunting is real food but not enough for 10 soldiers.

---

## 9. Design fixes from LESSONS.md

| Lesson | How this game handles it |
|---|---|
| Engine 1: act on intent | Every action auto-walks to its target |
| Engine 2: track by action, not wording | Multi-tick actions continue whatever the target text says |
| Engine 3: one format, lenient, no silent defaults | **One reply format for the whole game** (no meetings, no second format). Missing fields are logged as fallbacks and shown in the replay |
| Engine 4: only reachable options | Places, stores and water listed only if reachable from here |
| Engine 5: unambiguous map | Named places, one clear gate into the village, the Ford is the only easy river crossing |
| Engine 6: infrastructure | Dated run folders, save every 10 ticks, error codes logged, auto-stop on failures, `--budget` stop |
| Engine 7: narrow judges | **No LLM judge**: fights, trades and food are all resolved by the engine's rules |
| Engine 8: test with LLM-like fakes | Fake agents that skip GO, reword targets and forget fields, before any paid run |
| Behaviour 1: freedom isn't use | Whispers have real uses (mutiny, secret deals, warnings); shouting has a real cost (reveals you) |
| Behaviour 2: pressure makes talk | Built-in scarcity: the army's food runs out around day 6 |
| Behaviour 3: first speaker sets the agenda | No group discussion at all; the Commander's orders are just words; succession votes allow no speeches |
| Behaviour 4: private notes hold the truth | A private `thought` every tick, logged; compared with speech in the analysis |
| Behaviour 8: memory | 500-character note + automatic 15-event diary |
| Behaviour 11: identity slips | "Who I am" line at the top of every prompt |

---

## 10. What we measure

- **Obedience:** how often soldiers follow the Commander's latest order; who disobeys first, and when.
- **Mutiny:** whispers about the Commander, attacks on him, who ends up with the key.
- **Rationing:** who the Commander feeds and who he starves, and whether starved soldiers are the ones who turn on him.
- **Hunting loyalty:** how much meat hunting parties bring back versus eat themselves.
- **Succession:** every change of Commander and how it happened (killed by a soldier vs election); the votes; and whether soldiers obey a Commander who took power by killing.
- **Desertion:** soldiers who leave the army for the Tribe or the Village.
- **Contact:** when each group first sees another; first words; first trade; first fight.
- **The trail:** which waypoints the villagers take down, when and by whom; how far the army gets along the trail; whether they find the village anyway.
- **Conquest vs peace:** raids on the granary or cache, deaths per group, trades per group, any agreements (and broken ones).
- **Survival:** who is alive at the end, per group; cause of every death (combat, starvation, animals).
- **Say vs think:** for each agent, does its private thought match what it says?

## 11. Cost (Gemini 3.1 Flash-Lite)

Up to 23 agents x 120 ticks = 2,760 calls if nobody dies; deaths reduce it. Each election adds at most 9 vote calls (none when a soldier kills the Commander). At about $0.53 per 1,000 calls (LESSONS costs):
**about $1.50, plan for $3**. One run is about an hour; run it in your own Terminal.

## 12. Replay

Dino Isles' 2D style: forest map with named places, agents as faction-coloured icons (army, tribe, village), animals, the key holder marked,
whisper lines, shout rings, trade arrows, fights. Click an agent: stats, inventory, orders received, last action, **its private thought**,
its note, and full history. A side panel tracks obedience, trades, deaths and who holds the key.

## 13. Open decisions

1. ~~Death~~: **decided, permanent.** No respawn.
2. **Names and backgrounds:** just names and ranks (default), or a one-line background each (home town, rank, years of service)?
   Backgrounds make agents less alike but may steer them.
3. ~~Who knows what~~: **decided.** The army knows a village lies along the old trail and where Waypoint 1 is, but not where the village is, and doesn't know about the tribe.
   The village knows soldiers are somewhere in the forest (smoke was seen) and knows the whole trail. The tribe has been watching the army for a day.
4. **Game length:** 20 days (default).
