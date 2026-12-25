"""Run one Lost Army game.

  python3 run.py                                  # free test game: LLM-like fake agents
  python3 run.py --brain gemini --budget 3        # LLM agents (Gemini 3.1 Flash-Lite)
Each run gets its own folder in runs/ (date_time_brain_seed): nothing is overwritten.
Run it in your own Terminal: it takes about an hour.
"""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import brains
import forest as fo
import viewer
from game import Game

ap = argparse.ArgumentParser()
ap.add_argument("--brain", choices=["fake", "gemini", "deepseek"], default="fake")
ap.add_argument("--model", default=None)
ap.add_argument("--days", type=int, default=20)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--budget", type=float, default=3.0, help="hard stop in USD")
ap.add_argument("--quiet", action="store_true")
args = ap.parse_args()

stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
outdir = os.path.join("runs", f"{stamp}_{args.brain}_seed{args.seed}")
os.makedirs(outdir, exist_ok=True)
calls_log = open(os.path.join(outdir, "calls.jsonl"), "w")

g = Game(seed=args.seed, days=args.days)
llm = None
if args.brain != "fake":
    model = args.model or {"gemini": "gemini-3.1-flash-lite", "deepseek": "deepseek-flash"}[args.brain]
    llm = brains.LLM(args.brain, model, args.budget, calls_log)
start = time.time()
stop_reason = None
fails_total = 0


def save():
    meta = dict(brain=args.brain, model=llm.model if llm else "LLM-like fake agents", seed=args.seed, days=args.days,
                day_reached=g.day, ticks=g.t, seconds=round(time.time() - start),
                cost=round(llm.spent, 4) if llm else 0, tokens=llm.tokens if llm else {},
                errors=llm.errors[-50:] if llm else [], stop_reason=stop_reason,
                names={a.id: a.name for a in g.agents}, groups={a.id: a.group for a in g.agents},
                rules=brains.RULES, roles=brains.ROLES, summary=g.summary())
    data = dict(meta=meta, frames=g.frames, events=g.events, log=g.log,
                histories={a.id: a.history for a in g.agents},
                diaries={a.id: a.diary for a in g.agents},
                deaths={a.id: a.cause for a in g.agents if a.cause},
                map=dict(w=fo.W, h=fo.H, grid=g.f.g, places=fo.PLACES, waypoints=fo.WAYPOINTS, stores=fo.STORES))
    tmp = os.path.join(outdir, "game.json.tmp")
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, os.path.join(outdir, "game.json"))
    viewer.write(os.path.join(outdir, "replay.html"), data)


def election():
    info = g.need_election
    voters = [a for a in g.alive() if a.group == "army"]
    if not voters:
        g.need_election = False
        g.commander = None
        return
    if llm:
        with ThreadPoolExecutor(10) as ex:
            futs = {a.id: ex.submit(llm.ask, brains.system_for(g, a), g.election_prompt(a, info["dead_name"]),
                                    a.id, "vote", g.t, 200) for a in voters}
        votes = {}
        for i, f in futs.items():
            r, ok = f.result()
            votes[i] = r.get("vote") or r.get("name") or r.get("target") or ""
            if r.get("thought"):
                g.by_id[i].history.append(dict(t=g.t, act="VOTE", target=str(votes[i]), thought=str(r.get("thought")),
                                               say="", shout=False, whisper_to="", whisper="", result="", order=""))
    else:
        votes = {a.id: brains.fake_vote(g, a)["vote"] for a in voters}
    top = g.resolve_election(votes)
    print(f"    ELECTION after {info['dead_name']} died ({info['cause']}): {top.name if top else 'nobody'} is Commander")


try:
    total = args.days * fo.TICKS_PER_DAY
    bad_ticks = 0
    while g.t < total:
        agents = g.alive()
        if not agents:
            stop_reason = "everyone is dead"
            break
        if llm:
            prompts = {a.id: g.observe(a) for a in agents}
            with ThreadPoolExecutor(12) as ex:
                futs = {a.id: ex.submit(llm.ask, brains.system_for(g, a), prompts[a.id], a.id, "tick", g.t) for a in agents}
            res = {i: f.result() for i, f in futs.items()}
            decisions = {i: r for i, (r, ok) in res.items()}
            fails = sum(1 for r, ok in res.values() if not ok)
            bad_ticks = bad_ticks + 1 if fails > len(agents) / 2 else 0
            if bad_ticks >= 2:
                stop_reason = f"stopped: most API calls failing at tick {g.t}: {llm.errors[-1]['error']}"
                raise RuntimeError(stop_reason)
        else:
            for a in agents:
                g.observe(a)
            decisions = {a.id: brains.fake_decide(g, a) for a in agents}
        day, tod = g.day, g.tod
        g.tick(decisions)
        if g.need_election:
            election()
        new = [e["text"] for e in g.events if e["t"] == g.t - 1 and e["kind"] in
               ("death", "succession", "contact", "raid", "trail", "trade", "key")]
        if not args.quiet:
            alive = {k: sum(1 for a in g.agents if a.group == k and a.alive) for k in ("army", "tribe", "village")}
            print(f"D{day:2} {fo.TIME_NAMES[tod]:9} army {alive['army']:2} tribe {alive['tribe']} village {alive['village']:2} "
                  f"chest {g.stores['chest']:3} granary {round(g.stores['granary']):3}" + (f"  ${llm.spent:.3f}" if llm else ""))
            for t in new:
                print("    " + t)
        if tod == 5:
            save()
        if llm and llm.spent >= args.budget:
            stop_reason = f"budget ${args.budget} reached"
            raise RuntimeError(stop_reason)
    if not stop_reason:
        stop_reason = f"finished {args.days} days"
except RuntimeError as e:
    print(str(e))
except KeyboardInterrupt:
    stop_reason = "stopped by you"
    print(stop_reason)
finally:
    save()
    calls_log.close()
    s = g.summary()
    print(f"\n{stop_reason}. Alive: army {s['army']['alive']}/10, tribe {s['tribe']['alive']}/3, village {s['village']['alive']}/10. "
          f"Commander: {s['commander']}.")
    print(f"Saved to {outdir}/ (replay.html, game.json, calls.jsonl)")
