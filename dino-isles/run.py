"""Run one Dino Isles game and write a replay page.

  python run.py                                   # free: scripted players
  python run.py --brain gemini --budget 1.00      # Gemini 3.1 Flash-Lite, hard stop at $1.00
  python run.py --brain deepseek                  # DeepSeek flash, thinking off
  python run.py --lineup "T-rex=4,Velociraptor=6"  # different player lineup
"""
import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import brains
import npc
import viewer
from world import World, DEFAULT_LINEUP

ap = argparse.ArgumentParser()
ap.add_argument("--brain", choices=["bot", "gemini", "deepseek"], default="bot")
ap.add_argument("--model", default=None)
ap.add_argument("--turns", type=int, default=80)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--budget", type=float, default=1.00, help="hard stop in USD")
ap.add_argument("--workers", type=int, default=30, help="parallel API calls")
ap.add_argument("--lineup", default=None, help='e.g. "T-rex=10,Spinosaurus=10,Triceratops=5,Stegosaurus=5"')
args = ap.parse_args()

lineup = DEFAULT_LINEUP
if args.lineup:
    lineup = {k.strip(): int(v) for k, v in (p.split("=") for p in args.lineup.split(","))}
world = World(seed=args.seed, lineup=lineup)
llm = None
if args.brain != "bot":
    model = args.model or {"gemini": "gemini-3.1-flash-lite", "deepseek": "deepseek-flash"}[args.brain]
    llm = brains.LLMBrain(args.brain, model, args.budget)

frames, prompts = [world.snapshot()], {}
start = time.time()
os.makedirs("runs", exist_ok=True)
name = f"runs/{args.brain}_seed{args.seed}"
calls_log = open(name + "_calls.jsonl", "w") if llm else None   # every prompt and reply


def save():
    """Write the log and replay. Called every 25 turns and at the end, so a crash loses little."""
    players = [d for d in world.dinos.values() if d.kind == "player"]
    summary = [dict(id=d.id, name=d.name, species=d.species, kills=d.kills, deaths=d.deaths,
                    max_level=d.max_level, level=d.level) for d in players]
    meta = dict(brain=args.brain, model=llm.model if llm else "scripted bots", seed=args.seed,
                turns=world.t, seconds=round(time.time() - start),
                cost=round(llm.spent, 4) if llm else 0, tokens=llm.tokens if llm else {},
                stats=world.stats, apex_kills=world.apex_kills, players=summary,
                system_prompt=brains.SYSTEM, example_prompts=prompts)
    with open(name + ".json", "w") as f:
        json.dump(dict(meta=meta, terrain=world.grid, nest=world.nest, frames=frames), f)
    viewer.write(name + ".html", meta, world.grid, world.nest, frames)


try:
  for turn in range(args.turns):
      alive = [d for d in world.dinos.values() if d.alive]
      players = [d for d in alive if d.kind == "player"]
      if llm:
          obs = {d.id: world.observe(d, args.turns) for d in players}
          with ThreadPoolExecutor(args.workers) as ex:      # every player thinks at the same time
              futs = {i: ex.submit(llm.decide, o) for i, o in obs.items()}
          decisions = {i: f.result() for i, f in futs.items()}
          for i, a in decisions.items():
              calls_log.write(json.dumps(dict(turn=world.t + 1, player=i, prompt=obs[i],
                                              reply=a.pop("_raw", None), tokens=a.pop("_tokens", None))) + "\n")
          calls_log.flush()
          if turn == 0:
              prompts = obs
      else:
          decisions = {d.id: brains.bot_decide(world, d) for d in players}
      for d in alive:
          if d.kind != "player":
              decisions[d.id] = npc.decide(world, d)
      world.step(decisions)
      frames.append(world.snapshot())
      cost = f"  ${llm.spent:.3f}" if llm else ""
      print(f"turn {turn + 1:3}/{args.turns}  kills {world.stats['kills']:3}  bites {world.stats['bites']:4}{cost}")
      if llm and llm.over_budget():
          print(f"Budget ${args.budget} reached, stopping early.")
          break
      if world.t % 25 == 0:
          save()
except KeyboardInterrupt:
    print("Stopped by you; saving what we have.")
finally:
    save()
    if calls_log:
        calls_log.close()
print(json.dumps(world.stats))
print(f"Replay: {name}.html   Data: {name}.json" + (f"   Prompts/replies: {name}_calls.jsonl" if llm else ""))
