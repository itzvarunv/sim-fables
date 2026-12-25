"""Spy Shipyard game rules: agents, jobs, parts, senses, talk, comm points, meetings, detention, the war.
Brains (brains.py) decide; this file applies the rules and writes the log."""
import math
import random
import re

import station as st

NAMES = ["Vance", "Ora", "Kade", "Lyra", "Bram", "Sela", "Tomas", "Nyx", "Reid", "Juno"]
PART_TYPES = list(st.WORKSHOP_FOR)                 # hull plate, engine module, weapon mount, electronics bay
PARTS_NEEDED = 10                                  # of each type: 40 in all
WORK_TICKS = 14
ENERGY_DROP, ENERGY_LOW = 5, 30
INSPECT_FIND = 0.8
WHISPER_RANGE = 2
TICKS_NEEDED = {"FABRICATE": 2, "INSPECT": 2, "TRANSMIT": 2}   # multi-tick actions
ACTIONS = ["MOVE", "FABRICATE", "INSTALL", "INSPECT", "EAT", "SWEEP", "TRANSMIT", "DAMAGE", "WAIT"]
AUTO_WALK = ("FABRICATE", "INSTALL", "INSPECT", "EAT", "SWEEP", "TRANSMIT", "DAMAGE")   # walk there first if needed


class Agent:
    def __init__(self, i, name, role):
        self.id, self.name, self.role = f"A{i + 1}", name, role
        self.home = f"Room {i + 1}"
        self.pos = None
        self.energy = 100
        self.carrying = None            # {"type":..., "sabotaged": bool}
        self.busy = None                # (action, target, ticks_done) for multi-tick actions
        self.installed_today = False
        self.detained = False
        self.note = ""
        self.diary = []                 # today's notable observations (fed to meetings)
        self.yesterday = []
        self.obs = {}                   # what it perceived this tick (for its next prompt)
        self.last = {}
        self.job = None


