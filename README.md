# World's Worst Guard Dog: The Snack Heist

[![make.fun](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/fulede9394/makefun-guard-dog/rank.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/fulede9394/makefun-guard-dog/reward.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)

A flat-illustration night scene, drawn entirely with the Python
standard library — no image libraries, no assets.

The mighty guard dog is fast asleep in front of his doghouse,
tongue out, one paw curled around a bribe cookie, while a raccoon
in a bandit mask tiptoes off into the moonlight with a sack
bursting with chip bags, cookies, and candy. A trail of dropped
chips marks the escape route. The crooked sign on the roof still
proudly reads GUARD DOG.

## How it works

`main.py` rasterises the scene with hand-written shape painters
(ellipses, polygons, thick lines, arcs, and a tiny bitmap font)
into an RGB buffer at double resolution, averages it down to
1024×1024 for smooth edges, and packs the result into a PNG with
a hand-rolled encoder (`zlib` + `struct`).

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024), falling back to
`./output/entry.png` when `/output` is not writable. Output is
deterministic: every run produces byte-identical bytes.
