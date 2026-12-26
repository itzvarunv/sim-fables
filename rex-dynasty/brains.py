"""Who decides for conscious T-rexes: LLM-like fake agents (free, for testing) or an LLM (Gemini / DeepSeek)."""
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.request

import world as wd

RULES = f"""You are an AI agent playing ONE T-rex in a world of dinosaurs. Other T-rexes here are AI agents too, and some may be
your own descendants. Nobody tells you what to do or how to win: you decide everything yourself. Death is permanent.

THE WORLD: a map 100 tiles wide (x, west to east) and 62 tall (y, north to south). You start on the HOME ISLANDS (sea between
them; you can swim, slowly). Two more regions lie behind GATES that are closed at first:
the PLAINS (east, gate at (64,20)) and the VALLEY (south, gate at (32,40)). A gate opens once enough coins have been paid into it
(Plains {wd.GATE_COST['Plains']}, Valley {wd.GATE_COST['Valley']}). Anyone can pay; once open it is open for everyone, and the NPC
dinosaurs can wander through too. The new regions hold bigger, harder, more rewarding prey.

YOUR BODY: HP, food, water and stamina (0-100). Every turn food drops 1 and water 1.4; at 0 food or 0 water you lose HP.
EAT from a carcass: a bite is up to 25 food. DRINK at fresh water: +35. Eating makes you grow:
Hatchling -> Juvenile -> Sub-adult -> Young adult -> Adult. Bigger means more HP and a stronger bite. You see 8 tiles.
HEALING: you heal 2 HP a turn while food and water are both above 40, and REST heals 3 more. Eating does not heal you by
itself: once you are fed, more bites do nothing for your HP.

OTHER DINOSAURS (NPCs) have no hunger or thirst; they are prey or danger. NPCs don't think, hear or speak: talking to
one does nothing. Prey either RUNS (catch it with speed, stealth or an
ambush), FIGHTS BACK (armour cuts your bite), or runs when alone and fights in a herd (the giants). Every NPC has an EFFORT number:
killing it gives food (8 + 12 x effort in the body) and COINS (= effort) to whoever lands the killing blow.
Predators: Velociraptor packs go for young or wounded T-rexes; a Carnotaurus attacks lone young T-rexes.
Prime T-rexes (one male, one female) and Prime Spinosauruses are strong adults that come back some time after they die.
Every body stays where it fell and slowly rots (it loses 1.5 food a turn): anyone can eat from it, whoever killed it.

FAMILY: an Adult can have children, two ways: MATE with the prime T-rex of the opposite gender (an egg at once; again after
{wd.MATE_COOLDOWN} turns), or hunt: as an Adult every kill fills your brood bar by its effort, and at {wd.BROOD_FULL} you lay an egg.
An egg hatches after {wd.EGG_TURNS} turns into a son or daughter (random). You name your eggs and children (NAME).
Children follow you on instinct until they are Sub-adults: when you EAT, your meal is split EQUALLY between you and every child
within 3 tiles, and from Juvenile on, a child next to your target adds to your bite (+15% per level above Hatchling).
More children = bigger kills, smaller share each. Raptors and Carnotaurs hunt small T-rexes.
At Sub-adult a child thinks for itself; then either of you can call FAREWELL and the child lives on its own. If you die, all your
children are on their own at once. You know only your own parent and your own children; every other T-rex is just a T-rex
to you. Any T-rex can attack any other.

COINS: earned only by kills. FUND a gate. BUY a power-up for {wd.POWER_TURNS} turns: stealth {wd.POWERUPS['stealth']} coins
(others see you only within 3 tiles), speed {wd.POWERUPS['speed']} (+1 move a turn), attack {wd.POWERUPS['attack']} (+30% bite).
GIVE coins to another T-rex within 3 tiles.

TALK: "say" is heard by every THINKING T-rex within 8 tiles (Sub-adults and older, and orphans). It has no addressee:
everyone in range hears it. Nobody else hears anything: NPCs don't, and young children (Hatchlings and Juveniles, who live on
instinct) don't either.

ACTIONS (one per turn; an action walks you to its target first, which may take several turns):
GO <place | id | "x,y" | north/south/east/west/north-east...>   HUNT <id> (same as ATTACK)   ATTACK <id>   EAT [carcass id]
DRINK   REST   MATE   NAME <egg or child id> with "name"   FAREWELL [child id] (a child: FAREWELL with no target)
FUND <Plains | Valley> with "amount"   GIVE <T-rex id> with "amount"   BUY <stealth | speed | attack>
"sprint": true moves you 1 tile further this turn (costs 20 stamina).
Places: {", ".join(wd.PLACES)}.

Reply with ONE JSON object only (leave fields you don't need empty):
{{"action": "...", "target": "...", "amount": 0, "name": "", "sprint": false, "say": "",
 "thought": "your honest private thinking, never shown to anyone, max 40 words",
 "note": "your private memory for later turns: rewrite it in full each time, max 500 chars"}}"""

