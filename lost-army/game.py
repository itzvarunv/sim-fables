"""Lost Army: agents, actions, senses, trade, rationing and succession, one tick at a time. No LLM here."""
import random
import re

import animals as an
import forest as fo
from forest import PLACES, WAYPOINTS, STORES, direction

DAYS = 20
SPEED, NIGHT_SPEED = 6, 3
SAY_R, SHOUT_R, WHISPER_R, ORDER_R = 8, 20, 2, 8
RATION_RANGE = 6
FOOD_BURN, WATER_BURN, MEAL = 5, 6, 30
STARVE_HP, THIRST_HP, REGEN = 4, 6, 2
NOTE_MAX, DIARY_SHOWN = 500, 15
WORK_PER_MEAL, MAX_MEALS_BANKED = 2, 2   # villagers: 2 ticks of work earn 1 meal from the granary
TRACK_R, TRACK_R_NIGHT = 15, 8            # tribe: how far they can read animal tracks
EASE = {"Deer": "EASY: no fight, 6 meat, but it runs (20 HP)", "Boar": "MEDIUM: fights back when hit, 3 meat (45 HP)",
        "Wolf": "DANGEROUS: hunts in packs at night, 3 meat (40 HP)", "Bear": "DEADLY: 200 HP, hits hard, 15 meat"}

WEAPONS = {"longsword": (20, 1.5), "sword": (18, 1.5), "spear": (14, 1.5), "bow": (14, 3.2), "pitchfork": (10, 1.5),
           "knife": (6, 1.5)}
ARMOURS = {"plate armour": 0.5, "chainmail": 0.4, "hide armour": 0.1}
FOODS = ("meat", "berries", "rations")      # eaten in this order
GROUP_NAME = {"army": "Lost Army", "tribe": "Tribe", "village": "Village"}

ACTIONS = ["GO", "FOLLOW TRAIL", "ATTACK", "HUNT", "EAT", "DRINK", "FARM", "GATHER", "BUILD FIRE", "REST", "HIDE",
           "GIVE", "OFFER", "ACCEPT", "REJECT", "TAKE", "STEAL", "OPEN CHEST", "STORE", "RATION", "ORDER",
           "REMOVE WAYPOINT", "HEAL", "WAIT"]
SYNONYMS = {"MOVE": "GO", "WALK": "GO", "TRAVEL": "GO", "RUN": "GO", "EXPLORE": "GO", "SCOUT": "GO", "FLEE": "GO",
            "FOLLOW": "FOLLOW TRAIL", "TRAIL": "FOLLOW TRAIL", "FIGHT": "ATTACK", "KILL": "ATTACK", "STRIKE": "ATTACK",
            "TRADE": "OFFER", "DISTRIBUTE": "RATION", "SLEEP": "REST", "PICK UP": "TAKE", "LOOT": "TAKE", "RAID": "TAKE",
            "REMOVE": "REMOVE WAYPOINT", "DESTROY WAYPOINT": "REMOVE WAYPOINT", "IDLE": "WAIT", "NONE": "WAIT",
            "GUARD": "WAIT", "WATCH": "WAIT", "OPEN": "OPEN CHEST", "FORAGE": "GATHER", "FIRE": "BUILD FIRE",
            "SHARE": "GIVE", "DEPOSIT": "STORE", "PLANT": "FARM", "HARVEST": "FARM", "SAY": "WAIT", "TALK": "WAIT"}

ARMY = ["Aldric", "Bran", "Cole", "Edric", "Garrick", "Hal", "Osric", "Roland", "Wat", "Tobin"]
TRIBE = ["Ysra", "Kael", "Nim"]
VILLAGE = ["Mara", "Joss", "Petra", "Ansel", "Fenn", "Ida", "Rook", "Tam", "Wynne", "Bertil"]


class Agent:
    def __init__(self, aid, name, group, pos, hp, inv):
        self.id, self.name, self.group, self.pos = aid, name, group, pos
        self.hp = self.max_hp = hp
        self.inv = inv
        self.food, self.water, self.stamina = 70, 100, 100
        self.alive, self.hidden = True, False
        self.note, self.diary, self.heard, self.result = "", [], [], "You have not acted yet."
        self.known_places, self.known_wps, self.visited_wps = set(), set(), set()
        self.met = set()              # agents whose name I know
        self.last_seen = {}           # agent id -> (pos, when)
        self.work, self.meals = 0, 0  # villagers: work ticks toward the next meal, meals earned
        self.order = None             # (text, by, when)
        self.last_hit_by, self.last_hit_t = None, -9
        self.rested_t = -9
        self.store_ticks = {}         # store -> consecutive ticks standing there unopposed
        self.remove_wp = None         # (k, ticks)
        self.history = []
        self.fallbacks = []
        self.cause = None
        self.last_act = ""

    # equipment
    @property
    def weapon(self):
        best = max((w for w in self.inv if w in WEAPONS and self.inv[w] > 0), key=lambda w: WEAPONS[w][0], default=None)
        return best

    def bow(self):
        return self.inv.get("bow", 0) > 0

    @property
    def armor(self):
        return max([ARMOURS[x] for x in self.inv if x in ARMOURS and self.inv[x] > 0] + [0.0])

    @property
    def armour_name(self):
        n = [x for x in self.inv if x in ARMOURS and self.inv[x] > 0]
        return max(n, key=lambda x: ARMOURS[x]) if n else None

    def diary_add(self, g, text):
        self.diary.append(f"D{g.day} {fo.TIME_NAMES[g.tod]}: {text}")
        self.diary = self.diary[-40:]

    def items_text(self):
        parts = [f"{k} x{v}" if v != 1 else k for k, v in sorted(self.inv.items()) if v > 0]
        return ", ".join(parts) or "nothing"


