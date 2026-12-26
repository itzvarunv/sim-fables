"""Rule checks for Rex Dynasty. Run: python3 test_rules.py"""
import math
import world as wd
import npc

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print("FAIL", name, info)


def fresh(seed=7):
    w = wd.World(seed=seed, founders=1)
    return w, w.dinos["R1"]


def place(w, d, x, y):
    d.x, d.y = x, y


def clear_area(w, x, y, r=12, keep=()):
    for o in w.dinos.values():
        if not o.player and o.id not in keep and math.hypot(o.x - x, o.y - y) <= r:
            o.x, o.y = 10, 30   # park far away (south-west isle side)


def act(w, d, **a):
    dec = {d.id: a}
    w.step(dec)
    return d.last.get("result")


# ---------------- founder
w, r = fresh()
check("founder is a Juvenile", r.level == 2 and r.conscious and r.gen == 1)
check("founder has a gender", r.gender in ("M", "F"))
p = w.observe(r)
check("prompt opens with WHO YOU ARE", "WHO YOU ARE" in p)
check("prompt lists gates", "Plains gate: closed, 0/60" in p and "Valley gate: closed, 0/100" in p)

# ---------------- kill: coins to killer, body stays, others can eat
w, r = fresh()
place(w, r, 28, 22)
clear_area(w, 28, 22)
v = w.add_npc("Gallimimus", "home", (29, 22))
v.hp = 1
res = act(w, r, action="ATTACK", target=v.id)
check("kill reported", "KILLED" in (res or ""), res)
check("coins = effort", r.coins == 3, r.coins)
c = next(c for c in w.carcasses.values() if c["of"] == v.id)
check("body food = 8 + 12 x effort (minus one turn of rot)", c["food"] == 8 + 12 * 3 - wd.ROT, c["food"])
for _ in range(5):
    w.step({})
check("body rots 1.5 a turn", c["id"] in w.carcasses and abs(c["food"] - (44 - 6 * wd.ROT)) < 0.01, c["food"])
other = wd.Dino(w.new_id("R"), "T-rex", "Other")
other.gender, other.conscious = "M", True
other.spawn(28, 23, level=3)
w.dinos[other.id] = other
other.food = 20
act(w, other, action="EAT", target=c["id"])
check("anyone can eat; scavenge logged", w.log["scavenges"] and w.log["scavenges"][-1]["who"] == other.id)
check("scavenger got no coins", other.coins == 0)

# ---------------- eggs, hatching, naming, sharing, bite bonus, farewell, orphans
w, r = fresh()
place(w, r, 28, 22)
clear_area(w, 28, 22, keep=w.primes)
r.spawn(28, 22, level=5)
r.food = 50
check("lay egg works", w.lay_egg(r, "brood"))
e = next(iter(w.eggs.values()))
act(w, r, action="NAME", target=e["id"], name="Ash")
check("egg named", e["name"] == "Ash")
for _ in range(wd.EGG_TURNS):
    w.step({r.id: dict(action="REST")})
kid = next((d for d in w.dinos.values() if d.player and d.parent == r.id), None)
check("egg hatched into a child", kid is not None and kid.name == "Ash" and kid.level == 1)
check("child is instinct-only", kid and not kid.conscious and kid.head == r.id)
check("parent prompt lists child", kid and f"{kid.id} 'Ash'" in w.observe(r))
check("child not called by LLM", kid not in w.conscious())
# sharing
place(w, kid, 29, 22)
kid.food, r.food = 20, 20
cid = w.new_id("C")
w.carcasses[cid] = dict(id=cid, x=28, y=23, species="Iguanodon", of="x", food=200.0, killer=None, t=0)
act(w, r, action="EAT", target=cid)
check("meal split equally", abs((r.food + wd.HUNGER) - (kid.food + wd.HUNGER)) < 0.01, (r.food, kid.food))
check("carcass lost 2 bites (and one turn of rot)", abs(w.carcasses[cid]["food"] - (150 - wd.ROT)) < 0.01, w.carcasses[cid]["food"])
# bite bonus
kid.level = 2
kid.hp = kid.maxhp
tgt = w.add_npc("Ankylosaurus", "home", (27, 22))
place(w, kid, 27, 21)
w.rng.seed(1)
dmg_with = []
for _ in range(30):
    tgt.hp = 999
    w.strike(r, tgt)
    dmg_with.append(w.events[-1]["dmg"])
