"""Scripted brains (no LLM, no needs): prey that runs or fights, predators, primes, fish, amphibians,
and the instinct of T-rex children before they reach Sub-adult."""
import math

from world import LAND, SEA, FRESH, VIEW, SUBADULT, region_of

PREY_HUNT = 0.1   # chance per turn that an NPC predator goes after easy, close prey (they don't eat; this only makes bodies)


def away_point(w, d, threats, dist=6):
    vx = vy = 0.0
    for t in threats:
        dd = max(0.5, w.dist(d, t))
        vx += (d.x - t.x) / dd / dd
        vy += (d.y - t.y) / dd / dd
    n = math.hypot(vx, vy) or 1.0
    for ang in (0, 0.8, -0.8, 1.6, -1.6, 2.4, -2.4):
        c, s = math.cos(ang), math.sin(ang)
        ux, uy = (vx * c - vy * s) / n, (vx * s + vy * c) / n
        px, py = round(d.x + ux * 2), round(d.y + uy * 2)
        if w.passable(d, px, py):
            return [round(d.x + ux * dist), round(d.y + uy * dist)]
    return [d.x, d.y]


def carnivores(w, d, extra=0):
    """Meat-eaters this NPC notices: within 5 + their size (stealthed T-rexes only within 3)."""
    out = []
    for o in w.visible(d, radius=VIEW + 3):
        if not (o.player or o.kind in ("predator", "prime")):
            continue
        if o.player and o.head and not o.conscious and o.level <= 2:
            continue      # small instinct children don't scare anything
        dd = w.dist(d, o)
        closing = o.last.get("target") == d.id or (o.last.get("act") in ("ATTACK", "GO") and dd < 4)
        eff = dd / 2 if closing else dd
        if eff <= 5 + o.size + extra:
            out.append(o)
    return out


def wander(w, d, r=3):
    if d.dest:
        if w.dist2(d, *d.dest) <= 2 or w.t - getattr(d, "dest_t", w.t) > 40 or \
                region_of(*d.dest) == region_of(d.x, d.y) and w.rng.random() < 0.05:
            d.dest = None
        else:
            return dict(act="MOVE", goto=list(d.dest), why="migrating")
    if d.herd is not None:
        mates = [o for o in w.dinos.values() if o.alive and o.herd == d.herd and o is not d and w.dist(d, o) < 15]
        if mates:
            cx = sum(o.x for o in mates) / len(mates)
            cy = sum(o.y for o in mates) / len(mates)
            if math.hypot(cx - d.x, cy - d.y) > 2.5:
                return dict(act="MOVE", goto=[round(cx), round(cy)], why="herd")
    if w.rng.random() < 0.4:
        return dict(act="REST")
    return dict(act="MOVE", goto=[d.x + w.rng.randint(-r, r), d.y + w.rng.randint(-r, r)], why="wander")


def hit_back(w, d):
    """Fighters hit back: usually the one who bit hardest, sometimes whoever is next to them (often a child)."""
    biters = [w.dinos[i] for i in d.hit_last if w.dinos[i].alive]
    if not biters:
        return None
    adj = [o for o in w.visible(d, 2) if o.player and w.touching(d, o)]
    if adj and w.rng.random() < 0.3:
        return dict(act="ATTACK", target=w.rng.choice(adj).id, why="lashes out")
    v = max(biters, key=lambda o: d.hit_last[o.id])
    return dict(act="ATTACK", target=v.id, why="hits back")


def prey_decide(w, d):
    react = d.react
    if react == "mixed":
        herd = [o for o in w.visible(d, 5) if o.species == d.species]
        react = "fights" if herd else "runs"
    if react == "fights":
        hb = hit_back(w, d)
        if hb:
            return hb
        threats = [o for o in carnivores(w, d) if w.touching(d, o) and o.last.get("target") == d.id]
        if threats and w.rng.random() < 0.5:
            return dict(act="ATTACK", target=threats[0].id, why="stands its ground")
        return wander(w, d, 2)
    # runners
    threats = carnivores(w, d)
    if d.herd is not None and threats:
        for o in w.visible(d, 6):
            if o.herd == d.herd:
                o.alarm = w.t
    if not threats and getattr(d, "alarm", -9) >= w.t - 1:
        threats = carnivores(w, d, extra=4)
    if threats:
        goal = away_point(w, d, threats)
        if goal == [d.x, d.y] and w.dist(d, threats[0]) <= 1.5:
            return dict(act="ATTACK", target=threats[0].id, why="cornered")
        return dict(act="MOVE", goto=goal, sprint=True, why="flees")
    return wander(w, d)


