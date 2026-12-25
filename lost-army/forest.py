"""The forest map: terrain, named places, the trail, water, paths and sight. No agents here."""
import heapq
import math
import random

W, H = 60, 40
TIME_NAMES = ["dawn", "morning", "noon", "afternoon", "dusk", "night"]
TICKS_PER_DAY = 6

# terrain: sight range from that tile, movement cost (None = impassable)
SIGHT = dict(forest=4, clearing=8, field=8, river=8, ford=8, thicket=2, village=8, gate=8, water=8, wall=0)
COST = dict(forest=1, clearing=1, field=1, river=4, ford=1, thicket=2, village=1, gate=1, water=None, wall=None)
NIGHT_SIGHT = 2

PLACES = {
    "Army Camp": (8, 6), "Camp Spring": (5, 11), "Old Oak": (20, 8), "Wolf Hollow": (12, 21),
    "Clearing": (30, 15), "Bear Ridge": (48, 8), "Tribe's Hollow": (55, 20), "Tribe Pool": (57, 23),
    "River Bank West": (10, 24), "The Ford": (30, 26), "River Bank East": (48, 24),
    "Village Gate": (31, 30), "Village Square": (31, 33), "Granary": (27, 33), "Village Well": (35, 33),
    "Fields": (31, 36),
}
WAYPOINTS = [(11, 10), (15, 15), (20, 19), (25, 22), (29, 24), (31, 28)]
STORES = {"chest": (8, 6), "granary": (27, 33), "cache": (55, 20)}
STORE_NAMES = {"chest": "the army's supply chest", "granary": "the village granary", "cache": "the tribe's meat cache"}
VILLAGE_BOX = (22, 30, 40, 38)   # palisade x0, y0, x1, y1 (walls on the border)
GATE = (31, 30)