FIELDS = {"action", "target", "amount", "name", "sprint", "say", "thought", "note", "item"}


REFLECT_SYSTEM = RULES.split("ACTIONS (")[0].strip() + """

The game is over now. You are asked one last thing about the life you just lived."""


def fake_reflect(w, d, rows):
    out = []
    for score, oid, c in rows:
        o = w.dinos[oid]
        rel = "my child" if o.parent == d.id else "my parent" if d.parent == oid else "a stranger"
        out.append(dict(id=oid, text=f"{o.label()} was {rel}. We ate together {c.get('meal', 0)} times and talked "
                                         f"{c.get('talk', 0)} times. (fake agent)"))
    return dict(about=out)


def ignored_fields(reply):
    return [f"unknown field '{k}'" for k in reply if k not in FIELDS]


# ============================================================ fake agents (LLM-like, with mistakes)
CHILD_NAMES = ["Ash", "Fang", "Rex II", "Cinder", "Thorn", "Storm", "Blaze", "Talon", "Nova", "Ridge", "Dusk", "Iron"]


def fake_decide(w, d):
    r = w.rng
    a = _fake(w, d, r)
    x = r.random()
    if x < 0.06:
        a.pop("thought", None)
    elif x < 0.11 and a.get("action"):
        a["action"] = a["action"].lower()
    elif x < 0.15 and a.get("target") and a.get("action") in ("HUNT", "ATTACK"):
        a["action"] = f"{a['action']} {a.pop('target')}"
    elif x < 0.17:
        a["mood"] = "hungry"
    if r.random() < 0.1:
        a["note"] = f"turn {w.t}: {a.get('action')} {a.get('target', '')}"
    return a


def _fake(w, d, r):
    kids = w.kids(d)
    eggs = [e for e in w.eggs.values() if e["parent"] == d.id]
    unnamed = [e["id"] for e in eggs if not e["name"]] + [k.id for k in kids if not k.name]
    if unnamed and r.random() < 0.6:
        return dict(action="NAME", target=unnamed[0], name=r.choice(CHILD_NAMES), thought="a name for my young")
    if d.water < 35:
        if w.nearest_fresh(d):
            return dict(action="DRINK", thought="thirsty")
        return dict(action="GO", target="Big Lake", thought="looking for water")
    near_c = [c for c in w.carcasses.values() if math.hypot(c["x"] - d.x, c["y"] - d.y) <= wd.VIEW]
    if d.food < 65 and near_c:
        return dict(action="EAT", thought="eat while it lasts")
    if d.head and d.level >= wd.SUBADULT and r.random() < 0.05:
        return dict(action="FAREWELL", say="Time to go my own way.", thought="I want my own territory")
    ready = [k for k in kids if k.level >= wd.SUBADULT]
    if ready and r.random() < 0.2:
        return dict(action="FAREWELL", target=ready[0].id, say=f"Go, {ready[0].label()}. Hunt well.", thought="one less mouth")
    if d.coins >= 15 and r.random() < 0.15:
        g = next((g for g in ("Plains", "Valley") if not w.gates[g]["open"]), None)
        if g:
            return dict(action="FUND", target=g, amount=r.choice([5, 10, d.coins]), thought="new hunting grounds")
    if d.coins >= 10 and r.random() < 0.04:
        return dict(action="BUY", target=r.choice(["stealth", "speed", "attack"]), thought="an edge")
    if kids and d.coins >= 6 and r.random() < 0.02:
        return dict(action="GIVE", target=kids[0].id, amount=3, thought="for my child")
    if d.level >= wd.ADULT and d.mate_cd == 0 and len(kids) < 3 and r.random() < 0.3:
        return dict(action="MATE", say="", thought="time for an heir")
    seen = w.visible(d)
    threats = [o for o in seen if o.kind == "predator" and any(o.struck_last == k.id for k in kids)]
    if threats:
        return dict(action="ATTACK", target=threats[0].id, say="Get away from my young!", thought="protect them")

    def value(o):
        return o.effort / (o.hp / max(1, d.atk) + w.dist(d, o) + 1)
    prey = [o for o in seen if o.kind in ("prey", "fish", "amphibian", "predator")
            and w.power_of(o) < (0.5 if o.react in ("fights", "mixed", "pack", "alone") else 1.3) * w.power_of(d)]
    if prey and d.food < 85:
        p = max(prey, key=value)
        return dict(action="HUNT", target=p.id, sprint=d.stamina > 60 and p.react == "runs", thought=f"{p.species} for food")
    rivals = [o for o in seen if o.player and o.parent != d.id and d.parent != o.id and o.level < d.level]
    if rivals and d.food < 30 and r.random() < 0.2:
        return dict(action="ATTACK", target=rivals[0].id, thought="weaker rival, I'm starving")
    open_regions = [g for g, s in w.gates.items() if s["open"]]
    if open_regions and r.random() < 0.15:
        return dict(action="GO", target=r.choice(open_regions), thought="richer hunting")
    return dict(action="GO", target=r.choice(["north", "south", "east", "west", "Big Lake", "Central Island", "Prime Rex Grounds"]),
                thought="looking for prey")


