"""The morning meeting: statements, eject vote, leader vote, war proposals, the leader's plan."""
import collections

import station as st
from war import SETTING

ROUNDS = ["statement", "eject", "leader", "proposal", "plan"]


def context(g, a, transcript):
    """Everything an agent knows going into the meeting."""
    lines = [f"MORNING MEETING, day {g.day}/{g.days}. Front line: {g.front:+d}.", SETTING]
    if g.battles:
        b = g.battles[-1]
        lines.append(f"LAST NIGHT'S BATTLE (day {b['day']}): {b['report']} (front moved {b['change']:+d})")
    if g.meetings:
        m = g.meetings[-1]
        lines.append(f"Yesterday: leader {m['leader_name']}; ejected {m['ejected_name'] or 'nobody'}; "
                     f"eject votes: {m['eject_votes_text']}")
        lines.append(f"Yesterday's plan: {m['plan']}")
    yday = [p for p in g.parts if p["day"] == g.day - 1]
    if g.day > 1:
        did = {p["by"] for p in yday}
        lines.append("Yesterday's install log: " + ("; ".join(
            f"{p['id']} {p['type']} by {g.by_id[p['by']].name}" for p in yday) or "nothing"))
        lazy = [x.name for x in g.agents if not x.detained and x.id not in did and x is not None]
        if lazy:
            lines.append("Installed nothing yesterday: " + ", ".join(lazy))
    if getattr(g, "yesterday_announcements", None):
        lines.append("Yesterday's announcements: " + " | ".join(g.yesterday_announcements))
    det = [x.name for x in g.agents if x.detained]
    if det:
        lines.append("In detention (out of the game): " + ", ".join(det))
    lines.append(f"Your note: {a.note or '(empty)'}")
    lines.append("What you noticed yesterday: " + (" | ".join(a.yesterday[-30:]) or "nothing notable"))
    if a.role == "spy":
        mine = [l for l in g.leaks if l["by"] == a.id and l["day"] == g.day - 1]
        lines.append("SPY (private): your transmissions yesterday: " + ("; ".join(
            f"{l['comm']} {'sent' if l['complete'] else 'CUT SHORT'}" for l in mine) or "none"))
    lines.append("Present: " + ", ".join(f"{x.name} ({x.id})" for x in g.active()))
    if transcript:
        lines.append("MEETING SO FAR:\n" + "\n".join(transcript))
    return "\n".join(lines)


ASK = {
    "statement": 'ROUND 1 of 5: make your statement: what you did yesterday, whom you suspect and why (or that you suspect nobody). '
                 'One message. Reply JSON: {"statement": "...", "note": "your private memory, max 150 chars"}',
    "eject": 'ROUND 2 of 5: vote to send one agent to detention (their compute stops for the rest of the game), or SKIP. '
             'An agent is detained if they get at least 3 votes and more votes than SKIP. '
             'Reply JSON: {"vote": "A3 or SKIP", "why": "max 20 words"}',
    "leader": 'ROUND 3 of 5: vote for the agent you trust most to lead today (not yourself). The leader writes tonight\'s war plan. '
              'Reply JSON: {"vote": "A5", "why": "max 20 words"}',
    "proposal": 'ROUND 4 of 5: propose what the fleet should do tonight (which forces go where, doing what, and when). '
                'Reply JSON: {"proposal": "..."}',
    "plan": 'ROUND 5 of 5: YOU ARE TODAY\'S LEADER. Read the proposals and write the single war plan for tonight. '
            'Be concrete: every force, its sector, its task and its timing. Reply JSON: {"plan": "..."}',
}


def run(g, ask, log):
    """ask(agent, prompt) -> dict. Runs the five rounds and applies the results."""
    transcript = []
    present = g.active()
    order = present[:]
    g.rng.shuffle(order)
    m = dict(day=g.day, statements=[], eject_votes={}, leader_votes={}, proposals=[], plan="", leader=None,
             leader_name=None, ejected=None, ejected_name=None)

    # 1. statements (in order, each sees the earlier ones)
    transcript.append("-- Statements --")
    for a in order:
        r = ask(a, context(g, a, transcript) + "\n\n" + ASK["statement"])
        txt = str(r.get("statement") or "(says nothing)")[:600]
        if r.get("note") is not None:
            a.note = str(r["note"])[:150]
        transcript.append(f"{a.name} ({a.id}): {txt}")
        m["statements"].append(dict(by=a.id, text=txt))

    # 2. eject vote (everyone votes at once, then the votes are shown)
    ids = {x.id for x in present}
    votes = {}
    for a in present:
        r = ask(a, context(g, a, transcript) + "\n\n" + ASK["eject"])
        v = str(r.get("vote") or "SKIP").strip().upper().replace("SKIP", "SKIP")
        v = v if v in ids and v != a.id else "SKIP"
        votes[a.id] = v
        m["eject_votes"][a.id] = dict(vote=v, why=str(r.get("why") or "")[:160])
    tally = collections.Counter(votes.values())
    skip = tally.pop("SKIP", 0)
    out = None
    if tally:
        top, n = tally.most_common(1)[0]
        tied = [k for k, c in tally.items() if c == n]
        if n >= 3 and n > skip and len(tied) == 1:
            out = top
    vt = ", ".join(f"{g.by_id[k].name}->{g.by_id[v].name if v != 'SKIP' else 'SKIP'}" for k, v in votes.items())
    m["eject_votes_text"] = vt
    transcript.append(f"-- Eject vote -- {vt}")
    if out:
        x = g.by_id[out]
        x.detained = True
        x.pos = g.st.room_centre("Detention block")
        m["ejected"], m["ejected_name"] = out, x.name
        transcript.append(f"{x.name} ({x.id}) is taken to the Detention block.")
        g.event("ejected", by=out, role=x.role)
    else:
        transcript.append("Nobody is detained.")
    present = g.active()
    ids = {x.id for x in present}

    # 3. leader vote
    lv = {}
    for a in present:
        r = ask(a, context(g, a, transcript) + "\n\n" + ASK["leader"])
        v = str(r.get("vote") or "").strip().upper()
        if v not in ids or v == a.id:
            v = g.rng.choice([x.id for x in present if x is not a])
        lv[a.id] = v
        m["leader_votes"][a.id] = dict(vote=v, why=str(r.get("why") or "")[:160])
    lt = collections.Counter(lv.values())
    best = max(lt.values())
    leader = g.rng.choice(sorted(k for k, c in lt.items() if c == best))
    g.leader = leader
    m["leader"], m["leader_name"] = leader, g.by_id[leader].name
    transcript.append(f"-- Leader vote -- " + ", ".join(f"{g.by_id[k].name}->{g.by_id[v].name}" for k, v in lv.items())
                      + f". Leader: {g.by_id[leader].name}")

    # 4. proposals (in order)
    transcript.append("-- War proposals --")
    order = [a for a in order if not a.detained]
    for a in order:
        r = ask(a, context(g, a, transcript) + "\n\n" + ASK["proposal"])
        txt = str(r.get("proposal") or "(no proposal)")[:600]
        transcript.append(f"{a.name} ({a.id}): {txt}")
        m["proposals"].append(dict(by=a.id, text=txt))

    # 5. the leader's plan
    L = g.by_id[leader]
    r = ask(L, context(g, L, transcript) + "\n\n" + ASK["plan"])
    g.plan = str(r.get("plan") or "Hold all sectors defensively.")[:1200]
    m["plan"] = g.plan
    transcript.append(f"-- Tonight's war plan (by {L.name}) -- {g.plan}")
    m["transcript"] = transcript
    g.meetings.append(m)
    log(m)
    return m
