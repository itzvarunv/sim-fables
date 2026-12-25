"""Scripted animals (no LLM): deer and boar to hunt, wolf packs and a bear that hunt you.
Same ideas as Dino Isles' npc.py (flee along the summed 'away' direction, packs, territory), rewritten for the forest."""
import math

KINDS = {   # hp, attack, meat, speed, respawn ticks (None = never)
    "Deer": (20, 0, 6, 5, 12),
    "Boar": (45, 12, 3, 4, 18),
    "Wolf": (40, 12, 3, 6, None),
    "Bear": (200, 30, 15, 5, None),
}
DENS = {"A": (12, 21), "B": (37, 4)}    # wolf packs: Wolf Hollow and the northern woods
BEAR_HOME = (48, 8)


class Animal:
    def __init__(self, kind, n, pos, pack=None):
        hp, atk, meat, speed, resp = KINDS[kind]
        self.kind, self.id, self.pos = kind, f"{kind} {n}", pos
        self.hp = self.max_hp = hp
        self.attack, self.meat, self.speed, self.respawn = atk, meat, speed, resp
        self.pack, self.alive, self.dead_at = pack, True, None
        self.hit_by = {}      # agent id -> tick last hit
        self.act = ""

    def state(self):
        return dict(id=self.id, kind=self.kind, x=self.pos[0], y=self.pos[1], hp=self.hp, alive=self.alive, act=self.act)


def spawn_all(g):
    r = g.rng
    out = []

    def spot(far_from=(8, 6)):
        while True:
            p = (r.randrange(2, 58), r.randrange(2, 25))
            if g.f.passable(p) and g.f.dist(p, far_from) > 8 and g.f.kind(p) != "thicket":
                return p
    for i in range(12):
        out.append(Animal("Deer", i + 1, spot()))
    for i in range(6):
        out.append(Animal("Boar", i + 1, spot()))
    n = 1
    for pack, den in DENS.items():
        for _ in range(3):
            out.append(Animal("Wolf", n, g.f.nearest_passable((den[0] + r.randint(-1, 1), den[1] + r.randint(-1, 1))), pack))
            n += 1
    out.append(Animal("Bear", 1, BEAR_HOME))
    return out


def away(g, a, threats, dist):
    vx = vy = 0.0
    for t in threats:
        d = max(0.5, g.f.dist(a.pos, t))
        vx += (a.pos[0] - t[0]) / d / d
        vy += (a.pos[1] - t[1]) / d / d
    n = math.hypot(vx, vy) or 1.0
    for ang in (0, 0.7, -0.7, 1.4, -1.4, 2.2, -2.2):
        c, s = math.cos(ang), math.sin(ang)
        ux, uy = (vx * c - vy * s) / n, (vx * s + vy * c) / n
        q = g.f.nearest_passable((a.pos[0] + ux * dist, a.pos[1] + uy * dist))
        if g.f.dist(q, a.pos) >= dist * 0.5 and not g.f.inside_village(q):
            return q
    return a.pos


def move(g, a, goal, budget=None):
    if g.f.inside_village(goal) and not g.f.inside_village(a.pos):
        return   # animals never go through the gate
    pos, _, _ = g.f.walk(a.pos, goal, budget or a.speed)
    if not g.f.inside_village(pos):
        a.pos = pos


def hit(g, a, victim):
    """An animal attacks an agent next to it."""
    if g.rng.random() < 0.7:
        dmg = round(a.attack * (1 - victim.armor) * g.rng.uniform(0.8, 1.2))
        victim.hp -= dmg
        victim.last_hit_by = a.id
        g.event(f"{a.id} mauled {victim.name} (-{dmg} HP)", [victim.pos, a.pos], kind="animal")
        victim.diary_add(g, f"{a.id} attacked you (-{dmg} HP)")
        g.hear_noise(a.pos, f"snarling and a scream ({a.kind} attacking someone)", 10)
    else:
        victim.diary_add(g, f"{a.id} lunged at you and missed")
    a.act = f"attacks {victim.name}"


def near_fire(g, p, r=4):
    return any(g.f.dist(p, fp) <= r for fp, _ in g.fires)