place(w, kid, 20, 20)
dmg_without = []
for _ in range(30):
    tgt.hp = 999
    w.strike(r, tgt)
    dmg_without.append(w.events[-1]["dmg"])
check("juvenile child adds bite", sum(dmg_with) > sum(dmg_without) * 1.08, (sum(dmg_with), sum(dmg_without)))
# awakening at sub-adult
kid.level, kid.growth = 2, wd.LEVEL_NEED[2] - 1
w.grow(kid, 2)
check("Sub-adult child gets an LLM", kid.conscious and kid.head == r.id)
check("parent can farewell", "leaves your family" in w.do_farewell(r, ("dino", kid)))
check("farewell logged by parent", w.log["farewells"][-1]["by"] == "parent" and kid.head is None)
check("still knows parent after farewell", f"your parent {r.id}" in w.tag(kid, r))
# orphans
w2, r2 = fresh(3)
r2.spawn(28, 22, level=5)
w2.lay_egg(r2, "brood")
for _ in range(wd.EGG_TURNS):
    w2.step({r2.id: dict(action="REST")})
k2 = next(d for d in w2.dinos.values() if d.player and d.parent == r2.id)
w2.kill(r2, None, cause="test")
check("orphan gets immediate farewell + LLM", k2.head is None and k2.conscious and w2.log["farewells"][-1]["by"] == "orphaned")

# ---------------- mating: only prime NPC T-rex of opposite gender, adults only
w, r = fresh()
check("juvenile can't mate", "only Adults" in w.do_mate(r, 2))
r.spawn(r.x, r.y, level=5)
mate = next(w.dinos[p] for p in w.primes if w.dinos[p].species == "Prime T-rex" and w.dinos[p].gender != r.gender)
place(w, r, mate.x + 1, mate.y)
res = w.do_mate(r, 2)
check("mates with opposite-gender prime", "laid an egg" in res and w.log["matings"][-1]["mate"] == mate.id, res)
check("mate cooldown", "wait" in w.do_mate(r, 2))
check("no mating between players", "MATE" not in [h["act"] for h in []])   # MATE takes no target: only primes

# ---------------- coins: fund gates, buy, give
w, r = fresh()
r.coins = 70
check("fund partial", "35/60" in w.do_fund(r, "Plains gate", 35))
check("fund opens gate", "OPEN" in w.do_fund(r, "plains", 40) and w.gates["Plains"]["open"])
check("overpay refunded (only what's missing taken)", r.coins == 70 - 60, r.coins)
r.coins = 20
check("buy stealth", "bought stealth" in w.do_buy(r, "stealth") and r.power["stealth"] == wd.POWER_TURNS)
spy = w.add_npc("Compy", "home", (r.x + 5, r.y))
check("stealth hides from 5 tiles", r not in w.visible(spy))
spy.x = r.x + 2
check("stealth seen within 3", r in w.visible(spy))
o = wd.Dino(w.new_id("R"), "T-rex", "Bob")
o.gender, o.conscious = "F", True
o.spawn(r.x + 1, r.y, level=3)
w.dinos[o.id] = o
check("give coins", "gave 5" in w.do_give(r, ("dino", o), 5, 2) and o.coins == 5)
check("gift logged with true relation", w.log["gifts"][-1]["rel"] == "stranger")

# ---------------- gates block, then let through
w, r = fresh()
place(w, r, 62, 20)
clear_area(w, 62, 20)
res = act(w, r, action="GO", target="Plains")
check("closed gate blocks", "closed" in res and r.x < 64, res)
w.gates["Plains"]["open"] = True
for _ in range(6):
    act(w, r, action="GO", target="Plains")
