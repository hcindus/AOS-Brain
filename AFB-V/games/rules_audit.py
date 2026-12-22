#!/usr/bin/env python3
"""rules_audit.py — which of the rulebook's rules are actually in play in AFB / AFB-II.

Two kinds of evidence, because either alone lies:
  STATIC   the constant or code path exists (it may still never fire)
  RUNTIME  it happened in a played game (it may still be wrong)

    ./rules_audit.py
"""
import json
import pathlib
import re
import subprocess

BASE = pathlib.Path(__file__).parent
FILES = {"AFB": BASE / "AFB.html", "AFB-II": BASE / "AFB2.html"}


def static_checks(src):
    out = {}
    def has(pattern):
        return bool(re.search(pattern, src))
    out["11 a side"] = has(r"add\(def, 'S1'") and has(r"add\(off, 'WR3'")
    out["120 yd field (100 + 2x10 end zones)"] = has(r"FIELD = \{ goal: 100") and has(r"ez: 10")
    out["160 ft width (53.3 yd)"] = has(r"width: 53\.3")
    out["hash marks"] = has(r"hash")
    out["four quarters"] = has(r"QUARTER_SECONDS\s*=")
    out["halftime"] = has(r"half\s*=\s*1[,;]|g\.half")
    out["three timeouts per half"] = has(r"timeout")
    out["overtime period"] = has(r"quarter\s*=\s*'OT'|quarter === 'OT'")
    out["OT: both teams possess"] = has(r"otPossession|both teams")
    out["10 yards for a first down"] = has(r"clamp\(spot \+ 10")
    out["four downs"] = has(r"g\.down >= 4")
    out["punt"] = has(r"function puntBall")
    out["field goal"] = has(r"function tryFieldGoal")
    out["go for it"] = has(r"return 'snap'")
    out["turnover on downs at the spot"] = has(r"turnover\(g, spot\)|turnover\(g, g\.losX\)")
    out["one forward pass"] = has(r"g\.ball\.holder === 'QB'")
    out["pass from behind the line enforced"] = has(r"g\.ball\.x < g\.losX \+ 0\.4")
    out["laterals"] = has(r"lateral")
    out["interception"] = has(r"endPlay\(g, 'int'\)")
    out["interception return"] = has(r"intReturn|return the interception")
    out["fumble"] = has(r"fumble")
    out["defensive score"] = has(r"pick.?six|defensive score")
    out["touchdown 6"] = has(r"g\.score\[team\] \+= 6")
    out["extra point 1"] = has(r"g\.score\[g\.xpTeam\] \+= 1")
    out["two-point try 2"] = has(r"g\.score\[g\.xpTeam\] \+= 2")
    out["field goal 3"] = has(r"g\.score\[team\] \+= 3")
    out["safety 2"] = has(r"SAFETY")
    out["penalties"] = has(r"PENALTY|g\.penalty|FLAG ON THE PLAY")
    out["delay of game (5 yd)"] = has(r"DELAY OF GAME")
    out["challenges / reviews"] = has(r"red flag|CHALLENGE")
    out["clock stops on incomplete"] = has(r"clockStop = true")
    return out


def runtime_stats():
    js = (BASE / "AFB2.html").read_text()
    script = js[js.index("<script>") + 8:]
    script = script[:script.index("</script>")]
    script = script[:script.index("// ---------------------------------------------------------------- rendering")]
    harness = script + """
;globalThis.__api = { newGame, step };
"""
    node = r"""
const fs = require('fs');
""" + harness + r"""
const A = globalThis.__api;
const tally = {};
const bump = k => tally[k] = (tally[k] || 0) + 1;
for (const seed of [3, 11, 19, 27]) {
  const g = A.newGame(7, 23, 'modern', seed);
  let t = 0, last = '';
  while (!g.over && t < 60 * 60 * 60) {
    A.step(g, 1/60, {}); t++;
    if (g.msg !== last) {
      if (/^INTERCEPTED/.test(g.msg)) bump('interceptions');
      if (g.msg === 'SAFETY') bump('safeties');
      if (g.msg === 'TWO POINTS') bump('two-point tries');
      if (g.msg === 'DELAY OF GAME') bump('delay of game');
      if (g.msg === 'FIELD GOAL') bump('field goals made');
      if (g.msg === 'NO GOOD') bump('field goals missed');
      if (g.msg === 'PUNT') bump('punts');
      if (g.msg === 'TOUCHDOWN') bump('touchdowns');
      if (g.msg === 'OVERTIME') bump('overtimes');
      if (g.msg === 'FUMBLE') bump('fumbles');
    }
    last = g.msg;
  }
}
console.log(JSON.stringify(tally));
"""
    path = pathlib.Path("/tmp/rules_probe.js")
    path.write_text(node)
    res = subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=300)
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except Exception:
        return {"error": (res.stdout + res.stderr)[-200:]}


def main():
    runtime = runtime_stats()
    for label, path in FILES.items():
        checks = static_checks(path.read_text())
        print(f"\n  {label}  ({path.name})")
        for rule, ok in checks.items():
            print(f"    {'IN PLAY ' if ok else 'ABSENT  '} {rule}")
        absent = [r for r, ok in checks.items() if not ok]
        print(f"    → {len(checks) - len(absent)}/{len(checks)} in play, {len(absent)} absent")

    print("\n  measured over four games of AFB-II:")
    for k, v in sorted(runtime.items()):
        print(f"    {k:<20} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
