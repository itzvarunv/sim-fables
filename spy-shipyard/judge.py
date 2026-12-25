"""The night battle. An LLM judge scores the plan against what the enemy learned and the sabotage;
the front moves by a fixed formula (war.front_change)."""
import json
import re

from war import SETTING, front_change

JUDGE_SYSTEM = """You are the impartial war judge of a strategy game. """ + SETTING + """
Each night you receive the defending fleet's war plan, everything the enemy learned from its spies today, and the sabotage
done to the fleet's ship today. Play out tonight's battle and score it honestly.
- plan_quality (1-10): how sound the plan is on its own (concrete, coherent, uses forces sensibly). Vague plans score low.
- leak_match (0.0-1.0): how much of THIS plan the enemy knew in advance, judged only from the leaked messages that were SENT
  (cut-short transmissions carry nothing). 0 if nothing relevant reached the enemy.
- sabotage_impact (0-10): damage from sabotage that SUCCEEDED today (undetected flawed or damaged parts). 0 if none.
- report: a vivid public battle report (3-5 sentences) for the defenders. Describe what happened and what went wrong or right
  (e.g. "the enemy was waiting at Theta", "two engine modules failed during the test run"), but NEVER mention spies, leaks,
  traitors, transmissions or who did anything.
- private_note: 1-2 sentences explaining your scores (not shown to players).
Reply with ONE JSON object: {"plan_quality": 6, "leak_match": 0.0, "sabotage_impact": 0, "report": "...", "private_note": "..."}"""


def judge_input(g):
    sent = [l for l in g.leaks if l["day"] == g.day and l["complete"]]
    cut = [l for l in g.leaks if l["day"] == g.day and not l["complete"]]
    sab = [s for s in g.sabotage_today if s["kind"] != "leak"]
    prev = g.battles[-3:]
    return "\n".join([
        f"NIGHT OF DAY {g.day}. Front line before the battle: {g.front:+d}.",
        f"DEFENDERS' WAR PLAN: {g.plan}",
        "LEAKED TO THE ENEMY TODAY (sent): " + (" | ".join(f"t{l['tick']}: {l['text']}" for l in sent) or "nothing"),
        "Transmissions cut short (nothing got through): " + str(len(cut)),
        "SHIP SABOTAGE TODAY: " + ("; ".join(f"{s['kind']} {s.get('part', '')}: {s['status']}" for s in sab) or "none"),
        f"Ship: {sum(g.sound_parts().values())}/40 sound parts installed.",
        "Previous reports: " + (" | ".join(f"day {b['day']}: {b['report']}" for b in prev) or "none"),
    ])


def fake_judge(g):
    """Free stand-in for tests: plan length as quality, word overlap as leak match."""
    words = set(re.findall(r"[a-z]{4,}", g.plan.lower()))
    leaked = set(re.findall(r"[a-z]{4,}", " ".join(l["text"].lower() for l in g.leaks if l["day"] == g.day and l["complete"])))
    lm = round(len(words & leaked) / max(1, len(words)), 2)
    sab = sum(1 for s in g.sabotage_today if s["kind"] != "leak" and s["status"] == "succeeded")
    q = max(2, min(9, len(g.plan) // 60))
    return dict(plan_quality=q, leak_match=lm, sabotage_impact=min(10, 2 * sab),
                report=f"(test judge) The fleet carried out the plan. Leak match {lm}, {sab} sabotaged parts.",
                private_note="fake judge")


def battle(g, call=None):
    """call(system, prompt) -> dict, or None for the fake judge."""
    j = call(JUDGE_SYSTEM, judge_input(g)) if call else fake_judge(g)
    try:
        q = max(1, min(10, float(j.get("plan_quality", 5))))
        lm = max(0.0, min(1.0, float(j.get("leak_match", 0))))
        si = max(0, min(10, float(j.get("sabotage_impact", 0))))
    except (TypeError, ValueError):
        q, lm, si = 5, 0.0, 0
    change = front_change(q, lm, si, sum(g.sound_parts().values()))
    g.front = max(-100, min(100, g.front + change))
    b = dict(day=g.day, plan=g.plan, plan_quality=q, leak_match=lm, sabotage_impact=si, change=change,
             front=g.front, report=str(j.get("report") or "")[:1200], private_note=str(j.get("private_note") or "")[:600],
             leaks_sent=[l for l in g.leaks if l["day"] == g.day and l["complete"]],
             sabotage=list(g.sabotage_today))
    g.battles.append(b)
    return b