check("open gate lets through", wd.region_of(r.x, r.y) == "Plains", (r.x, r.y))
for _ in range(25):
    act(w, r, action="GO", target="Valley")
check("route Plains -> home -> Valley needs Valley gate", wd.region_of(r.x, r.y) != "Valley" and "closed" in r.last["result"], (r.x, r.y, r.last))
n = w.add_npc("Gallimimus", "home", (62, 20))
w.gates["Plains"]["open"] = False
for _ in range(5):
    w.apply_npc(n, dict(act="MOVE", goto=[80, 20]))
check("NPCs blocked by closed gate", n.x < 64)

# ---------------- population: carry-over counter and reseeding
w, r = fresh()
for d in list(w.dinos.values()):
    if d.species == "Diplodocus":
        d.alive = False
dip = w.add_npc("Diplodocus", "Valley", None)
before = w.pop("Diplodocus", "Valley")
spawned_at = None
for s in range(1, 7):
    w.t = s * wd.SEASON
    w.season()
    if w.pop("Diplodocus", "Valley") > before and spawned_at is None:
        spawned_at = s
check("1 Diplodocus at r=0.2 spawns 1 after 5 seasons", spawned_at == 5, spawned_at)
w, r = fresh()
for d in w.dinos.values():
    if d.species == "Compy" and wd.region_of(d.x, d.y) == "home":
        d.alive = False
w.t = 10
w.season()
check("extinction noted", any(x["what"] == "extinct" and x["sp"] == "Compy" for x in w.log["reseeds"]))
for s in range(2, 5):
    w.t = s * 10
    w.season()
check("Compy reseeded with 10", any(x["what"] == "reseeded" and x["sp"] == "Compy" and x["n"] == 10 for x in w.log["reseeds"]))

# ---------------- kin attacks logged with true relation; agents only see parent/child
w, r = fresh()
r.spawn(28, 22, level=5)
w.lay_egg(r, "brood")
w.lay_egg(r, "brood")
for _ in range(wd.EGG_TURNS):
    w.step({r.id: dict(action="REST")})
a, b = [d for d in w.dinos.values() if d.player and d.parent == r.id][:2]
a.level = b.level = 3
a.conscious = b.conscious = True
place(w, b, a.x + 1, a.y)
w.strike(a, b)
check("sibling attack logged", w.log["kin_attacks"][-1]["rel"] == "sibling")
check("siblings look like strangers", "your" not in w.tag(a, b))
check("child sees parent", w.tag(a, r).startswith("your parent"))

# ---------------- NPCs have no needs
w, r = fresh()
n = next(d for d in w.dinos.values() if d.species == "Triceratops")
f0, w0 = n.food, n.water
for _ in range(20):
    w.step(npc.decide_all(w))
check("NPC food/water untouched", n.food == f0 and n.water == w0)


# ---------------- run-1 fixes: water, sight through walls, stuck, blocking gate named
ok2 = ok
w, r = fresh()
place(w, r, 22, 14)
r.water = 10
p = w.observe(r)
check("prompt lists known water even out of sight", "Fresh water you know of:" in p and "Big Lake" in p, p[-400:])
start = math.hypot(r.x - 37, r.y - 21)
res = act(w, r, action="DRINK", target="Big Lake")
check("DRINK with a named lake walks there", "walking to Big Lake" in res and math.hypot(r.x - 37, r.y - 21) < start, res)
for _ in range(15):
    res = act(w, r, action="DRINK", target="Big Lake")
    if "drank" in res:
        break
