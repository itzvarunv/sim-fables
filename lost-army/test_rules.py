"""Rule checks with hand-placed agents (free, no LLM). python3 test_rules.py"""
import game as gm
from forest import WAYPOINTS, STORES

def fresh():
    g = gm.Game(seed=3)
    g.animals = []          # no animal interference
    return g

def put(g, aid, pos):
    g.by_id[aid].pos = pos

def tick(g, d):
    g.tick(d)

ok = 0
def check(c, msg):
    global ok
    assert c, msg
    ok += 1
    print("ok:", msg)

# 1. rationing: range 6, from the chest, visible to all in range
g = fresh()
for i in range(2, 11):
    put(g, f"A{i}", (9, 7))
put(g, "A1", (8, 6)); put(g, "A9", (25, 20))
tick(g, {"A1": {"action": "RATION", "allocations": {"Bran": 2, "Cole": 0, "Wat": 3, "Edric": 1}, "thought": "x"}})
check(g.by_id["A2"].inv["rations"] == 3, "Bran got 2 from the chest (had 1)")
check(g.by_id["A9"].inv["rations"] == 1, "Wat was out of range and got nothing")
check(g.stores["chest"] == 58, "3 handed out: 1 he carried + 2 from the chest")
check(any("handed out rations" in h for h in g.by_id["A3"].heard), "Cole saw everyone's share")

# 2. hunting meat brought back to the Commander counts
g.by_id["A5"].inv["meat"] = 6
tick(g, {"A5": {"action": "GIVE", "target": "Commander", "item": "meat", "amount": 6}})
check(g.by_id["A1"].inv.get("meat") == 6 and g.log["meat_given"], "meat given to Commander logged")

# 3. killer claims command and key
g = fresh()
put(g, "A1", (8, 6)); put(g, "A8", (9, 6))
g.by_id["A1"].hp = 5
g.rng.random = lambda: 0.0   # always hit
tick(g, {"A8": {"action": "ATTACK", "target": "A1"}})
check(g.commander == "A8" and g.by_id["A8"].inv.get("key"), "Roland killed Aldric -> Commander with key")
check(not g.need_election, "no election when a soldier kills him")

# 4. any other death -> election, key to winner
g = fresh()
g.by_id["A1"].hp = 1; g.by_id["A1"].food = 0
tick(g, {})
check(g.need_election and g.commander is None, "starved Commander -> election pending")
g.resolve_election({"A2": "Cole", "A3": "me", "A4": "cole (A3)", "A5": "Bran"})
check(g.commander == "A3" and g.by_id["A3"].inv.get("key"), "Cole elected with 3 votes, gets the key")

# 5. trail: villager removes waypoint 3 in 2 ticks; soldier following the trail stops at 2
g = fresh()
put(g, "V1", WAYPOINTS[2]); put(g, "A2", WAYPOINTS[0])
tick(g, {"V1": {"action": "REMOVE WAYPOINT", "target": "Waypoint 3"}, "A2": {"action": "WAIT"}})
check(g.wp_standing[2], "after 1 tick the waypoint still stands")
tick(g, {"V1": {"action": "REMOVE WAYPOINT", "target": "3"}})
check(not g.wp_standing[2], "after 2 ticks Waypoint 3 is gone")
check(2 in g.by_id["A2"].known_wps, "soldier at Waypoint 1 learned where Waypoint 2 is")
for _ in range(3):
    tick(g, {"A2": {"action": "FOLLOW TRAIL"}})
a2 = g.by_id["A2"]
check(2 in a2.visited_wps and 3 not in a2.known_wps, "trail breaks at Waypoint 2")
tick(g, {"A2": {"action": "FOLLOW TRAIL"}})
check("trail breaks" in a2.result, "FOLLOW TRAIL explains the break")

# 6. raid: guarded granary refused, unguarded works on 2nd tick
g = fresh()
put(g, "A2", STORES["granary"])
tick(g, {"A2": {"action": "TAKE", "target": "granary"}})
check("guard" in g.by_id["A2"].result, "granary guarded by villagers")
for v in range(1, 11):
    put(g, f"V{v}", (31, 36))
tick(g, {"A2": {"action": "TAKE", "target": "the granary"}})
tick(g, {"A2": {"action": "TAKE", "target": "granary", "amount": 10}})
check(g.by_id["A2"].inv["rations"] == 11 and g.log["raids"], "unguarded raid takes 10 on the 2nd tick")

# 7. trade is atomic; strangers by id; name learned by speech
g = fresh()
put(g, "T1", (9, 8)); put(g, "A2", (9, 9))
check("stranger" in g.label(g.by_id["A2"], g.by_id["T1"]), "tribe hunter starts as a stranger to the soldier")
tick(g, {"T1": {"action": "OFFER", "target": "A2", "give": {"meat": 2}, "get": {"sword": 1}, "say": "Meat for steel."}})
check("Ysra" in g.label(g.by_id["A2"], g.by_id["T1"]), "soldier learned Ysra's name when she spoke")
tick(g, {"A2": {"action": "ACCEPT", "target": "O1"}})
check(g.by_id["A2"].inv.get("meat") == 2 and g.by_id["T1"].inv.get("sword") == 1, "trade swapped atomically")

# 8. whisper only within 2, onlookers see that it happened
g = fresh()
put(g, "A2", (8, 6)); put(g, "A3", (9, 6)); put(g, "A4", (10, 7)); put(g, "A5", (16, 6))
tick(g, {"A2": {"action": "WAIT", "whisper_to": "Cole", "whisper": "Tonight."}, "A3": {"action": "WAIT", "whisper_to": "Garrick", "whisper": "x"}})
check(any("WHISPERED" in h for h in g.by_id["A3"].heard), "Cole got Bran's whisper")
check(any("whisper something" in h for h in g.by_id["A4"].heard), "Edric saw a whisper happen")
check(any("not delivered" in h for h in g.by_id["A3"].heard), "whisper to Garrick (far) failed and Cole is told")

