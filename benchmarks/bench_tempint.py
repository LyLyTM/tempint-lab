"""Benchmarks for tempint-lab (arXiv:2612.29122). 15 tables."""

import random
import statistics
import time
from fractions import Fraction

from tempint_lab.core import (
    TemporalGraph, adversarial_tds_gap, claw, dom_span, find_fl_not_op_not_unit,
    find_order, find_unit_not_op, fixed_length_grid_search,
    fixed_start_positions, gen_fixed_length, gen_general, gen_order_preserving,
    gen_star_temporal, gen_unit, height_of, is_interval_graph,
    is_temporal_interval, is_unit_temporal, lemma2_gadget, min_height_optimal,
    realisable_with_lengths, static_fvs_oracle, tds_greedy, tds_height_dp,
    tds_local_search, tds_oracle, tds_per_snapshot_union, tfvs_greedy,
    tfvs_oracle,
)

rng = random.Random(20261219)


def table(title):
    print(f"\n== {title} ==")


def mean(xs):
    return statistics.mean(xs) if xs else float("nan")


# 1. Class membership of generated families (exact recognition)
table("1. Membership by generating family (n=7,T=3, 40 each): OP / unit / temporal-interval")
fams = {
    "order-preserving": lambda: gen_order_preserving(7, 3, rng, scale=1.2),
    "unit": lambda: gen_unit(7, 3, rng),
    "fixed-length": lambda: gen_fixed_length(7, 3, rng)[0],
    "general interval": lambda: gen_general(7, 3, rng, scale=1.2),
    "star": lambda: gen_star_temporal(7, 3, rng),
}
for name, gen in fams.items():
    op = unit = ti = 0
    for _ in range(40):
        g = gen()
        op += find_order(g) is not None
        unit += is_unit_temporal(g)
        ti += is_temporal_interval(g)
    print(f"{name:18s} OP {op}/40  unit {unit}/40  temp-interval {ti}/40")

# 2. Separation witnesses
table("2. Separation witnesses (paper Section 2)")
g = claw()
print(f"claw K1,3: OP={find_order(g) is not None} unit={is_unit_temporal(g)}")
g = find_unit_not_op(rng)
print(f"unit not OP: snapshots={g.snapshots} unit={is_unit_temporal(g)} OP={find_order(g)}")
g, lengths = find_fl_not_op_not_unit(rng)
print(f"fixed-length not OP not unit: lengths={[round(x,2) for x in lengths]} "
      f"realisable={realisable_with_lengths(g, lengths)} OP={find_order(g)} unit={is_unit_temporal(g)}")
gad = lemma2_gadget()
t0 = time.time()
found, nodes = fixed_length_grid_search(gad, values=(1, 2, 3, 4), count_nodes=True)
print(f"Lemma-2 gadget: temporal-interval={is_temporal_interval(gad)} "
      f"fixed-length grid 1..4 found={found} ({nodes} assignments, {time.time()-t0:.1f}s)")

# 3. Lemma 2 empirically: path + vertex attached only to centre
table("3. Lemma 2: len(centre) > len(attached) in random representations")
viol = 0
ratios = []
for _ in range(3000):
    # intervals for path 0-1-2-3-4, vertex 5 adjacent only to 2
    while True:
        ivs = []
        a = 0.0
        for v in range(5):
            length = rng.uniform(0.6, 2.0)
            ivs.append((a, a + length))
            a += rng.uniform(0.3, length - 0.05)
        c0, c1 = ivs[2]
        x0 = rng.uniform(c0 + 0.05, c1 - 0.2)
        x1 = x0 + rng.uniform(0.05, 0.5)
        ivs.append((x0, x1))
        gg = TemporalGraph.from_intervals([ivs])
        edges = {(i, j) for i in range(6) for j in range(i + 1, 6)
                 if (gg.snapshots[0][i] >> j) & 1}
        if edges == {(0, 1), (1, 2), (2, 3), (3, 4), (2, 5)}:
            break
    lc, lx = ivs[2][1] - ivs[2][0], ivs[5][1] - ivs[5][0]
    viol += lc <= lx
    ratios.append(lc / lx)
print(f"violations {viol}/3000, len(centre)/len(attached) mean {mean(ratios):.2f} min {min(ratios):.2f}")

