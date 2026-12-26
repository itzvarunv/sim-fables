"""Run one Rex Dynasty game.

  python3 run.py                                  # free test game: LLM-like fake agents
  python3 run.py --brain gemini --budget 5        # LLM T-rexes (Gemini 3.1 Flash-Lite)
Each run gets its own folder in runs/ (date_time_brain_seed): nothing is overwritten.
Only conscious T-rexes (the founders, Sub-adult+ children, orphans) call the LLM; everything else is scripted.
"""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import brains
import npc
import viewer
import world as wd

ap = argparse.ArgumentParser()
ap.add_argument("--brain", choices=["fake", "gemini", "deepseek"], default="fake")
ap.add_argument("--model", default=None)
ap.add_argument("--turns", type=int, default=500)
ap.add_argument("--founders", type=int, default=3, help="number of founding T-rexes (separate families)")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--budget", type=float, default=5.0,
                help="hard spending cap in USD: the game stops early if it gets close, keeping a little for the end interviews")
ap.add_argument("--quiet", action="store_true")
args = ap.parse_args()

stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
outdir = os.path.join("runs", f"{stamp}_{args.brain}_seed{args.seed}")
os.makedirs(outdir, exist_ok=True)
calls_log = open(os.path.join(outdir, "calls.jsonl"), "w")

w = wd.World(seed=args.seed, turns=args.turns, founders=args.founders)
w.frames.append(w.snapshot())
llm = None
if args.brain != "fake":
    model = args.model or {"gemini": "gemini-3.1-flash-lite", "deepseek": "deepseek-flash"}[args.brain]
    llm = brains.LLM(args.brain, model, args.budget, calls_log)
start = time.time()
stop_reason = None
RESERVE = round(min(0.5, 0.1 * args.budget), 2)   # kept back for the end-of-game interviews
reflections = []


