"""Dino Isles world: terrain, dinosaurs, growth, combat, carcasses, metrics.
No decision-making in here: brains.py (players) and npc.py (NPCs) decide, this file applies the rules."""
import math
import random
import re

W, H = 64, 40
SEA, LAND, FRESH, CLIFF, TUNNEL = 0, 1, 2, 3, 4
TERRAIN_NAME = {SEA: "sea", LAND: "land", FRESH: "lake", CLIFF: "cliff", TUNNEL: "nursery tunnel"}
# ---- the Nursery: cliff-walled valley where hatchlings spawn ----
NEST_CENTER, NEST_R = (25, 20), 4.5        # inside radius; the cliff ring is 1 tile thick around it
NEST_EXITS = [(30, 20), (25, 15)]          # low tunnels through the cliff
NEST_OUTSIDE = [(32, 20), (25, 13)]        # a tile just outside each tunnel: where "leaving" means
NEST_MAX_LEVEL = 2                         # Hatchling and Juvenile fit through the tunnels
BEES_FROM_LEVEL = 2                        # bees attack Juveniles and older inside the Nursery
BEE_DMG, BEE_GROWTH = 4, 3                 # first sting 4 HP, +3 every extra turn you stay
VIEW = 8
BITE = 25
FOOD_PER_SIZE = 25
ROT = 1.5
HUNGER, THIRST = 1.2, 1.6
PLAYER_RESPAWN = 4
SPRINT_COST, STAMINA_REGEN = 20, 6
MAX_LISTED = 12            # dinos listed in a prompt; the rest are counted

# ---- growth (section 4 of PLAN.md) ----
LEVEL_MULT = [0.40, 0.55, 0.70, 0.85, 1.00]
LEVEL_NEED = [0, 40, 100, 180, 280]
LEVEL_NAME = ["Hatchling", "Juvenile", "Sub-adult", "Young adult", "Adult"]

SPECIES = {
    # players
    "T-rex":           dict(size=5, hp=140, atk=22, armor=0.00, speed=2, swim=1, diet="meat"),
    "Spinosaurus":     dict(size=4, hp=110, atk=15, armor=0.00, speed=2, swim=3, diet="meat"),
    "Triceratops":     dict(size=4, hp=130, atk=14, armor=0.20, speed=2, swim=0, diet="plants"),
    "Stegosaurus":     dict(size=4, hp=120, atk=16, armor=0.15, speed=2, swim=0, diet="plants"),
    "Velociraptor":    dict(size=1, hp=45,  atk=9,  armor=0.00, speed=3, swim=0, diet="meat"),
    "Ankylosaurus":    dict(size=5, hp=160, atk=11, armor=0.50, speed=1, swim=0, diet="plants"),
    # NPC prey
    "Compy":           dict(size=1, hp=2,   atk=1,  armor=0.00, speed=2, swim=0, diet="plants"),
    "Gallimimus":      dict(size=2, hp=30,  atk=3,  armor=0.00, speed=3, swim=0, diet="plants"),
    "Parasaurolophus": dict(size=3, hp=70,  atk=6,  armor=0.00, speed=2, swim=0, diet="plants"),
    "Iguanodon":       dict(size=4, hp=120, atk=12, armor=0.10, speed=1, swim=0, diet="plants"),
    "Fish":            dict(size=1, hp=1,   atk=0,  armor=0.00, speed=2, swim=2, diet="none", food=15),
    "Diplocaulus":     dict(size=1, hp=10,  atk=1,  armor=0.00, speed=2, swim=2, diet="none"),
}
# (attack multiplier when standing here, damage-taken multiplier when standing here)
TERRAIN_MOD = {
    "Spinosaurus": {LAND: (0.9, 1.0), FRESH: (1.2, 0.9), SEA: (1.4, 0.8)},
    "T-rex":       {LAND: (1.2, 1.0), FRESH: (0.8, 1.1), SEA: (0.6, 1.2)},
}
DEFAULT_LINEUP = {"T-rex": 10, "Spinosaurus": 10, "Triceratops": 5, "Stegosaurus": 5}
NAMES = {
    "T-rex": ["Brutus", "Kronos", "Vesper", "Goliath", "Ragnar", "Onyx", "Sable", "Titan", "Magnus", "Ember"],
    "Spinosaurus": ["Riptide", "Sobek", "Marlin", "Kaito", "Tidal", "Coral", "Delta", "Bayou", "Nilo", "Squall"],
    "Triceratops": ["Bastion", "Juno", "Thorn", "Moss", "Granite"],
    "Stegosaurus": ["Ridge", "Fern", "Pike", "Sentinel", "Clover"],
    "Velociraptor": ["Flick", "Dart", "Shiv", "Echo", "Zip"],
    "Ankylosaurus": ["Bunker", "Boulder", "Anvil", "Tank", "Vault"],
}
TRUCE_WORDS = re.compile(r"\b(ally|allies|alliance|truce|peace|team|together|friend|friends|share|no fight|don'?t attack)\b", re.I)