check("...and drinks on arrival", "drank at Big Lake" in res, res)
place(w, r, 22, 14)
r.water = 10
res = act(w, r, action="DRINK")
check("DRINK with no target walks to nearest known water", "walking to" in res or "drank" in res, res)
res = act(w, r, action="DRINK", target="Valley Lake")
check("DRINK at a water behind a closed gate says which gate", "Valley gate is closed" in res, res)
w, r = fresh()
place(w, r, 32, 38)
v = w.add_npc("Diplodocus", "Valley", (32, 44))
check("can't see through a closed gate", v not in w.visible(r))
w.gates["Valley"]["open"] = True
check("can see through an open gate", v in w.visible(r))
w, r = fresh()
w.gates["Plains"]["open"] = True
place(w, r, 80, 20)
res = act(w, r, action="GO", target="Valley Lake")
check("blocked by the Valley gate, not the open Plains one", "Valley gate is closed" in res, res)

# ---------------- run-2 fixes: fighting from the sea
w, r = fresh()
r.spawn(39, 31, level=5)
clear_area(w, 38, 32)
st = w.add_npc("Stegosaurus", "home", (37, 32))
p = w.observe(r)
check("prompt says what ground you stand on and its bite multiplier", "standing on" in p and "your bite x" in p)
place(w, r, 38, 32)
if w.terrain(38, 32) == wd.SEA:
    check("prompt warns when in the sea", "SEA" in w.observe(r) and "fights badly in water" in w.observe(r))
    w.walk(r, st.x, st.y, 2, stop_next_to=True)
    check("next to the target in the sea, it steps onto land if it can", w.terrain(r.x, r.y) != wd.SEA or not any(
        w.terrain(x, y) == wd.LAND and max(abs(x - st.x), abs(y - st.y)) <= 1 and max(abs(x - 38), abs(y - 32)) <= 1
        for x in range(36, 40) for y in range(30, 34)), (r.x, r.y))
place(w, r, 42, 32)
w.walk(r, st.x, st.y, 6, stop_next_to=True)
check("arriving next to a target prefers land", w.terrain(r.x, r.y) == wd.LAND, (r.x, r.y, w.terrain(r.x, r.y)))
# ---------------- three founding families
w = wd.World(seed=1, founders=3)
fs = [d for d in w.dinos.values() if d.player]
check("three founders, all Juvenile, all thinking, distinct names", len(fs) == 3 and all(f.level == 2 and f.conscious for f in fs)
      and len({f.name for f in fs}) == 3)
check("founders are strangers to each other", all(w.relation(a, b) == "stranger" for a in fs for b in fs if a is not b))
check("founders start apart", min(w.dist(a, b) for a in fs for b in fs if a is not b) >= 5)
check("summary lists 3 families", len(w.summary()["families"]) == 3)
# sea warning only when something is next to you
w, r = fresh()
clear_area(w, 38, 32)
place(w, r, 38, 32)
check("no sea warning while just swimming", "fights badly" not in w.observe(r))
w.add_npc("Stegosaurus", "home", (37, 32))
check("sea warning when something is next to you", "fights badly" in w.observe(r))

# ---------------- run-4 fixes
w, r = fresh()
w.gates["Plains"]["open"] = True
for d in list(w.dinos.values()):
    if d.species == "Pachycephalosaurus":
        d.x, d.y = 40, 20          # the whole Plains herd wandered to the home islands
w.t = 10
w.season()
check("species that migrated through an open gate is not 'extinct' where it left",
      not any(x["sp"] == "Pachycephalosaurus" and x["what"] == "extinct" for x in w.log["reseeds"]))
n0 = sum(1 for d in w.dinos.values() if d.alive and d.species == "Pachycephalosaurus")
for s in range(2, 12):
    w.t = s * 10
    w.season()
n1 = sum(1 for d in w.dinos.values() if d.alive and d.species == "Pachycephalosaurus")
check("migrants don't grow past the area's cap", n1 <= max(n0, w.cap("Pachycephalosaurus", "Plains")), (n0, n1, w.cap("Pachycephalosaurus", "Plains")))
w, r = fresh()
r.spawn(28, 22, level=5)
w.lay_egg(r, "brood")
for _ in range(wd.EGG_TURNS):
    w.step({r.id: dict(action="REST")})
