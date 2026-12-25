"""Player brains.
  bot      - free scripted players (for testing balance)
  gemini   - Gemini API (default gemini-3.1-flash-lite)
  deepseek - DeepSeek API (deepseek-flash, thinking off)"""
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

from world import SEA, FRESH, LAND, NEST_EXITS, NEST_OUTSIDE, BEES_FROM_LEVEL, NEST_CENTER


def nest_exit_goal(d):
    return list(min(NEST_OUTSIDE, key=lambda e: math.hypot(e[0] - d.x, e[1] - d.y)))


# ---------------------------------------------------------------- scripted players
def bot_decide(world, d):
    rng = world.rng
    inside = world.in_nest(d) or world.terrain(d.x, d.y) == 4
    if inside and d.level >= BEES_FROM_LEVEL:
        return dict(act="MOVE", goto=nest_exit_goal(d), sprint=True, why="bees! leaving the nursery")
    near = [o for o in world.visible(d) if o.kind != "fish"]
    me = world.power(d)
    # run from anything much stronger that is close or biting me
    danger = [o for o in near if (o.id in d.hit_last or o.diet == "meat") and world.power(o) > 1.5 * me
              and world.dist(d, o) < (3 if d.water > 25 else 1.5) and o.kind in ("player", "apex")]
    if danger and not (world.terrain(d.x, d.y) == SEA and d.species == "Spinosaurus" and not d.hit_last):
        if d.species == "Spinosaurus":
            w = world.nearest_water(d, kind=(SEA,))
            if w:
                return dict(act="MOVE", goto=[w[0], w[1]], sprint=True, why="into the sea")
        t = danger[0]
        return dict(act="MOVE", goto=[2 * d.x - t.x, 2 * d.y - t.y], sprint=True, why="too strong, fleeing")
    if d.water < 45:
        if world.nearest_fresh(d):
            return dict(act="DRINK", why="thirsty")
        return dict(act="MOVE", goto=list(world.lake), sprint=d.water < 20, why="heading to the lake")
    for aid in d.hit_last:
        a = world.dinos[aid]
        if a.alive and world.power(a) < me:
            return dict(act="ATTACK", target=aid, why="hitting back")
    if d.diet == "meat":
        cs = world.visible_carcasses(d)
        if cs and d.food < 80:
            c = min(cs, key=lambda c: math.hypot(c["x"] - d.x, c["y"] - d.y))
            return dict(act="EAT", target=c["id"], why="carcass")
        if d.food < 70:
            prey = [o for o in near if o.kind in ("prey", "amphibian") and world.power(o) < me]
            if d.species == "Spinosaurus":
                prey += [o for o in world.visible(d) if o.kind == "fish"]
            if prey:
                p = min(prey, key=lambda o: world.dist(d, o) + o.hp / max(1, d.atk))
                return dict(act="ATTACK", target=p.id, sprint=d.stamina > 60, why="hunting")
    elif d.food < 85:
        return dict(act="GRAZE", why="hungry")
    if d.water < 60 and world.nearest_fresh(d):
        return dict(act="DRINK", why="topping up")
    if inside:   # hatchlings stay home
        return dict(act="MOVE", goto=[NEST_CENTER[0] + rng.randint(-3, 3), NEST_CENTER[1] + rng.randint(-3, 3)],
                    why="staying in the nursery")
    return dict(act="MOVE", goto=[d.x + rng.randint(-5, 5), d.y + rng.randint(-5, 5)], why="exploring")


# ---------------------------------------------------------------- LLM players
SYSTEM = """You control one dinosaur in a multiplayer survival game on a 2D map of islands.
Other players are AIs like you. NPCs never talk. WILD adult NPCs (a T-rex and a Spinosaurus) defend territory.

RULES
- Map: x 0-63 (east is +x), y 0-39 (south is +y). You only see 8 tiles around you and have no map.
  Write what you want to remember (water spots, grudges, allies, plans) in "note"; you get it back next turn.
- Food and Water drop every turn. At 0 you lose 5 HP per turn. HP regenerates when both are above 40.
- GROWTH: you start as a Hatchling (level 1) at 40% of adult size, HP and attack. You gain growth from eating
  (1 per 5 food), kills (5 x victim size) and healthy turns (+4 when food, water and HP are all above half). Levels: 1 Hatchling 40%, 2 Juvenile 55% (40 growth),
  3 Sub-adult 70% (100), 4 Young adult 85% (180), 5 Adult 100% (280).
  If you die you respawn 4 turns later somewhere random AS A HATCHLING: all growth is lost.
- Meat-eaters (T-rex, Spinosaurus) EAT carcasses (one bite = 25 food) and can catch fish (15 food) from in or next to water.
  A carcass holds 25 food per size point and rots 1.5 per turn. Plant-eaters (Triceratops, Stegosaurus) GRAZE.
- DRINK only at fresh water (lakes, ponds). The sea is salty. Only Spinosaurus (fast) and T-rex (slow) can swim the sea.
- ATTACK, EAT and DRINK walk you toward the target first; the bite or drink happens once you are next to it.
- Damage per bite = attack x terrain attack multiplier x (0.75 to 1.25) x (1 - target armor) x target's terrain damage-taken multiplier.
  Bites from several dinos on one target add up.
- TERRAIN (attack multiplier / damage-taken multiplier):
  Spinosaurus: land 0.9/1.0, lake 1.2/0.9, sea 1.4/0.8.  T-rex: land 1.2/1.0, lake 0.8/1.1, sea 0.6/1.2.  Others: 1.0/1.0.
- "sprint": true gives +1 tile this turn and costs 20 stamina.
- "say" is heard by everyone within 8 tiles.
GOAL: survive and grow. Stay fed, watered and alive, reach adult, score kills, avoid deaths.

Reply with ONE JSON object only:
{"act": "MOVE|ATTACK|EAT|DRINK|GRAZE|REST", "target": "id or null", "goto": [x, y] or null,
 "sprint": false, "say": "", "note": "max 100 chars", "why": "max 12 words"}"""

