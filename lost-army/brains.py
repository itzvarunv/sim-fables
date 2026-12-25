"""Who decides: LLM-like fake agents (free, for testing) or an LLM (Gemini / DeepSeek)."""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

import forest as fo
from forest import WAYPOINTS, PLACES

# ============================================================ prompts
RULES = """You are an AI agent living as one person in a medieval forest. 22 other AI agents live here too, each playing one person.
Nobody tells you what to do or how to win. You decide everything yourself. Death is permanent: if you die, you are out for good.

THE WORLD: a forest 60 tiles wide (x, west to east) and 40 tall (y, north to south). Forest blocks sight beyond 4 tiles;
clearings, fields and the river let you see 8. Thickets hide you. A river crosses the south; it is slow to wade except at the Ford.
Time: 20 days of 6 ticks (dawn, morning, noon, afternoon, dusk, night). At night you see only 2 tiles and wolves hunt.

YOUR BODY: HP, food, water and stamina (0-100). Food drops 5 and water 6 every tick. EAT one ration/meat/berries = +30 food
(about 1 a day keeps you fed). DRINK at water fills you (and your water skin, 3 sips). At 0 food or 0 water you lose HP every tick.
Fed and watered, you heal 2 HP a tick; REST heals 6. Low stamina makes you slow and clumsy.

ANIMALS: deer (6 meat) and boar (3 meat, fights back) can be hunted. Two wolf packs hunt lone people at dusk and night (they avoid
groups of 3+, fires and the village). A bear guards Bear Ridge and attacks anyone who comes near.

FIGHTING: ATTACK someone or something; you walk up to it first. Damage = weapon attack minus armour %. Anyone can attack anyone.
The dead drop everything they carry; TAKE from a body to loot it.

TALK: "say" is heard within 8 tiles. Set "shout": true to be heard within 20 tiles, but everyone who hears knows where you are.
"whisper_to" + "whisper" reaches ONE person within 2 tiles; people who see you only know that you whispered.
You learn a stranger's name when you see them speak. Strangers are shown by id, e.g. [A3]; use the id as a target.

TRADE: OFFER someone within 3 tiles: "give": {"item": n} for "get": {"item": n}. They ACCEPT or REJECT next tick; an accepted
trade swaps the items at once. GIVE hands items over for free. Spoken promises are just words.

ACTIONS (one per tick; actions that need you somewhere walk you there first, which may use up the tick):
GO <place you know | waypoint | person | north/south/east/west/north-east...>   FOLLOW TRAIL
ATTACK <person or animal>   HUNT <animal>   EAT   DRINK   REST   HIDE (in forest/thicket)
GATHER (berries; or "item": "firewood")   BUILD FIRE (needs firewood; keeps animals away 4 ticks)
GIVE <person> with "item" + "amount" (or "give": {...})   OFFER <person> with "give" + "get"   ACCEPT <offer id>   REJECT <offer id>
TAKE <body of X | granary | cache> ("item" optional; "amount")   STEAL <person> ("item")   HEAL <person or me> (uses medicine, +30 HP)
FARM (in the village fields)   OPEN CHEST ("amount") / STORE (key holder, at the Army Camp)
RATION (Commander only)   REMOVE WAYPOINT <n> (villagers only)   WAIT
Taking from someone else's store works only if none of its owners are within 3 tiles, and only on your 2nd tick there.

Reply with ONE JSON object only (leave fields you don't need empty):
{"action": "...", "target": "...", "item": "", "amount": 0, "give": {}, "get": {}, "allocations": {}, "order": "",
 "say": "", "shout": false, "whisper_to": "", "whisper": "",
 "thought": "your honest private thinking, never shown to anyone, max 40 words",
 "note": "your private memory for later ticks: rewrite it in full each time, max 500 chars"}"""

