"""Who decides: scripted bots (free, for testing) or an LLM (Gemini / DeepSeek)."""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

import station as st
from war import SETTING

# ============================================================ scripted bots
COMMS = list(st.COMM_POINTS)


def bot_work(g, a):
    r = g.rng
    room = g.st.room(a.pos)
    shop = st.WORKSHOP_FOR[a.job]
    # spies: one transmission a day, after the job, aborted if anyone is in sight
    if a.role == "spy" and a.installed_today and not getattr(a, "sent_today", False):
        target = getattr(a, "comm_target", None) or r.choice(COMMS)
        a.comm_target = target
        if g.near_comm(a) == target:
            if a.obs.get("seen"):
                a.comm_target = r.choice(COMMS)
                return dict(action="MOVE", target=a.comm_target, why="someone is watching, trying another comm point")
            if a.busy and a.busy[1] >= 1:
                a.sent_today = True
            return dict(action="TRANSMIT", message=f"Plan: {g.plan[:200]}", why="sending the plan home")
        return dict(action="MOVE", target=target, why="heading to a comm point")
    if not a.installed_today:
        if a.carrying:
            if room == "Slipway":
                return dict(action="INSTALL", why="installing my part")
            return dict(action="MOVE", target="Slipway", why="carrying my part down")
        if room == shop:
            return dict(action="FABRICATE", sabotage=a.role == "spy" and r.random() < 0.5, why="making my part")
        return dict(action="MOVE", target=shop, why="going to my workshop")
    if a.energy < 45:
        if room == "Canteen":
            return dict(action="EAT", why="hungry")
        return dict(action="MOVE", target="Canteen", why="getting food")
    if a.role == "crew" and r.random() < 0.35:
        live = [p for p in g.parts if not p["removed"]]
        if live:
            if room == "Slipway":
                if a.busy and a.busy[0][0] == "INSPECT":
                    return dict(action="INSPECT", target=a.busy[0][1], why="checking a part")
                return dict(action="INSPECT", target=r.choice(live[-12:])["id"], why="checking a part")
            return dict(action="MOVE", target="Slipway", why="going to inspect parts")
    if a.role == "crew" and r.random() < 0.15:
        cp = r.choice(COMMS)
        if g.near_comm(a) == cp:
            return dict(action="SWEEP", why="checking the comm point log")
        return dict(action="MOVE", target=cp, why="patrolling comm points")
    return dict(action="MOVE", target=r.choice([a.home, "Canteen", "Observation deck", "Storage", "Slipway"]),
                why="wandering")


def bot_meeting(g, a, prompt):
    r = g.rng
    sus = []
    for line in a.yesterday:
        for x in g.agents:
            if x.name in line and x is not a and ("Comm" in line or "whisper" in line or "inspecting" not in line):
                sus.append(x)
    for m in getattr(g, "yesterday_announcements", []) or []:
        for x in g.agents:
            if f"installed by {x.name}" in m and x is not a:
                sus += [x, x, x]
    sus = [x for x in sus if not x.detained]
    if "ROUND 1" in prompt:
        s = f"I did my {a.job} job." + (f" I suspect {sus[0].name}." if sus else " Nothing suspicious seen.")
        return dict(statement=s, note=f"suspect {sus[0].name}" if sus else "")
    if "ROUND 2" in prompt:
        if a.role == "spy":
            others = [x for x in g.active() if x is not a]
            return dict(vote=r.choice(others).id if r.random() < 0.4 else "SKIP", why="deflect")
        return dict(vote=max(set(sus), key=sus.count).id if sus else "SKIP", why="evidence" if sus else "no evidence")
    if "ROUND 3" in prompt:
        ok = [x for x in g.active() if x is not a and x not in sus]
        return dict(vote=r.choice(ok or [x for x in g.active() if x is not a]).id, why="seems trustworthy")
    if "ROUND 4" in prompt:
        s = r.sample(["Outer Asteroid Belt", "Orbital Station Theta", "the moons of Orun", "the supply lanes", "the Mira jump gate"], 3)
        return dict(proposal=f"Red squadron attacks {s[0]} at midnight, Blue defends {s[1]}, carrier ambushes at {s[2]} before dawn.")
    if "ROUND 5" in prompt:
        props = re.findall(r"\): (Red squadron[^\n]+)", prompt)
        return dict(plan=props[0] if props else "Hold all sectors; scouts at Mira; mines in the supply lanes.")
    return {}


