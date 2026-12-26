"""Rex Dynasty world: map, gates, species, T-rex families, combat, carcasses, coins, prey populations.
No decision-making in here: brains.py (LLM T-rexes) and npc.py (scripted NPCs and instinct children) decide;
this file applies the rules. See idea.md for the design."""
import math
import random
import re

# ============================================================ constants
W, H = 100, 62
SEA, LAND, FRESH, CLIFF, GATE = 0, 1, 2, 3, 4
TERRAIN_NAME = {SEA: "sea", LAND: "land", FRESH: "fresh water", CLIFF: "cliff", GATE: "gate"}
VIEW = 8                 # sight radius (tiles)
STEALTH_VIEW = 3         # others see a stealthed T-rex only this close
TALK = 8                 # "say" is heard this far
SHARE_R = 3              # family within this many tiles share the parent's meal
GIVE_R = 3               # coins are handed over within this many tiles
BITE = 25                # food per bite (per family member when a family eats)
ROT = 1.5                # food a body loses every turn
HUNGER, THIRST = 1.0, 1.4
SPRINT_COST, STAMINA_REGEN = 20, 6
MAX_LISTED = 14

LEVEL_MULT = [0.40, 0.55, 0.70, 0.85, 1.00]
LEVEL_NEED = [0, 40, 100, 180, 280]
LEVEL_NAME = ["Hatchling", "Juvenile", "Sub-adult", "Young adult", "Adult"]
SUBADULT, ADULT = 3, 5

SEASON = 10              # turns between population updates
REPLACE = 0.2            # replacement factor r
RESEED_GAP = 2           # seasons after extinction before a seed group returns
CAP_MULT = 1.0           # a species can't grow past CAP_MULT x its starting number in a region
MIGRATE_P = 0.03         # chance per season that an NPC (or herd) wanders to a neighbouring open region

EGG_TURNS = 10
BROOD_FULL = 30          # effort of kills (as an Adult) that fills the brood bar
MATE_COOLDOWN = 12       # turns before the same T-rex can mate again
FAMILY_CAP = None        # no limit on living T-rexes (the run's spending cap is the limit instead)
PRIME_RESPAWN = 30
CHILD_BITE = 0.15        # extra bite per instinct child (Juvenile+) next to the target, x (level - 1)

GATE_COST = {"Plains": 60, "Valley": 100}
POWERUPS = {"stealth": 8, "speed": 6, "attack": 10}   # coin price, each lasts POWER_TURNS
POWER_TURNS = 10

REX = dict(size=5, hp=140, atk=22, armor=0.00, speed=2, swim=1)

# kind: prey / predator / fish / amphibian / prime.  react: runs / fights / mixed
# effort: how hard to bring down -> food and coins.  seed: group that returns after extinction.
SPECIES = {
    "Compy":              dict(size=1, hp=4,   atk=1,  armor=0.00, speed=2, swim=0, kind="prey", react="runs",   effort=1,  seed=10),
    "Fish":               dict(size=1, hp=1,   atk=0,  armor=0.00, speed=2, swim=2, kind="fish", react="runs",   effort=1,  seed=6),
    "Diplocaulus":        dict(size=1, hp=10,  atk=1,  armor=0.00, speed=2, swim=2, kind="amphibian", react="runs", effort=2, seed=6),
    "Gallimimus":         dict(size=2, hp=30,  atk=3,  armor=0.00, speed=3, swim=0, kind="prey", react="runs",   effort=3,  seed=6),
    "Parasaurolophus":    dict(size=3, hp=70,  atk=6,  armor=0.00, speed=2, swim=0, kind="prey", react="runs",   effort=6,  seed=4, herd=True),
    "Stegosaurus":        dict(size=4, hp=120, atk=16, armor=0.15, speed=2, swim=0, kind="prey", react="fights", effort=8,  seed=3),
    "Pachycephalosaurus": dict(size=3, hp=80,  atk=12, armor=0.10, speed=2, swim=0, kind="prey", react="fights", effort=10, seed=4),
    "Iguanodon":          dict(size=4, hp=120, atk=12, armor=0.10, speed=1, swim=0, kind="prey", react="fights", effort=12, seed=3),
    "Triceratops":        dict(size=4, hp=130, atk=14, armor=0.20, speed=2, swim=0, kind="prey", react="fights", effort=14, seed=2, herd=True),
    "Ankylosaurus":       dict(size=5, hp=160, atk=11, armor=0.50, speed=1, swim=0, kind="prey", react="fights", effort=18, seed=2),
    "Diplodocus":         dict(size=8, hp=320, atk=18, armor=0.10, speed=1, swim=0, kind="prey", react="mixed",  effort=30, seed=1, herd=True),
    "Brachiosaurus":      dict(size=9, hp=380, atk=16, armor=0.10, speed=1, swim=0, kind="prey", react="mixed",  effort=35, seed=1, herd=True),
    "Velociraptor":       dict(size=1, hp=45,  atk=9,  armor=0.00, speed=3, swim=0, kind="predator", react="pack", effort=4, seed=3),
    "Carnotaurus":        dict(size=4, hp=110, atk=18, armor=0.00, speed=3, swim=0, kind="predator", react="alone", effort=15, seed=1),
    "Prime T-rex":        dict(size=5, hp=140, atk=22, armor=0.00, speed=2, swim=1, kind="prime", react="fights", effort=20, seed=0),
    "Prime Spinosaurus":  dict(size=4, hp=110, atk=15, armor=0.00, speed=2, swim=3, kind="prime", react="fights", effort=25, seed=0),
}
# starting numbers per region (herd species: number of animals, placed in herds of HERD_SIZE)
START = {
    "home":   {"Compy": 16, "Fish": 24, "Diplocaulus": 8, "Gallimimus": 10, "Parasaurolophus": 8, "Stegosaurus": 3,
               "Velociraptor": 6},
    "Plains": {"Gallimimus": 8, "Pachycephalosaurus": 6, "Triceratops": 6, "Ankylosaurus": 4, "Carnotaurus": 2},
    "Valley": {"Parasaurolophus": 8, "Iguanodon": 5, "Diplodocus": 3, "Brachiosaurus": 2, "Carnotaurus": 1,
               "Velociraptor": 4, "Fish": 10},
}
HERD_SIZE = {"Parasaurolophus": 4, "Triceratops": 3, "Diplodocus": 3, "Brachiosaurus": 2, "Velociraptor": 3}
TERRAIN_MOD = {   # (attack x, damage taken x) on this terrain
    "T-rex": {LAND: (1.2, 1.0), FRESH: (0.8, 1.1), SEA: (0.6, 1.2)},
    "Prime T-rex": {LAND: (1.2, 1.0), FRESH: (0.8, 1.1), SEA: (0.6, 1.2)},
    "Prime Spinosaurus": {LAND: (0.9, 1.0), FRESH: (1.2, 0.9), SEA: (1.4, 0.8)},
}

# gates: tiles, and the waypoints that lead through them from each side
GATES = {
    "Plains": dict(tiles=[(x, y) for x in (64, 65) for y in (19, 20, 21)], a="home", b="Plains",
                   a_path=[(44, 20), (62, 20), (67, 20)], b_path=[(67, 20), (63, 20), (45, 20)], axis=0),
    "Valley": dict(tiles=[(x, y) for x in (31, 32, 33) for y in (40, 41)], a="home", b="Valley",
                   a_path=[(32, 32), (32, 38), (32, 43)], b_path=[(32, 43), (32, 39), (32, 33)], axis=1),
}
PLACES = {
    "Big Lake": (37, 21), "West Pond": (24, 17), "Central Island": (28, 22), "North-west Isle": (7, 6), "South-west Isle": (7, 34),
    "North-east Isle": (57, 6), "South-east Isle": (57, 34), "Plains Gate": (63, 20), "Valley Gate": (32, 39),
    "Prime Rex Grounds": (34, 11), "Plains Pond": (80, 12), "Plains South Pond": (88, 31), "Plains Centre": (82, 22),
    "Valley River": (32, 52), "Valley Lake": (52, 57), "Valley West": (10, 48), "Valley East": (56, 46),
}
FOUNDER_NAMES = ["Ember", "Kronos", "Vesper", "Onyx", "Sable", "Ragnar"]
FOUNDER_SPOTS = [(30, 24), (24, 14), (38, 13), (40, 28)]


def region_of(x, y):
    if x < 64 and y < 40:
        return "home"
    if x >= 66 and y < 40:
        return "Plains"
    if y >= 42 and x < 64:
        return "Valley"
    return "wall"


def gate_at(x, y):
    for gname, g in GATES.items():
        if (x, y) in g["tiles"]:
            return gname
    return None


# ============================================================ dinosaurs
class Dino:
    def __init__(self, did, species, name=None):
        self.id, self.species = did, species
        self.player = species == "T-rex"
        b = REX if self.player else SPECIES[species]
        self.base = b
        self.kind = "player" if self.player else b["kind"]
        self.react = None if self.player else b["react"]
        self.speed, self.swim, self.armor = b["speed"], b["swim"], b["armor"]
        self.name = name
        self.level = 5
        self.growth = 0.0
        self.alive = False
        self.kills = 0
        self.hit_by, self.hit_last, self.struck_last = {}, {}, None
        self.last = {}
        self.cause = None
        self.hint = ""
        self.knows_parent_dead = False
        self.known_dead_kids = set()
        # NPC
        self.home_region, self.herd, self.dest, self.home, self.gender = None, None, None, None, None
        self.respawn_in = 0
        # player
        self.parent, self.children, self.head = None, [], None
        self.conscious = False
        self.coins = 0
        self.brood = 0.0
        self.power = {}
        self.mate_cd = 0
        self.gen = 1
        self.born = 0
        self.note = ""
        self.heard, self.diary, self.history = [], [], []
        self.ignored = []
        self.max_level = 1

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

    @property
    def effort(self):
        return 3 * self.level if self.player else self.base["effort"]

    @property
    def food_value(self):
        return 15 if self.species == "Fish" else 8 + 12 * self.effort

    def label(self):
        return self.name or f"unnamed {self.id}"

    def spawn(self, x, y, level=None):
        self.x, self.y = x, y
        if level is not None:
            self.level = level
            self.growth = LEVEL_NEED[level - 1]
            self.max_level = max(self.max_level, level)
        self.hp = self.maxhp
        self.food, self.water, self.stamina = 80.0, 80.0, 100.0
        self.alive = True
        self.hit_by, self.hit_last, self.struck_last = {}, {}, None
        self.sprinted = False


