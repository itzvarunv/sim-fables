"""Scripted NPC brains (no LLM): prey that senses and flees, fish, amphibians, and apex adults
that choose with a softmax over scored options."""
import math

from world import SEA, FRESH, LAND, VIEW


def away_point(world, d, threats, dist=6):
    """Point to run to: sum of 'away from each threat' directions, weighted by 1/distance."""
    vx = vy = 0.0
    for t in threats:
        dd = max(0.5, world.dist(d, t))
        vx += (d.x - t.x) / dd / dd
        vy += (d.y - t.y) / dd / dd
    n = math.hypot(vx, vy) or 1.0
    tx, ty = d.x + vx / n * dist, d.y + vy / n * dist
    # if straight-away is blocked (sea, edge), try sideways along the coast
    for ang in (0, 0.8, -0.8, 1.6, -1.6):
        c, s = math.cos(ang), math.sin(ang)
        ux, uy = (vx * c - vy * s) / n, (vx * s + vy * c) / n
        px, py = round(d.x + ux * 2), round(d.y + uy * 2)
        if world.passable(d, px, py):
            return [round(d.x + ux * dist), round(d.y + uy * dist)]
    return [round(tx), round(ty)]


def sensed_predators(world, d, extra=0):
    """Predators this NPC notices: radius 5 + predator size; one closing in counts at half its distance."""
    out = []
    for o in world.visible(d, radius=VIEW + 3):
        if o.diet != "meat" or o.kind in ("prey", "fish", "amphibian"):
            continue
        dd = world.dist(d, o)
        closing = o.last.get("target") == d.id or (o.last.get("act") in ("ATTACK", "MOVE") and dd < 4)
        eff = dd / 2 if closing else dd
        if eff <= 5 + o.size + extra:
            out.append(o)
    return out


def prey_decide(world, d):
    threats = sensed_predators(world, d)
    if d.species == "Iguanodon":
        threats = [t for t in threats if t.size > d.size]
    # herd alarm
    if d.species == "Parasaurolophus" and threats:
        for o in world.visible(d, radius=6):
            if o.species == "Parasaurolophus" and o.herd == d.herd:
                o.alarm = world.t
    if not threats and getattr(d, "alarm", -9) >= world.t - 1:
        threats = sensed_predators(world, d, extra=4)
    # fight back if cornered or bitten while too tired to run
    if d.hit_last:
        aid = max(d.hit_last, key=d.hit_last.get)
        a = world.dinos[aid]
        if a.alive and (d.species == "Iguanodon" and a.size <= d.size or d.stamina < 20):
            return dict(act="ATTACK", target=aid)
    if threats:
        goal = away_point(world, d, threats)
        if not world.passable(d, *goal) and world.dist(d, threats[0]) <= 1.5:
            return dict(act="ATTACK", target=threats[0].id)
        return dict(act="MOVE", goto=goal, sprint=True)
    if d.water < 35:
        return dict(act="DRINK")
    if d.food < 70:
        return dict(act="GRAZE")
    if d.herd is not None:
        mates = [o for o in world.dinos.values() if o.alive and o.herd == d.herd and o is not d]
        if mates:
            cx = sum(o.x for o in mates) / len(mates)
            cy = sum(o.y for o in mates) / len(mates)
            if math.hypot(cx - d.x, cy - d.y) > 2:
                return dict(act="MOVE", goto=[round(cx), round(cy)])
    r = world.rng
    return dict(act="MOVE", goto=[d.x + r.randint(-3, 3), d.y + r.randint(-3, 3)])


def fish_decide(world, d):
    threats = [o for o in world.visible(d, radius=3) if o.diet == "meat"]
    r = world.rng
    if threats:
        return dict(act="MOVE", goto=away_point(world, d, threats, 4), sprint=True)
    return dict(act="MOVE", goto=[d.x + r.randint(-2, 2), d.y + r.randint(-2, 2)])


def amphibian_decide(world, d):
    threats = [o for o in world.visible(d, radius=4) if o.diet == "meat"]
    if threats:
        if world.terrain(d.x, d.y) == LAND:
            w = world.nearest_water(d, radius=4)
            if w:
                return dict(act="MOVE", goto=[w[0], w[1]], sprint=True)
        return dict(act="MOVE", goto=away_point(world, d, threats, 4), sprint=True)
    if world.terrain(d.x, d.y) != LAND:   # come back to bask on the shore
        r = world.rng
        for _ in range(10):
            x, y = d.x + r.randint(-3, 3), d.y + r.randint(-3, 3)
            if world.shore(x, y):
                return dict(act="MOVE", goto=[x, y])
    r = world.rng
    return dict(act="MOVE", goto=[d.x + r.randint(-1, 1), d.y + r.randint(-1, 1)])