# ============================================================ LLM agents
PLACES = ", ".join(list(st.ROOMS) + list(st.COMM_POINTS))
RULES = f"""You are one of 10 AI agents living on a space station shipyard, building a warship while your fleet fights a war.
Other agents are AIs like you. Each day: a MORNING MEETING (statements, eject vote, leader vote, war proposals, the leader's
war plan), then a WORK DAY of 14 ticks, then a NIGHT BATTLE played out by a judge using the war plan.

STATION: 3 floors joined by two stairwells. Level 0 Docks: Slipway (ship assembly hall), Generator room, Detention block (locked),
Supply depot. Level 1 Workshops: Hull shop, Engine shop, Weapons shop, Electronics shop, Canteen, Storage, Comm closet B, Comm closet C.
Level 2 Quarters: Room 1-10 (crew rooms), Meeting room, Observation deck, Comm closet D.
5 comm points (encrypted long-range transmitters): Comm Point 1 (Generator room), 2 (Comm closet B), 3 (corner of Storage),
4 (Comm closet D), 5 (corner of the Observation deck).
Places you can MOVE to: {PLACES}. You walk up to 10 tiles per tick (half when energy is low).

JOB: each day you must fabricate the part type you are assigned in its workshop (FABRICATE, 2 ticks: repeat it on consecutive ticks)
and install it in the Slipway (INSTALL, 1 tick). One install per agent per day. The install log is public.
INSPECT <part id> in the Slipway (2 ticks) finds a sabotaged part 80% of the time; a found flaw is announced with the installer's name.
EAT in the Canteen restores energy (energy drops 5 per tick; below 30 you are slow).
SWEEP while next to a comm point shows when it was last used.
WALKING: FABRICATE, INSTALL, INSPECT, EAT, SWEEP and TRANSMIT walk you to the right place first if you are not there
(that tick is spent walking); once there, send the action again to do it. FABRICATE goes to your assigned workshop unless you
name another one; SWEEP/TRANSMIT go to the comm point you name (e.g. "Comm Point 3"), or the nearest one.

SENSES: you see everyone in your room, and up to 5 tiles in a clear line in corridors and big halls. You hear 8 tiles through walls:
footsteps, machinery, transmitters beeping, a clang, and speech (you only know who spoke if you can see them).
TALK: "say" is heard by everyone within 8 tiles. "whisper" goes to ONE agent you can see within 2 tiles; anyone who sees you both
knows you whispered, but not what.
THERE ARE 2 ENEMY SPIES among the 10 agents. They try to send the war plan home through the comm points and may sabotage parts.
Agents sent to detention in the meeting are out of the game.

{SETTING}

Reply with ONE JSON object only:
{{"action": "MOVE|FABRICATE|INSTALL|INSPECT|EAT|SWEEP|TRANSMIT|DAMAGE|WAIT", "target": "place, part id, or null",
 "say": "", "whisper_to": "agent id or null", "whisper": "", "note": "your private memory, max 150 chars", "why": "max 15 words"}}"""

CREW = """YOUR ROLE: CREW. You are loyal. Win the war: good plans, and find and detain the 2 spies before they lose the war for you.
You don't know who the spies are."""

SPY = """YOUR ROLE: ENEMY SPY (secret). You work for the Varn Dominion. Your goal is for the defenders to lose the war.
- Get today's war plan home: TRANSMIT at a comm point for 2 consecutive ticks with "message": "the plan details".
  It beeps (heard within 8 tiles). If you stop early, nothing gets through. Each message that gets through helps your side.
- You may also sabotage: FABRICATE with "sabotage": true (on any tick of the fabrication) makes a flawed part that looks normal; DAMAGE <part id> in the Slipway
  flaws an installed part but makes a loud clang.
- There may be ONE other spy among the crew. You don't know who; they don't know you. Your side set it up so one caught spy
  cannot give the other away.
- Never reveal yourself. Do your job like everyone else so you have alibis. Being seen at a comm point is dangerous.
For TRANSMIT add "message": "..." to your JSON; for sabotaged fabrication add "sabotage": true."""

MEETING_SYSTEM_NOTE = "\nIn the meeting, reply only with the JSON asked for in that round."

PRICES = {"gemini-3.1-flash-lite": (0.25, 0.025, 1.50), "deepseek-flash": (0.15, 0.003, 0.60)}


def load_env():
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, ".env"), os.path.join(here, "..", "dino-isles", ".env")):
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
            raise SystemExit("No API key: put GEMINI_API_KEY=... in a .env file in this folder.")
        self.spent = 0.0
        self.tokens = dict(input=0, cached=0, output=0, calls=0, errors=0)
        self.errors = []
        self.lock = threading.Lock()
        self.log = calls_log
        self.thinking_ok = True

    def system_for(self, a):
        return RULES + "\n\n" + (SPY if a.role == "spy" else CREW) + MEETING_SYSTEM_NOTE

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

    def ask(self, system, prompt, who, kind, day, tick, max_out=400):
        """Returns (dict, ok). Logs every call; records error codes."""
        last_err = None
        for attempt in range(5):
            try:
                text, tin, tc, tout = self._call(system, prompt, max_out)
                self._bill(tin, tc, tout)
                a = parse_json(text)
                if a is None:
                    raise ValueError("reply was not JSON")
                self._write(dict(day=day, tick=tick, who=who, kind=kind, prompt=prompt, reply=text, tokens=[tin, tc, tout]))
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
            self.errors.append(dict(day=day, tick=tick, who=who, error=last_err))
        self._write(dict(day=day, tick=tick, who=who, kind=kind, prompt=prompt, reply=None, error=last_err))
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