class Forest:
    def __init__(self, seed):
        r = random.Random(seed * 7 + 3)
        g = [["forest"] * W for _ in range(H)]

        def disc(cx, cy, rad, kind):
            for y in range(max(0, cy - rad), min(H, cy + rad + 1)):
                for x in range(max(0, cx - rad), min(W, cx + rad + 1)):
                    if (x - cx) ** 2 + (y - cy) ** 2 <= rad * rad + 1:
                        g[y][x] = kind

        # thicket patches first (so clearings carve through them)
        for _ in range(14):
            disc(r.randrange(2, W - 2), r.randrange(2, 24), r.randrange(1, 3), "thicket")
        disc(55, 20, 4, "thicket")
        disc(8, 6, 3, "clearing")
        disc(20, 8, 2, "clearing")
        disc(12, 21, 2, "clearing")
        disc(30, 15, 4, "clearing")
        disc(48, 8, 3, "clearing")
        g[20][55] = "clearing"
        g[11][5] = "water"
        g[23][57] = "water"
        for x in range(W):
            for y in (26, 27):
                g[y][x] = "ford" if 29 <= x <= 31 else "river"
        x0, y0, x1, y1 = VILLAGE_BOX
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                edge = x in (x0, x1) or y in (y0, y1)
                g[y][x] = "wall" if edge else ("field" if y >= 35 else "village")
        g[GATE[1]][GATE[0]] = "gate"
        g[33][35] = "water"   # the well
        # clear the trail tiles of thicket so it reads as a path
        for (wx, wy) in WAYPOINTS:
            if g[wy][wx] in ("thicket",):
                g[wy][wx] = "forest"
        self.g = g

    # ---------------------------------------------------------------- basics
    def kind(self, p):
        x, y = p
        if 0 <= x < W and 0 <= y < H:
            return self.g[y][x]
        return "wall"

    def passable(self, p):
        return COST.get(self.kind(p)) is not None

    @staticmethod
    def dist(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def inside_village(self, p):
        x0, y0, x1, y1 = VILLAGE_BOX
        return x0 < p[0] < x1 and y0 < p[1] < y1

    def near_water(self, p):
        x, y = p
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if self.kind((x + dx, y + dy)) in ("water", "river", "ford"):
                    return True
        return False

    def sight(self, p, night):
        s = SIGHT.get(self.kind(p), 4)
        return min(s, NIGHT_SIGHT) if night else s

    def can_see(self, a, b, night, hidden=False):
        """Can someone standing at a see someone standing at b?"""
        d = self.dist(a, b)
        if hidden:
            lim = 1 if self.kind(b) == "thicket" else 2
            if d > lim:
                return False
        if self.inside_village(a) != self.inside_village(b) and d > 3 and self.kind(a) != "gate" and self.kind(b) != "gate":
            return False   # the palisade blocks the view
        target_cover = 2 if self.kind(b) == "thicket" else 99
        return d <= min(self.sight(a, night), target_cover) or d <= 1.5

    def place_at(self, p):
        """Name of the nearest named place, with how far."""
        best = min(PLACES.items(), key=lambda kv: self.dist(p, kv[1]))
        d = self.dist(p, best[1])
        return best[0] if d <= 2.5 else f"{round(d)} tiles {direction(p, best[1])} of {best[0]}"

    # ---------------------------------------------------------------- paths
    def path(self, start, goal, limit=4000):
        """Cheapest path (list of tiles, excluding start). Goal may be impassable: we stop next to it."""
        if start == goal:
            return []
        goal_ok = self.passable(goal)
        best = {start: 0}
        prev = {}
        pq = [(0, 0, start)]
        n = 0
        while pq and n < limit * 10:
            _, c, p = heapq.heappop(pq)
            n += 1
            if p == goal or (not goal_ok and self.dist(p, goal) <= 1.5):
                out = []
                while p != start:
                    out.append(p)
                    p = prev[p]
                return out[::-1]
            if c > best.get(p, 1e9):
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                q = (p[0] + dx, p[1] + dy)
                k = self.kind(q)
                cost = COST.get(k)
                if cost is None or not (0 <= q[0] < W and 0 <= q[1] < H):
                    continue
                if dx and dy:   # no corner cutting through walls
                    if not self.passable((p[0] + dx, p[1])) or not self.passable((p[0], p[1] + dy)):
                        continue
                nc = c + cost * (1.4 if dx and dy else 1)
                if nc < best.get(q, 1e9):
                    best[q] = nc
                    prev[q] = p
                    heapq.heappush(pq, (nc + self.dist(q, goal) * 0.5, nc, q))
        return None

    def walk(self, start, goal, budget):
        """Walk toward goal spending up to `budget` movement points. Returns (new_pos, arrived, reachable)."""
        path = self.path(start, goal)
        if path is None:
            return start, False, False
        pos, spent = start, 0.0
        for q in path:
            c = COST[self.kind(q)] * (1.4 if q[0] != pos[0] and q[1] != pos[1] else 1)
            if spent + c > budget + 0.01:
                break
            spent += c
            pos = q
        arrived = pos == goal or (not self.passable(goal) and self.dist(pos, goal) <= 1.5)
        return pos, arrived, True

    def nearest_passable(self, p):
        x, y = max(0, min(W - 1, round(p[0]))), max(0, min(H - 1, round(p[1])))
        for r in range(0, 8):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    q = (x + dx, y + dy)
                    if self.passable(q):
                        return q
        return (x, y)


def direction(to, frm):
    dx, dy = to[0] - frm[0], to[1] - frm[1]
    if abs(dx) < 0.5 and abs(dy) < 0.5:
        return "here"
    ang = math.degrees(math.atan2(-dy, dx)) % 360
    names = ["east", "north-east", "north", "north-west", "west", "south-west", "south", "south-east"]
    return names[int((ang + 22.5) // 45) % 8]


DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0), "north-east": (1, -1),
        "north-west": (-1, -1), "south-east": (1, 1), "south-west": (-1, 1), "northeast": (1, -1),
        "northwest": (-1, -1), "southeast": (1, 1), "southwest": (-1, 1)}
