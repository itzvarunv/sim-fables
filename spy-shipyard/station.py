"""The station: 3 floors of rooms and corridors, pathfinding, sight and hearing.
No game rules here: game.py uses this to move agents and decide who sees and hears what."""
import math
from collections import deque

W, H, FLOORS = 40, 20, 3
FLOOR_NAME = ["Level 0 (Docks)", "Level 1 (Workshops)", "Level 2 (Quarters)"]
WALL, FLOOR_T, STAIR = "#", ".", "S"
SPEED = 10           # tiles per tick
SIGHT = 5            # tiles, outside your own room, needs a clear line
HEARING = 8          # tiles, through walls
STAIR_HEAR = 4       # within this many tiles of a stairwell you hear the floor above/below near it
STAIRS_X = (1, 19, 38)   # west, central and east stairwells (tiles at y = 9 and 10 on every floor)

# room name -> (floor, x0, y0, x1, y1 inclusive interior, door (x, y))
ROOMS = {
    # Level 0: Docks
    "Generator room": (0, 4, 1, 14, 7, (9, 8)),
    "Detention block": (0, 16, 1, 25, 7, (20, 8)),
    "Supply depot": (0, 27, 1, 36, 7, (31, 8)),
    "Slipway": (0, 4, 12, 36, 18, (10, 11)),
    # Level 1: Workshops
    "Hull shop": (1, 4, 1, 10, 7, (7, 8)),
    "Engine shop": (1, 12, 1, 18, 7, (15, 8)),
    "Weapons shop": (1, 20, 1, 26, 7, (23, 8)),
    "Electronics shop": (1, 28, 1, 35, 7, (31, 8)),
    "Canteen": (1, 4, 12, 15, 18, (9, 11)),
    "Comm closet B": (1, 17, 12, 20, 14, (18, 11)),
    "Storage": (1, 22, 12, 30, 18, (26, 11)),
    "Comm closet C": (1, 32, 12, 35, 14, (33, 11)),
    # Level 2: Quarters
    "Meeting room": (2, 26, 1, 36, 7, (31, 8)),
    "Observation deck": (2, 26, 12, 32, 18, (29, 11)),
    "Comm closet D": (2, 34, 12, 36, 14, (35, 11)),
}
# second door for the Slipway (it's a big hall)
EXTRA_DOORS = [(0, 30, 11)]
# 10 crew rooms on Level 2: five above the corridor, five below
for i in range(5):
    x0 = 4 + i * 4
    ROOMS[f"Room {i + 1}"] = (2, x0, 1, x0 + 2, 7, (x0 + 1, 8))
    ROOMS[f"Room {i + 6}"] = (2, x0, 12, x0 + 2, 18, (x0 + 1, 11))

# comm points: name -> (floor, x, y)
COMM_POINTS = {
    "Comm Point 1": (0, 13, 2),      # corner of the Generator room
    "Comm Point 2": (1, 19, 13),     # Comm closet B
    "Comm Point 3": (1, 29, 17),     # back corner of Storage
    "Comm Point 4": (2, 35, 13),     # Comm closet D
    "Comm Point 5": (2, 31, 17),     # corner of the Observation deck
}
# where things happen
WORKSHOP_FOR = {"hull plate": "Hull shop", "engine module": "Engine shop",
                "weapon mount": "Weapons shop", "electronics bay": "Electronics shop"}