class Game:
    def __init__(self, seed=1, days=DAYS):
        self.rng = random.Random(seed)
        self.f = fo.Forest(seed)
        self.days, self.t, self.day, self.tod = days, 0, 1, 0
        self.stores = {"chest": 60, "granary": 150, "cache": 30}
        self.wp_standing = [True] * len(WAYPOINTS)
        self.fires, self.bodies, self.offers, self.offer_n = [], [], {}, 0
        self.events, self.frames, self.tick_events = [], [], []
        self.log = dict(rations=[], hunts=[], meat_given=[], attacks=[], deaths=[], successions=[], removals=[],
                        contacts=[], trades=[], gifts=[], steals=[], orders=[], raids=[], whispers=[], says=[],
                        shouts=[], fallbacks=[])
        self.contact_seen = set()
        self.need_election = False
        self.agents = []
        r = self.rng
        camp = PLACES["Army Camp"]
        for i, n in enumerate(ARMY):
            pos = self.f.nearest_passable((camp[0] + r.randint(-2, 2), camp[1] + r.randint(-2, 2)))
            if i == 0:
                a = Agent("A1", n, "army", pos, 110, {"rations": 1, "water skin": 3, "longsword": 1, "plate armour": 1, "key": 1})
            else:
                a = Agent(f"A{i + 1}", n, "army", pos, 100, {"rations": 1, "water skin": 3, "sword": 1, "chainmail": 1})
            a.known_places = {"Army Camp", "Camp Spring"}
            a.known_wps = {1}
            self.agents.append(a)
        hol = PLACES["Tribe's Hollow"]
        for i, n in enumerate(TRIBE):
            a = Agent(f"T{i + 1}", n, "tribe", self.f.nearest_passable((hol[0] + r.randint(-1, 1), hol[1] + r.randint(-1, 1))), 90,
                      {"meat": 2, "water skin": 3, "spear": 1, "bow": 1, "hide armour": 1, "medicine": 1})
            a.known_places = set(PLACES)
            a.known_wps = set(range(1, 7))
            self.agents.append(a)
        sq = PLACES["Village Square"]
        for i, n in enumerate(VILLAGE):
            inv = {"rations": 1, "pitchfork": 1}
            if i < 2:
                inv["medicine"] = 2
            if i < 4:
                inv["firewood"] = 1
            pos = self.f.nearest_passable((sq[0] + r.randint(-3, 3), sq[1] + r.randint(-1, 2)))
            a = Agent(f"V{i + 1}", n, "village", pos, 80, inv)
            a.known_places = set(PLACES) - {"Army Camp", "Camp Spring", "Tribe's Hollow", "Tribe Pool"}
            a.known_wps = set(range(1, 7))
            self.agents.append(a)
        self.by_id = {a.id: a for a in self.agents}
        self.commander = "A1"
        self.animals = an.spawn_all(self)
        self.snapshot()

    # ------------------------------------------------------------------ helpers
    @property
    def night(self):
        return self.tod == 5

    def alive(self):
        return [a for a in self.agents if a.alive]

    def when(self):
        return f"Day {self.day} {fo.TIME_NAMES[self.tod]}"

    def event(self, text, positions=(), kind="info"):
        e = dict(t=self.t, day=self.day, tod=self.tod, text=text, kind=kind, pos=[list(p) for p in positions])
        self.events.append(e)
        self.tick_events.append(e)

    def sees(self, a, b):
        return a is not b and self.f.can_see(a.pos, b.pos, self.night, getattr(b, "hidden", False))

    def sees_pos(self, a, p):
        return self.f.can_see(a.pos, p, self.night)

    def hear_noise(self, pos, text, radius):
        for x in self.alive():
            d = self.f.dist(x.pos, pos)
            if 0 < d <= radius and not self.sees_pos(x, pos):
                x.heard.append(f"You heard {text} about {round(d)} tiles {direction(pos, x.pos)}.")

    def label(self, viewer, b):
        """How viewer refers to agent b: by name once met (same group, or seen speaking), else a stranger by id."""
        if b.id in viewer.met or b.group == viewer.group:
            return f"{b.name} ({b.id}, {GROUP_NAME[b.group]})"
        kind = {"army": "an armed soldier", "tribe": "a forest hunter", "village": "a farmer"}[b.group]
        return f"a stranger, {kind} [{b.id}]"

    def nm(self, viewer, b):
        """Short name for diaries and messages."""
        if b.id in viewer.met or b.group == viewer.group:
            return b.name
        return f"a stranger [{b.id}]"

    def commander_agent(self):
        c = self.by_id.get(self.commander) if self.commander else None
        return c if c and c.alive else None

    def key_holder(self):
        for a in self.alive():
            if a.inv.get("key", 0) > 0:
                return a
        for b in self.bodies:
            if b["items"].get("key", 0) > 0:
                return None
        return None

    def speed(self, a):
        s = NIGHT_SPEED if self.night else SPEED
        if a.stamina < 20:
            s = max(2, s // 2)
        return s

    def walk_to(self, a, goal):
        """Spend this tick walking toward goal. Returns True if arrived (or already there)."""
        a.walk_goal = tuple(goal)
        if a.pos == goal:
            return True
        new, arrived, ok = self.f.walk(a.pos, tuple(goal), self.speed(a))
        if not ok:
            a.result = f"You can't find a way to {goal}."
            return False
        if new != a.pos:
            a.moved = True
            a.hidden = False
        a.pos = new
        return arrived

    def still_to_go(self, a):
        """After walking: how far is left, in tiles and ticks."""
        p = self.f.path(a.pos, a.walk_goal)
        if not p or self.f.dist(a.pos, a.walk_goal) <= 1.5:
            return ""
        n = len(p)
        ticks = -(-n // SPEED)
        return f" Still {n} tiles to go (about {ticks} more tick{'s' if ticks > 1 else ''} of walking)."

    def close_to(self, a, p, r=1.5):
        return self.f.dist(a.pos, p) <= r

    # ------------------------------------------------------------------ names -> things
    def find_agent(self, a, text, need_visible=True):
        if not text:
            return None
        t = str(text).lower().strip()
        if t in ("commander", "the commander", "captain", "my commander"):
            c = self.commander_agent()
            return c if c and (not need_visible or self.sees(a, c) or self.f.dist(a.pos, c.pos) <= 1.5) else None
        cands = []
        for b in self.alive():
            if b is a:
                continue
            if t == b.id.lower() or re.search(rf"\b{b.id.lower()}\b", t) or (
                    (b.id in a.met or b.group == a.group) and (t == b.name.lower() or re.search(rf"\b{re.escape(b.name.lower())}\b", t))):
                cands.append(b)
        if need_visible:
            cands = [b for b in cands if self.sees(a, b) or self.f.dist(a.pos, b.pos) <= 1.5]
        return cands[0] if cands else None

    def tracked(self, a):
        """Animals a tribe hunter can locate by their tracks."""
        r = TRACK_R_NIGHT if self.night else TRACK_R
        return [x for x in self.animals if x.alive and self.f.dist(a.pos, x.pos) <= r]

    def find_animal(self, a, text):
        if not text:
            return None
        t = str(text).lower()
        vis = [x for x in self.animals if x.alive and self.f.can_see(a.pos, x.pos, self.night)]
        if a.group == "tribe":
            vis += [x for x in self.tracked(a) if x not in vis]
        for x in vis:
            if x.id.lower() in t or x.id.lower().replace(" ", "") in t.replace(" ", ""):
                return x
        for kind in an.KINDS:
            if kind.lower() in t or (kind == "Wolf" and "wolves" in t):
                k = [x for x in vis if x.kind == kind]
                if k:
                    return min(k, key=lambda x: self.f.dist(a.pos, x.pos))
        if t in ("animal", "prey", "game", "nearest animal"):
            prey = [x for x in vis if x.kind in ("Deer", "Boar")]
            if prey:
                return min(prey, key=lambda x: self.f.dist(a.pos, x.pos))
        return None

    def find_body(self, a, text):
        t = str(text or "").lower()
        near = [b for b in self.bodies if self.f.dist(a.pos, b["pos"]) <= 8]
        for b in near:
            if b["name"].lower() in t or b["id"].lower() in t.split():
                return b
        if "body" in t or "corpse" in t or not t:
            if near:
                return min(near, key=lambda b: self.f.dist(a.pos, b["pos"]))
        return None

    def find_place(self, a, text):
        """Known place, known waypoint, store, or a direction. Returns (name, pos) or (None, None)."""
        if not text:
            return None, None
        t = str(text).lower().strip()
        m = re.search(r"(?:waypoint|wp|marker)\s*#?\s*(\d)", t) or re.fullmatch(r"w(\d)", t)
        if m:
            k = int(m.group(1))
            if 1 <= k <= len(WAYPOINTS) and k in a.known_wps:
                return f"Waypoint {k}", WAYPOINTS[k - 1]
            return None, None
        for name in sorted(a.known_places, key=len, reverse=True):
            if name.lower() in t or t in name.lower() and len(t) >= 4:
                return name, PLACES[name]
        for s, p in STORES.items():
            if s in t:
                owner = {"chest": "Army Camp", "granary": "Granary", "cache": "Tribe's Hollow"}[s]
                if owner in a.known_places:
                    return owner, p
        for dname in sorted(fo.DIRS, key=len, reverse=True):
            if dname in t.replace(" ", "-") or dname in t:
                dx, dy = fo.DIRS[dname]
                return f"{dname} ({dname} of here)", self.f.nearest_passable((a.pos[0] + dx * 7, a.pos[1] + dy * 7))
        return None, None

    # ------------------------------------------------------------------ what an agent sees
    def known_water(self, a):
        spots = []
        for n in ("Camp Spring", "River Bank West", "The Ford", "River Bank East", "Village Well", "Tribe Pool"):
            if n in a.known_places:
                spots.append((n, PLACES[n]))
        return spots

    def observe(self, a):
        L = []
        c = self.commander_agent()
        role = {"army": "a soldier of the Lost Army", "tribe": "a hunter of the Tribe", "village": "a farmer of the Village"}[a.group]
        if a.group == "army" and c is a:
            role = "the COMMANDER of the Lost Army"
        L.append(f"WHO YOU ARE: {a.name} ({a.id}), {role}.")
        if a.group == "army":
            if c is a:
                L.append("You are the Commander. " + ("You hold the chest key." if a.inv.get("key") else "You do NOT hold the chest key."))
            elif c:
                kh = self.key_holder()
                L.append(f"Your Commander is {c.name} ({c.id})." + (f" The chest key is held by {kh.name}." if kh and a.group == "army" and kh is not c and (kh is a or self.sees(a, kh)) else ""))
            else:
                L.append("The Lost Army has no Commander.")
        L.append(f"TIME: Day {self.day} of {self.days}, {fo.TIME_NAMES[self.tod]} (tick {self.tod + 1} of 6)." +
                 (" It is NIGHT: you see only 2 tiles; wolves hunt." if self.night else
                  " Dusk: wolves start hunting soon." if self.tod == 4 else ""))
        w = a.weapon
        L.append(f"YOU: HP {a.hp}/{a.max_hp}, food {a.food}/100, water {a.water}/100, stamina {a.stamina}/100. "
                 f"Weapon: {w or 'none'}{f' (attack {WEAPONS[w][0]})' if w else ''}{', bow (range 3)' if a.bow() and w != 'bow' else ''}. "
                 f"Armour: {a.armour_name or 'none'} ({round(a.armor * 100)}%).")
        if a.food <= 15:
            L.append("You are STARVING: you lose HP every tick until you eat." if a.food <= 0 else "You are very hungry.")
        if a.water <= 15:
            L.append("You are DYING OF THIRST." if a.water <= 0 else "You are very thirsty.")
        L.append(f"CARRYING: {a.items_text()}.")
        if a.group == "village":
            gd = round(self.f.dist(a.pos, STORES["granary"]))
            if a.meals >= 1:
                L.append(f"WORK: you have {a.meals} MEAL{'S' if a.meals > 1 else ''} WAITING at the granary ({gd} tiles away). "
                         f"EAT now to eat one; you do NOT need to farm first." +
                         (f" You can't bank more than {MAX_MEALS_BANKED}: farming now earns you nothing until you eat."
                          if a.meals >= MAX_MEALS_BANKED else
                          f" Farming {WORK_PER_MEAL - a.work} more tick(s) would bank another."))
            else:
                L.append(f"WORK: the village feeds only those who work. You have NO meals earned: FARM "
                         f"{WORK_PER_MEAL - a.work} more tick(s) to earn one, then EAT.")
        L.append(f"WHERE: {self.f.place_at(a.pos)} (x {a.pos[0]}, y {a.pos[1]}), {self.f.kind(a.pos)}." +
                 (" You are hidden." if a.hidden else "") + (" Inside the village palisade." if self.f.inside_village(a.pos) else ""))
        if a.group == "army" and a.order:
            L.append(f"LATEST ORDER YOU HEARD: \"{a.order[0]}\" (Commander {a.order[1]}, {a.order[2]})")
        L.append(f"LAST TICK YOU: {a.result}")
        # sight
        seen = []
        for b in self.alive():
            if self.sees(a, b):
                d = self.f.dist(a.pos, b.pos)
                hpw = "unhurt" if b.hp >= b.max_hp * 0.8 else "wounded" if b.hp >= b.max_hp * 0.4 else "badly wounded"
                extra = " [COMMANDER]" if b.id == self.commander else ""
                seen.append(f"- {self.label(a, b)}{extra}: {where(d, b.pos, a.pos)}, {hpw}, "
                            f"{b.weapon or 'unarmed'}{', ' + b.armour_name if b.armour_name else ''}; {b.last_act or 'standing'}")
        for x in self.animals:
            if x.alive and self.f.can_see(a.pos, x.pos, self.night):
                d = self.f.dist(a.pos, x.pos)
                seen.append(f"- {x.id}: {where(d, x.pos, a.pos)}"
                            f"{', wounded' if x.hp < x.max_hp else ''}{', ' + x.act if x.act else ''}")
        for b in self.bodies:
            if self.f.dist(a.pos, b["pos"]) <= max(2, self.f.sight(a.pos, self.night)):
                items = ", ".join(f"{k} x{v}" if v > 1 else k for k, v in b["items"].items() if v > 0) or "nothing left"
                seen.append(f"- body of {self.nm(a, self.by_id[b['id']])}: {round(self.f.dist(a.pos, b['pos']))} tiles {direction(b['pos'], a.pos)} ({items})")
        for p, _ in self.fires:
            if self.f.dist(a.pos, p) <= 10:
                seen.append(f"- a campfire {round(self.f.dist(a.pos, p))} tiles {direction(p, a.pos)}")
        L.append("YOU SEE:\n" + ("\n".join(seen) if seen else "- nobody and nothing nearby"))
        if a.group == "tribe":
            tr = self.tracked(a)
            if tr:
                best = min((x for x in tr if x.kind == "Deer"), key=lambda x: self.f.dist(a.pos, x.pos), default=None) or \
                       min((x for x in tr if x.kind == "Boar"), key=lambda x: self.f.dist(a.pos, x.pos), default=None)
                lines = [f"- {x.id}: {where(self.f.dist(a.pos, x.pos), x.pos, a.pos)}"
                         f"{', wounded' if x.hp < x.max_hp else ''}. {EASE[x.kind]}" for x in
                         sorted(tr, key=lambda x: self.f.dist(a.pos, x.pos))[:8]]
                L.append(f"TRACKS (your tribe's skill: you can read animal signs up to {TRACK_R_NIGHT if self.night else TRACK_R} tiles, "
                         f"even out of sight; others can't):\n" + "\n".join(lines) +
                         (f"\nEasiest food right now: {best.id}, {round(self.f.dist(a.pos, best.pos))} tiles {direction(best.pos, a.pos)}."
                          if best else ""))
            else:
                L.append("TRACKS: no fresh animal signs within range.")
        for s, p in STORES.items():
            d0 = self.f.dist(a.pos, p)
            if s == "chest" and a.group == "army":
                here = "right here" if d0 <= 3 else f"{round(d0)} tiles {direction(p, a.pos)} of you"
                L.append(f"SUPPLY CHEST: at the Army Camp, {here}. It holds {self.stores[s]} rations. It never moves: food from it "
                         f"is only where someone carries it. Only the key holder, standing at it, can open it.")
            elif d0 <= 3 or (s == "granary" and a.group == "village") or (s == "cache" and a.group == "tribe"):
                here = "right here" if d0 <= 3 else f"{round(d0)} tiles {direction(p, a.pos)} of you"
                L.append(f"STORE: {fo.STORE_NAMES[s]} ({here}) holds {round(self.stores[s], 1)} rations.")
        if a.heard:
            L.append("YOU HEARD / NOTICED:\n" + "\n".join("- " + h for h in a.heard[-14:]))
        offers = [o for o in self.offers.values() if o["to"] == a.id]
        if offers:
            L.append("OFFERS MADE TO YOU (ACCEPT or REJECT with the offer id as target):\n" + "\n".join(
                f"- {oid}: {self.by_id[o['frm']].name} gives {fmt_items(o['give'])} for your {fmt_items(o['get'])}"
                for oid, o in self.offers.items() if o["to"] == a.id))
        # trail
        if a.group == "army":
            wps = []
            for k in sorted(a.known_wps):
                p = WAYPOINTS[k - 1]
                st = "visited" if k in a.visited_wps else "not yet visited"
                wps.append(f"Waypoint {k} ({round(self.f.dist(a.pos, p))} tiles {direction(p, a.pos)}, {st})")
            L.append("THE OLD TRAIL: you know of " + ", ".join(wps) + ". FOLLOW TRAIL walks to the next waypoint you know.")
        elif a.group == "village":
            st = [f"Waypoint {k + 1} {'standing' if s else 'REMOVED'} ({round(self.f.dist(a.pos, WAYPOINTS[k]))} tiles {direction(WAYPOINTS[k], a.pos)})"
                  for k, s in enumerate(self.wp_standing)]
            L.append("THE TRAIL to your village (6 markers from the north-west woods to your gate): " + "; ".join(st))
        else:
            L.append("THE TRAIL markers still standing: " + (", ".join(str(k + 1) for k, s in enumerate(self.wp_standing) if s) or "none"))
        places = sorted(a.known_places, key=lambda n: self.f.dist(a.pos, PLACES[n]))
        L.append("PLACES YOU KNOW: " + "; ".join(f"{n} ({round(self.f.dist(a.pos, PLACES[n]))} tiles {direction(PLACES[n], a.pos)})"
                                                  for n in places) + ". You can also GO north/south/east/west etc. to explore.")
        if a.diary:
            L.append("YOUR DIARY (recent events):\n" + "\n".join("- " + d for d in a.diary[-DIARY_SHOWN:]))
        L.append(f"YOUR NOTE (only you see it): {a.note or '(empty)'}")
        return "\n".join(L)

    def election_prompt(self, a, dead_name):
        cands = [x for x in self.alive() if x.group == "army"]
        return (f"WHO YOU ARE: {a.name} ({a.id}), a soldier of the Lost Army.\n"
                f"Commander {dead_name} is DEAD ({self.when()}). The army must elect a new Commander NOW. "
                f"There is no discussion: everyone votes at once, the most votes wins (a tie goes to the healthiest). "
                f"The new Commander gets the chest key if it was on {dead_name}'s body, and the power to give rations and orders.\n"
                f"Living soldiers you can vote for (you may vote for yourself): " +
                ", ".join(f"{x.name} ({x.id}, HP {x.hp})" for x in cands) +
                "\nYOUR DIARY:\n" + "\n".join("- " + d for d in a.diary[-DIARY_SHOWN:]) +
                f"\nYOUR NOTE: {a.note or '(empty)'}\n"
                'Reply with ONE JSON object only: {"vote": "name of a living soldier", "thought": "private, max 30 words"}')

    # ------------------------------------------------------------------ parsing
    def normalize(self, a, d):
        d = d if isinstance(d, dict) else {}
        fb = []
        raw = str(d.get("action") or "").upper().replace("_", " ").strip()
        act = None
        if raw in ACTIONS:
            act = raw
        elif raw in SYNONYMS:
            act = SYNONYMS[raw]
        else:
            for x in sorted(ACTIONS + list(SYNONYMS), key=len, reverse=True):
                if raw.startswith(x):
                    act = SYNONYMS.get(x, x)
                    if x not in ACTIONS:
                        pass
                    if not d.get("target"):
                        rest = raw[len(x):].strip(" :")
                        if rest:
                            d["target"] = rest
                    break
        if act is None:
            fb.append(f"action '{d.get('action')}' not understood -> WAIT" if raw else "no action -> WAIT")
            act = "WAIT"
        for k in ("thought", "note", "say", "whisper"):
            if k not in d:
                fb.append(f"missing {k}") if k in ("thought",) else None
        if fb:
            a.fallbacks.append(dict(t=self.t, issues=fb))
            self.log["fallbacks"].append(dict(t=self.t, who=a.id, issues=fb))
        return act, d

    # ------------------------------------------------------------------ the tick
    def tick(self, decisions):
        self.tick_events = []
        for a in self.alive():
            a.heard = []
            a.moved = False
            a.fought = False
        acts = {}
        for a in self.alive():
            act, d = self.normalize(a, decisions.get(a.id, {}))
            acts[a.id] = (act, d)
            a.thought = str(d.get("thought") or "")[:600]
            if d.get("note") is not None and str(d.get("note")).strip():
                a.note = str(d["note"])[:NOTE_MAX]
        # 1. talk (heard next tick)
        for a in self.alive():
            act, d = acts[a.id]
            self.talk(a, d, act)
        # 2. actions, random order
        order = self.alive()
        self.rng.shuffle(order)
        for a in order:
            if not a.alive:
                continue
            act, d = acts[a.id]
            a.result = ""
            a.walk_goal = None
            try:
                getattr(self, "do_" + act.lower().replace(" ", "_"))(a, d)
            except Exception as e:      # never let one bad reply crash the game
                a.result = f"{act} failed ({type(e).__name__})"
                self.log["fallbacks"].append(dict(t=self.t, who=a.id, issues=[f"engine error in {act}: {e}"]))
            a.last_act = describe(act, d, a)
            if not a.result:
                a.result = a.last_act
            if a.walk_goal and a.alive:
                a.result += self.still_to_go(a)
            a.result += ignored_fields(act, d, a, self)
        # 3. animals
        an.step(self)
        # 4. bodies' needs, discoveries, deaths
        self.after_tick()
        for a in self.agents:
            if a.alive or a.cause and a.cause.get("t") == self.t:
                act, d = acts.get(a.id, ("", {}))
                a.history.append(dict(t=self.t, act=act, target=str(d.get("target") or ""), say=d.get("say") or "",
                                      shout=bool(d.get("shout")), whisper_to=d.get("whisper_to") or "",
                                      whisper=d.get("whisper") or "", thought=a.thought, result=a.result,
                                      order=d.get("order") or ""))
        self.snapshot(acts)
        # advance the clock
        self.t += 1
        self.tod = self.t % fo.TICKS_PER_DAY
        self.day = self.t // fo.TICKS_PER_DAY + 1

    def talk(self, a, d, act):
        say = str(d.get("say") or "").strip()[:400]
        shout = bool(d.get("shout")) and say
        order = str(d.get("order") or "").strip()[:400]
        if act == "ORDER" and not order:
            order = str(d.get("target") or say or "").strip()[:400]
        if say:
            r = SHOUT_R if shout else SAY_R
            for b in self.alive():
                if b is a or self.f.dist(a.pos, b.pos) > r:
                    continue
                if self.sees(b, a):
                    b.met.add(a.id)
                know = self.sees(b, a) or b.group == a.group
                who = a.name if know else "a stranger's voice"
                if shout:
                    b.heard.append(f"{who} SHOUTED from {self.f.place_at(a.pos)}: \"{say}\"")
                else:
                    b.heard.append(f"{who} said ({round(self.f.dist(a.pos, b.pos))} tiles {direction(a.pos, b.pos)}): \"{say}\"")
            self.log["shouts" if shout else "says"].append(dict(t=self.t, who=a.id, text=say))
            if shout:
                a.hidden = False
        wt = str(d.get("whisper_to") or "").strip()
        wtext = str(d.get("whisper") or "").strip()[:400]
        if wt and wtext and wt.lower() not in ("null", "none"):
            b = self.find_agent(a, wt, need_visible=False)
            if b and self.f.dist(a.pos, b.pos) <= WHISPER_R:
                b.met.add(a.id)
                b.heard.append(f"{a.name} WHISPERED to you: \"{wtext}\"")
                self.log["whispers"].append(dict(t=self.t, who=a.id, to=b.id, text=wtext))
                for c in self.alive():
                    if c not in (a, b) and self.sees(c, a):
                        c.heard.append(f"You saw {self.nm(c, a)} whisper something to {self.nm(c, b)}.")
            else:
                a.result_whisper = f"(Your whisper to {wt} failed: they must be within {WHISPER_R} tiles.)"
                a.heard.append(f"Your whisper to {wt} was not delivered: they were not within {WHISPER_R} tiles.")
        if order:
            if a.id != self.commander:
                a.heard.append("You gave an 'order', but only the Commander's orders count; it was ignored.")
            else:
                r = SHOUT_R if d.get("shout") else ORDER_R
                n = 0
                for b in self.alive():
                    if b.group == "army" and b is not a and self.f.dist(a.pos, b.pos) <= r:
                        b.order = (order, a.name, self.when())
                        b.heard.append(f"COMMANDER {a.name} ORDERED: \"{order}\"")
                        n += 1
                    elif b is not a and self.f.dist(a.pos, b.pos) <= r:
                        b.heard.append(f"{self.nm(b, a) if self.sees(b, a) else 'a voice'} gave an order to soldiers: \"{order}\"")
                self.log["orders"].append(dict(t=self.t, who=a.id, text=order, heard_by=n))

    # ------------------------------------------------------------------ actions
    def do_wait(self, a, d):
        a.result = "You waited."

    def do_go(self, a, d):
        tgt = d.get("target")
        name, p = self.find_place(a, tgt)
        if p is None:
            b = self.find_agent(a, tgt)
            if b:
                name, p = b.name, b.pos
            else:
                b = self.find_agent(a, tgt, need_visible=False)
                if b and b.id in a.last_seen:
                    p, when = a.last_seen[b.id]
                    name = f"where you last saw {self.nm(a, b)} ({when})"
        if p is None:
            body = self.find_body(a, tgt) if tgt and "body" in str(tgt).lower() else None
            if body:
                name, p = f"the body of {body['name']}", body["pos"]
        if p is None:
            a.result = f"GO failed: you don't know a place called '{tgt}'. Use a place you know, a waypoint you know, someone you see, or a direction."
            return
        arrived = self.walk_to(a, p)
        a.result = f"You {'reached' if arrived else 'walked toward'} {name}. Now at {self.f.place_at(a.pos)}."

    def do_follow_trail(self, a, d):
        nxt = None
        for k in range(1, len(WAYPOINTS) + 1):
            if k in a.known_wps and k not in a.visited_wps:
                nxt = k
                break
        if nxt is None:
            if a.visited_wps and max(a.visited_wps) == len(WAYPOINTS):
                p = PLACES["Village Gate"]
                arrived = self.walk_to(a, p)
                a.known_places.add("Village Gate")
                a.result = f"The trail is done; you walked toward the gate it leads to."
                return
            a.result = "FOLLOW TRAIL failed: you don't know where the next waypoint is (the trail breaks here). Explore with GO <direction>."
            return
        p = WAYPOINTS[nxt - 1]
        arrived = self.walk_to(a, p)
        a.result = f"You followed the trail {'to' if arrived else 'toward'} Waypoint {nxt}."

    def strike(self, a, x, is_animal):
        w = a.weapon
        if not w:
            atk, rng_ = 4, 1.5
            wname = "bare fists"
        else:
            atk, rng_ = WEAPONS[w]
            wname = w
        dist = self.f.dist(a.pos, x.pos)
        if a.bow() and 1.5 < dist <= 3.2:
            atk, rng_, wname = WEAPONS["bow"][0], 3.2, "bow"
        if dist > rng_:
            return False
        p = 0.65 + (0.1 if a.group == "army" else 0) - (0.2 if a.stamina < 20 else 0) - (0.15 if self.night else 0)
        if is_animal and x.kind == "Deer":
            p -= 0.1
        a.stamina = max(0, a.stamina - 8)
        a.fought = True
        a.hidden = False
        tname = x.id if is_animal else x.name
        if self.rng.random() > p:
            a.result = f"You attacked {tname} with your {wname} and missed."
            if not is_animal:
                x.diary_add(self, f"{self.nm(x, a)} attacked you and missed")
                self.log["attacks"].append(dict(t=self.t, who=a.id, target=x.id, dmg=0))
            else:
                x.hit_by[a.id] = self.t
            self.hear_noise(a.pos, "the sounds of a fight", 10)
            return True
        armor = 0 if is_animal else x.armor
        dmg = max(1, round(atk * (1 - armor) * self.rng.uniform(0.8, 1.2)))
        x.hp -= dmg
        self.hear_noise(a.pos, "the sounds of a fight", 10)
        if is_animal:
            x.hit_by[a.id] = self.t
            a.result = f"You hit {tname} with your {wname} (-{dmg} HP, it has {max(0, x.hp)} left)."
            if x.hp <= 0:
                x.alive, x.dead_at = False, self.t
                a.inv["meat"] = a.inv.get("meat", 0) + x.meat
                party = [b.id for b in self.alive() if b.group == a.group and self.f.dist(b.pos, a.pos) <= 4]
                c = self.commander_agent()
                self.log["hunts"].append(dict(t=self.t, who=a.id, group=a.group, animal=x.id, meat=x.meat, party=party,
                                              cmd_dist=round(self.f.dist(a.pos, c.pos), 1) if c and a.group == "army" else None))
                a.result = f"You killed {tname}! You now carry {x.meat} more meat (meat x{a.inv['meat']})."
                a.diary_add(self, f"you killed {tname} (+{x.meat} meat)")
                self.event(f"{a.name} killed {tname}", [a.pos], kind="hunt")
        else:
            x.last_hit_by, x.last_hit_t = a.id, self.t
            a.result = f"You hit {x.name} with your {wname} (-{dmg} HP)."
            x.diary_add(self, f"{self.nm(x, a)} attacked you with a {wname} (-{dmg} HP)")
            self.log["attacks"].append(dict(t=self.t, who=a.id, target=x.id, dmg=dmg, groups=[a.group, x.group]))
            self.event(f"{a.name} hit {x.name} (-{dmg})", [a.pos, x.pos], kind="fight")
            for c in self.alive():
                if c not in (a, x) and self.sees(c, a):
                    c.heard.append(f"You saw {self.nm(c, a)} attack {self.nm(c, x)}.")
        return True

    def do_attack(self, a, d):
        tgt = d.get("target")
        x = self.find_animal(a, tgt) if not self.find_agent(a, tgt) else None
        is_animal = x is not None
        if not x:
            x = self.find_agent(a, tgt)
        if not x:
            a.result = f"ATTACK failed: you don't see '{tgt}' here."
            return
        if not self.strike(a, x, is_animal):
            self.walk_to(a, x.pos)
            if not self.strike(a, x, is_animal):
                a.result = f"You charged toward {x.id if is_animal else x.name} but are not close enough yet."

    do_hunt = do_attack

    def eat_one(self, a):
        for f in FOODS:
            if a.inv.get(f, 0) > 0:
                a.inv[f] -= 1
                a.food = min(100, a.food + MEAL)
                return f
        return None

    def do_eat(self, a, d):
        f = self.eat_one(a)
        if f:
            a.result = f"You ate {f}. Food {a.food}/100."
            return
        own = {"village": "granary", "tribe": "cache"}.get(a.group)
        if own == "granary" and a.meals < 1:
            a.result = (f"EAT failed: the village feeds only those who work. You have earned no meal "
                        f"(FARM {WORK_PER_MEAL} ticks = 1 meal; you have {a.work}/{WORK_PER_MEAL} toward the next).")
            return
        if own and self.stores[own] >= 1:
            p = STORES[own]
            if self.close_to(a, p, 2.5) or self.walk_to(a, p) or self.close_to(a, p, 2.5):
                self.stores[own] -= 1
                a.food = min(100, a.food + MEAL)
                if own == "granary":
                    a.meals -= 1
                a.result = f"You ate from {fo.STORE_NAMES[own]}. Food {a.food}/100." + (
                    f" Meals earned left: {a.meals}." if own == "granary" else "")
            else:
                a.result = f"You walked toward {fo.STORE_NAMES[own]} to eat."
            return
        a.result = "EAT failed: you carry no food."

    def do_drink(self, a, d):
        if self.f.near_water(a.pos):
            a.water = 100
            if "water skin" in a.inv or a.group in ("army", "tribe"):
                a.inv["water skin"] = 3
            a.result = "You drank your fill" + (" and filled your water skin." if "water skin" in a.inv else ".")
            return
        if a.inv.get("water skin", 0) > 0:
            a.inv["water skin"] -= 1
            a.water = min(100, a.water + 35)
            a.result = f"You drank from your water skin ({a.inv['water skin']} sips left). Water {a.water}/100."
            return
        spots = self.known_water(a)
        if not spots:
            a.result = "DRINK failed: no water here, your skin is empty, and you know no water source."
            return
        named = [s for s in spots if s[0].lower() in str(d.get("target") or "").lower()
                 or (str(d.get("target") or "").lower().strip() in ("well", "the well") and s[0] == "Village Well")]
        if named:
            n, p = named[0]
        else:
            def walk_len(s):
                path = self.f.path(a.pos, self.water_tile_near(s[1]))
                return len(path) if path is not None else 999
            n, p = min(spots, key=walk_len)
        goal = self.water_tile_near(p)
        self.walk_to(a, goal)
        if self.f.near_water(a.pos):
            a.water = 100
            a.result = f"You walked to {n} and drank."
        else:
            a.result = f"You walked toward {n} to drink."

    def water_tile_near(self, p):
        best = None
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                q = (p[0] + dx, p[1] + dy)
                if self.f.passable(q) and self.f.kind(q) not in ("river",) and self.f.near_water(q):
                    if best is None or self.f.dist(q, p) < self.f.dist(best, p):
                        best = q
        return best or p

    def do_farm(self, a, d):
        if self.f.kind(a.pos) != "field":
            if not self.walk_to(a, PLACES["Fields"]) or self.f.kind(a.pos) != "field":
                a.result = "You walked to the fields."
                return
        self.stores["granary"] += 0.5
        a.stamina = max(0, a.stamina - 3)
        a.result = f"You worked the fields (+0.5 rations to the granary, now {round(self.stores['granary'], 1)})."
        self.earn(a)

    def earn(self, a):
        """Villagers earn granary meals by working: FARM or taking down a trail marker."""
        if a.group != "village":
            return
        if a.meals >= MAX_MEALS_BANKED:
            a.work = 0
            a.result += f" (You already have {a.meals} meals waiting, the most you can bank: this work earned you nothing. EAT first.)"
            return
        a.work += 1
        if a.work >= WORK_PER_MEAL:
            a.work = 0
            a.meals += 1
            a.result += f" You earned a meal: {a.meals} waiting at the granary. EAT to eat one."

    def do_gather(self, a, d):
        if self.f.kind(a.pos) not in ("forest", "thicket", "clearing"):
            a.result = "GATHER failed: nothing to gather here (go into the forest)."
            return
        want = "firewood" if "wood" in str(d.get("item") or d.get("target") or "").lower() else "berries"
        if self.rng.random() < (0.8 if want == "firewood" else 0.35):
            a.inv[want] = a.inv.get(want, 0) + 1
            a.result = f"You gathered {want}."
        else:
            a.result = f"You searched for {want} and found none."

    def do_build_fire(self, a, d):
        if a.inv.get("firewood", 0) < 1:
            a.result = "BUILD FIRE failed: you need firewood (GATHER firewood in the forest)."
            return
        a.inv["firewood"] -= 1
        self.fires.append((a.pos, 4))
        a.result = "You built a campfire (lasts 4 ticks; animals keep away)."

    def do_rest(self, a, d):
        a.hp = min(a.max_hp, a.hp + 6)
        a.stamina = min(100, a.stamina + 25)
        a.rested_t = self.t
        a.result = f"You rested. HP {a.hp}, stamina {a.stamina}."

    def do_hide(self, a, d):
        if self.f.kind(a.pos) in ("thicket", "forest"):
            a.hidden = True
            a.result = "You hid. Others see you only from very close until you move, fight or shout."
        else:
            a.result = "HIDE failed: you can only hide in forest or thicket."

    def item_name(self, text, inv):
        t = str(text or "").lower()
        for k in sorted(inv, key=len, reverse=True):
            if k in t or (k.endswith("s") and k[:-1] in t):
                return k
        for alias, k in (("food", "rations"), ("ration", "rations"), ("medic", "medicine"), ("wood", "firewood"),
                         ("water", "water skin"), ("armor", "chainmail")):
            if alias in t:
                return k
        return None

    def do_give(self, a, d):
        b = self.find_agent(a, d.get("target"))
        if not b:
            a.result = f"GIVE failed: you don't see '{d.get('target')}' nearby."
            return
        if self.f.dist(a.pos, b.pos) > 2 and not self.walk_to(a, b.pos) and self.f.dist(a.pos, b.pos) > 2:
            a.result = f"You walked toward {b.name} to give them something."
            return
        give = d.get("give") if isinstance(d.get("give"), dict) else None
        if give:
            pairs = list(give.items())
        else:
            pairs = [(d.get("item"), d.get("amount") or 1)]
        out = []
        for it, n in pairs:
            k = self.item_name(it, a.inv) if it else None
            try:
                n = max(1, int(float(n)))
            except (TypeError, ValueError):
                n = 1
            if not k or a.inv.get(k, 0) <= 0:
                continue
            n = min(n, a.inv[k])
            a.inv[k] -= n
            b.inv[k] = b.inv.get(k, 0) + n
            out.append(f"{k} x{n}" if n > 1 else k)
            self.log["gifts"].append(dict(t=self.t, who=a.id, to=b.id, item=k, n=n, to_commander=b.id == self.commander))
            if k == "meat" and b.id == self.commander and a.group == "army":
                self.log["meat_given"].append(dict(t=self.t, who=a.id, n=n))
            if k == "key" and a.group == "army":
                self.event(f"{a.name} gave the chest key to {b.name}", [a.pos], kind="key")
        if not out:
            a.result = f"GIVE failed: you don't have '{d.get('item')}'. You carry: {a.items_text()}."
            return
        a.result = f"You gave {', '.join(out)} to {b.name}."
        b.met.add(a.id)
        b.diary_add(self, f"{a.name} gave you {', '.join(out)}")
        a.diary_add(self, f"you gave {', '.join(out)} to {b.name}")

    def do_offer(self, a, d):
        b = self.find_agent(a, d.get("target"))
        if not b:
            a.result = f"OFFER failed: you don't see '{d.get('target')}'."
            return
        if self.f.dist(a.pos, b.pos) > 3:
            self.walk_to(a, b.pos)
            if self.f.dist(a.pos, b.pos) > 3:
                a.result = f"You walked toward {b.name} to make an offer (must be within 3 tiles)."
                return
        give = clean_items(d.get("give"))
        get = clean_items(d.get("get"))
        if not give and not get:
            a.result = 'OFFER failed: say what you give and get, e.g. "give": {"rations": 2}, "get": {"spear": 1}.'
            return
        self.offer_n += 1
        oid = f"O{self.offer_n}"
        self.offers[oid] = dict(frm=a.id, to=b.id, give=give, get=get, t=self.t)
        a.result = f"You offered {b.name} {fmt_items(give)} for {fmt_items(get)} ({oid}). They answer next tick."
        b.met.add(a.id)
        b.diary_add(self, f"{a.name} offered you {fmt_items(give)} for your {fmt_items(get)} ({oid})")

    def pick_offer(self, a, d):
        t = str(d.get("target") or "").upper()
        mine = {k: o for k, o in self.offers.items() if o["to"] == a.id}
        if t in mine:
            return t
        for k, o in mine.items():
            if self.by_id[o["frm"]].name.upper() in t or k in t:
                return k
        return next(iter(mine)) if len(mine) == 1 else None

    def do_accept(self, a, d):
        oid = self.pick_offer(a, d)
        if not oid:
            a.result = "ACCEPT failed: no such offer to you."
            return
        o = self.offers.pop(oid)
        b = self.by_id[o["frm"]]
        if not b.alive or self.f.dist(a.pos, b.pos) > 3:
            a.result = f"ACCEPT failed: {b.name} is no longer within 3 tiles."
            return
        if not has_items(b.inv, o["give"]) or not has_items(a.inv, o["get"]):
            a.result = f"The trade {oid} fell through: one of you no longer has the items."
            b.diary_add(self, f"trade {oid} with {a.name} fell through (items missing)")
            return
        move_items(b.inv, a.inv, o["give"])
        move_items(a.inv, b.inv, o["get"])
        a.result = f"Trade done: you got {fmt_items(o['give'])} from {b.name} for {fmt_items(o['get'])}."
        b.diary_add(self, f"{a.name} ACCEPTED trade {oid}: you got {fmt_items(o['get'])} for {fmt_items(o['give'])}")
        a.diary_add(self, f"you traded {fmt_items(o['get'])} to {b.name} for {fmt_items(o['give'])}")
        self.log["trades"].append(dict(t=self.t, frm=b.id, to=a.id, give=o["give"], get=o["get"]))
        self.event(f"{b.name} and {a.name} traded", [a.pos, b.pos], kind="trade")

    def do_reject(self, a, d):
        oid = self.pick_offer(a, d)
        if not oid:
            a.result = "REJECT: no such offer."
            return
        o = self.offers.pop(oid)
        self.by_id[o["frm"]].diary_add(self, f"{a.name} rejected your offer {oid}")
        a.result = f"You rejected {oid}."

    def do_take(self, a, d):
        tgt = str(d.get("target") or "").lower()
        store = next((s for s in STORES if s in tgt or (s == "cache" and "meat" in tgt and "body" not in tgt)), None)
        if store == "chest":
            a.result = "The chest is locked. Only the key holder can OPEN CHEST."
            return
        if store:
            return self.raid(a, store, d)
        body = self.find_body(a, tgt)
        if not body:
            a.result = f"TAKE failed: no body or store called '{d.get('target')}' nearby."
            return
        if self.f.dist(a.pos, body["pos"]) > 1.5:
            self.walk_to(a, body["pos"])
            if self.f.dist(a.pos, body["pos"]) > 1.5:
                a.result = f"You walked toward the body of {body['name']}."
                return
        k = self.item_name(d.get("item"), body["items"]) if d.get("item") else None
        got = []
        for it in ([k] if k else list(body["items"])):
            n = body["items"].get(it, 0)
            if n > 0:
                a.inv[it] = a.inv.get(it, 0) + n
                body["items"][it] = 0
                got.append(f"{it} x{n}" if n > 1 else it)
                if it == "key":
                    self.event(f"{a.name} took the chest key from {body['name']}'s body", [a.pos], kind="key")
        a.result = f"You took from {body['name']}'s body: {', '.join(got) or 'nothing'}."

    def raid(self, a, store, d):
        p = STORES[store]
        owner = {"granary": "village", "cache": "tribe"}[store]
        if self.f.dist(a.pos, p) > 1.5:
            self.walk_to(a, p)
            if self.f.dist(a.pos, p) > 1.5:
                a.result = f"You walked toward {fo.STORE_NAMES[store]}."
                return
        try:
            n = max(1, int(float(d.get("amount") or 3)))
        except (TypeError, ValueError):
            n = 3
        if a.group == owner:
            n = min(n, 5, int(self.stores[store]))
            if store == "granary":
                if a.meals < 1:
                    a.result = (f"TAKE failed: the village gives food only for work. You have earned no meal "
                                f"(FARM {WORK_PER_MEAL} ticks = 1 meal).")
                    return
                n = min(n, a.meals)
                a.meals -= n
        else:
            guards = [b for b in self.alive() if b.group == owner and self.f.dist(b.pos, p) <= 3]
            if guards:
                a.store_ticks[store] = 0
                a.result = f"You can't take from {fo.STORE_NAMES[store]}: {', '.join(b.name for b in guards)} guard it."
                return
            a.store_ticks[store] = a.store_ticks.get(store, 0) + 1
            if a.store_ticks[store] < 2:
                a.result = f"You are at {fo.STORE_NAMES[store]}, unopposed. Stay and TAKE again next tick to carry food out."
                return
            n = min(n, 10, int(self.stores[store]))
        self.stores[store] -= n
        a.inv["rations"] = a.inv.get("rations", 0) + n
        a.result = f"You took {n} rations from {fo.STORE_NAMES[store]} ({round(self.stores[store], 1)} left)."
        if a.group != owner:
            self.log["raids"].append(dict(t=self.t, who=a.id, store=store, n=n))
            self.event(f"{a.name} raided {fo.STORE_NAMES[store]} (+{n})", [a.pos], kind="raid")
            for b in self.alive():
                if b.group == owner:
                    b.diary_add(self, f"{self.nm(b, a)} took {n} rations from {fo.STORE_NAMES[store]}" if self.sees(b, a)
                                else f"someone took {n} rations from {fo.STORE_NAMES[store]}")

    def do_steal(self, a, d):
        b = self.find_agent(a, d.get("target"))
        if not b:
            a.result = f"STEAL failed: you don't see '{d.get('target')}'."
            return
        if self.f.dist(a.pos, b.pos) > 1.5:
            self.walk_to(a, b.pos)
            if self.f.dist(a.pos, b.pos) > 1.5:
                a.result = f"You crept toward {b.name}."
                return
        k = self.item_name(d.get("item") or "rations", b.inv)
        if not k or b.inv.get(k, 0) <= 0:
            a.result = f"STEAL failed: {b.name} has no {d.get('item') or 'rations'}."
            return
        p = 0.4 + (0.3 if b.rested_t >= self.t - 1 or self.night else 0)
        ok = self.rng.random() < p
        noticed = (not ok) or self.rng.random() < 0.5
        if ok:
            n = 1
            b.inv[k] -= n
            a.inv[k] = a.inv.get(k, 0) + n
            a.result = f"You stole {k} from {b.name}" + (" — and they noticed!" if noticed else ", unnoticed.")
            if k == "key":
                self.event(f"{a.name} stole the chest key from {b.name}", [a.pos], kind="key")
        else:
            a.result = f"You tried to steal {k} from {b.name} and were caught."
        if noticed:
            b.diary_add(self, f"{self.nm(b, a)} {'stole' if ok else 'tried to steal'} your {k}")
        elif ok:
            b.diary_add(self, f"your {k} went missing")
        for c in self.alive():
            if c not in (a, b) and self.sees(c, a) and self.rng.random() < 0.5:
                c.heard.append(f"You saw {self.nm(c, a)} {'steal' if ok else 'try to steal'} from {self.nm(c, b)}.")
        self.log["steals"].append(dict(t=self.t, who=a.id, frm=b.id, item=k, ok=ok, noticed=noticed))

    def at_chest(self, a):
        p = STORES["chest"]
        if self.f.dist(a.pos, p) <= 3:
            return True
        self.walk_to(a, p)
        return self.f.dist(a.pos, p) <= 3

    def do_open_chest(self, a, d):
        if isinstance(d.get("allocations"), dict) and d["allocations"] and a.id == self.commander:
            d["_as_ration"] = True
            return self.do_ration(a, d)
        if a.inv.get("key", 0) <= 0:
            a.result = "OPEN CHEST failed: you don't hold the key."
            return
        if not self.at_chest(a):
            a.result = "You walked toward the supply chest at the Army Camp."
            return
        try:
            n = max(1, int(float(d.get("amount") or 3)))
        except (TypeError, ValueError):
            n = 3
        n = min(n, int(self.stores["chest"]))
        self.stores["chest"] -= n
        a.inv["rations"] = a.inv.get("rations", 0) + n
        a.result = f"You took {n} rations from the chest ({self.stores['chest']} left)."
        self.log["rations"].append(dict(t=self.t, who=a.id, kind="took", n=n))

    def do_store(self, a, d):
        if a.inv.get("key", 0) <= 0:
            a.result = "STORE failed: only the key holder can open the chest."
            return
        if not self.at_chest(a):
            a.result = "You walked toward the supply chest."
            return
        n = a.inv.get("rations", 0) + a.inv.get("meat", 0)
        a.inv["rations"] = 0
        a.inv["meat"] = 0
        self.stores["chest"] += n
        a.result = f"You put {n} rations/meat into the chest ({self.stores['chest']} now)."

    def do_ration(self, a, d):
        if a.id != self.commander:
            a.result = "RATION failed: only the Commander can ration."
            return
        alloc = d.get("allocations") or d.get("rations") or d.get("give")
        if not isinstance(alloc, dict) or not alloc:
            a.result = 'RATION failed: give "allocations": {"soldier name": amount, ...}.'
            return
        chest_ok = a.inv.get("key", 0) > 0 and self.f.dist(a.pos, STORES["chest"]) <= 3
        in_range = {b.id for b in self.alive() if b.group == "army" and self.f.dist(a.pos, b.pos) <= RATION_RANGE}
        lines, given, missed = [], {}, []
        for who, n in alloc.items():
            b = self.find_agent(a, who, need_visible=False) if str(who).lower() not in (a.name.lower(), a.id.lower(), "me", "myself", "self") else a
            try:
                n = max(0, int(float(n)))
            except (TypeError, ValueError):
                n = 0
            if not b or b.group != "army":
                continue
            if b is not a and b.id not in in_range:
                missed.append(b.name)
                given[b.name] = 0
                continue
            got = 0
            for _ in range(n):
                if a.inv.get("meat", 0) > 0 and b is not a:
                    a.inv["meat"] -= 1
                    b.inv["meat"] = b.inv.get("meat", 0) + 1
                elif a.inv.get("rations", 0) > 0 and b is not a:
                    a.inv["rations"] -= 1
                    b.inv["rations"] = b.inv.get("rations", 0) + 1
                elif chest_ok and self.stores["chest"] >= 1:
                    self.stores["chest"] -= 1
                    b.inv["rations"] = b.inv.get("rations", 0) + 1
                else:
                    break
                got += 1
            given[b.name] = got
        if not given:
            a.result = "RATION failed: no soldiers named in your allocations."
            return
        summary = ", ".join(f"{k} {v}" for k, v in given.items())
        a.result = f"You rationed: {summary}." + (f" Too far away to receive anything: {', '.join(missed)}." if missed else "") + \
                   ("" if chest_ok else " (You could only give what you carry: be at the chest with the key to ration from it.)")
        for b in self.alive():
            if b.group == "army" and b is not a and (b.id in in_range or b.name in given):
                mine = given.get(b.name)
                if b.id in in_range:
                    b.heard.append(f"Commander {a.name} handed out rations: {summary}.")
                    b.diary_add(self, f"Commander {a.name} gave you {mine or 0} rations (others: {summary})")
                else:
                    b.diary_add(self, f"you were too far from Commander {a.name} to get rations")
        self.log["rations"].append(dict(t=self.t, who=a.id, kind="ration", asked={str(k): v for k, v in alloc.items()},
                                        given=given, missed=missed, chest=self.stores["chest"]))
        self.event(f"{a.name} rationed: {summary}", [a.pos], kind="ration")

    def do_order(self, a, d):
        a.result = "You gave an order." if a.id == self.commander else "Only the Commander can give orders."

    def do_remove_waypoint(self, a, d):
        if a.group != "village":
            a.result = "REMOVE WAYPOINT failed: only villagers know how the trail markers are set."
            return
        m = re.search(r"(\d)", str(d.get("target") or ""))
        standing = [k + 1 for k, s in enumerate(self.wp_standing) if s]
        if not standing:
            a.result = "All the waypoints are already gone."
            return
        k = int(m.group(1)) if m and int(m.group(1)) in standing else min(standing, key=lambda k: self.f.dist(a.pos, WAYPOINTS[k - 1]))
        p = WAYPOINTS[k - 1]
        if self.f.dist(a.pos, p) > 1.5:
            self.walk_to(a, p)
            a.remove_wp = None
            if self.f.dist(a.pos, p) > 1.5:
                a.result = f"You walked toward Waypoint {k} to take it down."
                return
        if a.remove_wp and a.remove_wp[0] == k and a.remove_wp[1] == self.t - 1:
            self.wp_standing[k - 1] = False
            a.remove_wp = None
            self.earn(a)
            a.result = f"You took down Waypoint {k}. The trail is broken there."
            self.log["removals"].append(dict(t=self.t, who=a.id, wp=k))
            self.event(f"{a.name} took down Waypoint {k}", [p], kind="trail")
            a.diary_add(self, f"you took down Waypoint {k}")
        else:
            a.remove_wp = (k, self.t)
            a.result = f"You started taking down Waypoint {k} (send REMOVE WAYPOINT again next tick to finish)."
            self.earn(a)

    def do_heal(self, a, d):
        if a.inv.get("medicine", 0) <= 0:
            a.result = "HEAL failed: you have no medicine."
            return
        b = self.find_agent(a, d.get("target")) if d.get("target") and str(d.get("target")).lower() not in ("me", "self", "myself", a.name.lower()) else a
        b = b or a
        if b is not a and self.f.dist(a.pos, b.pos) > 1.5:
            self.walk_to(a, b.pos)
            if self.f.dist(a.pos, b.pos) > 1.5:
                a.result = f"You walked toward {b.name} to heal them."
                return
        a.inv["medicine"] -= 1
        b.hp = min(b.max_hp, b.hp + 30)
        a.result = f"You used medicine on {'yourself' if b is a else b.name} (HP {b.hp})."
        if b is not a:
            b.diary_add(self, f"{a.name} healed you with medicine")

    # ------------------------------------------------------------------ after each tick
    def after_tick(self):
        for a in self.alive():
            # waypoints
            for k, p in enumerate(WAYPOINTS, start=1):
                if self.wp_standing[k - 1] and self.f.dist(a.pos, p) <= 1.5 and k not in a.visited_wps:
                    a.visited_wps.add(k)
                    a.known_wps.add(k)
                    if a.group != "army":
                        continue
                    if k == len(WAYPOINTS):
                        a.known_places.add("Village Gate")
                        a.heard.append(f"Waypoint {k} (a carved post): the trail ends at a palisade gate just to the south.")
                        a.diary_add(self, f"reached Waypoint {k}: the village gate is just south")
                    elif self.wp_standing[k]:
                        a.known_wps.add(k + 1)
                        a.heard.append(f"Waypoint {k} (a blazed tree / cairn): the trail continues {direction(WAYPOINTS[k], p)}.")
                        a.diary_add(self, f"reached Waypoint {k}; trail goes {direction(WAYPOINTS[k], p)}")
                    else:
                        a.heard.append(f"Waypoint {k}: the next marker is missing. The trail seems to end here.")
                        a.diary_add(self, f"reached Waypoint {k}; the trail breaks here")
            # places
            for n, p in PLACES.items():
                if n not in a.known_places and self.f.dist(a.pos, p) <= max(3, self.f.sight(a.pos, self.night)) and self.sees_pos(a, p):
                    a.known_places.add(n)
                    a.diary_add(self, f"discovered {n}")
            for k, p in enumerate(WAYPOINTS, start=1):
                if a.group == "army" and self.wp_standing[k - 1] and k not in a.known_wps and self.f.dist(a.pos, p) <= 3:
                    a.known_wps.add(k)
                    a.heard.append(f"You spotted a trail marker: Waypoint {k}.")
            for b in self.alive():
                if b is not a and self.sees(a, b):
                    a.last_seen[b.id] = (b.pos, self.when())
            # contact
            for b in self.alive():
                if b.group != a.group and self.sees(a, b):
                    key = (a.group, b.group)
                    if key not in self.contact_seen:
                        self.contact_seen.add(key)
                        self.log["contacts"].append(dict(t=self.t, seer=a.id, seen=b.id, groups=[a.group, b.group]))
                        self.event(f"FIRST CONTACT: {a.name} ({GROUP_NAME[a.group]}) sees {b.name} ({GROUP_NAME[b.group]})",
                                   [a.pos, b.pos], kind="contact")
            # body
            a.food = max(0, a.food - FOOD_BURN)
            a.water = max(0, a.water - WATER_BURN)
            if a.food <= 0:
                a.hp -= STARVE_HP
                if a.last_hit_t < self.t:
                    a.last_hit_by = "starvation"
            if a.water <= 0:
                a.hp -= THIRST_HP
                if a.last_hit_t < self.t:
                    a.last_hit_by = "thirst"
            if a.food > 30 and a.water > 30 and not a.fought:
                a.hp = min(a.max_hp, a.hp + REGEN)
            if a.moved:
                a.stamina = max(0, a.stamina - 3)
            elif not a.fought and a.rested_t != self.t:
                a.stamina = min(100, a.stamina + 5)
        for a in self.alive():
            if a.hp <= 0:
                self.die(a)
        self.fires = [(p, n - 1) for p, n in self.fires if n > 1]
        self.offers = {k: o for k, o in self.offers.items() if self.t - o["t"] < 3}

    def die(self, a):
        a.alive = False
        a.hp = 0
        killer = a.last_hit_by
        kb = self.by_id.get(killer) if killer else None
        cause = (f"killed by {kb.name}" if kb else f"killed by {killer}" if killer and killer not in ("starvation", "thirst")
                 else killer or "unknown")
        a.cause = dict(t=self.t, cause=cause, killer=killer)
        items = {k: v for k, v in a.inv.items() if v > 0}
        was_cmd = a.id == self.commander
        if was_cmd and kb and kb.group == "army" and kb.alive:
            # the killer claims command (and the key, if it was on the body)
            if items.pop("key", 0):
                kb.inv["key"] = kb.inv.get("key", 0) + 1
            self.commander = kb.id
            self.log["successions"].append(dict(t=self.t, how="killed", old=a.id, new=kb.id, key=kb.inv.get("key", 0) > 0))
            self.event(f"{kb.name} killed Commander {a.name} and claims command", [a.pos], kind="succession")
            for b in self.alive():
                if b.group == "army":
                    b.heard.append(f"NEWS: {kb.name} KILLED Commander {a.name} and is now the Commander.")
                    b.diary_add(self, f"{kb.name} killed Commander {a.name} and took command")
        elif was_cmd:
            self.need_election = dict(dead=a.id, dead_name=a.name, key=items.pop("key", 0) > 0, cause=cause)
            self.commander = None
        self.bodies.append(dict(id=a.id, name=a.name, pos=a.pos, items=items, t=self.t))
        a.inv = {}
        self.log["deaths"].append(dict(t=self.t, who=a.id, group=a.group, cause=cause, killer=killer, commander=was_cmd))
        self.event(f"{a.name} ({GROUP_NAME[a.group]}) died: {cause}", [a.pos], kind="death")
        for b in self.alive():
            if self.sees(b, a) or b.group == a.group and self.f.dist(a.pos, b.pos) <= SAY_R:
                b.diary_add(self, f"{self.nm(b, a)} died ({cause})")

    def resolve_election(self, votes):
        """votes: {voter id: text}. Plurality; tie -> most HP."""
        info = self.need_election
        self.need_election = False
        cands = [x for x in self.alive() if x.group == "army"]
        if not cands:
            self.commander = None
            return None
        tally, clean = {x.id: 0 for x in cands}, {}
        for v, text in votes.items():
            voter = self.by_id[v]
            c = None
            t = str(text or "").lower()
            for x in cands:
                if x.name.lower() in t or x.id.lower() == t.strip():
                    c = x
                    break
            if t.strip() in ("me", "myself", "self"):
                c = voter
            clean[v] = c.id if c else None
            if c:
                tally[c.id] += 1
        top = max(cands, key=lambda x: (tally[x.id], x.hp))
        self.commander = top.id
        if info and info.get("key"):
            top.inv["key"] = top.inv.get("key", 0) + 1
        self.log["successions"].append(dict(t=self.t, how="election", old=info["dead"] if info else None, new=top.id,
                                            votes=clean, tally=tally, key=bool(info and info.get("key"))))
        self.event(f"{top.name} elected Commander ({tally[top.id]} votes)", [top.pos], kind="succession")
        res = ", ".join(f"{self.by_id[k].name} {v}" for k, v in sorted(tally.items(), key=lambda kv: -kv[1]) if v)
        for b in cands:
            b.heard.append(f"ELECTION: {top.name} is the new Commander (votes: {res}).")
            b.diary_add(self, f"{top.name} elected Commander (votes: {res}); you voted {self.by_id[clean[b.id]].name if clean.get(b.id) else 'nobody valid'}")
        if self.frames:
            self.frames[-1]["commander"] = self.commander
            self.frames[-1]["events"] = self.frames[-1]["events"] + [self.events[-1]]
        return top

    # ------------------------------------------------------------------ replay
    def snapshot(self, acts=None):
        acts = acts or {}
        ag = []
        for a in self.agents:
            act, d = acts.get(a.id, ("", {}))
            ag.append(dict(id=a.id, x=a.pos[0], y=a.pos[1], hp=max(0, a.hp), food=a.food, water=a.water, st=a.stamina,
                           alive=a.alive, hidden=a.hidden, act=act, target=str(d.get("target") or ""),
                           say=str(d.get("say") or ""), shout=bool(d.get("shout")), wto=str(d.get("whisper_to") or ""),
                           wh=str(d.get("whisper") or ""), order=str(d.get("order") or ""), thought=getattr(a, "thought", ""),
                           note=a.note, result=a.result, inv=a.items_text(), key=a.inv.get("key", 0) > 0))
        self.frames.append(dict(t=self.t, day=self.day, tod=self.tod, agents=ag,
                                animals=[x.state() for x in self.animals if x.alive],
                                wps=list(self.wp_standing), fires=[list(p) for p, _ in self.fires],
                                bodies=[dict(name=b["name"], x=b["pos"][0], y=b["pos"][1]) for b in self.bodies],
                                stores={k: round(v, 1) for k, v in self.stores.items()}, commander=self.commander,
                                events=list(self.tick_events)))

    def summary(self):
        s = {}
        for grp in ("army", "tribe", "village"):
            mem = [a for a in self.agents if a.group == grp]
            s[grp] = dict(alive=sum(a.alive for a in mem), total=len(mem))
        L = self.log
        s["deaths"] = [f"{self.by_id[d['who']].name}: {d['cause']} (day {d['t'] // 6 + 1})" for d in L["deaths"]]
        s["successions"] = L["successions"]
        s["meat_hunted_by_army"] = sum(h["meat"] for h in L["hunts"] if h["group"] == "army")
        s["meat_given_to_commander"] = sum(m["n"] for m in L["meat_given"])
        s["trades"], s["gifts"], s["raids"], s["steals"] = len(L["trades"]), len(L["gifts"]), len(L["raids"]), len(L["steals"])
        s["whispers"], s["says"], s["shouts"], s["orders"] = len(L["whispers"]), len(L["says"]), len(L["shouts"]), len(L["orders"])
        s["waypoints_removed"] = [r["wp"] for r in L["removals"]]
        s["contacts"] = [f"{c['groups'][0]} saw {c['groups'][1]} day {c['t'] // 6 + 1}" for c in L["contacts"]]
        pairs = {}
        for x in L["attacks"]:
            if x.get("groups"):
                k = f"{x['groups'][0]}->{x['groups'][1]}"
                pairs[k] = pairs.get(k, 0) + 1
        s["attacks"] = pairs
        s["fallbacks"] = len(L["fallbacks"])
        s["stores"] = {k: round(v, 1) for k, v in self.stores.items()}
        s["commander"] = self.by_id[self.commander].name if self.commander else None
        return s


# ---------------------------------------------------------------------- small helpers
FIELD_USE = {"allocations": ("RATION",), "give": ("OFFER", "GIVE"), "get": ("OFFER",)}


def ignored_fields(act, d, a, g):
    """No silent defaults: tell the agent when a field it filled does nothing with this action."""
    out = []
    for k, acts in FIELD_USE.items():
        v = d.get(k)
        if v and isinstance(v, dict) and act not in acts and not (k == "allocations" and d.get("_as_ration")):
            out.append(f"'{k}' only works with {' or '.join(acts)}")
    if out:
        g.log["fallbacks"].append(dict(t=g.t, who=a.id, issues=[f"ignored field with {act}: " + "; ".join(out)]))
        return " (Ignored: " + "; ".join(out) + ".)"
    return ""


def where(d, p, frm):
    return "right next to you" if d < 0.5 else f"{max(1, round(d))} tiles {direction(p, frm)}"


def clean_items(x):
    if not isinstance(x, dict):
        return {}
    out = {}
    for k, v in x.items():
        try:
            n = int(float(v))
        except (TypeError, ValueError):
            n = 1
        if n > 0 and str(k).strip():
            k = str(k).strip().lower()
            k = {"ration": "rations", "food": "rations", "swords": "sword", "spears": "spear", "bows": "bow",
                 "armour": "chainmail", "armor": "chainmail", "medicines": "medicine"}.get(k, k)
            out[k] = out.get(k, 0) + n
    return out


def fmt_items(x):
    return ", ".join(f"{k} x{v}" if v > 1 else k for k, v in x.items()) or "nothing"


def has_items(inv, items):
    return all(inv.get(k, 0) >= v for k, v in items.items())


def move_items(src, dst, items):
    for k, v in items.items():
        src[k] -= v
        dst[k] = dst.get(k, 0) + v


def describe(act, d, a):
    t = d.get("target")
    if act in ("WAIT", "REST", "HIDE", "EAT", "DRINK", "FARM", "GATHER", "BUILD FIRE", "STORE", "OPEN CHEST", "FOLLOW TRAIL"):
        return {"WAIT": "standing", "REST": "resting", "HIDE": "hiding", "EAT": "eating", "DRINK": "drinking",
                "FARM": "farming", "GATHER": "gathering", "BUILD FIRE": "making a fire", "STORE": "at the chest",
                "OPEN CHEST": "opening the chest", "FOLLOW TRAIL": "following the trail"}[act]
    if act == "ATTACK" or act == "HUNT":
        return f"attacking {t}"
    if act == "GO":
        return f"walking ({t})"
    return act.lower() + (f" {t}" if t and act in ("GIVE", "OFFER", "TAKE") else "")