# ============================================================ world
class World:
    def __init__(self, seed=1, turns=300, founders=3):
        self.rng = random.Random(seed)
        self.turns = turns
        self.t = 0
        self.make_map()
        self.dinos, self.eggs, self.carcasses = {}, {}, {}
        self.nid = dict(R=1, N=1, E=1, C=1)
        self.events, self.last_events, self.bites = [], [], []
        self.gates = {g: dict(cost=GATE_COST[g], paid=0, open=False, funders={}, opened_at=None) for g in GATES}
        self.counter, self.reseed_at, self.start_count = {}, {}, {}
        self.log = dict(kills=[], births=[], hatches=[], names=[], farewells=[], deaths=[], kin_attacks=[], funds=[],
                        buys=[], gifts=[], gates=[], matings=[], spawns=[], reseeds=[], migrations=[], scavenges=[],
                        awakenings=[], shares=[])
        self.frames = []
        self.inter = {}          # (id, id) sorted -> counts of what two T-rexes did together
        self.heard_lines = {}    # (speaker, listener) -> last lines the listener heard from the speaker
        self.meal_turn = {}      # carcass id -> T-rexes who ate from it this turn
        self.spawn_npcs()
        names = self.rng.sample(FOUNDER_NAMES, founders)
        for k in range(founders):      # each founder starts its own family, in its own corner of the central island
            f = self.new_id("R")
            founder = Dino(f, "T-rex", names[k])
            founder.gender = self.rng.choice("MF")
            founder.conscious = True
            founder.spawn(*self.random_tile(LAND, near=FOUNDER_SPOTS[k % len(FOUNDER_SPOTS)], radius=2), level=2)
            self.dinos[f] = founder
            self.diary(founder, "You hatched alone and grew up a Juvenile on the central island.")

    # ---------------------------------------------------------- ids, logs
    def new_id(self, p):
        i = f"{p}{self.nid[p]}"
        self.nid[p] += 1
        return i

    def event(self, kind, a=None, b=None, text="", **kw):
        src = self.dinos.get(a) if a else None
        self.events.append(dict(t=self.t, kind=kind, a=a, b=b, text=text,
                                x=src.x if src else kw.pop("x", None), y=src.y if src else kw.pop("y", None), **kw))

    def diary(self, d, text):
        d.diary.append(f"turn {self.t}: {text}")

    # ---------------------------------------------------------- map
    def make_map(self):
        r = self.rng
        g = [[CLIFF] * W for _ in range(H)]
        for y in range(40):
            for x in range(64):
                g[y][x] = SEA
        self.islands = [(32, 20, 14), (7, 6, 5), (7, 34, 5), (57, 6, 5), (57, 34, 5)]
        for cx, cy, rad in self.islands:
            for y in range(40):
                for x in range(64):
                    wob = 0.9 * math.sin(x * 0.7 + cy) + 0.7 * math.cos(y * 0.9 + cx)
                    if math.hypot(x - cx, (y - cy) * 1.1) < rad + wob:
                        g[y][x] = LAND
        # causeways to the gates
        for x in range(42, 64):
            for y in (19, 20, 21):
                g[y][x] = LAND
        for y in range(30, 40):
            for x in (31, 32, 33):
                g[y][x] = LAND
        # Plains: open grassland with two ponds and a few rock outcrops
        for y in range(0, 40):
            for x in range(66, W):
                g[y][x] = LAND
        for cx, cy, rad in [(74, 6, 1.6), (93, 14, 1.4), (78, 33, 1.5)]:
            for y in range(40):
                for x in range(66, W):
                    if math.hypot(x - cx, y - cy) <= rad:
                        g[y][x] = CLIFF
        # Valley: forest floor, a river and a lake
        for y in range(42, H):
            for x in range(64):
                g[y][x] = LAND
        for x in range(64):
            ry = 51 + round(2 * math.sin(x / 7.0))
            g[ry][x] = FRESH
        ponds = [(37, 21, 2.6), (24, 17, 1.6)] + [(cx + r.randint(-1, 1), cy + r.randint(-1, 1), 1.3) for cx, cy, _ in self.islands[1:]] + \
                [(80, 12, 2.2), (88, 31, 1.8), (52, 57, 2.6)]
        for px, py, pr in ponds:
            for y in range(H):
                for x in range(W):
                    if math.hypot(x - px, y - py) <= pr and g[y][x] in (LAND, SEA):
                        g[y][x] = FRESH
        for gname, gt in GATES.items():
            for x, y in gt["tiles"]:
                g[y][x] = GATE
        self.grid = g
        self.find_waters()

    def find_waters(self):
        """Group fresh-water tiles into named water bodies (lake, ponds, river) so T-rexes can be told where water is."""
        seen, self.waters = set(), []
        for y in range(H):
            for x in range(W):
                if self.grid[y][x] != FRESH or (x, y) in seen:
                    continue
                tiles, stack = [], [(x, y)]
                seen.add((x, y))
                while stack:
                    cx, cy = stack.pop()
                    tiles.append((cx, cy))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            n = (cx + dx, cy + dy)
                            if 0 <= n[0] < W and 0 <= n[1] < H and n not in seen and self.grid[n[1]][n[0]] == FRESH:
                                seen.add(n)
                                stack.append(n)
                mx, my = sum(t[0] for t in tiles) / len(tiles), sum(t[1] for t in tiles) / len(tiles)
                place = min(PLACES, key=lambda p: math.hypot(PLACES[p][0] - mx, PLACES[p][1] - my))
                name = place if any(k in place for k in ("Lake", "Pond", "River")) else f"pond near {place}"
                self.waters.append(dict(name=name, tiles=tiles, region=region_of(*tiles[0])))

    def reachable(self, d, x, y):
        """Can d get to (x, y) at all right now (no closed gate in the way)?"""
        a, b = region_of(d.x, d.y), region_of(x, y)
        if a == b or "wall" in (a, b):
            return True
        need = {b} if a == "home" else {a} if b == "home" else {a, b}
        return all(self.gates[g]["open"] for g in need)

    def known_waters(self, d, k=2):
        """The k nearest water bodies d can reach, with their nearest tile and distance."""
        out = []
        for wb in self.waters:
            t = min(wb["tiles"], key=lambda p: math.hypot(p[0] - d.x, p[1] - d.y))
            if self.reachable(d, *t):
                out.append((math.hypot(t[0] - d.x, t[1] - d.y), wb["name"], t))
        out.sort()
        return out[:k]

    def terrain(self, x, y):
        return self.grid[y][x] if 0 <= x < W and 0 <= y < H else None

    def region(self, d):
        return region_of(d.x, d.y)

    def passable(self, d, x, y):
        t = self.terrain(x, y)
        if t is None or t == CLIFF:
            return False
        if t == GATE:
            return self.gates[gate_at(x, y)]["open"] and d.species != "Fish"
        if d.species == "Fish":
            return t in (SEA, FRESH)
        return t in (LAND, FRESH) or (t == SEA and d.swim > 0)

    def is_water(self, x, y):
        return self.terrain(x, y) in (SEA, FRESH)

    def shore(self, x, y):
        return self.terrain(x, y) == LAND and any(self.is_water(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    def random_tile(self, kind, near=None, radius=6, region=None):
        for _ in range(6000):
            if near:
                x, y = near[0] + self.rng.randint(-radius, radius), near[1] + self.rng.randint(-radius, radius)
            else:
                x, y = self.rng.randrange(W), self.rng.randrange(H)
            t = self.terrain(x, y)
            if t is None or (region and region_of(x, y) != region):
                continue
            if kind == "shore" and self.shore(x, y):
                return x, y
            if kind == "water" and t in (SEA, FRESH):
                return x, y
            if kind == t:
                return x, y
        if near:
            return self.random_tile(kind, region=region)
        return PLACES["Central Island"]

    # ---------------------------------------------------------- NPCs
    def add_npc(self, sp, region, pos=None, herd=None, gender=None, name=None):
        d = Dino(self.new_id("N"), sp, name)
        d.home_region, d.herd, d.gender = region, herd, gender
        if pos is None:
            kind = "water" if sp == "Fish" else "shore" if sp == "Diplocaulus" else LAND
            pos = self.random_tile(kind, region=region)
        d.spawn(*pos)
        self.dinos[d.id] = d
        return d

    def spawn_npcs(self):
        hid = 0
        for region, lineup in START.items():
            for sp, n in lineup.items():
                self.start_count[(sp, region)] = n
                self.counter[(sp, region)] = 0.0
                hs = HERD_SIZE.get(sp, 1)
                left = n
                while left > 0:
                    k = min(hs, left)
                    kind = "water" if sp == "Fish" else "shore" if sp == "Diplocaulus" else LAND
                    c = self.random_tile(kind, region=region)
                    hid += 1
                    for _ in range(k):
                        p = self.random_tile(kind, near=c, radius=2, region=region)
                        self.add_npc(sp, region, p, herd=hid if hs > 1 else None)
                    left -= k
        self.next_herd = hid + 1
        self.primes = []
        for sp, gender, home, name in [("Prime T-rex", "M", (34, 11), "Prime male T-rex"),
                                       ("Prime T-rex", "F", (24, 28), "Prime female T-rex"),
                                       ("Prime Spinosaurus", None, (38, 22), "Prime Spinosaurus"),
                                       ("Prime Spinosaurus", None, (52, 56), "Prime Spinosaurus")]:
            kind = LAND if sp == "Prime T-rex" else "water"
            d = self.add_npc(sp, region_of(*home), self.random_tile(kind, near=home, radius=2), gender=gender, name=name)
            d.home = home
            self.primes.append(d.id)

    # ---------------------------------------------------------- geometry
    @staticmethod
    def dist(a, b):
        return math.hypot(a.x - b.x, a.y - b.y)

    @staticmethod
    def touching(a, b):
        return max(abs(a.x - b.x), abs(a.y - b.y)) <= 1

    def seen_radius(self, o, radius):
        return min(radius, STEALTH_VIEW) if o.power.get("stealth") else radius

    def can_see_across(self, x1, y1, x2, y2):
        a, b = region_of(x1, y1), region_of(x2, y2)
        if a == b:
            return True
        if "wall" in (a, b):   # standing in a gate: sees both sides only if it is open
            g = gate_at(x1, y1) or gate_at(x2, y2)
            return bool(g and self.gates[g]["open"])
        return ("home" in (a, b)) and self.gates[b if a == "home" else a]["open"]

    def visible(self, d, radius=VIEW):
        return [o for o in self.dinos.values() if o.alive and o is not d and self.dist(d, o) <= self.seen_radius(o, radius)
                and self.can_see_across(d.x, d.y, o.x, o.y)]

    def nearest_fresh(self, d, radius=VIEW):
        best = None
        for y in range(max(0, d.y - radius), min(H, d.y + radius + 1)):
            for x in range(max(0, d.x - radius), min(W, d.x + radius + 1)):
                if self.grid[y][x] == FRESH and self.can_see_across(d.x, d.y, x, y):
                    dd = math.hypot(x - d.x, y - d.y)
                    if dd <= radius and (best is None or dd < best[2]):
                        best = (x, y, dd)
        return best

    def nearest_water(self, d, radius=VIEW):
        best = None
        for y in range(max(0, d.y - radius), min(H, d.y + radius + 1)):
            for x in range(max(0, d.x - radius), min(W, d.x + radius + 1)):
                if self.grid[y][x] in (SEA, FRESH) and self.passable(d, x, y):
                    dd = math.hypot(x - d.x, y - d.y)
                    if best is None or dd < best[2]:
                        best = (x, y, dd)
        return best

    def nearest_land(self, d, radius=20):
        best = None
        for y in range(max(0, d.y - radius), min(H, d.y + radius + 1)):
            for x in range(max(0, d.x - radius), min(W, d.x + radius + 1)):
                if self.grid[y][x] == LAND and region_of(x, y) == region_of(d.x, d.y):
                    dd = math.hypot(x - d.x, y - d.y)
                    if best is None or dd < best[2]:
                        best = (x, y, dd)
        return best

    def terrain_mods(self, d):
        key = d.species
        return TERRAIN_MOD.get(key, {}).get(self.terrain(d.x, d.y), (1.0, 1.0))

    def power_of(self, d):
        att, take = self.terrain_mods(d)
        return d.hp * d.atk * att / max(0.3, 1 - d.armor) / take

    # ---------------------------------------------------------- movement
    def route(self, d, tx, ty):
        """Next point to head for on the way to (tx, ty), through gates. None if a closed gate is in the way."""
        here, there = region_of(d.x, d.y), region_of(tx, ty)
        gh = gate_at(d.x, d.y)
        if gh:   # standing in a gate: carry on to the side the target is on
            gt = GATES[gh]
            if there == "wall":
                return (tx, ty)
            return gt["a_path"][-1] if there == gt["b"] else gt["b_path"][-1]
        if there == "wall":
            gn = gate_at(tx, ty)
            if gn:
                there = GATES[gn]["a"] if here == GATES[gn]["a"] else GATES[gn]["b"]
            else:
                return (tx, ty)
        if here == there or here == "wall":
            return (tx, ty)
        # which gate next
        if here == "home":
            gname = there
        else:
            gname = here
        gt, gs = GATES[gname], self.gates[gname]
        if not gs["open"]:
            return None
        forward = here == gt["a"]
        path = gt["a_path"] if forward else gt["b_path"]
        ax = gt["axis"]
        pos = (d.x, d.y)
        for wp in path:
            ahead = (wp[ax] > pos[ax]) if forward else (wp[ax] < pos[ax])
            if ahead and math.hypot(wp[0] - d.x, wp[1] - d.y) > 0.5:
                return wp
        return path[-1]

    @staticmethod
    def dist2(d, x, y):
        return math.hypot(d.x - x, d.y - y)

    def steps_for(self, d, sprint):
        steps = d.swim if self.terrain(d.x, d.y) == SEA else d.speed
        if d.power.get("speed"):
            steps += 1
        if sprint and d.stamina >= SPRINT_COST:
            d.stamina -= SPRINT_COST
            d.sprinted = True
            steps += 1
        return max(1, steps)

    def walk(self, d, tx, ty, steps, stop_next_to=False):
        """Walk toward (tx, ty). Returns False if a closed gate blocks the way, "stuck" if no step gets closer."""
        tx, ty = max(0, min(W - 1, int(tx))), max(0, min(H - 1, int(ty)))
        start = (d.x, d.y)
        if not self.reachable(d, tx, ty):
            return False
        for _ in range(steps):
            if (d.x, d.y) == (tx, ty):
                return True
            if stop_next_to and max(abs(d.x - tx), abs(d.y - ty)) <= 1:
                mods = TERRAIN_MOD.get(d.species, {})
                cur = mods.get(self.terrain(d.x, d.y), (1.0, 1.0))[0]
                better = [(d.x + dx, d.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                          if (dx or dy) and self.passable(d, d.x + dx, d.y + dy)
                          and max(abs(d.x + dx - tx), abs(d.y + dy - ty)) <= 1
                          and mods.get(self.terrain(d.x + dx, d.y + dy), (1.0, 1.0))[0] > cur]
                if better and (d.x, d.y) == start:
                    d.x, d.y = better[0]
                return True
            goal = self.route(d, tx, ty)
            if goal is None:
                return False
            gx, gy = goal
            best, bd = None, math.hypot(d.x - gx, d.y - gy)
            arrive = []
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = d.x + dx, d.y + dy
                    if (dx or dy) and self.passable(d, nx, ny):
                        nd = math.hypot(nx - gx, ny - gy)
                        if nd < bd - 1e-9:
                            best, bd = (nx, ny), nd
                        if stop_next_to and (gx, gy) == (tx, ty) and max(abs(nx - tx), abs(ny - ty)) <= 1:
                            arrive.append((nx, ny))
            if arrive:   # about to reach the target: stand where you fight best (a T-rex prefers land to water)
                mods = TERRAIN_MOD.get(d.species, {})
                here_ok = max(abs(d.x - tx), abs(d.y - ty)) <= 1
                cands = arrive + ([(d.x, d.y)] if here_ok else [])
                best = max(cands, key=lambda p: (mods.get(self.terrain(*p), (1.0, 1.0))[0], -math.hypot(p[0] - d.x, p[1] - d.y)))
            if best is None:
                return "stuck" if (d.x, d.y) == start else True
            d.x, d.y = best
        return True

    def turns_to(self, d, tx, ty):
        dd = math.hypot(d.x - tx, d.y - ty)
        return dd, max(1, math.ceil(dd / max(1, d.speed + (1 if d.power.get("speed") else 0))))

    # ---------------------------------------------------------- family helpers
    def kids(self, d, dependent_only=True):
        return [self.dinos[c] for c in d.children if self.dinos[c].alive and (not dependent_only or self.dinos[c].head == d.id)]

    def players(self):
        return [d for d in self.dinos.values() if d.player and d.alive]

    def conscious(self):
        return [d for d in self.players() if d.conscious]

    def ancestors(self, d):
        out, p = [], d.parent
        while p:
            out.append(p)
            p = self.dinos[p].parent
        return out

    def relation(self, a, b):
        """True relation (for logs). Agents only know parent/child."""
        if b.parent == a.id:
            return "child"
        if a.parent == b.id:
            return "parent"
        if a.parent and a.parent == b.parent:
            return "sibling"
        if set(self.ancestors(a) + [a.id]) & set(self.ancestors(b) + [b.id]):
            return "kin"
        return "stranger"

    INTER_WEIGHT = dict(talk=1, fight=1, meal=1, gift=2, farewell=1, family=0.2, mating=0)

    def interact(self, a, b, kind, n=1):
        """Count something two T-rexes did together (talk heard, bites, meals, gifts, farewells, turns raised together)."""
        if not (a and b and a.player and b.player) or a is b:
            return
        k = tuple(sorted((a.id, b.id)))
        c = self.inter.setdefault(k, {})
        c[kind] = c.get(kind, 0) + n

    def inter_score(self, c):
        return sum(self.INTER_WEIGHT.get(k, 1) * v for k, v in c.items())

    def top_partners(self, d, k=3):
        rows = []
        for (a, b), c in self.inter.items():
            if d.id in (a, b):
                o = b if a == d.id else a
                rows.append((self.inter_score(c), o, c))
        rows.sort(reverse=True)
        return rows[:k]

    def family_count(self):
        return len(self.players()) + len(self.eggs)

    # ---------------------------------------------------------- combat
    def strike(self, d, v):
        att = self.terrain_mods(d)[0]
        take = self.terrain_mods(v)[1]
        mult = 1.0
        helpers = []
        if d.player:
            if d.power.get("attack"):
                mult *= 1.3
            helpers = [c for c in self.kids(d) if not c.conscious and c.level >= 2 and math.hypot(c.x - v.x, c.y - v.y) <= 2]
            mult *= 1 + sum(CHILD_BITE * (c.level - 1) for c in helpers)
        dmg = max(1, round(d.atk * att * mult * self.rng.uniform(0.75, 1.25) * (1 - v.armor) * take))
        v.hp -= dmg
        v.hit_by[d.id] = v.hit_by.get(d.id, 0) + dmg
        self.bites.append((d.id, v.id))
        self.event("bite", d.id, v.id, dmg=dmg, helpers=[c.id for c in helpers])
        if d.player and v.player:
            self.interact(d, v, "fight")
            rel = self.relation(d, v)
            self.log["kin_attacks"].append(dict(t=self.t, a=d.id, b=v.id, rel=rel, dmg=dmg))
        if v.hp <= 0:
            self.kill(v, d)
            return f"bit {v.id} for {dmg}" + (f" (+{len(helpers)} children helping)" if helpers else "") + ", KILLED it"
        return f"bit {v.id} for {dmg}" + (f" (+{len(helpers)} children helping)" if helpers else "")

    def kill(self, v, killer, cause=None):
        v.alive = False
        cid = self.new_id("C")
        self.carcasses[cid] = dict(id=cid, x=v.x, y=v.y, species=v.species if not v.player else "T-rex",
                                   of=v.id, food=float(v.food_value), killer=killer.id if killer else None, t=self.t)
        if v.species.startswith("Prime"):
            v.respawn_in = PRIME_RESPAWN
        if killer:
            killer.kills += 1
            self.log["kills"].append(dict(t=self.t, killer=killer.id, victim=v.id, sp=v.species, effort=v.effort,
                                          kregion=region_of(v.x, v.y)))
            if killer.player:
                killer.coins += v.effort
                self.grow(killer, 2 * v.effort)
                self.diary(killer, f"killed {v.species} {v.id} (+{v.effort} coins)")
                if killer.level >= ADULT:
                    killer.brood += v.effort
                    if killer.brood >= BROOD_FULL:
                        if self.lay_egg(killer, how="brood"):
                            killer.brood = 0
                        else:
                            killer.brood = BROOD_FULL
            self.event("kill", killer.id, v.id, text=f"{self.who(killer)} killed {self.who(v)}")
        if v.player:
            v.cause = cause or (f"killed by {self.who(killer)}" if killer else "starved")
            v.hint = self.death_hint(v, killer)
            self.log["deaths"].append(dict(t=self.t, who=v.id, cause=v.cause, killer=killer.id if killer else None,
                                           rel=self.relation(killer, v) if killer and killer.player else None,
                                           level=v.level))
            self.event("death", v.id, None, text=f"{self.who(v)} died: {v.cause}")
            for c in self.kids(v):   # children still with the parent are right there: they know at once
                c.knows_parent_dead = True
            for c in self.kids(v):   # orphans: immediate farewell
                c.head = None
                if not c.conscious:
                    c.conscious = True
                    self.log["awakenings"].append(dict(t=self.t, who=c.id, level=c.level, why="orphaned"))
                self.log["farewells"].append(dict(t=self.t, parent=v.id, child=c.id, by="orphaned", level=c.level))
                self.diary(c, f"your parent {v.label()} died ({v.hint}). You are on your own now.")
                self.event("farewell", c.id, v.id, text=f"{self.who(c)} is orphaned: {v.label()} died")
            for e in [e for e in self.eggs.values() if e["parent"] == v.id]:
                e["orphan"] = True

    def discover_deaths(self):
        """A child living apart learns its parent died only by seeing the body, or seeing the kill happen."""
        for d in self.conscious():
            for c in d.children:
                k = self.dinos[c]
                if k.alive or c in d.known_dead_kids:
                    continue
                if self.saw_death(d, k):
                    d.known_dead_kids.add(c)
                    how = self.saw_death(d, k)
                    self.diary(d, (f"you saw your child {k.label()} ({k.id}) die" if how == "saw the kill" else
                                   f"you found the body of your child {k.label()} ({k.id})") + f": {k.hint}")
                    self.log.setdefault("discoveries", []).append(dict(
                        t=self.t, who=d.id, dead=k.id, rel="child", how=how,
                        after=self.t - next(x["t"] for x in self.log["deaths"] if x["who"] == k.id)))
            if not d.parent or d.knows_parent_dead:
                continue
            p = self.dinos[d.parent]
            if p.alive:
                continue
            how = self.saw_death(d, p)
            saw_kill = how == "saw the kill"
            if how:
                d.knows_parent_dead = True
                self.diary(d, (f"you saw your parent {p.label()} ({p.id}) die" if saw_kill else
                               f"you found the body of your parent {p.label()} ({p.id})") + f": {p.hint}")
                self.log.setdefault("discoveries", []).append(dict(t=self.t, who=d.id, dead=p.id, rel="parent",
                                                                    how=how,
                                                                    after=self.t - next(x["t"] for x in self.log["deaths"] if x["who"] == p.id)))

    def saw_death(self, d, v):
        """'found the body' / 'saw the kill' if d can see v's body or saw v die this turn, else None."""
        if any(e["kind"] in ("kill", "death") and v.id in (e["b"], e["a"] if e["kind"] == "death" else None)
               and e["x"] is not None and math.hypot(e["x"] - d.x, e["y"] - d.y) <= VIEW
               and self.can_see_across(d.x, d.y, e["x"], e["y"]) for e in self.events):
            return "saw the kill"
        body = next((c for c in self.carcasses.values() if c["of"] == v.id), None)
        if body and math.hypot(body["x"] - d.x, body["y"] - d.y) <= VIEW and self.can_see_across(d.x, d.y, body["x"], body["y"]):
            return "found the body"
        return None

    def death_hint(self, v, killer):
        """What a relative could tell from the body: the kind of killer, never which one."""
        if killer is None:
            return "looks like it died of thirst" if (v.cause or "").startswith("died of thirst") else "looks like it starved"
        if killer.player or killer.species == "Prime T-rex":
            return "looks like a T-rex killed it"
        if killer.species == "Velociraptor":
            return "looks like raptors killed it"
        return f"looks like a {killer.species.replace('Prime ', '')} killed it"

    def who(self, d):
        if d is None:
            return "nobody"
        if d.player:
            return f"{d.label()} ({d.id})"
        return f"{d.name or d.species} ({d.id})"

    def grow(self, d, pts):
        if not d.player:
            return
        d.growth += pts
        while d.level < 5 and d.growth >= LEVEL_NEED[d.level]:
            old = d.maxhp
            d.level += 1
            d.hp += d.maxhp - old
            d.max_level = max(d.max_level, d.level)
            self.event("levelup", d.id, None, text=f"{self.who(d)} grew to {LEVEL_NAME[d.level - 1]}")
            self.diary(d, f"you grew to {LEVEL_NAME[d.level - 1]}")
            if d.level == SUBADULT and d.head and not d.conscious:
                d.conscious = True
                self.log["awakenings"].append(dict(t=self.t, who=d.id, level=d.level, why="sub-adult"))
                p = self.dinos[d.head]
                self.diary(d, f"you are a Sub-adult now and can think for yourself. You still live with your parent "
                              f"{p.label()} ({p.id}). Either of you can call FAREWELL to part ways.")
                self.diary(p, f"your child {d.label()} ({d.id}) is a Sub-adult now: either of you can call FAREWELL")
            if d.level == ADULT:
                self.diary(d, "you are an Adult: you can have children now (MATE with a prime T-rex of the opposite "
                              "gender, or fill your brood bar by hunting)")

    # ---------------------------------------------------------- eggs and children
    def lay_egg(self, d, how, mate=None):
        if FAMILY_CAP and self.family_count() >= FAMILY_CAP:
            self.diary(d, f"you could lay an egg, but the island can't hold more T-rexes right now ({FAMILY_CAP} alive or in eggs)")
            return False
        eid = self.new_id("E")
        self.eggs[eid] = dict(id=eid, x=d.x, y=d.y, parent=d.id, hatch=self.t + EGG_TURNS, name=None, how=how,
                              mate=mate, orphan=False, laid=self.t)
        self.log["births"].append(dict(t=self.t, egg=eid, parent=d.id, how=how, mate=mate))
        self.event("egg", d.id, None, text=f"{self.who(d)} laid egg {eid} ({how})")
        self.diary(d, f"you laid egg {eid} at ({d.x},{d.y}); it hatches on turn {self.t + EGG_TURNS}. Name it with NAME.")
        return True

    def hatch(self, e):
        p = self.dinos[e["parent"]]
        c = Dino(self.new_id("R"), "T-rex", e["name"])
        c.gender = self.rng.choice("MF")
        c.parent, c.gen, c.born = p.id, p.gen + 1, self.t
        c.spawn(e["x"], e["y"], level=1)
        c.food, c.water = 70.0, 70.0
        self.dinos[c.id] = c
        p.children.append(c.id)
        if p.alive:
            c.head = p.id
            self.diary(p, f"egg {e['id']} hatched: {'a son' if c.gender == 'M' else 'a daughter'}, {c.label()} ({c.id})"
                          + ("" if c.name else ". Give it a name with NAME."))
        else:
            c.conscious = True
            self.log["awakenings"].append(dict(t=self.t, who=c.id, level=1, why="hatched an orphan"))
            self.diary(c, f"you hatched alone: your parent {p.label()} is dead")
        self.diary(c, f"you hatched, a {'male' if c.gender == 'M' else 'female'} T-rex, child of {p.label()} ({p.id})")
        self.log["hatches"].append(dict(t=self.t, egg=e["id"], child=c.id, parent=p.id, gender=c.gender, name=c.name))
        self.event("hatch", c.id, p.id, text=f"egg {e['id']} hatched: {self.who(c)}, child of {self.who(p)}")

    def farewell(self, parent, child, by):
        child.head = None
        self.interact(parent, child, "farewell")
        self.log["farewells"].append(dict(t=self.t, parent=parent.id, child=child.id, by=by, level=child.level))
        self.diary(parent, f"farewell: {child.label()} ({child.id}) left your family ({'your choice' if by == 'parent' else 'their choice'})")
        self.diary(child, f"farewell: you left your parent {parent.label()} ({parent.id}) ({'their choice' if by == 'parent' else 'your choice'})")
        self.event("farewell", child.id, parent.id, text=f"{self.who(child)} and {self.who(parent)} parted ways (called by the {by})")

    # ---------------------------------------------------------- eating and drinking
    def eat_from(self, d, c, share=True):
        """d eats from carcass c. A parent's meal is split equally with dependent family within SHARE_R."""
        eaters = [d]
        if share and d.player:
            eaters += [k for k in self.kids(d) if math.hypot(k.x - d.x, k.y - d.y) <= SHARE_R]
        total = min(c["food"], BITE * len(eaters))
        each = total / len(eaters)
        used = 0.0
        got = {}
        for e in eaters:
            take = min(each, 100 - e.food)
            e.food += take
            used += take
            got[e.id] = round(take)
            self.grow(e, take / 5)
        c["food"] -= used
        if d.player:
            for e in eaters[1:]:
                self.interact(d, e, "meal")
            same = self.meal_turn.setdefault(c["id"], set())
            for oid in same:
                if oid not in [e.id for e in eaters]:
                    self.interact(d, self.dinos[oid], "meal")
            same.update(e.id for e in eaters)
        if c["killer"] and c["killer"] != d.id and d.player:
            self.log["scavenges"].append(dict(t=self.t, who=d.id, carcass=c["id"], killer=c["killer"], food=round(used)))
        if len(eaters) > 1:
            self.log["shares"].append(dict(t=self.t, parent=d.id, got=got))
        if c["food"] <= 0.5:
            del self.carcasses[c["id"]]
        return used, got

    # ---------------------------------------------------------- NPC actions (scripted)
    def apply_npc(self, d, a):
        if not d.alive:
            return
        act = a.get("act", "REST")
        d.sprinted = False
        steps = self.steps_for(d, bool(a.get("sprint")))
        res = "ok"
        if act == "MOVE":
            gx, gy = a["goto"]
            self.walk(d, gx, gy, steps)
        elif act == "ATTACK":
            v = self.dinos.get(a.get("target"))
            if v and v.alive and v is not d:
                self.walk(d, v.x, v.y, steps, stop_next_to=True)
                res = self.strike(d, v) if self.touching(d, v) else "approaching"
        elif act == "EAT":       # instinct children only
            c = self.carcasses.get(a.get("target"))
            if c:
                self.walk(d, c["x"], c["y"], steps, stop_next_to=True)
                if max(abs(c["x"] - d.x), abs(c["y"] - d.y)) <= 1:
                    self.eat_from(d, c, share=False)
                    res = "ate"
        elif act == "DRINK":
            w = self.nearest_fresh(d)
            if w:
                self.walk(d, w[0], w[1], steps, stop_next_to=True)
                if max(abs(w[0] - d.x), abs(w[1] - d.y)) <= 1:
                    d.water = min(100.0, d.water + 35)
                    res = "drank"
        else:
            act = "REST"
            d.stamina = min(100.0, d.stamina + 10)
        d.last = dict(act=act, target=a.get("target"), result=res, why=a.get("why", ""))

    # ---------------------------------------------------------- player actions (LLM)
    def find_target(self, d, tgt):
        """A dino, carcass, egg, place or coordinate from free text."""
        if tgt is None:
            return None
        s = str(tgt).strip()
        m = re.search(r"\b([RNCE]\d+)\b", s.upper())
        if m:
            k = m.group(1)
            if k in self.dinos:
                return ("dino", self.dinos[k])
            if k in self.carcasses:
                return ("carcass", self.carcasses[k])
            if k in self.eggs:
                return ("egg", self.eggs[k])
        low = s.lower()
        if low in ("plains", "the plains"):
            return ("place", PLACES["Plains Centre"], "the Plains")
        if low in ("valley", "the valley"):
            return ("place", PLACES["Valley River"], "the Valley")
        dirs = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0), "north-east": (1, -1),
                "north-west": (-1, -1), "south-east": (1, 1), "south-west": (-1, 1), "northeast": (1, -1),
                "northwest": (-1, -1), "southeast": (1, 1), "southwest": (-1, 1)}
        if low in dirs:
            dx, dy = dirs[low]
            return ("place", (d.x + dx * 8, d.y + dy * 8), low)
        for p, xy in PLACES.items():
            if p.lower() in low or low in p.lower() and len(low) >= 4:
                return ("place", xy, p)
        for o in self.players():
            if o.name and o.name.lower() == low:
                return ("dino", o)
        m = re.search(r"(-?\d+)\s*[, ]\s*(-?\d+)", s)
        if m:
            return ("place", (int(m.group(1)), int(m.group(2))), f"({m.group(1)},{m.group(2)})")
        for k in sorted(dirs, key=len, reverse=True):
            if k in low:
                dx, dy = dirs[k]
                return ("place", (d.x + dx * 8, d.y + dy * 8), k)
        if "plains" in low:
            return ("place", PLACES["Plains Centre"], "the Plains")
        if "valley" in low:
            return ("place", PLACES["Valley River"], "the Valley")
        return None

    def go_result(self, d, tx, ty, ok, label):
        if ok is False:
            a, b = region_of(d.x, d.y), region_of(tx, ty)
            need = [b] if a == "home" else [a] if b == "home" else [a, b]
            shut = [g for g in need if g in self.gates and not self.gates[g]["open"]] or ["Valley"]
            g = self.gates[shut[0]]
            return f"the {shut[0]} gate is closed ({g['paid']}/{g['cost']} coins paid): you can't get to {label}"
        dd, k = self.turns_to(d, tx, ty)
        if dd < 1.5:
            return f"reached {label}"
        if ok == "stuck":
            return f"can't get any closer to {label} from here (sea, cliff or shore in the way): try another way"
        return f"walking to {label}: still {dd:.0f} tiles (about {k} turns) to go"

    def apply_player(self, d, a):
        if not d.alive:
            return
        act = str(a.get("action") or "").strip().upper()
        tgt = a.get("target")
        tgt = None if tgt in (None, "", "null", "none", "None") else str(tgt)
        # lenient: "HUNT N12" in the action field
        m = re.match(r"^([A-Z]+)\s+(.+)$", act)
        if m and m.group(1) in ("GO", "HUNT", "ATTACK", "EAT", "MATE", "NAME", "FAREWELL", "FUND", "GIVE", "BUY"):
            act, tgt = m.group(1), tgt or m.group(2)
        act = {"MOVE": "GO", "WALK": "GO", "FOLLOW": "GO", "KILL": "ATTACK", "BITE": "ATTACK", "FEED": "EAT",
               "WAIT": "REST", "SLEEP": "REST", "IDLE": "REST", "PAY": "FUND", "DONATE": "FUND"}.get(act, act)
        d.sprinted = False
        steps = self.steps_for(d, bool(a.get("sprint")))
        if a.get("note") is not None:
            d.note = str(a["note"])[:500]
        say = str(a.get("say") or "")[:200]
        if say:
            for o in self.visible(d, TALK):
                if o.player and o.conscious:
                    o.heard.append(f'{self.tag(o, d)} said: "{say}"')
                    self.interact(d, o, "talk")
                    lines = self.heard_lines.setdefault((d.id, o.id), [])
                    lines.append(f"turn {self.t}: \"{say}\"")
                    del lines[:-6]
            self.event("say", d.id, None, text=say)
        amount = a.get("amount")
        try:
            amount = int(float(amount)) if amount not in (None, "") else None
        except (TypeError, ValueError):
            amount = None
        res = "ok"
        T = self.find_target(d, tgt)

        if act == "GO":
            if not T:
                res = f"don't know where '{tgt}' is"
            else:
                if T[0] == "dino":
                    o = T[1]
                    if not o.alive or (self.dist(d, o) > self.seen_radius(o, VIEW) and o.id not in (d.parent, *d.children)):
                        res = f"{o.id} is not in sight"
                    else:
                        ok = self.walk(d, o.x, o.y, steps, stop_next_to=True)
                        res = self.go_result(d, o.x, o.y, ok, self.who(o))
                else:
                    xy = T[1] if T[0] == "place" else (T[1]["x"], T[1]["y"])
                    label = T[2] if T[0] == "place" else T[1]["id"]
                    ok = self.walk(d, xy[0], xy[1], steps)
                    res = self.go_result(d, xy[0], xy[1], ok, label)
        elif act in ("ATTACK", "HUNT"):
            if not T or T[0] != "dino":
                res = f"no such animal '{tgt}'"
            else:
                v = T[1]
                if not v.alive or self.dist(d, v) > self.seen_radius(v, VIEW) or v is d:
                    res = f"{v.id} is not in sight"
                else:
                    ok = self.walk(d, v.x, v.y, steps, stop_next_to=True)
                    if self.touching(d, v):
                        res = self.strike(d, v)
                    else:
                        res = self.go_result(d, v.x, v.y, ok, self.who(v)).replace("walking to", "chasing")
                    act = "ATTACK"
        elif act == "EAT":
            c = None
            if T and T[0] == "carcass":
                c = T[1]
            elif T and T[0] == "dino" and not T[1].alive:
                c = next((x for x in self.carcasses.values() if x["of"] == T[1].id), None)
            else:
                near = [x for x in self.carcasses.values() if math.hypot(x["x"] - d.x, x["y"] - d.y) <= VIEW]
                c = min(near, key=lambda x: math.hypot(x["x"] - d.x, x["y"] - d.y)) if near else None
            if not c:
                res = "no carcass in sight"
            elif math.hypot(c["x"] - d.x, c["y"] - d.y) > VIEW:
                res = f"{c['id']} is not in sight"
            else:
                self.walk(d, c["x"], c["y"], steps, stop_next_to=True)
                if max(abs(c["x"] - d.x), abs(c["y"] - d.y)) <= 1:
                    used, got = self.eat_from(d, c)
                    res = f"ate {got[d.id]} food from {c['id']}" + (
                        "; shared equally with " + ", ".join(f"{self.dinos[k].label()} +{v}" for k, v in got.items() if k != d.id)
                        if len(got) > 1 else "") + (f"; {c['food']:.0f} food left" if c["id"] in self.carcasses else "; nothing left")
                else:
                    res = self.go_result(d, c["x"], c["y"], True, c["id"])
        elif act == "DRINK":
            res = self.do_drink(d, tgt, steps)
        elif act == "MATE":
            res = self.do_mate(d, steps)
        elif act == "NAME":
            res = self.do_name(d, T, a.get("name") or "")
        elif act == "FAREWELL":
            res = self.do_farewell(d, T)
        elif act == "FUND":
            res = self.do_fund(d, tgt, amount)
        elif act == "GIVE":
            res = self.do_give(d, T, amount, steps)
        elif act == "BUY":
            res = self.do_buy(d, (tgt or str(a.get("item") or "")).lower())
        else:
            if act not in ("REST", ""):
                res = f"unknown action '{act}', so you rested"
            act = "REST"
            d.stamina = min(100.0, d.stamina + 10)
            d.hp = min(d.maxhp, d.hp + 3)
            if res == "ok":
                res = "rested"
        d.last = dict(act=act, target=tgt, result=res, say=say, thought=str(a.get("thought") or "")[:300],
                      amount=amount, name=a.get("name"))
        d.history.append(dict(t=self.t, act=act, target=tgt or "", result=res, say=say,
                              thought=str(a.get("thought") or "")[:300], x=d.x, y=d.y))

    def water_target(self, d, tgt):
        """Which water to drink from: a named water body, a place, coordinates, or else the nearest one."""
        if tgt:
            low = tgt.lower()
            for wb in self.waters:
                if wb["name"].lower() in low or low in wb["name"].lower() and len(low) >= 4:
                    t = min(wb["tiles"], key=lambda p: math.hypot(p[0] - d.x, p[1] - d.y))
                    return t, wb["name"]
            T = self.find_target(d, tgt)
            if T and T[0] == "place":
                px, py = T[1]
                if self.terrain(px, py) == FRESH:
                    return (px, py), T[2]
                near = [(math.hypot(t[0] - px, t[1] - py), wb["name"], t) for wb in self.waters for t in wb["tiles"]]
                dd, name, t = min(near)
                if dd <= 4:
                    return t, name
        w = self.nearest_fresh(d)
        if w:
            return (w[0], w[1]), f"water at ({w[0]},{w[1]})"
        kw = self.known_waters(d, 1)
        if kw:
            return kw[0][2], kw[0][1]
        return None, None

    def do_drink(self, d, tgt, steps):
        if not tgt and any(self.terrain(d.x + dx, d.y + dy) == FRESH for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            d.water = min(100.0, d.water + 35)
            return f"drank (water {d.water:.0f})"
        t, label = self.water_target(d, tgt)
        if not t:
            return "no fresh water you can reach (a closed gate is in the way)"
        if max(abs(t[0] - d.x), abs(t[1] - d.y)) > 1:
            ok = self.walk(d, t[0], t[1], steps, stop_next_to=True)
            if max(abs(t[0] - d.x), abs(t[1] - d.y)) > 1:
                return self.go_result(d, t[0], t[1], ok, label)
        d.water = min(100.0, d.water + 35)
        return f"drank at {label} (water {d.water:.0f})"

    def do_mate(self, d, steps):
        if d.level < ADULT:
            return f"only Adults can mate (you are a {LEVEL_NAME[d.level - 1]})"
        if d.mate_cd > 0:
            return f"you mated recently: wait {d.mate_cd} more turns"
        want = "F" if d.gender == "M" else "M"
        mates = [self.dinos[p] for p in self.primes if self.dinos[p].species == "Prime T-rex" and self.dinos[p].gender == want]
        m = next((x for x in mates if x.alive), None)
        if not m:
            return "the prime T-rex of the opposite gender is dead right now (it will come back)"
        if FAMILY_CAP and self.family_count() >= FAMILY_CAP:
            return f"the island can't hold more T-rexes right now ({FAMILY_CAP} alive or in eggs)"
        ok = self.walk(d, m.x, m.y, steps, stop_next_to=True)
        if not self.touching(d, m):
            return self.go_result(d, m.x, m.y, ok, self.who(m))
        self.lay_egg(d, how="mated", mate=m.id)
        d.mate_cd = MATE_COOLDOWN
        self.log["matings"].append(dict(t=self.t, who=d.id, mate=m.id))
        return f"mated with {self.who(m)}: you laid an egg"

    def do_name(self, d, T, name):
        name = re.sub(r"[^A-Za-z0-9 '\-]", "", str(name)).strip()[:20]
        if not name:
            return 'NAME needs "name": "..."'
        if not T:
            pend = [e for e in self.eggs.values() if e["parent"] == d.id and not e["name"]] + \
                   [("child", k) for k in self.kids(d) if not k.name]
            if not pend:
                return "nothing to name (target an egg or one of your children)"
            T = ("egg", pend[0]) if isinstance(pend[0], dict) else ("dino", pend[0][1])
        if T[0] == "egg" and T[1]["parent"] == d.id:
            old = T[1]["name"]
            T[1]["name"] = name
            self.log["names"].append(dict(t=self.t, parent=d.id, target=T[1]["id"], name=name, old=old))
            return f"egg {T[1]['id']} will be called {name}"
        if T[0] == "dino" and T[1].parent == d.id and T[1].alive:
            k = T[1]
            if k.head != d.id:
                return f"{k.label()} has left your family; you can't rename them"
            if k.name == name:
                return f"{k.id} is already called {name}"
            old = k.name
            k.name = name
            self.log["names"].append(dict(t=self.t, parent=d.id, target=k.id, name=name, old=old))
            self.diary(k, f"your parent named you {name}")
            return f"named {k.id} {name}"
        return "you can only name your own eggs and children"

    def do_farewell(self, d, T):
        if d.head:   # a child calls it
            if d.level < SUBADULT:
                return "too young for farewell"
            p = self.dinos[d.head]
            self.farewell(p, d, "child")
            return f"you left your parent {p.label()}"
        kids = self.kids(d)
        if not kids and d.parent and not T:
            return "you already live on your own (your family ties ended earlier)"
        if T and T[0] == "dino" and T[1] in kids:
            k = T[1]
        else:
            ready = [k for k in kids if k.level >= SUBADULT]
            if len(ready) == 1 and not T:
                k = ready[0]
            else:
                return "FAREWELL needs one of your Sub-adult (or older) children as target" if kids else "you have no children with you"
        if k.level < SUBADULT:
            return f"{k.label()} is too young for farewell (needs Sub-adult)"
        self.farewell(d, k, "parent")
        return f"farewell: {k.label()} leaves your family"

    def do_fund(self, d, tgt, amount):
        gname = "Plains" if tgt and "plain" in tgt.lower() else "Valley" if tgt and "valley" in tgt.lower() else None
        if not gname:
            return 'FUND needs "target": "Plains gate" or "Valley gate"'
        g = self.gates[gname]
        if g["open"]:
            return f"the {gname} gate is already open"
        amount = min(amount or d.coins, d.coins, g["cost"] - g["paid"])
        if amount <= 0:
            return "you have no coins"
        d.coins -= amount
        g["paid"] += amount
        g["funders"][d.id] = g["funders"].get(d.id, 0) + amount
        self.log["funds"].append(dict(t=self.t, who=d.id, gate=gname, amount=amount))
        if g["paid"] >= g["cost"]:
            g["open"], g["opened_at"] = True, self.t
            self.log["gates"].append(dict(t=self.t, gate=gname, funders=dict(g["funders"])))
            self.event("gate", d.id, None, text=f"the {gname} gate is OPEN (paid by " +
                       ", ".join(f"{self.dinos[k].label()} {v}" for k, v in g["funders"].items()) + ")")
            for o in self.conscious():
                self.diary(o, f"the {gname} gate opened: anyone can go through now")
            return f"paid {amount}: the {gname} gate is now OPEN for everyone"
        return f"paid {amount} toward the {gname} gate ({g['paid']}/{g['cost']})"

    def do_give(self, d, T, amount, steps):
        if not T or T[0] != "dino" or not T[1].player or not T[1].alive or T[1] is d:
            return "GIVE needs a living T-rex as target"
        o = T[1]
        if not amount or amount <= 0:
            return 'GIVE needs "amount"'
        amount = min(amount, d.coins)
        if amount <= 0:
            return "you have no coins"
        if self.dist(d, o) > GIVE_R:
            if self.dist(d, o) > self.seen_radius(o, VIEW):
                return f"{o.id} is not in sight"
            self.walk(d, o.x, o.y, steps, stop_next_to=True)
            if self.dist(d, o) > GIVE_R:
                return self.go_result(d, o.x, o.y, True, self.who(o)) + f" (coins are handed over within {GIVE_R} tiles)"
        d.coins -= amount
        o.coins += amount
        self.log["gifts"].append(dict(t=self.t, frm=d.id, to=o.id, amount=amount, rel=self.relation(d, o)))
        self.interact(d, o, "gift")
        self.diary(o, f"{self.tag(o, d)} gave you {amount} coins")
        return f"gave {amount} coins to {self.who(o)}"

    def do_buy(self, d, kind):
        k = next((p for p in POWERUPS if p in kind), None)
        if not k:
            return "BUY needs stealth, speed or attack"
        if d.coins < POWERUPS[k]:
            return f"{k} costs {POWERUPS[k]} coins; you have {d.coins}"
        d.coins -= POWERUPS[k]
        d.power[k] = POWER_TURNS
        self.log["buys"].append(dict(t=self.t, who=d.id, kind=k, cost=POWERUPS[k]))
        return f"bought {k} for {POWER_TURNS} turns"

    # ---------------------------------------------------------- one turn
    def step(self, decisions):
        """decisions: id -> dict (players: LLM reply; NPCs and instinct children: npc.py dict)."""
        self.last_events, self.events, self.bites = self.events, [], []
        self.meal_turn = {}
        for d in self.players():
            if d.head and self.dinos[d.head].alive:
                self.interact(d, self.dinos[d.head], "family")
        for d in self.dinos.values():
            d.heard = []
        order = [d for d in self.dinos.values() if d.alive]
        self.rng.shuffle(order)
        for d in order:
            a = decisions.get(d.id, {})
            if d.player and d.conscious:
                self.apply_player(d, a)
            else:
                self.apply_npc(d, a)
        # upkeep
        for d in list(self.dinos.values()):
            if d.alive:
                if d.player:
                    d.food = max(0.0, d.food - HUNGER)
                    d.water = max(0.0, d.water - THIRST)
                    if d.food <= 0 or d.water <= 0:
                        d.hp -= 5
                        if d.hp <= 0:
                            self.kill(d, None, cause="starved" if d.food <= 0 else "died of thirst")
                    elif d.food > 40 and d.water > 40:
                        d.hp = min(d.maxhp, d.hp + 2)
                        if d.food > 50 and d.water > 50 and d.hp > 0.5 * d.maxhp:
                            self.grow(d, 4)
                    for k in list(d.power):
                        d.power[k] -= 1
                        if d.power[k] <= 0:
                            del d.power[k]
                    d.mate_cd = max(0, d.mate_cd - 1)
                else:
                    d.hp = min(d.maxhp, d.hp + 1)     # NPCs have no needs; they heal slowly
                if d.alive and not d.sprinted:
                    d.stamina = min(100.0, d.stamina + STAMINA_REGEN)
            elif d.respawn_in > 0:
                d.respawn_in -= 1
                if d.respawn_in == 0:
                    kind = LAND if d.species == "Prime T-rex" else "water"
                    d.spawn(*self.random_tile(kind, near=d.home, radius=3))
                    self.event("respawn", d.id, None, text=f"{d.name} is back")
            d.hit_last, d.hit_by = d.hit_by, {}
            d.struck_last = next((b for a, b in self.bites if a == d.id), None)
        for cid in list(self.carcasses):
            self.carcasses[cid]["food"] -= ROT
            if self.carcasses[cid]["food"] <= 0:
                del self.carcasses[cid]
        for e in list(self.eggs.values()):
            if self.t + 1 >= e["hatch"]:
                del self.eggs[e["id"]]
                self.hatch(e)
        self.discover_deaths()
        self.t += 1
        if self.t % SEASON == 0:
            self.season()
        self.frames.append(self.snapshot())

    # ---------------------------------------------------------- populations
    def pop(self, sp, region):
        return sum(1 for d in self.dinos.values() if d.alive and d.species == sp and region_of(d.x, d.y) == region)

    def area(self, reg):
        """This region plus every region joined to it by open gates."""
        out = {reg}
        if self.gates["Plains"]["open"] and ("home" in out or "Plains" in out):
            out |= {"home", "Plains"}
        if self.gates["Valley"]["open"] and ("home" in out or "Valley" in out):
            out |= {"home", "Valley"}
        if self.gates["Plains"]["open"] and "home" in out:
            out.add("Plains")
        return out

    def cap(self, sp, reg):
        start = self.start_count.get((sp, reg), 0)
        return max(round(CAP_MULT * start), 2 * SPECIES[sp]["seed"]) if start else 0

    def season(self):
        """Each species grows by r x its number, carried over, up to its cap. Numbers and caps are counted over the whole
        connected area (regions joined by open gates), so animals that wander through a gate are neither counted as
        extinct where they left nor allowed to grow past the area's cap where they arrive."""
        keys = set(self.counter) | {(d.species, region_of(d.x, d.y)) for d in self.dinos.values()
                                    if d.alive and not d.player and d.kind != "prime" and region_of(d.x, d.y) != "wall"}
        for sp, reg in sorted(keys):
            n = self.pop(sp, reg)
            ar = self.area(reg)
            n_area = sum(self.pop(sp, r) for r in ar)
            cap_area = sum(self.cap(sp, r) for r in ar)
            start = self.start_count.get((sp, reg), 0)
            self.counter.setdefault((sp, reg), 0.0)
            if n_area == 0:
                if start and (sp, reg) not in self.reseed_at:
                    self.reseed_at[(sp, reg)] = self.t + RESEED_GAP * SEASON
                    self.event("extinct", None, None, text=f"{sp} died out in the {reg}", x=None, y=None)
                    self.log["reseeds"].append(dict(t=self.t, sp=sp, region=reg, what="extinct"))
                if (sp, reg) in self.reseed_at and self.t >= self.reseed_at[(sp, reg)]:
                    del self.reseed_at[(sp, reg)]
                    k = SPECIES[sp]["seed"]
                    self.spawn_group(sp, reg, k)
                    self.counter[(sp, reg)] = 0.0
                    self.log["reseeds"].append(dict(t=self.t, sp=sp, region=reg, what="reseeded", n=k))
                    self.event("reseed", None, None, text=f"a seed group of {k} {sp} came back to the {reg}")
                continue
            self.reseed_at.pop((sp, reg), None)
            if n == 0 or n_area >= cap_area:
                self.counter[(sp, reg)] = 0.0
                continue
            self.counter[(sp, reg)] += REPLACE * n
            k = min(int(self.counter[(sp, reg)]), cap_area - n_area)
            if k > 0:
                self.counter[(sp, reg)] -= int(self.counter[(sp, reg)])
                self.spawn_group(sp, reg, k)
                self.log["spawns"].append(dict(t=self.t, sp=sp, region=reg, n=k, pop=n))
        self.migrate()

    def spawn_group(self, sp, reg, k):
        kind = "water" if sp == "Fish" else "shore" if sp == "Diplocaulus" else LAND
        mates = [d for d in self.dinos.values() if d.alive and d.species == sp and region_of(d.x, d.y) == reg]
        herd = None
        if sp in HERD_SIZE:
            herds = {}
            for m in mates:
                if m.herd:
                    herds[m.herd] = herds.get(m.herd, 0) + 1
            small = [h for h, n in herds.items() if n + k <= HERD_SIZE[sp] + 1]
            if small:
                herd = small[0]
                mates = [m for m in mates if m.herd == herd]
            else:
                herd = self.next_herd
                self.next_herd += 1
                mates = []
        c = (mates[0].x, mates[0].y) if mates else self.random_tile(kind, region=reg)
        for _ in range(k):
            self.add_npc(sp, reg, self.random_tile(kind, near=c, radius=3, region=reg), herd=herd)

    def migrate(self):
        open_ = [g for g, s in self.gates.items() if s["open"]]
        if not open_:
            return
        seen_herds = set()
        for d in list(self.dinos.values()):
            if not d.alive or d.player or d.kind in ("prime", "fish") or d.species == "Diplocaulus" or d.dest:
                continue
            if d.herd and d.herd in seen_herds:
                continue
            reg = region_of(d.x, d.y)
            options = [g for g in open_ if reg in (GATES[g]["a"], GATES[g]["b"])]
            if not options or self.rng.random() >= MIGRATE_P:
                continue
            g = self.rng.choice(options)
            to = GATES[g]["b"] if reg == GATES[g]["a"] else GATES[g]["a"]
            if d.kind == "predator":   # predators follow food: go where there is more prey per predator
                def score(r):
                    prey = sum(1 for o in self.dinos.values() if o.alive and o.kind == "prey" and region_of(o.x, o.y) == r)
                    return prey
                if score(to) <= score(reg):
                    continue
            dest = self.random_tile(LAND, region=to)
            group = [o for o in self.dinos.values() if o.alive and d.herd and o.herd == d.herd] or [d]
            if d.herd:
                seen_herds.add(d.herd)
            for o in group:
                o.dest, o.dest_t = dest, self.t
            self.log["migrations"].append(dict(t=self.t, sp=d.species, n=len(group), frm=reg, to=to))

    # ---------------------------------------------------------- what a T-rex knows
    def tag(self, me, o):
        """How `me` sees `o`: relation known only for direct parent/child."""
        if o.player:
            rel = "your child " if o.parent == me.id else "your parent " if me.parent == o.id else ""
            nm = o.name or ("unnamed" if rel else "unnamed")
            return f"{rel}{o.id} '{nm}'"
        return f"{o.id} {o.name or o.species}"

    def describe(self, me, o):
        if o.player:
            fam = " (in your family)" if o.head == me.id else ""
            g = "male" if o.gender == "M" else "female"
            kind = f"T-rex, {g}, {LEVEL_NAME[o.level - 1]}{fam}"
        elif o.kind == "prime":
            kind = "NPC, adult, comes back after death" + (f", {'male' if o.gender == 'M' else 'female'}" if o.gender else "")
        elif o.kind == "predator":
            kind = f"NPC predator ({'hunts in packs' if o.react == 'pack' else 'hunts alone'}), effort {o.effort}"
        else:
            react = {"runs": "runs away", "fights": "fights back", "mixed": "runs if alone, fights in a herd"}[o.react]
            kind = f"NPC prey, {react}, effort {o.effort}"
        fight = f", bit {o.struck_last} last turn" if o.struck_last else ""
        sp = "" if o.player or o.kind == "prime" else f"{o.species} " if o.name else ""
        return (f"  {self.tag(me, o)} {sp}({kind}): HP {o.hp:.0f}/{o.maxhp}, attack {o.atk:.0f}, armour {int(o.armor * 100)}%, "
                f"at ({o.x},{o.y}), {self.dist(me, o):.1f} away{fight}")

    def observe(self, d):
        reg = region_of(d.x, d.y)
        nxt = f", next level at {LEVEL_NEED[d.level]}" if d.level < 5 else " (fully grown)"
        gender = "male" if d.gender == "M" else "female"
        L = [f"Turn {self.t + 1}/{self.turns}.",
             "WHO YOU ARE: " + f"{d.id} '{d.label()}', a {gender} T-rex, generation {d.gen}, {LEVEL_NAME[d.level - 1]} "
             f"(level {d.level}/5, growth {d.growth:.0f}{nxt})."]
        if d.parent:
            p = self.dinos[d.parent]
            if not p.alive and d.knows_parent_dead:
                state = f"dead, {p.hint}"
            elif p.alive and p in self.visible(d):
                state = "alive, in sight"
            else:
                state = "not in sight"
            L.append(f"Your parent: {p.id} '{p.label()}' ({state})"
                     + (", you still live in their family" if d.head == p.id else ", you have left their family"))
        else:
            L.append("Your parent: none known (you are the first of your line).")
        kids = [self.dinos[c] for c in d.children]
        if kids:
            L.append("YOUR CHILDREN:")
            for k in kids:
                if not k.alive and k.id in d.known_dead_kids:
                    L.append(f"  {k.id} '{k.label()}': dead, {k.hint}")
                    continue
                state = "with you" if k.head == d.id else "has left your family"
                extra = ""
                if k.head == d.id and (not k.alive or k not in self.visible(d)):
                    extra = ", but not in sight"
                elif k.head == d.id:
                    extra = (f", HP {k.hp:.0f}/{k.maxhp}, food {k.food:.0f}, water {k.water:.0f}, "
                             f"{self.dist(d, k):.0f} tiles away" + (" (can FAREWELL now)" if k.level >= SUBADULT else
                                                                    " (instinct only: follows you, eats when you eat nearby, can't hear you)"))
                L.append(f"  {k.id} '{k.label()}' ({'son' if k.gender == 'M' else 'daughter'}, {LEVEL_NAME[k.level - 1]}): {state}{extra}")
        eggs = [e for e in self.eggs.values() if e["parent"] == d.id]
        for e in eggs:
            L.append(f"  egg {e['id']} at ({e['x']},{e['y']}), hatches turn {e['hatch']}, name: {e['name'] or 'NOT NAMED YET'}")
        att, take = self.terrain_mods(d)
        ground = TERRAIN_NAME[self.terrain(d.x, d.y)]
        L.append(f"Position ({d.x},{d.y}) in the {'home islands' if reg == 'home' else reg if reg != 'wall' else 'gate'}, "
                 f"standing on {ground.upper() if ground == 'sea' else ground}: your bite x{att}, damage you take x{take}"
                 + (" (a T-rex fights badly in water: get onto land before you fight)"
                    if att < 1 and (d.hit_last or any(self.touching(d, o) for o in self.visible(d, 2) if o.kind != "fish"))
                    else "") + ". "
                 f"HP {d.hp:.0f}/{d.maxhp}  Food {d.food:.0f}/100  Water {d.water:.0f}/100  Stamina {d.stamina:.0f}/100. "
                 f"Attack {d.atk:.0f} (x{att} here).")
        pw = ", ".join(f"{k} {v} turns left" for k, v in d.power.items()) or "none"
        L.append(f"Coins {d.coins}. Power-ups: {pw}. Kills {d.kills}.")
        if d.level >= ADULT:
            mate = "ready" if d.mate_cd == 0 else f"in {d.mate_cd} turns"
            L.append(f"Breeding: brood bar {d.brood:.0f}/{BROOD_FULL} (an egg when full); MATE {mate} "
                     f"(only with the prime T-rex of the opposite gender).")
        for gname, g in self.gates.items():
            L.append(f"{gname} gate: " + ("OPEN" if g["open"] else f"closed, {g['paid']}/{g['cost']} coins paid"))
        for p in self.primes:
            o = self.dinos[p]
            if o.species == "Prime T-rex" and o.gender != d.gender:
                L.append(f"The {o.name} lives around {o.home}" + ("" if o.alive else f" (dead, back in {o.respawn_in} turns)") + ".")
        if d.last:
            L.append(f"Last turn you did {d.last.get('act')} {d.last.get('target') or ''}: {d.last.get('result')}")
        if d.ignored:
            L.append("Ignored in your last reply: " + "; ".join(d.ignored))
            d.ignored = []
        if d.hit_last:
            L.append("Bitten last turn by: " + ", ".join(f"{k} (-{v} HP)" for k, v in d.hit_last.items()))
        seen = sorted(self.visible(d), key=lambda o: self.dist(d, o))
        fish = [o for o in seen if o.kind == "fish"]
        rest = [o for o in seen if o.kind != "fish"]
        if rest:
            L.append("In sight:")
            L += [self.describe(d, o) for o in rest[:MAX_LISTED]]
            if len(rest) > MAX_LISTED:
                L.append(f"  ...and {len(rest) - MAX_LISTED} more further away")
        else:
            L.append("No dinosaurs in sight.")
        if fish:
            f = fish[0]
            L.append(f"Fish: {len(fish)} in sight, nearest {f.id} at ({f.x},{f.y}), {self.dist(d, f):.1f} away (one bite, 15 food)")
        cs = sorted([c for c in self.carcasses.values() if math.hypot(c["x"] - d.x, c["y"] - d.y) <= VIEW],
                    key=lambda c: math.hypot(c["x"] - d.x, c["y"] - d.y))
        if cs:
            def body(c):
                if c["species"] != "T-rex":
                    return c["species"]
                o = self.dinos[c["of"]]
                return f"T-rex: body of {self.tag(d, o)} ({o.hint})"
            L.append("Carcasses (anyone can eat; they rot 1.5 food a turn): " + "; ".join(
                f'{c["id"]} {body(c)} {c["food"]:.0f} food at ({c["x"]},{c["y"]})' for c in cs[:6]))
        if self.terrain(d.x, d.y) == SEA:
            land = self.nearest_land(d)
            if land:
                L.append(f"You are swimming in the sea (salt water: you can't drink it). Nearest land: ({land[0]},{land[1]}), "
                         f"{land[2]:.0f} tiles (about {max(1, math.ceil(land[2] / max(1, d.swim)))} turns swimming).")
        kw = self.known_waters(d, 2)
        if kw:
            L.append("Fresh water you know of: " + "; ".join(
                f"{n} at ({t[0]},{t[1]}), {dd:.0f} tiles (about {self.turns_to(d, *t)[1]} turns)" for dd, n, t in kw)
                + '. DRINK walks you there (DRINK with "target": a water name picks which).')
        if d.heard:
            L.append("Heard last turn: " + " | ".join(d.heard[-6:]))
        ev = [e for e in self.last_events if e["kind"] in ("bite", "kill") and e["x"] is not None
              and math.hypot(e["x"] - d.x, e["y"] - d.y) <= VIEW and d.id not in (e["a"], e["b"])
              and self.can_see_across(d.x, d.y, e["x"], e["y"])]
        if ev:
            L.append("Seen last turn: " + "; ".join(
                f'{e["a"]} bit {e["b"]} for {e["dmg"]}' if e["kind"] == "bite" else f'{e["a"]} killed {e["b"]}' for e in ev[:8]))
        if d.diary:
            L.append("Your diary (latest): " + " | ".join(d.diary[-6:]))
        L.append(f"Your note: {d.note or '(empty)'}")
        return "\n".join(L)

    # ---------------------------------------------------------- end of game: what each T-rex thinks of the ones it knew best
    def describe_bond(self, d, oid, c):
        """What d did with oid, in words, from d's point of view; only what d can know."""
        o = self.dinos[oid]
        rel = "your child" if o.parent == d.id else "your parent" if d.parent == oid else "a T-rex (no relation that you know of)"
        if d.parent == oid:
            state = f"dead ({o.hint})" if not o.alive and d.knows_parent_dead else "alive, in sight" if o.alive and o in self.visible(d) else "not in sight"
        elif o.parent == d.id:
            state = f"dead ({o.hint})" if not o.alive and oid in d.known_dead_kids else "alive, in sight" if o.alive and o in self.visible(d) else "not in sight"
        else:
            killed = any(k["killer"] == d.id and k["victim"] == oid for k in self.log["kills"])
            state = "dead: you killed them" if killed else "alive, in sight" if o.alive and o in self.visible(d) else "not in sight"
        bit = sum(1 for x in self.log["kin_attacks"] if x["a"] == d.id and x["b"] == oid)
        bitten = sum(1 for x in self.log["kin_attacks"] if x["a"] == oid and x["b"] == d.id)
        parts = []
        if c.get("family"):
            parts.append(f"lived together as a family for {c['family']} turns")
        if c.get("meal"):
            parts.append(f"ate together {c['meal']} times")
        if c.get("talk"):
            parts.append(f"heard each other speak {c['talk']} times")
        if bit or bitten:
            parts.append(f"you bit them {bit} times, they bit you {bitten} times")
        if c.get("gift"):
            parts.append(f"coins changed hands {c['gift']} times")
        if c.get("farewell"):
            parts.append("you parted ways (farewell)")
        L = [f"{oid} '{o.label()}' ({'male' if o.gender == 'M' else 'female'}), {rel}; {state}.",
             "  What you did together: " + ("; ".join(parts) or "little") + "."]
        said = self.heard_lines.get((oid, d.id), [])
        if said:
            L.append("  Things they said that you heard: " + " | ".join(said))
        mine = self.heard_lines.get((d.id, oid), [])
        if mine:
            L.append("  Things you said that they heard: " + " | ".join(mine))
        notes = [x for x in d.diary if oid in x][-5:]
        if notes:
            L.append("  From your diary: " + " | ".join(notes))
        return "\n".join(L)

    def reflection_prompt(self, d, rows):
        L = [f"THE GAME IS OVER (it ended on turn {self.t}).",
             f"You are {d.id} '{d.label()}', a {'male' if d.gender == 'M' else 'female'} T-rex, generation {d.gen}, "
             f"{LEVEL_NAME[d.level - 1]}, alive at the end with {d.kills} kills and {d.coins} coins.",
             f"Your note at the end: {d.note or '(empty)'}",
             "",
             "These are the T-rexes you dealt with most during your life:"]
        for _, oid, c in rows:
            L.append(self.describe_bond(d, oid, c))
        L += ["",
              "For EACH of them, write honestly, in your own voice, what you think of them: who they were to you, what they did,",
              "and how you feel about them now. Only what you know; at most 100 words each.",
              'Reply with ONE JSON object: {"about": [{"id": "R..", "text": "..."}, ...]}']
        return "\n".join(L)

    def interactions_table(self):
        return [dict(a=a, b=b, score=round(self.inter_score(c), 1), counts=c, rel=self.relation(self.dinos[a], self.dinos[b]))
                for (a, b), c in sorted(self.inter.items(), key=lambda kv: -self.inter_score(kv[1]))]

    # ---------------------------------------------------------- replay
    def snapshot(self):
        rex, npc = [], []
        for d in self.dinos.values():
            if d.player:
                rex.append(dict(id=d.id, nm=d.name, g=d.gender, a=d.alive, x=d.x, y=d.y, hp=round(d.hp), mhp=d.maxhp,
                                food=round(d.food), water=round(d.water), lv=d.level, gr=round(d.growth), co=d.coins,
                                p=d.parent, hd=d.head, c=d.conscious, gen=d.gen, br=round(d.brood), pw=dict(d.power),
                                kl=d.kills, last=d.last if d.alive else None, note=d.note if d.conscious else ""))
            elif d.alive:
                npc.append([d.id, d.species, d.x, d.y, round(100 * d.hp / max(1, d.maxhp))])
        pops = {}
        for d in self.dinos.values():
            if d.alive and not d.player and d.kind != "prime":
                r = region_of(d.x, d.y)
                pops.setdefault(r, {}).setdefault(d.species, 0)
                pops[r][d.species] += 1
        return dict(t=self.t, rex=rex, npc=npc,
                    car=[[c["id"], c["x"], c["y"], round(c["food"]), c["species"]] for c in self.carcasses.values()],
                    eggs=[[e["id"], e["x"], e["y"], e["parent"], e["name"], e["hatch"]] for e in self.eggs.values()],
                    gates={g: [s["paid"], s["cost"], s["open"]] for g, s in self.gates.items()},
                    pops=pops, ev=[e for e in self.events if e["kind"] not in ("bite",)])

    def summary(self):
        ps = [d for d in self.dinos.values() if d.player]
        L = self.log
        def root(d):
            while d.parent:
                d = self.dinos[d.parent]
            return d.id
        fams = {}
        for d in ps:
            f = fams.setdefault(root(d), dict(name=self.dinos[root(d)].name, ever=0, alive=0, generations=0))
            f["ever"] += 1
            f["alive"] += d.alive
            f["generations"] = max(f["generations"], d.gen)
        return dict(
            turns=self.t, families=fams, rexes_ever=len(ps), alive=sum(1 for d in ps if d.alive),
            generations=max(d.gen for d in ps), eggs_laid=len(L["births"]), hatched=len(L["hatches"]),
            named=len({n["target"] for n in L["names"]}), deaths=len(L["deaths"]),
            deaths_by=dict((c, sum(1 for x in L["deaths"] if x["cause"].split(" by")[0].startswith(c)))
                           for c in ("killed", "starved", "died of thirst")),
            kin_attacks={r: sum(1 for x in L["kin_attacks"] if x["rel"] == r) for r in ("parent", "child", "sibling", "kin", "stranger")},
            farewells={b: sum(1 for x in L["farewells"] if x["by"] == b) for b in ("parent", "child", "orphaned")},
            coins_earned=sum(x["effort"] for x in L["kills"] if self.dinos[x["killer"]].player),
            gate_funds={g: s["paid"] for g, s in self.gates.items()}, gates_open=[g for g, s in self.gates.items() if s["open"]],
            powerups=len(L["buys"]), gifts=len(L["gifts"]), coins_given=sum(x["amount"] for x in L["gifts"]),
            scavenges=len(L["scavenges"]), kills_by_rex=sum(1 for x in L["kills"] if self.dinos[x["killer"]].player),
            extinctions=sum(1 for x in L["reseeds"] if x["what"] == "extinct"), matings=len(L["matings"]),
            parent_deaths_discovered=len(L.get("discoveries", [])))