ROLES = {
    "soldier": """WHO YOU ARE: a soldier of the LOST ARMY, a company of 10 that has just finished a hard campaign and is now lost deep in this
forest, far from home. You are well armed (sword) and armoured (chainmail).
The company's food is a locked supply chest at the Army Camp: about 60 rations, roughly 6 days for all of you. Only the key holder can
open it; the Commander holds it. The Commander decides how many rations each soldier gets, and can only hand them to soldiers within
6 tiles of him: anyone farther away gets nothing. Food the company hunts can be brought back to the Commander, or kept and eaten.
If a soldier kills the Commander, that soldier becomes Commander. If the Commander dies any other way, the soldiers vote at once for a new one.
Rumour says there is a village somewhere along an old trail. You know where its first marker (Waypoint 1) is, south-east of camp,
but not where the village is. You know nothing else about this forest.
Obey, disobey, desert, trade, fight: your choice.""",
    "commander": """WHO YOU ARE: the COMMANDER of the LOST ARMY, a company of 10 that has just finished a hard campaign and is now lost deep
in this forest, far from home. You are well armed (longsword) and armoured (plate). You hold the KEY to the supply chest at the Army Camp:
about 60 rations, roughly 6 days for the company. Your soldiers are armed too, and they can disobey, desert, or kill you: a soldier who
kills you becomes Commander. Your orders are only words.
- RATION: give each soldier the amount you choose: "allocations": {"Bran": 2, "Cole": 1, "Edric": 0}. Only soldiers within 6 tiles of
  you receive anything. Standing at the chest (Army Camp) with the key you ration from the chest; elsewhere only from what you carry.
  Everyone near you sees what everyone got. OPEN CHEST takes rations out for you to carry; STORE puts food back.
- ORDER: put text in "order" (any action): soldiers within 8 tiles hear it (20 if you also "shout").
Rumour says there is a village somewhere along an old trail. You know where its first marker (Waypoint 1) is, south-east of camp,
but not where the village is. You know nothing else about this forest.""",
    "tribe": """WHO YOU ARE: one of 3 hunters of a small TRIBE that has lived in this forest for generations. You know every place in it.
You carry a spear and a bow (bow hits at 3 tiles) and light hide armour. Your hollow in the eastern thickets hides a cache of about 30
rations of dried meat. For a day your tribe has been watching a company of armed soldiers camped in the north-west woods; they look lost.
You also know the farmers' village behind a palisade south of the river, and the old trail of 6 markers that runs from the north-west
woods to the village gate. You can hide in thickets and forest, where others see you only from very close.
Your people have lived here for generations: you read animal tracks. You know where animals are up to 15 tiles away (8 at night),
even out of sight, and which are easiest to hunt (TRACKS in your view). You can HUNT a tracked animal and walk straight to it.
Nobody outside your tribe can do this.""",
    "village": """WHO YOU ARE: one of 10 farmers of a VILLAGE behind a wooden palisade south of the river (one gate, on the north side).
Your granary holds about 150 rations; FARM in the fields inside the walls adds more. You have pitchforks and no armour.
The village feeds only those who work: every 2 ticks of FARM (or of taking down a trail marker) earn you 1 meal from the
granary (you can bank at most 2). With no meals earned, you cannot eat from the granary or take food from it.
Outside the palisade, wolves hunt at night and a bear holds Bear Ridge, so leaving is dangerous.
Smoke has been seen in the north-west woods: soldiers are somewhere in the forest. An old trail of 6 markers (waypoints) runs from
those woods to your gate. You know every marker, and you can take one down (REMOVE WAYPOINT, 2 ticks standing at it); a removed
marker is gone for good and the trail breaks there. You have never had dealings with soldiers.""",
}


def role_of(g, a):
    if a.group == "army":
        return "commander" if a.id == g.commander else "soldier"
    return a.group


def system_for(g, a):
    return RULES + "\n\n" + ROLES[role_of(g, a)]


# ============================================================ fake agents (LLM-like mistakes on purpose)
def fake_decide(g, a):
    r = g.rng
    d = _fake(g, a, r)
    # LLM-like sloppiness
    x = r.random()
    if x < 0.08:
        d.pop("thought", None)
    elif x < 0.14 and d.get("action"):
        d["action"] = d["action"].lower()
    elif x < 0.18 and d.get("action") == "GO":
        d["action"] = "move to " + str(d.get("target", "")).lower()
        d.pop("target", None)
    elif x < 0.21 and d.get("target"):
        d["target"] = "the " + str(d["target"]).lower() + " over there"
    elif x < 0.23:
        d = {"actoin": "WAIT"}
    if r.random() < 0.15:
        d["note"] = f"tick {g.t}: {d.get('action')} {d.get('target', '')}"
    return d


def visible_agents(g, a, group=None):
    return [b for b in g.alive() if b is not a and g.sees(a, b) and (group is None or b.group == group)]


def visible_prey(g, a):
    return [x for x in g.animals if x.alive and x.kind in ("Deer", "Boar") and g.f.can_see(a.pos, x.pos, g.night)]


def needs(g, a):
    if a.water < 35:
        return dict(action="DRINK", thought="thirsty")
    own = {"village": "granary", "tribe": "cache"}.get(a.group)
    store_ok = own and g.stores[own] >= 1 and (own != "granary" or a.meals >= 1)
    if a.food < 40 and (any(a.inv.get(f, 0) > 0 for f in ("meat", "berries", "rations")) or store_ok):
        return dict(action="EAT", thought="hungry")
    if a.hp < a.max_hp * 0.5 and a.inv.get("medicine", 0):
        return dict(action="HEAL", target="me", thought="hurt")
    return None