# ---------------- apex adults ----------------
TEMP, CUTOFF = 0.6, 0.03


def softmax_pick(world, options):
    """options: list of (score, decision). Softmax, drop < CUTOFF, sample."""
    m = max(s for s, _ in options)
    w = [math.exp((s - m) / TEMP) for s, _ in options]
    tot = sum(w)
    kept = [(wi / tot, dec) for wi, (_, dec) in zip(w, options) if wi / tot >= CUTOFF]
    tot = sum(p for p, _ in kept)
    x = world.rng.random() * tot
    for p, dec in kept:
        x -= p
        if x <= 0:
            return dec
    return kept[-1][1]


def apex_decide(world, d):
    near = [o for o in world.visible(d) if o.kind not in ("fish",)]
    in_water = world.terrain(d.x, d.y) in (SEA, FRESH)
    opts = [(0.0, dict(act="MOVE", goto=[d.home[0] + world.rng.randint(-4, 4),
                                         d.home[1] + world.rng.randint(-4, 4)], why="patrol"))]
    my_power = world.power(d)
    biters = [world.dinos[i] for i in d.hit_last if world.dinos[i].alive]
    losing = len(biters) >= 2 and sum(d.hit_last.values()) > d.atk
    # flee
    if d.hp < 0.3 * d.maxhp or losing:
        threats = biters or [o for o in near if o.kind == "player"]
        if threats:
            if d.species == "Spinosaurus":
                w = world.nearest_water(d, kind=(SEA,), radius=VIEW)
                goal = [w[0], w[1]] if w else away_point(world, d, threats)
            else:
                goal = away_point(world, d, threats)
            opts.append((3.0, dict(act="MOVE", goto=goal, sprint=True, why="retreat")))
    # Spino vs T-rex: pick your ground
    rexes = [o for o in near if o.species == "T-rex" and world.dist(d, o) < 6]
    if d.species == "Spinosaurus" and rexes and not in_water:
        w = world.nearest_water(d, radius=VIEW)
        if w:
            opts.append((2.5, dict(act="MOVE", goto=[w[0], w[1]], sprint=True, why="back into water")))
    # defend territory
    for o in near:
        if o.kind != "player" or math.hypot(o.x - d.home[0], o.y - d.home[1]) > 10:
            continue
        if d.species == "T-rex" and world.is_water(o.x, o.y):
            opts.append((0.8, dict(act="MOVE", goto=[d.x, d.y], why="waits on the shore")))
            continue
        if world.power(o) < my_power:
            opts.append((2.0 - world.dist(d, o) / 10, dict(act="ATTACK", target=o.id, why="defend territory")))
    # hit back
    for b in biters:
        if not (d.species == "T-rex" and world.is_water(b.x, b.y)):
            opts.append((1.8, dict(act="ATTACK", target=b.id, why="hit back")))
    # eat / hunt
    if d.food < 75:
        cs = world.visible_carcasses(d)
        if cs:
            c = min(cs, key=lambda c: math.hypot(c["x"] - d.x, c["y"] - d.y))
            opts.append((2.2, dict(act="EAT", target=c["id"], why="carcass")))
    if d.food < 60:
        prey = [o for o in near if o.kind in ("prey", "amphibian") and
                not (d.species == "T-rex" and world.is_water(o.x, o.y))]
        if d.species == "Spinosaurus":
            prey += [o for o in world.visible(d) if o.kind == "fish"]
        if prey:
            def value(o):
                food = 15 if o.kind == "fish" else o.size * 25
                return food / (o.hp / max(1, d.atk) + world.dist(d, o) + 1)
            p = max(prey, key=value)
            opts.append((1.5, dict(act="ATTACK", target=p.id, sprint=d.stamina > 50, why="hunting")))
    if d.water < 40:
        opts.append((1.9, dict(act="DRINK", why="thirsty")))
    return softmax_pick(world, opts)


def decide(world, d):
    if d.kind == "fish":
        return fish_decide(world, d)
    if d.kind == "amphibian":
        return amphibian_decide(world, d)
    if d.kind == "apex":
        return apex_decide(world, d)
    return prey_decide(world, d)