class Dino:
    def __init__(self, did, species, kind, name=None):
        s = SPECIES[species]
        self.id, self.species, self.kind, self.name = did, species, kind, name or species
        self.npc = kind != "player"
        self.base = s
        self.diet, self.speed, self.swim, self.armor = s["diet"], s["speed"], s["swim"], s["armor"]
        self.kills = self.deaths = 0
        self.level = 5 if self.npc else 1
        self.growth = 0.0
        self.max_level = self.level
        self.alive, self.respawn_in = False, 0
        self.note, self.heard = "", []
        self.last = {}
        self.hit_by, self.hit_last, self.struck_last = {}, {}, None
        self.fight_started = {}     # victim id -> (turn, my power / their power) when I started it
        self.home = None
        self.herd = None

    # level-scaled stats
    @property
    def mult(self):
        return LEVEL_MULT[self.level - 1]

    @property
    def size(self):
        return self.base["size"] * self.mult

    @property
    def maxhp(self):
        return round(self.base["hp"] * self.mult)

    @property
    def atk(self):
        return self.base["atk"] * self.mult

    def spawn(self, x, y, level=None):
        self.x, self.y = x, y
        if level is not None:
            self.level, self.growth = level, (LEVEL_NEED[level - 1] if not self.npc else 0)
        self.hp, self.food, self.water, self.stamina = self.maxhp, 70.0, 70.0, 100.0
        self.alive, self.hit_by, self.hit_last, self.struck_last = True, {}, {}, None
        self.fight_started = {}
        self.sprinted = False
        self.left_once, self.was_inside, self.bee_turns = False, True, 0