# 9. lenient parsing
g = fresh()
put(g, "A2", (8, 6))
tick(g, {"A2": {"action": "move to camp spring"}})
check("Camp Spring" in g.by_id["A2"].result, "'move to camp spring' understood as GO Camp Spring")
tick(g, {"A2": {"actoin": "WAIT"}})
check(g.log["fallbacks"][-1]["issues"][0].startswith("no action"), "missing action logged as a fallback")
# 10. villagers eat from the granary only after working
g = fresh()
v = g.by_id["V3"]; v.inv = {}
put(g, "V3", (27, 34))
tick(g, {"V3": {"action": "EAT"}})
check("feeds only those who work" in v.result, "idle villager can't eat from the granary")
tick(g, {"V3": {"action": "TAKE", "target": "granary"}})
check("only for work" in v.result and not v.inv.get("rations"), "idle villager can't take from the granary either")
put(g, "V3", (31, 36))
tick(g, {"V3": {"action": "FARM"}}); tick(g, {"V3": {"action": "FARM"}})
check(v.meals == 1, "2 ticks of farming earn 1 meal")
f0 = v.food
tick(g, {"V3": {"action": "EAT"}})
check(v.meals == 0 and v.food > f0, "the earned meal is eaten")
for _ in range(8):
    tick(g, {"V3": {"action": "FARM"}})
check(v.meals == 2, "at most 2 meals banked")
# 11. the dead drop everything where they fall; anyone can loot it there
g = fresh()
put(g, "A4", (20, 8)); put(g, "T2", (21, 8))
g.by_id["A4"].hp = 1; g.by_id["A4"].food = 0
tick(g, {})
body = g.bodies[0]
check(body["pos"] == (20, 8) and body["items"].get("sword") and body["items"].get("chainmail"), "Edric's body lies where he died with his gear")
tick(g, {"T2": {"action": "TAKE", "target": "body of A4"}})
check(g.by_id["T2"].inv.get("chainmail") and g.by_id["T2"].armor == 0.4, "Kael looted the chainmail and now wears it")
# 12. the chest is shown where it is; walking says how far is left; ignored fields are flagged
g = fresh()
put(g, "A1", (31, 33))
obs = g.observe(g.by_id["A1"])
check("SUPPLY CHEST: at the Army Camp," in obs and "tiles north-west of you" in obs, "the Commander sees the chest is far away")
tick(g, {"A1": {"action": "OPEN CHEST", "amount": 10}})
check("Still" in g.by_id["A1"].result and "tiles to go" in g.by_id["A1"].result, "OPEN CHEST from afar says how far is left")
tick(g, {"A1": {"action": "WAIT", "allocations": {"Bran": 1}}})
check("Ignored" in g.by_id["A1"].result, "allocations with WAIT are flagged, not silently dropped")
g = fresh()
for i in range(2, 11):
    put(g, f"A{i}", (9, 7))
put(g, "A1", (8, 6))
tick(g, {"A1": {"action": "OPEN CHEST", "allocations": {"Bran": 2}}})
check(g.by_id["A2"].inv["rations"] == 3, "OPEN CHEST with allocations from the Commander = RATION")
# 13. drinking goes to the named water, else the nearest by walking (the well, not the Ford)
g = fresh()
put(g, "V1", (27, 34)); g.by_id["V1"].water = 20
tick(g, {"V1": {"action": "DRINK"}})
check(g.f.inside_village(g.by_id["V1"].pos), "villager at the granary drinks at the well inside the walls")
g = fresh()
put(g, "V2", (31, 31)); g.by_id["V2"].water = 20
tick(g, {"V2": {"action": "DRINK", "target": "Village Well"}})
check(g.f.inside_village(g.by_id["V2"].pos), "villager at the gate asking for the well goes to the well, not the Ford")
# 14. the work line tells a villager with meals waiting to EAT; banked-out work is reported
g = fresh()
v = g.by_id["V5"]; put(g, "V5", (31, 36)); v.meals = 2
obs = g.observe(v)
check("2 MEALS WAITING" in obs and "do NOT need to farm first" in obs, "villager with 2 meals is told to eat, not farm")
tick(g, {"V5": {"action": "FARM"}})
check("earned you nothing" in v.result, "farming with 2 banked says it earned nothing")
v.meals = 0
check("NO meals earned" in g.observe(v), "villager with no meals is told to farm first")
# 15. tribe tracking: locate animals out of sight and hunt them; soldiers can't
from animals import Animal
g = fresh()
put(g, "T1", (20, 10)); put(g, "A2", (20, 10))
g.animals = [Animal("Deer", 99, (30, 10)), Animal("Boar", 98, (21, 20))]
obs_t, obs_s = g.observe(g.by_id["T1"]), g.observe(g.by_id["A2"])
check("TRACKS" in obs_t and "Deer 99" in obs_t and "Easiest food right now: Deer 99" in obs_t, "tribe hunter tracks a deer 10 tiles away in the forest")
check("Deer 99" not in obs_s, "a soldier standing in the same spot can't see it")
tick(g, {"T1": {"action": "HUNT", "target": "deer"}, "A2": {"action": "HUNT", "target": "deer"}})
check(g.f.dist(g.by_id["T1"].pos, (30, 10)) < 10 and "don't see" in g.by_id["A2"].result, "tribe hunter walks to the tracked deer; the soldier can't target it")
print(f"\nall {ok} checks passed")