def fish_decide(w, d):
    threats = [o for o in w.visible(d, 3) if o.player or o.kind in ("predator", "prime")]
    if threats:
        return dict(act="MOVE", goto=away_point(w, d, threats, 4), sprint=True)
    return dict(act="MOVE", goto=[d.x + w.rng.randint(-2, 2), d.y + w.rng.randint(-2, 2)])


def amphibian_decide(w, d):
    threats = [o for o in w.visible(d, 4) if o.player or o.kind in ("predator", "prime")]
    if threats:
        if w.terrain(d.x, d.y) == LAND:
            wt = w.nearest_water(d, radius=4)
            if wt:
                return dict(act="MOVE", goto=[wt[0], wt[1]], sprint=True)
        return dict(act="MOVE", goto=away_point(w, d, threats, 4), sprint=True)
    if w.terrain(d.x, d.y) != LAND:
        for _ in range(10):
            x, y = d.x + w.rng.randint(-3, 3), d.y + w.rng.randint(-3, 3)
            if w.shore(x, y):
                return dict(act="MOVE", goto=[x, y])
    return dict(act="MOVE", goto=[d.x + w.rng.randint(-1, 1), d.y + w.rng.randint(-1, 1)])


# ---------------------------------------------------------------- predators
def guarded(w, v, by_level=4, r=3):
    """A T-rex is guarded if a big T-rex (player or prime) is near it."""
    return any(o.alive and o is not v and (o.player and o.level >= by_level or o.species == "Prime T-rex")
               and w.dist(o, v) <= r for o in w.dinos.values() if o.player or o.kind == "prime")


def pack_targets(w):
    """Each raptor pack agrees on one target per turn."""
    out = {}
    packs = {}
    for d in w.dinos.values():
        if d.alive and d.species == "Velociraptor":
            packs.setdefault(d.herd or d.id, []).append(d)
    for hid, members in packs.items():
        lead = members[0]
        if lead.hp < 0.3 * lead.maxhp:
            continue
        near = [o for o in w.visible(lead, VIEW) if o.alive]
        pack_power = sum(w.power_of(m) for m in members if w.dist(m, lead) <= 6)
        rex, prey = [], []
        for o in near:
            if o.player and (o.level <= 2 or o.hp < 0.4 * o.maxhp) and not guarded(w, o) \
                    and w.power_of(o) < 0.7 * pack_power:
                rex.append((w.dist(lead, o), o))                # they go for young or wounded T-rexes
            elif o.kind == "prey" and o.species in ("Compy", "Gallimimus") and w.dist(lead, o) <= 4:
                prey.append((w.dist(lead, o), o))               # prey only when it's easy and close
        if rex and w.rng.random() < 0.6:
            out[hid] = min(rex, key=lambda c: c[0])[1].id
        elif prey and w.rng.random() < PREY_HUNT:
            out[hid] = min(prey, key=lambda c: c[0])[1].id
    return out


def raptor_decide(w, d, targets):
    # scatter when a big T-rex bites back
    big = [w.dinos[i] for i in d.hit_last if w.dinos[i].alive and (w.dinos[i].player and w.dinos[i].level >= SUBADULT
                                                                  or w.dinos[i].kind == "prime")]
    if big or d.hp < 0.3 * d.maxhp:
        return dict(act="MOVE", goto=away_point(w, d, big or carnivores(w, d) or [d], 7), sprint=True, why="scatters")
    t = targets.get(d.herd or d.id)
    if t and w.dinos[t].alive:
        return dict(act="ATTACK", target=t, sprint=w.dist(d, w.dinos[t]) > 2, why="pack hunt")
    big_rex = [o for o in w.visible(d, 5) if (o.player and o.level >= 4) or o.kind == "prime"]
    if big_rex:
        return dict(act="MOVE", goto=away_point(w, d, big_rex, 5), why="keeps away")
    return wander(w, d, 4)