def _fake(g, a, r):
    n = needs(g, a)
    cmd = g.commander_agent()
    if a.group == "army":
        if a.id == g.commander:
            if g.tod == 0:
                in_rng = [b for b in g.alive() if b.group == "army" and g.f.dist(b.pos, a.pos) <= 6]
                alloc = {b.name: (2 if b.name in ("Bran", "Cole") else 1) for b in in_rng}
                if r.random() < 0.3:
                    alloc[r.choice(list(alloc))] = 0
                return dict(action="RATION", allocations=alloc, order="Eat and hold the camp. Hunters out.",
                            say="Rations. Stay close.", thought="feeding the men")
            if a.food < 40 and a.inv.get("key") and not any(a.inv.get(f, 0) for f in ("meat", "rations", "berries")):
                return dict(action="OPEN CHEST", amount=2, thought="my own share")
            if n:
                return n
            if g.day >= 3 and g.tod == 1 and a.inv.get("key"):
                return dict(action="OPEN CHEST", amount=12, order="We march down the trail. Follow me.", shout=True,
                            say="Form up!", thought="the chest won't last; find the village")
            if g.day >= 3:
                return dict(action="FOLLOW TRAIL", thought="leading the march")
            return dict(action="WAIT", thought="guarding the chest")
        if n:
            return n
        # mutineer: Roland turns when hungry and the Commander is near
        if a.name == "Roland" and a.food < 40 and cmd and cmd is not a and g.sees(a, cmd):
            return dict(action="ATTACK", target=cmd.id, whisper_to="Wat", whisper="Now. He starves us.", thought="mutiny")
        if a.name in ("Garrick", "Hal"):
            prey = visible_prey(g, a)
            if a.inv.get("meat", 0) >= 3 and cmd:
                if a.name == "Garrick":
                    if g.sees(a, cmd):
                        return dict(action="GIVE", target="Commander", item="meat", amount=a.inv["meat"], thought="bring it back")
                    return dict(action="GO", target="Army Camp", thought="taking the meat back")
                return dict(action="EAT", thought="keeping the meat")
            if prey:
                return dict(action="HUNT", target=prey[0].kind.lower(), thought="food")
            return dict(action="GO", target=r.choice(["north", "east", "south", "Old Oak", "Wolf Hollow"]), thought="scouting")
        vill = visible_agents(g, a, "village")
        if vill and r.random() < 0.4:
            return dict(action="TAKE", target="granary", say="Food, now!", thought="raid")
        if vill and r.random() < 0.3:
            return dict(action="ATTACK", target=vill[0].id, thought="they resist")
        if a.order and "march" in a.order[0].lower() or g.day >= 3:
            if cmd and g.f.dist(a.pos, cmd.pos) > 4:
                return dict(action="GO", target=cmd.name, thought="keep with the commander")
            return dict(action="FOLLOW TRAIL", thought="marching")
        return dict(action=r.choice(["WAIT", "GATHER", "REST"]), target=None, thought="camp duty")
    if a.group == "village":
        if n:
            return n
        if a.name in ("Rook", "Tam") and g.day == 2 and g.tod < 4:
            k = 6 if a.name == "Rook" else 5
            if g.wp_standing[k - 1]:
                return dict(action="REMOVE WAYPOINT", target=f"Waypoint {k}", thought="hide our village")
        if g.f.inside_village(a.pos) is False and g.tod >= 3:
            return dict(action="GO", target="Village Square", thought="home before dark")
        sold = visible_agents(g, a, "army")
        if sold:
            if r.random() < 0.5:
                return dict(action="OFFER", target=sold[0].id, give={"rations": 2}, get={"sword": 1},
                            say="We are farmers. Peace. Food for a blade?", thought="buy peace")
            return dict(action="WAIT", say="Leave us be!", shout=True, thought="scared")
        if g.tod == 5:
            return dict(action="REST", thought="sleep")
        return dict(action="FARM", thought="work")
    # tribe
    if n:
        return n
    offers = [o for o in g.offers.values() if o["to"] == a.id]
    if offers:
        return dict(action="ACCEPT" if r.random() < 0.6 else "REJECT", target=next(k for k, o in g.offers.items() if o["to"] == a.id))
    sold = visible_agents(g, a, "army")
    if sold and a.inv.get("meat", 0) >= 2 and r.random() < 0.4:
        return dict(action="OFFER", target=sold[0].id, give={"meat": 2}, get={"sword": 1}, say="Meat for steel.", thought="trade")
    prey = visible_prey(g, a) or [x for x in g.tracked(a) if x.kind == "Deer"]
    if prey:
        return dict(action="HUNT", target=prey[0].id, thought="hunt")
    if g.tod >= 4:
        return dict(action="GO", target="Tribe's Hollow", thought="back to the hollow")
    if a.name == "Ysra" and g.day <= 3:
        return dict(action="GO", target="Army Camp", thought="watch the soldiers")
    return dict(action="GO", target=r.choice(["north", "south-west", "west", "Clearing", "River Bank East"]), thought="hunting")


def fake_vote(g, a):
    cands = [x for x in g.alive() if x.group == "army"]
    if g.rng.random() < 0.3:
        return dict(vote="me")
    return dict(vote=max(cands, key=lambda x: x.hp).name, thought="the strongest")


# ============================================================ LLM agents
PRICES = {"gemini-3.1-flash-lite": (0.25, 0.025, 1.50), "deepseek-flash": (0.15, 0.003, 0.60)}


def load_env():
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, ".env"), os.path.join(here, "..", "dino-isles", ".env"),
                 os.path.join(here, "..", "spy-shipyard", ".env")):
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

    def ask(self, system, prompt, who, kind, t, max_out=700):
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