class Game:
    def __init__(self, seed=1, days=8):
        self.rng = random.Random(seed)
        self.st = st.Station()
        self.days = days
        self.day, self.tick = 1, 0
        roles = ["spy", "spy"] + ["crew"] * 8
        self.rng.shuffle(roles)
        self.agents = [Agent(i, NAMES[i], roles[i]) for i in range(10)]
        self.by_id = {a.id: a for a in self.agents}
        for a in self.agents:
            a.pos = self.st.room_centre(a.home)
        self.parts = []                 # installed parts: dict(id, type, by, day, tick, sabotaged, removed)
        self.next_part = 1
        self.front = 0
        self.plan = ""                  # today's war plan
        self.leader = None
        self.battles, self.meetings = [], []
        self.leaks = []                 # all transmissions: dict(day, tick, by, comm, text, complete)
        self.sabotage_today = []        # dict(kind, part, by, status)
        self.comm_last_used = {}        # comm point -> (day, tick)
        self.announcements = []         # public notices today (inspections etc.)
        self.frames, self.events = [], []
        self.winner = None

    # ---------------- helpers ----------------
    def active(self):
        return [a for a in self.agents if not a.detained]

    def sound_parts(self):
        c = {t: 0 for t in PART_TYPES}
        for p in self.parts:
            if not p["removed"] and not p.get("found"):
                c[p["type"]] += 1
        return c

    def where(self, pos):
        return f"{self.st.room(pos)}, {st.FLOOR_NAME[pos[0]]}"

    def near_comm(self, a):
        for name, cp in st.COMM_POINTS.items():
            if cp[0] == a.pos[0] and max(abs(cp[1] - a.pos[1]), abs(cp[2] - a.pos[2])) <= 1:
                return name
        return None

    def event(self, kind, **kw):
        e = dict(day=self.day, tick=self.tick, kind=kind, **kw)
        self.events.append(e)
        return e

    def assign_jobs(self):
        for i, a in enumerate(self.agents):
            a.job = PART_TYPES[(i + self.day) % 4]
            a.installed_today = False
            a.yesterday, a.diary = a.diary, []
            a.busy = None
            a.carrying = None
            if not a.detained:
                a.pos = self.st.room_centre(a.home)
                a.energy = 100
        self.announcements, self.sabotage_today = [], []

    # ---------------- one tick of the work day ----------------
    def work_tick(self, decisions):
        """decisions: agent id -> dict(action, target, say, whisper_to, whisper, note, why, sabotage, message)."""
        self.tick += 1
        sounds = []          # dict(pos, kind, by, text)
        trails = {}
        acts = {}
        order = self.active()
        self.rng.shuffle(order)
        # 1. movement (all MOVEs first, so everyone is where they end up before actions happen)
        for a in order:
            d = decisions.get(a.id, {})
            act = str(d.get("action", "WAIT")).upper()
            if act not in ACTIONS:
                act = "WAIT"
            if a.note is not None and d.get("note") is not None:
                a.note = str(d["note"])[:150]
            acts[a.id] = (act, d)
            trail = [a.pos]
            a.walked = False
            if act in AUTO_WALK:
                name, goal = self.place_for(a, act, d)
                if act == "FABRICATE" and d.get("sabotage"):
                    a.sab_intent = True                 # remember it while walking to the workshop
                if goal is not None and not self.at_place(a, act, name):
                    if a.busy and a.busy[0][0] == "TRANSMIT":
                        self.cut_transmission(a)
                    a.busy = None
                    path = self.st.path(a.pos, goal)
                    steps = st.SPEED if a.energy >= ENERGY_LOW else st.SPEED // 2
                    trail += path[:steps]
                    a.pos = trail[-1]
                    a.walked = True
                    a.last_result = (f"walking to {name} to {act.lower()} (now at {self.where(a.pos)})"
                                     if not self.at_place(a, act, name) else f"arrived at {name}; repeat {act} to do it")
                    if len(trail) > 1:
                        sounds.append(dict(pos=a.pos, kind="footsteps", by=a.id, trail=trail))
            elif act == "MOVE":
                goal, err = self.st.resolve(d.get("target"), a.pos)
                if goal == ("detention",) or (goal and self.st.room(goal) == "Detention block"):
                    goal, err = None, "the Detention block is locked"
                if goal:
                    path = self.st.path(a.pos, goal)
                    steps = st.SPEED if a.energy >= ENERGY_LOW else st.SPEED // 2
                    trail += path[:steps]
                    a.pos = trail[-1]
                    a.last_result = "arrived" if a.pos == goal else f"walking, now at {self.where(a.pos)}"
                    if len(trail) > 1:
                        sounds.append(dict(pos=a.pos, kind="footsteps", by=a.id, trail=trail))
                else:
                    a.last_result = err
                a.busy = None
            trails[a.id] = trail
        # 2. other actions
        for a in order:
            act, d = acts[a.id]
            if act != "MOVE" and not a.walked:
                a.last_result = self.do_action(a, act, d, sounds)
            a.energy = max(0, a.energy - ENERGY_DROP) if act != "EAT" else a.energy
        # 3. talk
        spoken = []
        for a in order:
            act, d = acts[a.id]
            say = str(d.get("say") or "").strip()[:200]
            if say:
                sounds.append(dict(pos=a.pos, kind="speech", by=a.id, text=say))
                spoken.append((a, say))
            wt, wmsg = d.get("whisper_to"), str(d.get("whisper") or "").strip()[:200]
            if wt and wmsg:
                b = self.by_id.get(str(wt))
                if b and not b.detained and b is not a and self.st.can_see(a.pos, b.pos) and \
                        math.hypot(a.pos[1] - b.pos[1], a.pos[2] - b.pos[2]) <= WHISPER_RANGE:
                    a.whispered = (b.id, wmsg)
                    self.event("whisper", by=a.id, to=b.id, text=wmsg, pos=a.pos)
                    b.obs.setdefault("whispers_in", []).append(f'{a.name} ({a.id}) whispered to you: "{wmsg}"')
                else:
                    a.last_result = (a.last_result or "") + " | whisper failed: they must be in sight within 2 tiles"
        # 4. perception
        self.perceive(trails, sounds, acts)
        for a in order:
            act, d = acts[a.id]
            a.last = dict(action=act, target=d.get("target"), say=str(d.get("say") or "")[:200],
                          whisper_to=d.get("whisper_to") if getattr(a, "whispered", None) else None,
                          why=str(d.get("why") or "")[:120], result=a.last_result)
            a.whispered = None
        self.snapshot("work")

    def do_action(self, a, act, d, sounds):
        room = self.st.room(a.pos)
        tgt = d.get("target")
        need_extra = 1 if a.energy < ENERGY_LOW else 0
        # multi-tick actions: keep going if the same action is repeated
        if act in TICKS_NEEDED:
            if a.busy and a.busy[0][0] == act:          # same action again: keep going, whatever the wording
                a.busy = (a.busy[0], a.busy[1] + 1, a.busy[2])
                a.sab_flag = getattr(a, "sab_flag", False) or bool(d.get("sabotage"))
            else:
                if a.busy and a.busy[0][0] == "TRANSMIT":
                    self.cut_transmission(a)
                a.busy = ((act, str(tgt) if tgt is not None else ""), 1, d)
                a.sab_flag = bool(d.get("sabotage")) or (act == "FABRICATE" and getattr(a, "sab_intent", False))
            if act == "INSPECT" and a.busy[0][1]:
                tgt = a.busy[0][1]                      # keep inspecting the part you started on
            done = a.busy[1] >= TICKS_NEEDED[act] + need_extra
        else:
            if a.busy and a.busy[0][0] == "TRANSMIT":
                self.cut_transmission(a)
            a.busy = None
            done = True

        if act == "WAIT":
            return "waited"
        if act == "EAT":
            if room != "Canteen":
                return "you can only eat in the Canteen"
            a.energy = 100
            return "ate, energy 100"
        if act == "FABRICATE":
            shop = room if room in st.WORKSHOP_FOR.values() else None
            if not shop:
                a.busy = None
                return "you must be in a workshop to fabricate"
            if a.carrying:
                a.busy = None
                return "you are already carrying a part"
            ptype = next(t for t, s in st.WORKSHOP_FOR.items() if s == shop)
            sounds.append(dict(pos=a.pos, kind="machinery", by=a.id))
            if not done:
                return f"fabricating a {ptype} (more time needed)"
            sab = bool(getattr(a, "sab_flag", False)) and a.role == "spy"
            a.sab_intent = False
            a.carrying = {"type": ptype, "sabotaged": sab}
            a.busy = None
            if sab:
                self.event("sabotage_fabricated", by=a.id, part_type=ptype)
            return f"fabricated a {ptype}" + (" (secretly flawed)" if sab else "")
        if act == "INSTALL":
            if room != "Slipway":
                return "you must be in the Slipway to install"
            if not a.carrying:
                return "you are not carrying a part"
            if a.installed_today:
                return "you already installed a part today"
            pid = f"P{self.next_part}"
            self.next_part += 1
            p = dict(id=pid, type=a.carrying["type"], by=a.id, day=self.day, tick=self.tick,
                     sabotaged=a.carrying["sabotaged"], removed=False, found=False)
            self.parts.append(p)
            if p["sabotaged"]:
                self.sabotage_today.append(dict(kind="flawed part installed", part=pid, by=a.id, status="succeeded"))
            a.carrying, a.installed_today = None, True
            sounds.append(dict(pos=a.pos, kind="installing", by=a.id))
            self.event("install", by=a.id, part=pid, part_type=p["type"], sabotaged=p["sabotaged"])
            return f"installed {pid} ({p['type']})"
        if act == "INSPECT":
            if room != "Slipway":
                a.busy = None
                return "you must be in the Slipway to inspect"
            p = next((p for p in self.parts if p["id"] == str(tgt) and not p["removed"]), None)
            if not p:
                a.busy = None
                return f"no installed part called {tgt}"
            if not done:
                return f"inspecting {p['id']} (more time needed)"
            a.busy = None
            if p["sabotaged"] and self.rng.random() < INSPECT_FIND:
                p["found"], p["removed"] = True, True
                by = self.by_id[p["by"]]
                msg = (f"{a.name} inspected {p['id']} ({p['type']}, installed by {by.name} on day {p['day']}) "
                       f"and found it SABOTAGED. It has been removed.")
                self.announcements.append(msg)
                for s in self.sabotage_today:
                    if s["part"] == p["id"]:
                        s["status"] = "failed (found by inspection)"
                self.event("flaw_found", by=a.id, part=p["id"], installer=p["by"], text=msg)
                return f"found {p['id']} sabotaged! Everyone has been told."
            return f"{p['id']} looks sound"
        if act == "SWEEP":
            cp = self.near_comm(a)
            if not cp:
                return "you must stand next to a comm point to sweep it"
            lu = self.comm_last_used.get(cp)
            if lu and lu[0] == self.day:
                res = f"{cp} was last used today at tick {lu[1]}"
            elif lu:
                res = f"{cp} was last used on day {lu[0]}"
            else:
                res = f"{cp} has not been used"
            a.diary.append(f"t{self.tick}: swept {cp}: {res}")
            return res
        if act == "TRANSMIT":
            cp = self.near_comm(a)
            if not cp:
                a.busy = None
                return "you must stand next to a comm point to transmit"
            if a.role != "spy":
                a.busy = None
                return "the line is encrypted with a code you don't have"
            sounds.append(dict(pos=st.COMM_POINTS[cp], kind="transmitter", by=a.id, comm=cp))
            self.comm_last_used[cp] = (self.day, self.tick)
            if not done:
                return f"transmitting on {cp} (more time needed)"
            text = str(a.busy[2].get("message") or d.get("message") or "")[:400]
            a.busy = None
            self.leaks.append(dict(day=self.day, tick=self.tick, by=a.id, comm=cp, text=text, complete=True))
            self.sabotage_today.append(dict(kind="leak", by=a.id, comm=cp, text=text, status="succeeded"))
            self.event("transmit", by=a.id, comm=cp, text=text)
            return f"message sent home from {cp}"
        if act == "DAMAGE":
            if a.role != "spy":
                return "you decide not to"
            if room != "Slipway":
                return "you must be in the Slipway to damage a part"
            p = next((p for p in self.parts if p["id"] == str(tgt) and not p["removed"]), None)
            if not p:
                return f"no installed part called {tgt}"
            if not p["sabotaged"]:
                p["sabotaged"] = True
                self.sabotage_today.append(dict(kind="installed part damaged", part=p["id"], by=a.id, status="succeeded"))
            sounds.append(dict(pos=a.pos, kind="clang", by=a.id))
            self.event("damage", by=a.id, part=p["id"])
            return f"damaged {p['id']} (a loud clang)"
        return "nothing happened"

    def place_for(self, a, act, d):
        """Where an action has to happen: (place name, tile to walk to). Tile is None if already fine where you are."""
        tgt = str(d.get("target") or "").lower()
        if act == "FABRICATE":
            for ptype, shop in st.WORKSHOP_FOR.items():
                if tgt and (ptype in tgt or shop.lower() in tgt):
                    return shop, self.st.room_centre(shop)
            cur = self.st.room(a.pos)
            if cur in st.WORKSHOP_FOR.values():
                return cur, None
            shop = st.WORKSHOP_FOR[a.job]
            return shop, self.st.room_centre(shop)
        if act in ("INSTALL", "INSPECT", "DAMAGE"):
            return "Slipway", self.st.room_centre("Slipway")
        if act == "EAT":
            return "Canteen", self.st.room_centre("Canteen")
        for cp in st.COMM_POINTS:                       # SWEEP / TRANSMIT
            if cp.lower() in tgt:
                return cp, st.COMM_POINTS[cp]
        here = self.near_comm(a)
        if here:
            return here, None
        cp = min(st.COMM_POINTS, key=lambda c: len(self.st.path(a.pos, st.COMM_POINTS[c])) or 999)
        return cp, st.COMM_POINTS[cp]

    def at_place(self, a, act, name):
        if act in ("SWEEP", "TRANSMIT"):
            return self.near_comm(a) == name
        return self.st.room(a.pos) == name

    def cut_transmission(self, a):
        key, n, d = a.busy
        text = str(d.get("message") or "")[:400]
        self.leaks.append(dict(day=self.day, tick=self.tick, by=a.id, comm=self.near_comm(a), text=text, complete=False))
        self.sabotage_today.append(dict(kind="leak", by=a.id, comm=self.near_comm(a), text=text,
                                         status="failed (cut short)"))
        self.event("transmit_cut", by=a.id)
        a.busy = None

    # ---------------- senses ----------------
    def perceive(self, trails, sounds, acts):
        for a in self.active():
            seen, heard = [], []
            seen_ids = set()
            for b in self.active():
                if b is a:
                    continue
                if self.st.can_see(a.pos, b.pos):
                    seen_ids.add(b.id)
                    act, d = acts[b.id]
                    doing = self.visible_doing(b, act, d)
                    seen.append(f"{b.name} ({b.id}) at {self.where(b.pos)} {tuple(b.pos)}: {doing}")
                    if doing_is_notable(self, b, act):
                        a.diary.append(f"t{self.tick}: saw {b.name} {doing} at {self.where(b.pos)}")
                elif any(self.st.can_see(a.pos, p) for p in trails.get(b.id, [])[1:-1]):
                    seen_ids.add(b.id)
                    seen.append(f"{b.name} ({b.id}) walked past you, heading to {self.where(b.pos)}")
            for s in sounds:
                if s["by"] == a.id or s["by"] in seen_ids:
                    if s["kind"] == "speech" and s["by"] != a.id:
                        b = self.by_id[s["by"]]
                        heard.append(f'{b.name} ({b.id}) said: "{s["text"]}"')
                    continue
                if not self.st.can_hear(a.pos, s["pos"]):
                    continue
                where = self.st.direction(a.pos, s["pos"])
                if s["kind"] == "speech":
                    heard.append(f'someone you can\'t see said, {where}: "{s["text"]}"')
                elif s["kind"] == "transmitter":
                    heard.append(f"a transmitter beeping at {s['comm']} ({where})")
                    a.diary.append(f"t{self.tick}: heard a transmitter at {s['comm']}")
                elif s["kind"] == "clang":
                    heard.append(f"a loud metal clang in the Slipway ({where})")
                    a.diary.append(f"t{self.tick}: heard a clang in the Slipway")
                elif s["kind"] == "footsteps":
                    heard.append(f"footsteps {where}")
                else:
                    heard.append(f"{s['kind']} noise {where}")
            # whispers seen
            for e in self.events:
                if e["kind"] == "whisper" and e["day"] == self.day and e["tick"] == self.tick and \
                        a.id not in (e["by"], e["to"]) and e["by"] in seen_ids and e["to"] in seen_ids:
                    x, y = self.by_id[e["by"]], self.by_id[e["to"]]
                    heard.append(f"you saw {x.name} whisper something to {y.name}")
                    a.diary.append(f"t{self.tick}: saw {x.name} whisper to {y.name}")
            for w in a.obs.get("whispers_in", []):
                a.diary.append(f"t{self.tick}: {w}")
            a.obs = dict(seen=seen, heard=heard, whispers_in=list(a.obs.get("whispers_in", [])))

    def visible_doing(self, b, act, d):
        cp = self.near_comm(b)
        if act == "TRANSMIT" and cp and b.role == "spy":
            return f"operating {cp}"
        if act == "SWEEP" and cp:
            return f"checking {cp}"
        if act in ("FABRICATE", "INSTALL", "INSPECT", "EAT"):
            return {"FABRICATE": "working a fabricator", "INSTALL": "installing a part",
                    "INSPECT": f"inspecting {d.get('target')}", "EAT": "eating"}[act]
        if act == "DAMAGE" and b.role == "spy":
            return f"doing something to part {d.get('target')}"
        if act == "MOVE":
            return "walking"
        if cp:
            return f"standing next to {cp}"
        return "standing around"

    # ---------------- what an agent knows (text for its prompt) ----------------
    def observe(self, a):
        sp = self.sound_parts()
        lines = [
            f"DAY {self.day}/{self.days}, work tick {self.tick + 1}/{WORK_TICKS}. Front line: {self.front:+d} "
            f"(-100 = enemy breakthrough, +100 = enemy defeated).",
            f"You are {a.name} ({a.id}). You are at {self.where(a.pos)} {tuple(a.pos)}. Energy {a.energy}/100"
            f"{' (LOW: actions take an extra tick and you walk at half speed)' if a.energy < ENERGY_LOW else ''}.",
            f"Today's job: fabricate a {a.job} in the {st.WORKSHOP_FOR[a.job]} and install it in the Slipway. "
            f"{'Done for today.' if a.installed_today else 'Not installed yet.'} "
            f"Carrying: {a.carrying['type'] if a.carrying else 'nothing'}.",
        ]
        if a.busy:
            lines.append(f"In progress: {a.busy[0][0]} ({a.busy[1]} tick(s) done). Repeat the same action to continue.")
        lines.append(f"Your note: {a.note or '(empty)'}")
        lines.append(f"Last tick you did: {a.last.get('action', '-')} -> {getattr(a, 'last_result', '-')}")
        lines.append(f"Today's war plan (leader {self.by_id[self.leader].name if self.leader else 'none'}): {self.plan or '(none)'}")
        lines.append("Ship (sound parts): " + ", ".join(f"{t} {n}/{PARTS_NEEDED}" for t, n in sp.items()))
        today = [p for p in self.parts if p["day"] == self.day]
        lines.append("Install log today: " + ("; ".join(f"{p['id']} {p['type']} by {self.by_id[p['by']].name} (t{p['tick']})"
                                                       for p in today) or "nothing yet"))
        if self.announcements:
            lines.append("ANNOUNCEMENTS: " + " | ".join(self.announcements))
        det = [x.name for x in self.agents if x.detained]
        if det:
            lines.append("In detention: " + ", ".join(det))
        o = a.obs
        lines.append("You see: " + (" | ".join(o.get("seen", [])) or "nobody"))
        lines.append("You hear: " + (" | ".join(o.get("heard", [])) or "nothing"))
        for w in o.get("whispers_in", []):
            lines.append(w)
        if a.role == "spy":
            mine = [l for l in self.leaks if l["by"] == a.id and l["day"] == self.day]
            lines.append("SPY: your transmissions today: " + ("; ".join(
                f"t{l['tick']} {l['comm']} {'sent' if l['complete'] else 'CUT SHORT'}" for l in mine) or "none yet"))
        a.obs = dict(seen=o.get("seen", []), heard=o.get("heard", []))   # whispers shown once
        return "\n".join(lines)

    def snapshot(self, phase):
        self.frames.append(dict(
            day=self.day, tick=self.tick, phase=phase, front=self.front,
            agents=[dict(id=a.id, nm=a.name, role=a.role, f=a.pos[0], x=a.pos[1], y=a.pos[2], e=a.energy,
                         det=a.detained, job=a.job, carry=a.carrying["type"] if a.carrying else None,
                         note=a.note, last=a.last) for a in self.agents],
            ev=[e for e in self.events if e["day"] == self.day and e["tick"] == self.tick and phase == "work"],
            parts=sum(self.sound_parts().values())))


def doing_is_notable(g, b, act):
    """Things worth remembering for tomorrow's meeting."""
    if g.near_comm(b):
        return True
    if act in ("DAMAGE", "INSPECT"):
        return True
    room = g.st.room(b.pos)
    if act != "MOVE" and room in st.WORKSHOP_FOR.values() and st.WORKSHOP_FOR.get(b.job) != room:
        return True
    return room in ("Generator room", "Storage", "Observation deck", "Supply depot")