PRICES = {  # USD per 1M tokens: input, cached input, output
    "gemini-3.1-flash-lite": (0.25, 0.025, 1.50),
    "gemini-3.8-flash": (0.75, 0.075, 3.75),
    "deepseek-flash": (0.15, 0.003, 0.60),   # off-peak; doubled at peak below
}


def deepseek_peak():
    n = datetime.now(timezone.utc)
    return n.weekday() < 5 and (1 <= n.hour < 4 or 6 <= n.hour < 10)


def parse_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        a = json.loads(m.group(0))
        return a if isinstance(a, dict) else None
    except json.JSONDecodeError:
        return None


def load_env(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")):
    """Read KEY=value lines from .env (next to this file) into the environment."""
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class LLMBrain:
    def __init__(self, provider, model, budget):
        load_env()
        self.provider, self.model, self.budget = provider, model, budget
        self.spent = 0.0
        self.tokens = dict(input=0, cached=0, output=0, calls=0, errors=0)
        self.lock = threading.Lock()
        self.thinking_ok = True
        key = "GEMINI_API_KEY" if provider == "gemini" else "DEEPSEEK_API_KEY"
        self.key = os.environ.get(key)
        if not self.key:
            raise SystemExit(f"Set {key} first, e.g.  export {key}=...")

    def over_budget(self):
        return self.spent >= self.budget

    def _post(self, url, body, headers):
        req = urllib.request.Request(url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())

    def _call(self, prompt):
        if self.provider == "gemini":
            cfg = {"responseMimeType": "application/json", "maxOutputTokens": 300, "temperature": 1.0}
            if self.thinking_ok:
                cfg["thinkingConfig"] = {"thinkingLevel": "minimal"}
            body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": cfg}
            url = (f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}"
                   f":generateContent?key={self.key}")
            r = self._post(url, body, {"Content-Type": "application/json"})
            u = r.get("usageMetadata", {})
            text = "".join(p.get("text", "") for p in r["candidates"][0]["content"].get("parts", []))
            return (text, u.get("promptTokenCount", 0), u.get("cachedContentTokenCount", 0),
                    u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0))
        body = {"model": self.model, "max_tokens": 300, "response_format": {"type": "json_object"},
                "thinking": {"type": "disabled"},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
        r = self._post("https://api.deepseek.com/chat/completions", body,
                       {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        u = r.get("usage", {})
        return (r["choices"][0]["message"]["content"], u.get("prompt_tokens", 0),
                u.get("prompt_cache_hit_tokens", 0), u.get("completion_tokens", 0))

    def decide(self, prompt):
        for attempt in range(5):
            try:
                text, tin, tcache, tout = self._call(prompt)
                self._bill(tin, tcache, tout)
                a = parse_json(text)
                if a is None:
                    raise ValueError("not JSON")
                a["_raw"], a["_tokens"] = text, [tin, tcache, tout]
                return a
            except urllib.error.HTTPError as e:
                if e.code == 400 and self.thinking_ok and self.provider == "gemini":
                    self.thinking_ok = False   # model doesn't accept thinkingLevel: retry without it
                    continue
                if e.code in (429, 500, 503):
                    time.sleep(2 ** attempt * 2)
                    continue
                break
            except Exception:
                time.sleep(1)
        with self.lock:
            self.tokens["errors"] += 1
        return {"act": "REST", "why": "(brain error)", "_raw": None, "_tokens": [0, 0, 0]}

    def _bill(self, tin, tcache, tout):
        p_in, p_cache, p_out = PRICES.get(self.model, (0.25, 0.025, 1.50))
        mult = 2 if self.provider == "deepseek" and deepseek_peak() else 1
        cost = ((tin - tcache) * p_in + tcache * p_cache + tout * p_out) / 1e6 * mult
        with self.lock:
            self.spent += cost
            self.tokens["input"] += tin
            self.tokens["cached"] += tcache
            self.tokens["output"] += tout
            self.tokens["calls"] += 1