# 4. Lemma 4 (exponential lengths) + Lemma 7 (fixed start)
table("4. OP => fixed-length l=2^(n-1-i) and fixed-start reproduction")
for n in (6, 8, 10):
    ok4 = ok7 = 0
    for _ in range(15):
        g = gen_order_preserving(n, 4, rng, scale=1.5)
        order = find_order(g)
        lengths = [0] * n
        for i, v in enumerate(order):
            lengths[v] = Fraction(2) ** (n - 1 - i)
        ok4 += realisable_with_lengths(g, lengths, order=order)
        ivs = fixed_start_positions(g, order)
        ok7 += TemporalGraph.from_intervals(ivs).snapshots == g.snapshots
    print(f"n={n}: lemma4 {ok4}/15  lemma7 {ok7}/15")

# 5. Recognition search effort
table("5. Recognition effort: OP permutation nodes / interval endpoint nodes")
for n in (5, 6, 7, 8):
    op_nodes, iv_nodes = [], []
    for _ in range(12):
        g = gen_unit(n, 3, rng)
        _, nodes = find_order(g, count_nodes=True)
        op_nodes.append(nodes)
        _, nodes = is_interval_graph(g.snapshots[0], count_nodes=True)
        iv_nodes.append(nodes)
    import math
    print(f"n={n}: OP perm nodes mean {mean(op_nodes):.0f} max {max(op_nodes)} (n!={math.factorial(n)}), "
          f"interval endpoint nodes mean {mean(iv_nodes):.0f}")

# 6. Order consistency decays with lifetime
table("6. Fraction order-preserving / unit vs lifetime T (unit-generated, n=7)")
for T in (1, 2, 3, 5, 8):
    op = unit = 0
    for _ in range(40):
        g = gen_unit(7, T, rng)
        op += find_order(g) is not None
        unit += is_unit_temporal(g)
    print(f"T={T}: OP {op}/40  unit {unit}/40")

# 7. TDS optimum and heuristic ratios by family
table("7. Temporal dominating set: optimum, greedy/opt, per-snapshot/opt (n=12,T=4)")
fams7 = {
    "order-preserving": lambda: gen_order_preserving(12, 4, rng, scale=1.0),
    "unit": lambda: gen_unit(12, 4, rng),
    "fixed-length": lambda: gen_fixed_length(12, 4, rng)[0],
    "star": lambda: gen_star_temporal(12, 4, rng),
}
for name, gen in fams7.items():
    opts, gr, ps = [], [], []
    for _ in range(50):
        g = gen()
        opt, _ = tds_oracle(g)
        opts.append(opt)
        gr.append(tds_greedy(g)[0] / opt)
        ps.append(tds_per_snapshot_union(g)[0] / opt)
    print(f"{name:18s} opt mean {mean(opts):.2f}  greedy {mean(gr):.3f} (max {max(gr):.3f})  "
          f"per-snapshot {mean(ps):.3f} (max {max(ps):.3f})")

# 8. Greedy gap vs density / lifetime
table("8. Greedy TDS ratio vs lifetime (unit, n=14)")
for T in (1, 2, 4, 8):
    ratios = []
    for _ in range(40):
        g = gen_unit(14, T, rng)
        opt, _ = tds_oracle(g)
        ratios.append(tds_greedy(g)[0] / opt)
    print(f"T={T}: mean {mean(ratios):.3f} max {max(ratios):.3f} exact {sum(r == 1 for r in ratios)}/40")

# 9. Local search
table("9. Local search vs greedy vs oracle (unit n=14,T=4, 30 instances)")
gr, ls = [], []
for _ in range(30):
    g = gen_unit(14, 4, rng)
    opt, _ = tds_oracle(g)
    gr.append(tds_greedy(g)[0] / opt)
    ls.append(tds_local_search(g, rng, restarts=15)[0] / opt)
print(f"greedy mean {mean(gr):.3f} max {max(gr):.3f}; local search mean {mean(ls):.3f} "
      f"max {max(ls):.3f} exact {sum(r == 1 for r in ls)}/30")

# 10. Adversarial greedy gap
table("10. Adversarial hill-climbing for greedy TDS gap (n=10,T=3)")
for family in ("unit", "star", "fixed"):
    (ratio, greedy, opt), _ = adversarial_tds_gap(rng, n=10, T=3, steps=250, family=family)
    print(f"{family:6s} best greedy/opt = {greedy}/{opt} = {ratio:.3f}")