class Station:
    def __init__(self):
        self.grid = [[[WALL] * W for _ in range(H)] for _ in range(FLOORS)]
        self.room_at = [[[None] * W for _ in range(H)] for _ in range(FLOORS)]
        for f in range(FLOORS):
            for y in (9, 10):                      # main corridor
                for x in range(1, W - 1):
                    self.grid[f][y][x] = FLOOR_T
            for sx in STAIRS_X:
                for y in (9, 10):
                    self.grid[f][y][sx] = STAIR
        for name, (f, x0, y0, x1, y1, (dx, dy)) in ROOMS.items():
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.grid[f][y][x] = FLOOR_T
                    self.room_at[f][y][x] = name
            self.grid[f][dy][dx] = FLOOR_T          # door
            self.room_at[f][dy][dx] = name
        for f, x, y in EXTRA_DOORS:
            self.grid[f][y][x] = FLOOR_T
            self.room_at[f][y][x] = "Slipway"
        self._paths = {}

    # ---------- basics ----------
    def walkable(self, f, x, y):
        return 0 <= f < FLOORS and 0 <= x < W and 0 <= y < H and self.grid[f][y][x] != WALL

    def room(self, pos):
        f, x, y = pos
        return self.room_at[f][y][x] or "Corridor"

    def neighbours(self, pos):
        f, x, y = pos
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if self.walkable(f, x + dx, y + dy):
                yield (f, x + dx, y + dy)
        if self.grid[f][y][x] == STAIR:
            for df in (-1, 1):
                if self.walkable(f + df, x, y):
                    yield (f + df, x, y)

    def room_tiles(self, name):
        f, x0, y0, x1, y1, _ = ROOMS[name]
        return [(f, x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]

    def room_centre(self, name):
        f, x0, y0, x1, y1, _ = ROOMS[name]
        return (f, (x0 + x1) // 2, (y0 + y1) // 2)

    # ---------- pathfinding (BFS over all 3 floors) ----------
    def path(self, start, goal):
        """Shortest walkable path from start to goal, as a list of tiles (excluding start). [] if unreachable."""
        if start == goal:
            return []
        prev = {start: None}
        q = deque([start])
        while q:
            cur = q.popleft()
            if cur == goal:
                break
            for n in self.neighbours(cur):
                if n not in prev:
                    prev[n] = cur
                    q.append(n)
        if goal not in prev:
            return []
        out, cur = [], goal
        while cur != start:
            out.append(cur)
            cur = prev[cur]
        return out[::-1]

    def resolve(self, target, here):
        """Turn a destination given by an agent into a tile: a room name, a comm point name,
        'Room 3', or [floor, x, y]. Returns (tile, error)."""
        if isinstance(target, (list, tuple)) and len(target) == 3:
            try:
                t = tuple(int(v) for v in target)
            except (TypeError, ValueError):
                return None, "bad coordinates"
            return (t, None) if self.walkable(*t) else (None, "that tile is a wall")
        name = str(target or "").strip()
        for cp, pos in COMM_POINTS.items():
            if name.lower() == cp.lower():
                return pos, None
        for room in ROOMS:
            if name.lower() == room.lower():
                return self.room_centre(room), None
        return None, f"unknown place '{name}'"

    def step_toward(self, pos, goal, steps=SPEED):
        """Walk up to `steps` tiles along the shortest path. Returns (new_pos, arrived)."""
        p = self.path(pos, goal)
        if not p:
            return pos, pos == goal
        new = p[min(steps, len(p)) - 1]
        return new, new == goal

    # ---------- senses ----------
    def line_clear(self, a, b):
        """No wall tile on the straight line between two tiles on the same floor."""
        f, x0, y0 = a
        _, x1, y1 = b
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(1, n):
            x = round(x0 + (x1 - x0) * i / n)
            y = round(y0 + (y1 - y0) * i / n)
            if self.grid[f][y][x] == WALL:
                return False
        return True

    def can_see(self, a, b):
        if a[0] != b[0]:
            return False
        ra, rb = self.room(a), self.room(b)
        if ra == rb and ra != "Corridor" and ra != "Slipway":
            return True                      # same (small) room: you see everyone in it
        d = math.hypot(a[1] - b[1], a[2] - b[2])
        return d <= SIGHT and self.line_clear(a, b)

    def can_hear(self, listener, source, radius=HEARING):
        if listener[0] == source[0]:
            return math.hypot(listener[1] - source[1], listener[2] - source[2]) <= radius
        if abs(listener[0] - source[0]) == 1:  # through a stairwell
            for sx in STAIRS_X:
                if math.hypot(listener[1] - sx, listener[2] - 9.5) <= STAIR_HEAR and \
                        math.hypot(source[1] - sx, source[2] - 9.5) <= STAIR_HEAR:
                    return True
        return False

    def direction(self, listener, source):
        """Rough description of where a sound came from, e.g. 'about 6 tiles to the north-west'."""
        if listener[0] != source[0]:
            return "from the stairwell, " + ("above you" if source[0] > listener[0] else "below you")
        dx, dy = source[1] - listener[1], source[2] - listener[2]
        d = round(math.hypot(dx, dy))
        ns = "north" if dy < -1 else "south" if dy > 1 else ""
        ew = "west" if dx < -1 else "east" if dx > 1 else ""
        way = "-".join(p for p in (ns, ew) if p) or "right next to you"
        return f"about {d} tiles to the {way}" if d else "right next to you"

    # ---------- debug ----------
    def ascii(self, f, marks=None):
        marks = marks or {}
        rows = []
        for y in range(H):
            row = ""
            for x in range(W):
                if (f, x, y) in marks:
                    row += marks[(f, x, y)]
                elif any(p == (f, x, y) for p in COMM_POINTS.values()):
                    row += "C"
                else:
                    row += self.grid[f][y][x]
            rows.append(row)
        return "\n".join(rows)


if __name__ == "__main__":
    s = Station()
    for f in range(FLOORS):
        print(FLOOR_NAME[f])
        print(s.ascii(f))
        print()