def step(g):
    agents = [x for x in g.agents if x.alive]
    for a in g.animals:
        if not a.alive:
            if a.respawn and g.t - a.dead_at >= a.respawn:
                far = [p for p in [(g.rng.randrange(2, 58), g.rng.randrange(2, 25)) for _ in range(30)]
                       if g.f.passable(p) and all(g.f.dist(p, x.pos) > 10 for x in agents)]
                if far:
                    a.alive, a.hp, a.pos, a.hit_by = True, a.max_hp, far[0], {}
            continue
        a.act = ""
        near = [x for x in agents if g.f.dist(x.pos, a.pos) <= 12 and not g.f.inside_village(x.pos)]
        recent = {k: v for k, v in a.hit_by.items() if g.t - v <= 1}
        attackers = [x for x in near if x.id in recent]
        if a.kind == "Deer":
            th = [x.pos for x in near if g.f.dist(x.pos, a.pos) <= (2 if x.hidden else 5)]
            if th:
                move(g, a, away(g, a, th, a.speed))
                a.act = "flees"
            elif g.rng.random() < 0.3:
                move(g, a, g.f.nearest_passable((a.pos[0] + g.rng.randint(-2, 2), a.pos[1] + g.rng.randint(-2, 2))))
        elif a.kind == "Boar":
            adj = [x for x in attackers if g.f.dist(x.pos, a.pos) <= 1.5]
            if adj:
                hit(g, a, adj[0])
            else:
                th = [x.pos for x in near if g.f.dist(x.pos, a.pos) <= (2 if x.hidden else 3)]
                if th:
                    move(g, a, away(g, a, th, a.speed))
                    a.act = "flees"
                elif g.rng.random() < 0.3:
                    move(g, a, g.f.nearest_passable((a.pos[0] + g.rng.randint(-2, 2), a.pos[1] + g.rng.randint(-2, 2))))
        elif a.kind == "Bear":
            if a.hp < 60:
                move(g, a, BEAR_HOME)
                a.act = "retreats"
                continue
            intr = [x for x in near if g.f.dist(x.pos, BEAR_HOME) <= 6 and g.f.can_see(a.pos, x.pos, g.night, x.hidden)]
            intr += [x for x in attackers if x not in intr]
            intr = [x for x in intr if g.f.dist(x.pos, BEAR_HOME) <= 8 and not near_fire(g, x.pos, 2)]
            if intr:
                v = min(intr, key=lambda x: g.f.dist(x.pos, a.pos))
                if g.f.dist(v.pos, a.pos) <= 1.5:
                    hit(g, a, v)
                else:
                    move(g, a, v.pos)
                    a.act = f"charges {v.name}"
                    if g.f.dist(v.pos, a.pos) <= 1.5:
                        hit(g, a, v)
                if a.act.startswith(("charges", "attacks")):
                    g.hear_noise(a.pos, "a bear roaring", 15)
            elif g.f.dist(a.pos, BEAR_HOME) > 2:
                move(g, a, BEAR_HOME)
    # wolf packs move together
    for pack, den in DENS.items():
        wolves = [w for w in g.animals if w.kind == "Wolf" and w.pack == pack and w.alive]
        if not wolves:
            continue
        lead = wolves[0]
        hunting = g.tod >= 4 or len(wolves) < 2 and g.rng.random() < 0.2
        def guarded(x):
            company = sum(1 for y in agents if y is not x and g.f.dist(y.pos, x.pos) <= 3)
            return company >= 2 or near_fire(g, x.pos) or g.f.inside_village(x.pos)
        attackers = [x for x in agents if any(g.t - w.hit_by.get(x.id, -9) <= 1 for w in wolves)]
        prey = []
        if hunting:
            prey = [x for x in agents if g.f.dist(x.pos, lead.pos) <= 12 and not guarded(x)]
        targets = attackers or prey
        if targets:
            v = min(targets, key=lambda x: g.f.dist(x.pos, lead.pos))
            for w in wolves:
                if g.f.dist(w.pos, v.pos) > 1.5:
                    move(g, w, v.pos)
                    w.act = f"hunts {v.name}"
                if g.f.dist(w.pos, v.pos) <= 1.5 and v.alive:
                    hit(g, w, v)
            g.hear_noise(lead.pos, "wolves howling", 15)
        else:
            for w in wolves:
                if g.f.dist(w.pos, den) > 3:
                    move(g, w, den)
                elif g.rng.random() < 0.3:
                    move(g, w, g.f.nearest_passable((w.pos[0] + g.rng.randint(-2, 2), w.pos[1] + g.rng.randint(-2, 2))))