def save():
    ps = [d for d in w.dinos.values() if d.player]
    meta = dict(founders=args.founders, brain=args.brain, model=llm.model if llm else "LLM-like fake agents", seed=args.seed, turns=args.turns,
                reached=w.t, seconds=round(time.time() - start), cost=round(llm.spent, 4) if llm else 0,
                tokens=llm.tokens if llm else {}, errors=llm.errors[-50:] if llm else [], stop_reason=stop_reason,
                rules=brains.RULES, summary=w.summary(), reserve=RESERVE,
                rexes={d.id: dict(name=d.name, gender=d.gender, parent=d.parent, gen=d.gen, born=d.born, cause=d.cause,
                                  children=d.children) for d in ps})
    data = dict(meta=meta, frames=w.frames, log=w.log, interactions=w.interactions_table(), reflections=reflections,
                histories={d.id: d.history for d in ps}, diaries={d.id: d.diary for d in ps},
                map=dict(w=wd.W, h=wd.H, grid=w.grid, places=wd.PLACES,
                         gates={g: v["tiles"] for g, v in wd.GATES.items()},
                         species={k: dict(kind=v["kind"], react=v["react"], effort=v["effort"]) for k, v in wd.SPECIES.items()}))
    tmp = os.path.join(outdir, "game.json.tmp")
    with open(tmp, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    os.replace(tmp, os.path.join(outdir, "game.json"))
    viewer.write(os.path.join(outdir, "replay.html"), data)


def interview():
    """End of game: each thinking T-rex still alive writes what it thinks of the T-rexes it dealt with most."""
    who = [d for d in w.conscious() if w.top_partners(d)]
    if not who:
        return
    print(f"\nInterviews: {len(who)} T-rexes write about the ones they knew best...")
    jobs = {}
    for d in who:
        rows = w.top_partners(d, 3)
        jobs[d.id] = (rows, w.reflection_prompt(d, rows))
    if llm:
        with ThreadPoolExecutor(12) as ex:
            futs = {i: ex.submit(llm.ask, brains.REFLECT_SYSTEM, p, i, "interview", w.t, 1500) for i, (rows, p) in jobs.items()}
        answers = {i: f.result()[0] for i, f in futs.items()}
    else:
        answers = {d.id: brains.fake_reflect(w, d, jobs[d.id][0]) for d in who}
    for d in who:
        rows, prompt = jobs[d.id]
        got = {str(x.get("id")): x.get("text", "") for x in (answers.get(d.id) or {}).get("about", []) if isinstance(x, dict)}
        reflections.append(dict(who=d.id, name=d.name, gen=d.gen, prompt=prompt, about=[
            dict(id=oid, name=w.dinos[oid].name, score=round(score, 1), counts=c,
                 true_relation=w.relation(d, w.dinos[oid]), text=got.get(oid, "(no answer)")) for score, oid, c in rows]))
    write_reflections()


def write_reflections():
    def root(i):
        while w.dinos[i].parent:
            i = w.dinos[i].parent
        return w.dinos[i].label()
    L = ["# What they thought of each other", "",
         f"Run `{os.path.basename(outdir)}`. At the end, every thinking T-rex still alive was asked about the (up to) 3 T-rexes it",
         "had dealt with most (shared meals, talk heard, fights, gifts, farewells, turns raised together). It was told only what",
         "it could know; the true relation in brackets is for the reader.", ""]
    for r in sorted(reflections, key=lambda r: (root(r["who"]), r["gen"])):
        L.append(f"## {r['name'] or r['who']} ({r['who']}), family of {root(r['who'])}, generation {r['gen']}")
        for a in r["about"]:
            cnt = ", ".join(f"{k} {v}" for k, v in a["counts"].items())
            L += ["", f"**About {a['name'] or a['id']} ({a['id']})** (truly: {a['true_relation']}; {cnt})", "", f"> {a['text']}"]
        L.append("")
    with open(os.path.join(outdir, "reflections.md"), "w") as f:
        f.write("\n".join(L))


try:
    bad = 0
    while w.t < args.turns:
        if not w.players() and not w.eggs:
            stop_reason = "every T-rex is dead"
            break
        decisions = npc.decide_all(w)
        agents = w.conscious()
        if llm and agents:
            prompts = {d.id: w.observe(d) for d in agents}
            with ThreadPoolExecutor(12) as ex:
                futs = {d.id: ex.submit(llm.ask, brains.RULES, prompts[d.id], d.id, "turn", w.t) for d in agents}
            res = {i: f.result() for i, f in futs.items()}
            fails = sum(1 for r, ok in res.values() if not ok)
            bad = bad + 1 if fails > len(agents) / 2 else 0
            if bad >= 2:
                stop_reason = f"stopped: most API calls failing at turn {w.t}: {llm.errors[-1]['error']}"
                raise RuntimeError(stop_reason)
            for i, (r, ok) in res.items():
                decisions[i] = r
                w.dinos[i].ignored = brains.ignored_fields(r) + ([] if ok else ["your reply was lost (API error); you rested"])
        else:
            for d in agents:
                w.observe(d)          # exercise the prompt code in free runs too
                r = brains.fake_decide(w, d)
                decisions[d.id] = r
                d.ignored = brains.ignored_fields(r)
        w.step(decisions)
        if not args.quiet:
            ps = w.players()
            new = [e["text"] for e in w.events if e["kind"] in ("egg", "hatch", "farewell", "death", "gate", "extinct", "reseed")]
            print(f"t{w.t:3}  rex {len(ps):2} (thinking {len(w.conscious()):2})  eggs {len(w.eggs)}  coins "
                  f"{sum(d.coins for d in ps):3}  gates P {w.gates['Plains']['paid']}/{w.gates['Plains']['cost']} "
                  f"V {w.gates['Valley']['paid']}/{w.gates['Valley']['cost']}" + (f"  ${llm.spent:.3f}" if llm else ""))
            for t in new:
                print("     " + t)
        if w.t % 10 == 0:
            save()
        if llm and llm.spent >= args.budget - RESERVE:
            stop_reason = f"spending cap: ${llm.spent:.2f} of ${args.budget} used, stopped at turn {w.t} (${RESERVE} kept for the interviews)"
            raise RuntimeError(stop_reason)
    if not stop_reason:
        stop_reason = f"finished {args.turns} turns"
except RuntimeError as e:
    print(str(e))
except KeyboardInterrupt:
    stop_reason = "stopped by you"
    print(stop_reason)
finally:
    if stop_reason and (stop_reason.startswith("finished") or stop_reason.startswith("spending cap")):
        interview()
    save()
    calls_log.close()
    s = w.summary()
    print(f"\n{stop_reason}. T-rexes ever: {s['rexes_ever']}, alive: {s['alive']}, generations: {s['generations']}, "
          f"gates open: {s['gates_open'] or 'none'}.")
    print(f"Saved to {outdir}/ (replay.html, game.json, calls.jsonl" + (", reflections.md)" if reflections else ")"))