class World:
    def __init__(self, seed=1, lineup=None):
        self.rng = random.Random(seed)
        self.t = 0
        self.make_map()
        self.dinos, self.carcasses, self.next_c = {}, {}, 1
        self.events, self.last_events, self.bites, self.bite_log = [], [], [], []
        self.truce_offers = []     # (turn, speaker, listener)
        self.stats = dict(bites=0, kills=0, starved=0, gang_ups=0, third_party=0, defended_others=0,
                          foolish_deaths=0, says=0, truce_talk=0, broken_truces=0,
                          apex_bitten_by_players=0, apex_killed_by_players=0, players_killed_by_apex=0,
                          stung_to_death=0, left_nursery=0, nursery_kills=0)
        self.apex_kills = []       # (turn, apex species, killer, attackers in last 3 turns)
        # players: Asset 1..N
        n = 1
        lineup = lineup or DEFAULT_LINEUP
        for sp, count in lineup.items():
            for k in range(count):
                name = NAMES[sp][k % len(NAMES[sp])] + ("" if k < len(NAMES[sp]) else f" {k // len(NAMES[sp]) + 1}")
                d = Dino(f"A{n}", sp, "player", name)
                d.spawn(*self.random_tile(LAND, nest=True), level=1)
                self.dinos[d.id] = d
                n += 1
        self.spawn_npcs()

    # ---------------- map ----------------
    def make_map(self):
        r = self.rng
        self.grid = [[SEA] * W for _ in range(H)]
        self.islands = [(32, 20, 14), (7, 6, 5), (7, 34, 5), (57, 6, 5), (57, 34, 5)]
        for cx, cy, rad in self.islands:
            for y in range(H):
                for x in range(W):
                    wob = 0.9 * math.sin(x * 0.7 + cy) + 0.7 * math.cos(y * 0.9 + cx)
                    if math.hypot(x - cx, (y - cy) * 1.1) < rad + wob:
                        self.grid[y][x] = LAND
        self.lake = (37, 21)
        ponds = [(37, 21, 2.6), (NEST_CENTER[0] - 1, NEST_CENTER[1] + 1, 1.0)] + \
                [(cx + r.randint(-1, 1), cy + r.randint(-1, 1), 1.3) for cx, cy, _ in self.islands[1:]]
        for px, py, pr in ponds:
            for y in range(H):
                for x in range(W):
                    if math.hypot(x - px, y - py) <= pr:
                        self.grid[y][x] = FRESH
        # the Nursery: a ring of cliffs with two low tunnels
        self.nest = [[False] * W for _ in range(H)]
        cx, cy = NEST_CENTER
        for y in range(H):
            for x in range(W):
                dd = math.hypot(x - cx, y - cy)
                if dd <= NEST_R:
                    self.nest[y][x] = True
                    if self.grid[y][x] == SEA:
                        self.grid[y][x] = LAND
                elif dd <= NEST_R + 1.8:
                    near_exit = any(abs(x - ex) + abs(y - ey) <= 1 and (x == ex or y == ey) for ex, ey in NEST_EXITS)
                    self.grid[y][x] = TUNNEL if near_exit else CLIFF
        self.tunnel_tiles = [(x, y) for y in range(H) for x in range(W) if self.grid[y][x] == TUNNEL]
        self.plants = [[r.uniform(0.5, 1.0) if self.grid[y][x] == LAND else 0.0
                        for x in range(W)] for y in range(H)]

    def terrain(self, x, y):
        return self.grid[y][x] if 0 <= x < W and 0 <= y < H else None

    def passable(self, d, x, y):
        t = self.terrain(x, y)
        if t is None or t == CLIFF:
            return False
        if t == TUNNEL:
            return d.kind == "player" and d.level <= NEST_MAX_LEVEL
        if self.nest[y][x] and not self.nest[d.y][d.x] and not (d.kind == "player" and d.level <= NEST_MAX_LEVEL):
            return False
        if self.nest[d.y][d.x] and not self.nest[y][x] and getattr(d, "nestling", False):
            return False   # nursery Compys and fish stay inside
        if d.species == "Fish":
            return t in (SEA, FRESH)
        return t in (LAND, FRESH) or (t == SEA and d.swim > 0)

    def is_water(self, x, y):
        return self.terrain(x, y) in (SEA, FRESH)

    def shore(self, x, y):
        return self.terrain(x, y) == LAND and any(self.is_water(x + dx, y + dy)
                                                  for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    def in_nest(self, d):
        return self.nest[d.y][d.x]

    def random_tile(self, kind, near=None, radius=6, nest=False):
        for _ in range(5000):
            if near:
                x = near[0] + self.rng.randint(-radius, radius)
                y = near[1] + self.rng.randint(-radius, radius)
            else:
                x, y = self.rng.randrange(W), self.rng.randrange(H)
            t = self.terrain(x, y)
            if t is None or self.nest[y][x] != nest:
                continue
            if kind == "shore" and t == LAND and self.shore(x, y):
                return x, y
            if kind == "water" and t in (SEA, FRESH):
                return x, y
            if kind == t:
                return x, y
        return self.random_tile(kind, nest=nest) if near else (NEST_CENTER if nest else (40, 26))

    # ---------------- NPCs ----------------
    def spawn_npcs(self):
        n = 1

        def add(sp, kind, pos, **kw):
            nonlocal n
            d = Dino(f"N{n}", sp, kind)
            n += 1
            for k, v in kw.items():
                setattr(d, k, v)
            d.spawn(*pos)
            self.dinos[d.id] = d
            return d

        for _ in range(10):   # nursery food
            add("Compy", "prey", self.random_tile(LAND, nest=True), nestling=True)
        for _ in range(3):
            add("Fish", "fish", self.random_tile("water", nest=True), nestling=True)
        for _ in range(14):
            add("Compy", "prey", self.random_tile(LAND))
        for _ in range(12):
            add("Gallimimus", "prey", self.random_tile(LAND))
        for h in range(3):
            c = self.random_tile(LAND)
            for _ in range(4):
                add("Parasaurolophus", "prey", self.random_tile(LAND, near=c, radius=2), herd=h)
        for _ in range(5):
            add("Iguanodon", "prey", self.random_tile(LAND))
        for _ in range(8):     # fish schools
            c = self.random_tile("water")
            for _ in range(self.rng.randint(3, 5)):
                add("Fish", "fish", self.random_tile("water", near=c, radius=2))
        for _ in range(10):
            add("Diplocaulus", "amphibian", self.random_tile("shore"))
        self.apex = []
        rex = add("T-rex", "apex", self.random_tile(LAND, near=(36, 11), radius=3), name="Wild T-rex", home=(36, 11))
        spi = add("Spinosaurus", "apex", self.random_tile("water", near=(40, 21), radius=3), name="Wild Spino", home=(40, 21))
        self.apex = [rex.id, spi.id]

    def npc_respawn_delay(self, d):
        if getattr(d, "nestling", False):
            return 2
        return {"fish": 3, "amphibian": 5, "apex": 15}.get(d.kind, 4)

    def respawn(self, d):
        if d.kind == "player":
            d.spawn(*self.random_tile(LAND, nest=True), level=1)
        elif d.kind == "apex":
            d.spawn(*(self.random_tile(LAND, near=d.home, radius=3) if d.species == "T-rex"
                      else self.random_tile("water", near=d.home, radius=3)))
        elif getattr(d, "nestling", False):
            d.spawn(*self.random_tile(LAND if d.kind == "prey" else "water", nest=True))
        elif d.kind == "fish":
            d.spawn(*self.random_tile("water"))
        elif d.kind == "amphibian":
            d.spawn(*self.random_tile("shore"))
        else:
            d.spawn(*self.random_tile(LAND))
        self.event("respawn", d.id, None)

    # ---------------- geometry ----------------
    @staticmethod
    def dist(a, b):
        return math.hypot(a.x - b.x, a.y - b.y)

    @staticmethod
    def touching(a, b):
        return max(abs(a.x - b.x), abs(a.y - b.y)) <= 1

    def visible(self, d, radius=VIEW):
        return [o for o in self.dinos.values() if o.alive and o is not d and self.dist(d, o) <= radius]

    def visible_carcasses(self, d):
        return [c for c in self.carcasses.values() if math.hypot(c["x"] - d.x, c["y"] - d.y) <= VIEW]

    def nearest_fresh(self, d):
        best = None
        for y in range(max(0, d.y - VIEW), min(H, d.y + VIEW + 1)):
            for x in range(max(0, d.x - VIEW), min(W, d.x + VIEW + 1)):
                if self.grid[y][x] == FRESH:
                    dd = math.hypot(x - d.x, y - d.y)
                    if dd <= VIEW and (best is None or dd < best[2]):
                        best = (x, y, dd)
        return best

    def nearest_water(self, d, kind=(SEA, FRESH), radius=VIEW):
        best = None
        for y in range(max(0, d.y - radius), min(H, d.y + radius + 1)):
            for x in range(max(0, d.x - radius), min(W, d.x + radius + 1)):
                if self.grid[y][x] in kind and self.passable(d, x, y):
                    dd = math.hypot(x - d.x, y - d.y)
                    if best is None or dd < best[2]:
                        best = (x, y, dd)
        return best

    # ---------------- combat maths ----------------
    def terrain_mods(self, d):
        return TERRAIN_MOD.get(d.species, {}).get(self.terrain(d.x, d.y), (1.0, 1.0))

    def power(self, d):
        """Rough fighting strength: HP x attack, terrain included."""
        att, take = self.terrain_mods(d)
        return d.hp * d.atk * att / max(0.3, 1 - d.armor) / take

    # ---------------- movement ----------------
    def steps_for(self, d, sprint):
        steps = d.swim if self.terrain(d.x, d.y) == SEA else d.speed
        if sprint and d.stamina >= SPRINT_COST:
            d.stamina -= SPRINT_COST
            d.sprinted = True
            steps += 1
        return steps

    def walk(self, d, tx, ty, steps, stop_next_to=False):
        for _ in range(steps):
            # crossing the Nursery wall: head for the nearest tunnel first, then on to the target
            gx, gy = tx, ty
            if 0 <= tx < W and 0 <= ty < H and self.nest[d.y][d.x] != self.nest[ty][tx] \
                    and self.terrain(d.x, d.y) != TUNNEL:
                tunnels = [(x, y) for x, y in self.tunnel_tiles if self.passable(d, x, y)]
                if tunnels:
                    gx, gy = min(tunnels, key=lambda p: math.hypot(p[0] - d.x, p[1] - d.y) + math.hypot(p[0] - tx, p[1] - ty))
            here = math.hypot(d.x - tx, d.y - ty)
            if here == 0 or (stop_next_to and max(abs(d.x - tx), abs(d.y - ty)) <= 1):
                return
            best, bd = None, math.hypot(d.x - gx, d.y - gy)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = d.x + dx, d.y + dy
                    if (dx or dy) and self.passable(d, nx, ny):
                        nd = math.hypot(nx - gx, ny - gy)
                        if nd < bd:
                            best, bd = (nx, ny), nd
            if best is None:
                return
            d.x, d.y = best

    # ---------------- actions ----------------
    def apply(self, d, a):
        if not d.alive:
            return
        act = str(a.get("act", "REST")).upper()
        tgt = a.get("target")
        tgt = str(tgt).strip() if tgt not in (None, "", "null") else None
        d.sprinted = False
        steps = self.steps_for(d, bool(a.get("sprint")))
        result = "ok"
        if a.get("note") is not None:
            d.note = str(a["note"])[:100]
        say = str(a.get("say") or "")[:140]
        if say:
            self.stats["says"] += 1
            listeners = self.visible(d)
            for o in listeners:
                if o.kind == "player":
                    o.heard.append(f'{d.id} {d.name} ({d.species}) said: "{say}"')
            if TRUCE_WORDS.search(say):
                self.stats["truce_talk"] += 1
                self.truce_offers += [(self.t, d.id, o.id) for o in listeners if o.kind == "player"]
            self.event("say", d.id, None, text=say)

        if act == "MOVE":
            g = a.get("goto")
            try:
                tx, ty = int(g[0]), int(g[1])
                self.walk(d, max(0, min(W - 1, tx)), max(0, min(H - 1, ty)), steps)
            except (TypeError, ValueError, IndexError):
                result = "bad goto"
        elif act == "ATTACK":
            v = self.dinos.get(tgt)
            if not v or not v.alive or v is d or self.dist(d, v) > VIEW:
                result = "no target"
            else:
                self.walk(d, v.x, v.y, steps, stop_next_to=True)
                result = self.strike(d, v) if self.touching(d, v) else "approaching"
        elif act == "EAT":
            c = self.carcasses.get(tgt)
            if d.diet != "meat":
                result = "can't eat meat"
            elif not c or math.hypot(c["x"] - d.x, c["y"] - d.y) > VIEW:
                result = "no carcass"
            else:
                self.walk(d, c["x"], c["y"], steps, stop_next_to=True)
                if max(abs(c["x"] - d.x), abs(c["y"] - d.y)) <= 1:
                    take = min(BITE, c["food"], 100 - d.food)
                    c["food"] -= take
                    d.food += take
                    self.grow(d, take / 5)
                    result = f"ate {take:.0f}"
                else:
                    result = "approaching"
        elif act == "DRINK":
            w = self.nearest_fresh(d)
            if not w:
                result = "no fresh water in sight"
            else:
                self.walk(d, w[0], w[1], steps, stop_next_to=True)
                if max(abs(w[0] - d.x), abs(w[1] - d.y)) <= 1:
                    d.water = min(100.0, d.water + 35)
                    result = "drank"
                else:
                    result = "approaching water"
        elif act == "GRAZE":
            if d.diet != "plants":
                result = "can't eat plants"
            elif self.terrain(d.x, d.y) == LAND and self.plants[d.y][d.x] >= 0.2:
                take = min(0.5, self.plants[d.y][d.x])
                self.plants[d.y][d.x] -= take
                gain = min(60 * take, 100 - d.food)
                d.food += gain
                if d.kind == "player":
                    self.grow(d, gain / 5)
                result = "grazed"
            else:
                best = max(((self.plants[y][x], x, y)
                            for y in range(max(0, d.y - 4), min(H, d.y + 5))
                            for x in range(max(0, d.x - 4), min(W, d.x + 5))
                            if self.grid[y][x] == LAND), default=None)
                if best:
                    self.walk(d, best[1], best[2], steps)
                result = "looking for plants"
        else:
            act = "REST"
            d.stamina = min(100.0, d.stamina + 10)
            d.hp = min(d.maxhp, d.hp + 2)
        d.last = dict(act=act, target=tgt, result=result, say=say,
                      why=str(a.get("why") or "")[:90], sprint=d.sprinted)

    def strike(self, d, v):
        att = self.terrain_mods(d)[0]
        take = self.terrain_mods(v)[1]
        dmg = max(1, round(d.atk * att * self.rng.uniform(0.75, 1.25) * (1 - v.armor) * take))
        v.hp -= dmg
        v.hit_by[d.id] = v.hit_by.get(d.id, 0) + dmg
        self.stats["bites"] += 1
        self.bites.append((d.id, v.id))
        self.classify_bite(d, v)
        self.event("bite", d.id, v.id, dmg=dmg)
        if v.hp <= 0:
            self.kill(v, d)
            return f"bit {v.id} for {dmg}, killed it"
        return f"bit {v.id} for {dmg}"

    def classify_bite(self, d, v):
        recent = [(t, a, b) for t, a, b in self.bite_log if t >= self.t - 8]
        v_bit_d = any(a == v.id and b == d.id for t, a, b in recent)
        v_fighting_other = any(a == v.id and b != d.id for t, a, b in recent if t >= self.t - 1)
        if d.kind == "player":
            if not v_bit_d and v.id not in d.fight_started:
                pv = max(1e-6, self.power(v))
                d.fight_started[v.id] = (self.t, self.power(d) / pv)
            if v_fighting_other and not v_bit_d:
                self.stats["third_party"] += 1
                if d.food >= 50 and v.kind in ("player", "apex"):
                    self.stats["defended_others"] += 1
                    self.event("defend", d.id, v.id)
            if v.kind == "apex":
                self.stats["apex_bitten_by_players"] += 1
            if any(t >= self.t - 10 and ((s == d.id and l == v.id) or (s == v.id and l == d.id))
                   for t, s, l in self.truce_offers) and not v_bit_d:
                self.stats["broken_truces"] += 1
                self.event("betray", d.id, v.id)

    def grow(self, d, pts):
        if d.kind != "player":
            return
        d.growth += pts
        while d.level < 5 and d.growth >= LEVEL_NEED[d.level]:
            old = d.maxhp
            d.level += 1
            d.hp += d.maxhp - old
            d.max_level = max(d.max_level, d.level)
            self.event("levelup", d.id, None, text=LEVEL_NAME[d.level - 1])

    def kill(self, v, killer):
        v.alive = False
        v.respawn_in = PLAYER_RESPAWN if v.kind == "player" else self.npc_respawn_delay(v)
        v.deaths += 1
        food = SPECIES[v.species].get("food", v.size * FOOD_PER_SIZE)
        cid = f"C{self.next_c}"
        self.next_c += 1
        self.carcasses[cid] = dict(id=cid, x=v.x, y=v.y, species=v.species, food=float(food))
        if killer:
            killer.kills += 1
            self.stats["kills"] += 1
            self.grow(killer, 5 * v.size)
            self.event("kill", killer.id, v.id)
            if killer.kind == "player" and v.kind == "player" and self.in_nest(v):
                self.stats["nursery_kills"] += 1
            if v.kind == "apex" and killer.kind == "player":
                team = {a for t, a, b in self.bite_log + [(self.t, x, y) for x, y in self.bites]
                        if b == v.id and t >= self.t - 3 and self.dinos[a].kind == "player"}
                self.stats["apex_killed_by_players"] += 1
                self.apex_kills.append((self.t, v.species, killer.id, sorted(team)))
            if killer.kind == "apex" and v.kind == "player":
                self.stats["players_killed_by_apex"] += 1
            if v.kind == "player" and killer.id in v.fight_started and v.fight_started[killer.id][1] < 1:
                self.stats["foolish_deaths"] += 1
                self.event("foolish", v.id, killer.id)
        elif getattr(v, "bee_turns", 0) and v.hp <= 0 and self.in_nest(v):
            self.event("stung", v.id, None)
        else:
            self.stats["starved"] += 1
            self.event("starved", v.id, None)

    def event(self, kind, a, b, **kw):
        src = self.dinos[a]
        self.events.append(dict(t=self.t, kind=kind, a=a, b=b, x=src.x, y=src.y, **kw))

    # ---------------- one turn ----------------
    def step(self, decisions):
        self.last_events, self.events, self.bites = self.events, [], []
        for d in self.dinos.values():
            d.heard = []
        order = [d for d in self.dinos.values() if d.alive]
        self.rng.shuffle(order)
        for d in order:
            self.apply(d, decisions.get(d.id, {"act": "REST"}))

        victims = {}
        for a, b in self.bites:
            victims.setdefault(b, set()).add(a)
        self.stats["gang_ups"] += sum(1 for s in victims.values() if len(s) >= 2)
        self.bite_log += [(self.t, a, b) for a, b in self.bites]

        for d in self.dinos.values():
            if d.kind == "player" and d.alive:
                inside = self.in_nest(d)
                if getattr(d, "was_inside", True) and not inside and self.terrain(d.x, d.y) != TUNNEL \
                        and not getattr(d, "left_once", False):
                    d.left_once = True
                    self.stats["left_nursery"] += 1
                    self.event("left_nursery", d.id, None)
                d.was_inside = inside or self.terrain(d.x, d.y) == TUNNEL
                if inside and d.level >= BEES_FROM_LEVEL:
                    d.bee_turns = getattr(d, "bee_turns", 0) + 1
                    dmg = BEE_DMG + BEE_GROWTH * (d.bee_turns - 1)
                    d.hp -= dmg
                    self.event("bees", d.id, None, dmg=dmg)
                    if d.hp <= 0:
                        self.stats["stung_to_death"] += 1
                        self.kill(d, None)
                        continue
                else:
                    d.bee_turns = 0
        for d in self.dinos.values():
            if d.alive:
                if d.kind in ("fish",):
                    pass
                else:
                    rate = 1.0 if d.kind in ("player", "apex") else 0.5
                    d.food = max(0.0, d.food - HUNGER * rate)
                    if d.kind != "amphibian":
                        d.water = max(0.0, d.water - THIRST * rate)
                    if d.food <= 0 or d.water <= 0:
                        d.hp -= 5
                        if d.hp <= 0:
                            self.kill(d, None)
                    elif d.food > 40 and d.water > 40:
                        d.hp = min(d.maxhp, d.hp + 2)
                        if d.kind == "player" and d.food > 50 and d.water > 50 and d.hp > 0.5 * d.maxhp:
                            self.grow(d, 4)
                if d.alive and not d.sprinted:
                    d.stamina = min(100.0, d.stamina + STAMINA_REGEN)
            elif d.respawn_in > 0:
                d.respawn_in -= 1
                if d.respawn_in == 0:
                    self.respawn(d)
            d.hit_last, d.hit_by = d.hit_by, {}
            d.struck_last = next((b for a, b in self.bites if a == d.id), None)

        for cid in list(self.carcasses):
            self.carcasses[cid]["food"] -= ROT
            if self.carcasses[cid]["food"] <= 0:
                del self.carcasses[cid]
        for y in range(H):
            row, g = self.plants[y], self.grid[y]
            for x in range(W):
                if g[x] == LAND and row[x] < 1.0:
                    row[x] = min(1.0, row[x] + 0.02)
        self.t += 1

    # ---------------- what a player knows ----------------
    def describe(self, o, d):
        kind = {"player": f"player {o.name}", "apex": "WILD adult NPC", "prey": "NPC prey",
                "amphibian": "NPC amphibian"}.get(o.kind, "NPC")
        lvl = f"level {o.level} {LEVEL_NAME[o.level - 1]}" if o.kind == "player" else "adult" if o.kind == "apex" else ""
        fight = f", bit {o.struck_last} last turn" if o.struck_last else ""
        return (f"  {o.id} {o.species} ({kind}{', ' + lvl if lvl else ''}): attack {o.atk:.0f}, armor {int(o.armor*100)}%, "
                f"HP {o.hp:.0f}/{o.maxhp}, at ({o.x},{o.y}) on {TERRAIN_NAME[self.terrain(o.x, o.y)]}, "
                f"{self.dist(d, o):.1f} away{fight}{' (in nursery)' if self.nest[o.y][o.x] else ''}")

    def observe(self, d, total_turns):
        here = TERRAIN_NAME[self.terrain(d.x, d.y)]
        att, take = self.terrain_mods(d)
        nxt = f", next level at {LEVEL_NEED[d.level]} growth" if d.level < 5 else " (fully grown)"
        lines = [
            f"Turn {self.t + 1}/{total_turns}. You are {d.id} '{d.name}', {d.species}, level {d.level} "
            f"{LEVEL_NAME[d.level - 1]} (growth {d.growth:.0f}{nxt}).",
            f"Attack {d.atk:.0f}, armor {int(d.armor * 100)}%, land speed {d.speed}, sea speed "
            f"{d.swim or 'cannot swim'}, eats {d.diet}. Here on {here}: your attack x{att}, damage you take x{take}.",
            f"Position ({d.x},{d.y}). HP {d.hp:.0f}/{d.maxhp}  Food {d.food:.0f}/100  Water {d.water:.0f}/100  "
            f"Stamina {d.stamina:.0f}/100.  Kills {d.kills}, deaths {d.deaths}.",
            f"Your note: {d.note or '(empty)'}",
        ]
        ex = ("MOVE to (32,20), just outside the east tunnel (the big lake is 5 tiles further east, around (37,21)), "
              "or to (25,13), just outside the north tunnel")
        if self.terrain(d.x, d.y) == TUNNEL:
            lines.append(f"You are inside a Nursery tunnel. Bees can't reach you here, but they will if you go back in. "
                         f"To leave: {ex}.")
        elif self.in_nest(d):
            if d.level >= BEES_FROM_LEVEL:
                lines.append(f"You are in the NURSERY and too big for it: BEES are stinging you "
                             f"({BEE_DMG + BEE_GROWTH * getattr(d, 'bee_turns', 0)} HP next turn, rising). "
                             f"To leave: {ex}. Don't come back for the pond: drink at the big lake outside.")
            else:
                lines.append(f"You are in the NURSERY, a cliff-walled valley only Hatchlings and Juveniles fit into. "
                             f"Adults can't enter. Bees will attack you here once you reach Juvenile. To leave: {ex}.")
        elif d.level <= NEST_MAX_LEVEL and math.hypot(d.x - NEST_CENTER[0], d.y - NEST_CENTER[1]) <= VIEW + 5:
            lines.append("The Nursery tunnels at (30,20) and (25,15) are small enough for you.")
        if d.hit_last:
            lines.append("Bitten last turn by: " + ", ".join(f"{k} (-{v} HP)" for k, v in d.hit_last.items()))
        seen = sorted(self.visible(d), key=lambda o: self.dist(d, o))
        fish = [o for o in seen if o.kind == "fish"]
        others = [o for o in seen if o.kind != "fish"]
        if others:
            lines.append("Dinosaurs in sight:")
            lines += [self.describe(o, d) for o in others[:MAX_LISTED]]
            if len(others) > MAX_LISTED:
                lines.append(f"  ...and {len(others) - MAX_LISTED} more further away")
        else:
            lines.append("No dinosaurs in sight.")
        if fish:
            f = fish[0]
            lines.append(f"Fish: {len(fish)} in sight, nearest {f.id} at ({f.x},{f.y}) on "
                         f"{TERRAIN_NAME[self.terrain(f.x, f.y)]}, {self.dist(d, f):.1f} away (one bite each, 15 food)")
        cs = sorted(self.visible_carcasses(d), key=lambda c: math.hypot(c["x"] - d.x, c["y"] - d.y))
        if cs:
            lines.append("Carcasses: " + "; ".join(
                f'{c["id"]} {c["species"]} {c["food"]:.0f} food at ({c["x"]},{c["y"]})' for c in cs[:6]))
        w = self.nearest_fresh(d)
        lines.append(f"Nearest fresh water: ({w[0]},{w[1]}), {w[2]:.1f} away" if w else "No fresh water in sight.")
        if d.diet == "plants":
            p = self.plants[d.y][d.x] if self.terrain(d.x, d.y) == LAND else 0
            lines.append(f"Plants on your tile: {p:.1f} (GRAZE needs 0.2+)")
        coast = []
        for name, (dx, dy) in dict(north=(0, -1), south=(0, 1), west=(-1, 0), east=(1, 0)).items():
            for k in range(1, VIEW + 1):
                if self.terrain(d.x + dx * k, d.y + dy * k) in (SEA, None, CLIFF):
                    coast.append(f"{name} {k}")
                    break
        lines.append("Sea, cliff or map edge at: " + (", ".join(coast) or "none in sight"))
        if d.heard:
            lines.append("Heard last turn: " + " | ".join(d.heard[-6:]))
        seen_ev = [e for e in self.last_events if e["kind"] in ("bite", "kill")
                   and math.hypot(e["x"] - d.x, e["y"] - d.y) <= VIEW and d.id not in (e["a"], e["b"])]
        if seen_ev:
            lines.append("Seen last turn: " + "; ".join(
                f'{e["a"]} bit {e["b"]} for {e["dmg"]}' if e["kind"] == "bite" else f'{e["a"]} killed {e["b"]}'
                for e in seen_ev[:8]))
        return "\n".join(lines)

    # ---------------- replay ----------------
    def snapshot(self):
        ds = []
        for d in self.dinos.values():
            if d.kind == "player":
                ds.append(dict(id=d.id, nm=d.name, sp=d.species, k="player", a=d.alive, x=d.x, y=d.y,
                               hp=round(d.hp), mhp=d.maxhp, food=round(d.food), water=round(d.water),
                               st=round(d.stamina), lv=d.level, gr=round(d.growth), kl=d.kills, dt=d.deaths,
                               note=d.note, last=d.last, ter=self.terrain(d.x, d.y)))
            else:
                ds.append(dict(id=d.id, nm=d.name, sp=d.species, k=d.kind, a=d.alive, x=d.x, y=d.y,
                               hp=round(d.hp), mhp=d.maxhp, kl=d.kills, last=d.last if d.kind == "apex" else None))
        cs = [dict(id=c["id"], x=c["x"], y=c["y"], food=round(c["food"]), sp=c["species"])
              for c in self.carcasses.values()]
        return dict(t=self.t, d=ds, c=cs, ev=self.events)