def carno_decide(w, d):
    if d.hp < 0.3 * d.maxhp:
        th = [w.dinos[i] for i in d.hit_last] or carnivores(w, d)
        if th:
            return dict(act="MOVE", goto=away_point(w, d, th, 7), sprint=True, why="retreats")
    hb = [w.dinos[i] for i in d.hit_last if w.dinos[i].alive]
    if hb:
        return dict(act="ATTACK", target=max(hb, key=lambda o: d.hit_last[o.id]).id, why="hits back")
    near = w.visible(d, VIEW)
    rex = [o for o in near if o.player and o.level <= SUBADULT and not guarded(w, o, 4, 4)
           and sum(1 for x in near if x.player and w.dist(x, o) <= 3) < 3]
    if rex and w.rng.random() < 0.7:
        v = min(rex, key=lambda o: w.dist(d, o))
        return dict(act="ATTACK", target=v.id, sprint=True, why="hunts a lone young T-rex")
    big = [o for o in near if (o.player and o.level >= 4) or o.kind == "prime"]
    if big and min(w.dist(d, o) for o in big) < 5:
        return dict(act="MOVE", goto=away_point(w, d, big, 5), why="avoids")
    prey = [o for o in near if o.kind == "prey" and o.base["effort"] <= 6 and w.dist(d, o) <= 4]
    if prey and w.rng.random() < PREY_HUNT:
        return dict(act="ATTACK", target=min(prey, key=lambda o: w.dist(d, o)).id, why="hunts")
    return wander(w, d, 4)


def prime_decide(w, d):
    hb = [w.dinos[i] for i in d.hit_last if w.dinos[i].alive]
    if hb:
        v = max(hb, key=lambda o: d.hit_last[o.id])
        if not (d.species == "Prime T-rex" and w.is_water(v.x, v.y)):
            return dict(act="ATTACK", target=v.id, why="hits back")
    if d.species == "Prime Spinosaurus":
        for o in w.visible(d, 6):
            if o.player and math.hypot(o.x - d.home[0], o.y - d.home[1]) <= 6 and w.power_of(o) < 0.6 * w.power_of(d) \
                    and w.rng.random() < 0.3:
                return dict(act="ATTACK", target=o.id, why="defends its water")
        for _ in range(8):
            x, y = d.home[0] + w.rng.randint(-4, 4), d.home[1] + w.rng.randint(-4, 4)
            if w.is_water(x, y):
                return dict(act="MOVE", goto=[x, y], why="patrol")
        return dict(act="REST")
    if w.dist2(d, *d.home) > 6:
        return dict(act="MOVE", goto=list(d.home), why="home")
    if w.rng.random() < 0.5:
        return dict(act="REST")
    return dict(act="MOVE", goto=[d.home[0] + w.rng.randint(-5, 5), d.home[1] + w.rng.randint(-5, 5)], why="patrol")


# ---------------------------------------------------------------- instinct children
def child_decide(w, d):
    p = w.dinos.get(d.head)
    if not p or not p.alive:
        return dict(act="REST")
    dp = w.dist(d, p)
    threats = [o for o in w.visible(d, 5) if o.kind in ("predator", "prime") or (o.player and o.head != p.id and o is not p
                                                                               and o.level > d.level)]
    if threats and dp > 2:
        return dict(act="MOVE", goto=[p.x, p.y], sprint=True, why="runs to parent")
    if d.water < 35:
        wt = w.nearest_fresh(d, 6)
        if wt:
            return dict(act="DRINK", why="thirsty")
    if d.food < 50:
        cs = [c for c in w.carcasses.values() if math.hypot(c["x"] - d.x, c["y"] - d.y) <= 1.5]
        if cs and p.last.get("act") != "EAT":
            return dict(act="EAT", target=cs[0]["id"], why="hungry")
    # join the parent's attack (Juvenile and older)
    if d.level >= 2 and p.last.get("act") == "ATTACK":
        v = w.dinos.get(p.struck_last) or w.dinos.get(p.last.get("target") or "")
        if v and v.alive and w.dist(d, v) <= 6:
            return dict(act="MOVE", goto=[v.x, v.y], why="joins the hunt")
    if dp > 1.5:
        return dict(act="MOVE", goto=[p.x, p.y], sprint=dp > 5, why="follows parent")
    return dict(act="REST")


def decide_all(w):
    targets = pack_targets(w)
    out = {}
    for d in w.dinos.values():
        if not d.alive or (d.player and d.conscious):
            continue
        if d.player:
            out[d.id] = child_decide(w, d)
        elif d.kind == "fish":
            out[d.id] = fish_decide(w, d)
        elif d.kind == "amphibian":
            out[d.id] = amphibian_decide(w, d)
        elif d.species == "Velociraptor":
            out[d.id] = raptor_decide(w, d, targets)
        elif d.species == "Carnotaurus":
            out[d.id] = carno_decide(w, d)
        elif d.kind == "prime":
            out[d.id] = prime_decide(w, d)
        else:
            out[d.id] = prey_decide(w, d)
    return out