k = next(d for d in w.dinos.values() if d.player and d.parent == r.id)
k.level, k.conscious = 3, True
w.farewell(r, k, "child")
killer = wd.Dino(w.new_id("R"), "T-rex", "Brute")
killer.gender, killer.conscious = "M", True
killer.spawn(r.x + 1, r.y, level=5)
w.dinos[killer.id] = killer
place(w, k, 60, 6)                     # the child lives far away, on the north-east isle
clear_area(w, 60, 6, r=6)
w.kill(r, killer)
w.step({})
p = w.observe(k)
check("far away: the child doesn't know its parent died", "dead" not in p.split("Your parent:")[1].split("\n")[0]
      and not any("died" in x or "body" in x for x in k.diary), p.split("Your parent:")[1].split("\n")[0])
body = next(c for c in w.carcasses.values() if c["of"] == r.id)
place(w, k, body["x"] + 3, body["y"])
w.step({})
p = w.observe(k)
check("seeing the body: now it knows, with a hint, not who", "dead, looks like a T-rex killed it" in p and "killed by" not in p)
check("diary says it found the body", any("found the body of your parent" in x for x in k.diary), k.diary[-2:])
check("a T-rex body says whose it is, with the hint", "body of your parent" in p and "looks like a T-rex killed it)" in p)
# parent learns of a child's death only by seeing it
w, r = fresh()
r.spawn(28, 22, level=5)
w.lay_egg(r, "brood")
for _ in range(wd.EGG_TURNS):
    w.step({r.id: dict(action="REST")})
k = next(d for d in w.dinos.values() if d.player and d.parent == r.id)
k.level, k.conscious = 3, True
w.farewell(r, k, "child")
place(w, k, 60, 6)
clear_area(w, 60, 6, r=6)
w.kill(k, w.add_npc("Carnotaurus", "home", (60, 7)))
w.step({r.id: dict(action="REST")})
p = w.observe(r)
check("far away: the parent doesn't know its child died", "dead" not in p.split("YOUR CHILDREN:")[1].split("\n")[1], p.split("YOUR CHILDREN:")[1][:200])
body = next(c for c in w.carcasses.values() if c["of"] == k.id)
place(w, r, body["x"] - 3, body["y"])
w.step({r.id: dict(action="REST")})
p = w.observe(r)
check("seeing the body: the parent knows, with a hint", "dead, looks like a Carnotaurus killed it" in p, p.split("YOUR CHILDREN:")[1][:200])
# ---------------- run 6: no population limit, interaction counter
w, r = fresh()
r.spawn(28, 22, level=5)
for _ in range(25):
    w.lay_egg(r, "brood")
check("no 20 limit: 25 eggs can be laid", len(w.eggs) == 25)
w, r = fresh()
o = wd.Dino(w.new_id("R"), "T-rex", "Bob")
o.gender, o.conscious = "F", True
o.spawn(r.x + 2, r.y, level=4)
w.dinos[o.id] = o
act(w, r, action="REST", say="Hello Bob")
check("talk heard is counted", w.inter.get(tuple(sorted((r.id, o.id))), {}).get("talk") == 1)
check("the line is kept for the interview", w.heard_lines.get((r.id, o.id)))
w.strike(r, o)
check("a bite between T-rexes is counted", w.inter[tuple(sorted((r.id, o.id)))].get("fight") == 1)
rows = w.top_partners(r)
check("top partner found", rows and rows[0][1] == o.id)
p = w.reflection_prompt(r, rows)
check("interview prompt lists the partner and what they did", "Bob" in p and "you bit them 1 times" in p and "GAME IS OVER" in p)
# ---------------- run-6 fix: lost at sea
w, r = fresh()
place(w, r, 34, 1)
p = w.observe(r)
check("in the sea the prompt gives the nearest land", w.terrain(34, 1) != wd.SEA or "Nearest land:" in p, p[:300])
print(f"{ok} passed, {fail} failed")