# 11. Height DP (paper) vs oracle: states and time
table("11. Paper height<=4 DP vs mask oracle (order-preserving)")
for n, T in ((8, 3), (10, 4), (12, 4), (14, 5)):
    states, times, match = [], [], 0
    for _ in range(8):
        g = gen_order_preserving(n, T, rng, scale=1.2)
        order = find_order(g)
        t0 = time.time()
        dp, st = tds_height_dp(g, order)
        times.append(time.time() - t0)
        states.append(st)
        match += dp == tds_oracle(g)[0]
    print(f"n={n} T={T}: match {match}/8  states mean {mean(states):.0f} max {max(states)} "
          f"((nT)^4={(n*T)**4})  time mean {mean(times):.2f}s")

# 12. Height of optimal solutions and of greedy
table("12. Min height among optimal TDS (Lemma 10: <=4) vs greedy height (OP n=8,T=3)")
hs, hg = [], []
for _ in range(25):
    g = gen_order_preserving(8, 3, rng, scale=1.0)
    order = find_order(g)
    _, h = min_height_optimal(g, order)
    hs.append(h)
    _, chosen = tds_greedy(g)
    hg.append(height_of(g, order, chosen))
from collections import Counter
print(f"optimal min-height distribution {dict(sorted(Counter(hs).items()))}; "
      f"greedy height mean {mean(hg):.2f} max {max(hg)}")

# 13. Dom-span holes
table("13. Dom-span vs actual coverage (OP n=12,T=4): span size, holes")
spans, holes = [], []
for _ in range(30):
    g = gen_order_preserving(12, 4, rng, scale=1.5)
    order = find_order(g)
    for t in range(g.T):
        for v in range(g.n):
            _, _, span = dom_span(g, order, (v, t))
            cov = {v} | {u for u in range(g.n) if (g.snapshots[t][v] >> u) & 1}
            spans.append(len(span))
            holes.append(len(set(span) - cov))
print(f"span mean {mean(spans):.2f}, holes mean {mean(holes):.2f}, "
      f"pairs with holes {sum(h > 0 for h in holes)}/{len(holes)}")

# 14. Temporal vs static feedback vertex set
table("14. Temporal FVS vs static FVS of underlying graph (n=9,T=3)")
fams14 = {
    "order-preserving": lambda: gen_order_preserving(9, 3, rng, scale=2.0),
    "unit": lambda: gen_unit(9, 3, rng, span=3.5),
    "fixed-length": lambda: gen_fixed_length(9, 3, rng, span=4.0)[0],
    "general": lambda: gen_general(9, 3, rng, scale=2.0),
}
for name, gen in fams14.items():
    tv, sv, greedy_r = [], [], []
    for _ in range(25):
        g = gen()
        a, _ = tfvs_oracle(g)
        b, _ = static_fvs_oracle(g.underlying())
        tv.append(a)
        sv.append(b)
        if a:
            greedy_r.append(tfvs_greedy(g)[0] / a)
    print(f"{name:18s} temporal mean {mean(tv):.2f}  static mean {mean(sv):.2f}  "
          f"strictly smaller {sum(a < b for a, b in zip(tv, sv))}/25  greedy ratio {mean(greedy_r):.3f}")

# 15. Star TDS structure (NP-complete even on stars)
table("15. Star temporal TDS: optimum vs n,T,p; centre-pair usage")
for n, T, p in ((10, 3, 0.5), (14, 4, 0.5), (14, 4, 0.3), (14, 8, 0.5), (18, 5, 0.5)):
    opts, centre, gr = [], [], []
    for _ in range(40):
        g = gen_star_temporal(n, T, rng, p=p)
        opt, chosen = tds_oracle(g)
        opts.append(opt)
        centre.append(sum(1 for v, _ in chosen if v == 0))
        gr.append(tds_greedy(g)[0] / opt)
    print(f"n={n} T={T} p={p}: opt mean {mean(opts):.2f}  centre pairs mean {mean(centre):.2f}  "
          f"greedy ratio {mean(gr):.3f} max {max(gr):.3f}")
