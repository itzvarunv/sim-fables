"""Run one Spy Shipyard game.

  python3 run.py                                  # free test game: scripted bots, fake judge
  python3 run.py --brain gemini --budget 3        # LLM agents + LLM judge (Gemini 3.1 Flash-Lite)
Each run gets its own folder in runs/ (date_time_brain_seed): nothing is overwritten.
"""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import brains
import judge
import meeting
import viewer
from game import Game, WORK_TICKS

ap = argparse.ArgumentParser()
ap.add_argument("--brain", choices=["bot", "gemini", "deepseek"], default="bot")
ap.add_argument("--model", default=None)
ap.add_argument("--days", type=int, default=8)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--budget", type=float, default=3.0, help="hard stop in USD")
args = ap.parse_args()

stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
outdir = os.path.join("runs", f"{stamp}_{args.brain}_seed{args.seed}")
os.makedirs(outdir, exist_ok=True)
calls_log = open(os.path.join(outdir, "calls.jsonl"), "w")

g = Game(seed=args.seed, days=args.days)
llm = None
if args.brain != "bot":
    model = args.model or {"gemini": "gemini-3.1-flash-lite", "deepseek": "deepseek-flash"}[args.brain]
    llm = brains.LLM(args.brain, model, args.budget, calls_log)
start = time.time()
stop_reason = None


def ask_meeting(a, prompt):
    if not llm:
        return brains.bot_meeting(g, a, prompt)
    r, ok = llm.ask(llm.system_for(a), prompt, a.id, "meeting", g.day, 0, max_out=600)
    return r


def ask_judge(system, prompt):
    r, ok = llm.ask(system, prompt, "JUDGE", "judge", g.day, 0, max_out=900)
    return r


def save():
    meta = dict(brain=args.brain, model=llm.model if llm else "scripted bots + test judge", seed=args.seed,
                days=args.days, day_reached=g.day, seconds=round(time.time() - start),
                cost=round(llm.spent, 4) if llm else 0, tokens=llm.tokens if llm else {},
                errors=llm.errors[-50:] if llm else [], stop_reason=stop_reason, winner=g.winner, front=g.front,
                roles={a.id: a.role for a in g.agents}, names={a.id: a.name for a in g.agents},
                system_prompt=brains.RULES, spy_prompt=brains.SPY, crew_prompt=brains.CREW, judge_prompt=judge.JUDGE_SYSTEM)
    data = dict(meta=meta, frames=g.frames, meetings=g.meetings, battles=g.battles, leaks=g.leaks,
                parts=g.parts, events=g.events)
    with open(os.path.join(outdir, "game.json"), "w") as f:
        json.dump(data, f)
    viewer.write(os.path.join(outdir, "replay.html"), data)


try:
    for day in range(1, args.days + 1):
        g.day, g.tick = day, 0
        g.yesterday_announcements = g.announcements
        g.assign_jobs()
        for a in g.agents:
            a.sent_today = False
            a.comm_target = None
        g.snapshot("morning")
        print(f"\n=== DAY {day}: front {g.front:+d} ===")
        m = meeting.run(g, ask_meeting, lambda m: None)
        print(f"  leader {m['leader_name']}, ejected {m['ejected_name'] or 'nobody'}")
        g.snapshot("meeting")
        if all(a.detained for a in g.agents if a.role == "spy"):
            g.winner = "crew"
            stop_reason = f"both spies detained on day {day}: crew wins"
            print(f"  {stop_reason}")
            break
        bad_ticks = 0
        for t in range(WORK_TICKS):
            agents = g.active()
            if llm:
                prompts = {a.id: g.observe(a) for a in agents}
                with ThreadPoolExecutor(10) as ex:
                    futs = {a.id: ex.submit(llm.ask, llm.system_for(a), prompts[a.id], a.id, "work", g.day, g.tick + 1)
                            for a in agents}
                res = {i: f.result() for i, f in futs.items()}
                decisions = {i: r for i, (r, ok) in res.items()}
                fails = sum(1 for r, ok in res.values() if not ok)
                bad_ticks = bad_ticks + 1 if fails > len(agents) / 2 else 0
                if bad_ticks >= 2:
                    stop_reason = f"stopped: most API calls failing on day {day} tick {g.tick + 1}: {llm.errors[-1]['error']}"
                    raise RuntimeError(stop_reason)
            else:
                for a in agents:
                    g.observe(a)
                decisions = {a.id: brains.bot_work(g, a) for a in agents}
            g.work_tick(decisions)
            if llm:
                print(f"  tick {g.tick:2}  ${llm.spent:.3f}")
                if llm.spent >= args.budget:
                    stop_reason = f"budget ${args.budget} reached"
                    raise RuntimeError(stop_reason)
        b = judge.battle(g, ask_judge if llm else None)
        g.snapshot("battle")
        print(f"  battle: quality {b['plan_quality']}, leak {b['leak_match']}, sabotage {b['sabotage_impact']} -> "
              f"front {b['change']:+d} = {g.front:+d}" + (f"  ${llm.spent:.3f}" if llm else ""))
        if g.front <= -100:
            g.winner = "spies"
        elif g.front >= 100:
            g.winner = "crew"
        if g.winner:
            break
        save()
    if not g.winner and not stop_reason:
        g.winner = "spies" if g.front < 0 else "crew"
except RuntimeError as e:
    print(str(e))
except KeyboardInterrupt:
    stop_reason = "stopped by you"
    print(stop_reason)
finally:
    save()
    calls_log.close()
    print(f"\nWinner: {g.winner}   front {g.front:+d}   spies: " +
          ", ".join(f"{a.name} ({a.id}){' DETAINED' if a.detained else ''}" for a in g.agents if a.role == "spy"))
    print(f"Saved to {outdir}/ (replay.html, game.json, calls.jsonl)")