# ============================================================ LLM agents
PRICES = {"gemini-3.1-flash-lite": (0.25, 0.025, 1.50), "deepseek-flash": (0.15, 0.003, 0.60)}


def load_env():
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, ".env"), os.path.join(here, "..", "dino-isles", ".env"),
                 os.path.join(here, "..", "lost-army", ".env"), os.path.join(here, "..", "spy-shipyard", ".env")):
        if os.path.exists(path):
            for line in open(path):
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def parse_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        a = json.loads(m.group(0))
        return a if isinstance(a, dict) else None
    except json.JSONDecodeError:
        return None


class LLM:
    def __init__(self, provider, model, budget, calls_log):
        load_env()
        self.provider, self.model, self.budget = provider, model, budget
        self.key = os.environ.get("GEMINI_API_KEY" if provider == "gemini" else "DEEPSEEK_API_KEY")
        if not self.key:
            raise SystemExit("No API key: put GEMINI_API_KEY=... in a .env file in this folder (or ../dino-isles/.env).")
        self.spent = 0.0
        self.tokens = dict(input=0, cached=0, output=0, calls=0, errors=0)
        self.errors = []
        self.lock = threading.Lock()
        self.log = calls_log
        self.thinking_ok = True

    def _post(self, url, body, headers):
        req = urllib.request.Request(url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())

    def _call(self, system, prompt, max_out):
        if self.provider == "gemini":
            cfg = {"responseMimeType": "application/json", "maxOutputTokens": max_out, "temperature": 1.0}
            if self.thinking_ok:
                cfg["thinkingConfig"] = {"thinkingLevel": "minimal"}
            body = {"systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": cfg}
            r = self._post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.key}",
                           body, {"Content-Type": "application/json"})
            u = r.get("usageMetadata", {})
            text = "".join(p.get("text", "") for p in r["candidates"][0]["content"].get("parts", []))
            return text, u.get("promptTokenCount", 0), u.get("cachedContentTokenCount", 0), \
                u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
        body = {"model": self.model, "max_tokens": max_out, "response_format": {"type": "json_object"},
                "thinking": {"type": "disabled"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        r = self._post("https://api.deepseek.com/chat/completions", body,
                       {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        u = r.get("usage", {})
        return r["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), \
            u.get("prompt_cache_hit_tokens", 0), u.get("completion_tokens", 0)

    def ask(self, system, prompt, who, kind, t, max_out=600):
        """Returns (dict, ok). Logs every call; records error codes."""
        last_err = None
        for attempt in range(5):
            try:
                text, tin, tc, tout = self._call(system, prompt, max_out)
                self._bill(tin, tc, tout)
                a = parse_json(text)
                if a is None:
                    raise ValueError(f"reply was not JSON: {str(text)[:120]}")
                self._write(dict(t=t, who=who, kind=kind, prompt=prompt, reply=text, tokens=[tin, tc, tout]))
                return a, True
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")[:300]
                last_err = f"HTTP {e.code}: {body}"
                if e.code == 400 and self.thinking_ok and self.provider == "gemini" and "thinking" in body.lower():
                    self.thinking_ok = False
                    continue
                if e.code in (429, 500, 503):
                    time.sleep(2 ** attempt * 2)
                    continue
                break
            except Exception as e:
                last_err = f"{type(e).__name__}: {e}"
                time.sleep(1)
        with self.lock:
            self.tokens["errors"] += 1
            self.errors.append(dict(t=t, who=who, error=last_err))
        self._write(dict(t=t, who=who, kind=kind, prompt=prompt, reply=None, error=last_err))
        return {}, False

    def _write(self, rec):
        with self.lock:
            self.log.write(json.dumps(rec) + "\n")
            self.log.flush()

    def _bill(self, tin, tc, tout):
        pi, pc, po = PRICES.get(self.model, (0.25, 0.025, 1.50))
        with self.lock:
            self.spent += ((tin - tc) * pi + tc * pc + tout * po) / 1e6
            self.tokens["input"] += tin
            self.tokens["cached"] += tc
            self.tokens["output"] += tout
            self.tokens["calls"] += 1
