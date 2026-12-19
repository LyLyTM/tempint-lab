"""Toy-scale simulation of classes of temporal interval graphs.

Reference: Enright, Kutner, Meeks & Yates, "On classes of temporal
interval graphs", arXiv:2612.29122 (submitted 17 Dec 2026).

Classes studied (paper Section 2): temporal interval graphs (every
snapshot is an interval graph), unit, order-preserving, unit
order-preserving, and the new fixed-length class (each vertex keeps the
same interval length across snapshots; positions may move).  The paper
shows fixed-length strictly contains both order-preserving and unit,
that the latter two are incomparable, that fixed-start equals
order-preserving, and that recognising fixed-length graphs is
NP-complete (reduction from exactly-1-in-3 SAT).  Temporal Dominating
Set (choose vertex-time pairs dominating every vertex) and Non-Strict
Temporal Feedback Vertex Set are polynomial on order-preserving graphs
but NP-hard already on unit graphs.

Everything here is exact at toy scale: endpoint-order backtracking for
interval recognition, permutation search for order-preserving / unit
recognition, difference constraints (Bellman-Ford) for fixed-length
realisability with given lengths, a grid search over length assignments,
mask DP for the temporal dominating set oracle, the paper's height<=4
state DP for order-preserving instances, and simple-cycle enumeration
for temporal feedback vertex set.  Pure standard library.
"""

from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction


# ----------------------------------------------------------------------
# Temporal graphs: snapshots as adjacency bitmasks
# ----------------------------------------------------------------------

class TemporalGraph:
    """Snapshots[t][v] = bitmask of neighbours of v at time t (no self)."""

    def __init__(self, n, snapshots):
        self.n = n
        self.snapshots = [list(s) for s in snapshots]
        self.T = len(self.snapshots)

    @classmethod
    def from_intervals(cls, intervals_per_t):
        """intervals_per_t[t][v] = (a, b); adjacent iff intervals meet
        with positive overlap (endpoints are assumed distinct)."""
        snaps = []
        n = len(intervals_per_t[0])
        for ivs in intervals_per_t:
            adj = [0] * n
            for i in range(n):
                for j in range(i + 1, n):
                    a1, b1 = ivs[i]
                    a2, b2 = ivs[j]
                    if a1 < b2 and a2 < b1:
                        adj[i] |= 1 << j
                        adj[j] |= 1 << i
            snaps.append(adj)
        return cls(n, snaps)

    @classmethod
    def from_edges(cls, n, edges_per_t):
        snaps = []
        for edges in edges_per_t:
            adj = [0] * n
            for i, j in edges:
                adj[i] |= 1 << j
                adj[j] |= 1 << i
            snaps.append(adj)
        return cls(n, snaps)

    def underlying(self):
        adj = [0] * self.n
        for snap in self.snapshots:
            for v in range(self.n):
                adj[v] |= snap[v]
        return adj

    def edge_times(self, i, j):
        return [t for t in range(self.T) if (self.snapshots[t][i] >> j) & 1]

    def density(self):
        tot = 0
        for snap in self.snapshots:
            tot += sum(bin(a).count("1") for a in snap) // 2
        return tot / max(1, self.T * self.n * (self.n - 1) / 2)


def _jitter(rng, x):
    return x + rng.uniform(0.001, 0.009)


def gen_order_preserving(n, T, rng, scale=1.0):
    """Left endpoints keep a fixed order; lengths vary per snapshot."""
    starts = sorted(rng.uniform(0, n) for _ in range(n))
    ivs = []
    for _ in range(T):
        ivs.append([(starts[v], starts[v] + _jitter(rng, rng.expovariate(1.0 / scale)))
                    for v in range(n)])
    return TemporalGraph.from_intervals(ivs)


def gen_unit(n, T, rng, span=None):
    span = span or n * 0.8
    ivs = []
    for _ in range(T):
        ivs.append([(a := rng.uniform(0, span), a + 1.0) for _ in range(n)])
    return TemporalGraph.from_intervals(ivs)


def gen_fixed_length(n, T, rng, lengths=None, span=None):
    lengths = lengths or [rng.uniform(0.4, 2.4) for _ in range(n)]
    span = span or n * 0.8
    ivs = []
    for _ in range(T):
        ivs.append([(a := rng.uniform(0, span), a + lengths[v])
                    for v in range(n)])
    return TemporalGraph.from_intervals(ivs), lengths


def gen_general(n, T, rng, scale=1.0):
    ivs = []
    for _ in range(T):
        row = []
        for _ in range(n):
            a = rng.uniform(0, n * 0.8)
            row.append((a, a + _jitter(rng, rng.expovariate(1.0 / scale))))
        ivs.append(row)
    return TemporalGraph.from_intervals(ivs)


def gen_star_temporal(n, T, rng, p=0.5):
    """Underlying star centred at 0; each spoke active w.p. p per time.
    The paper notes TDS is NP-complete even on underlying stars, which
    are fixed-length temporal interval graphs."""
    edges = []
    for _ in range(T):
        edges.append([(0, v) for v in range(1, n) if rng.random() < p])
    return TemporalGraph.from_edges(n, edges)


# ----------------------------------------------------------------------
# Static recognition (exact, toy scale)
# ----------------------------------------------------------------------

def is_interval_graph(adj, count_nodes=False):
    """Endpoint-order backtracking: sweep endpoints left to right; when
    an interval closes, its neighbour set must equal the set of
    intervals that overlapped it.  Prunes hard in practice for n<=9."""
    n = len(adj)
    nodes = [0]
    # state: started mask, finished mask, open mask implicit
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def rec(started, finished):
        nodes[0] += 1
        if finished == (1 << n) - 1:
            return True
        open_mask = started & ~finished
        # close an open interval v: neighbours of v must be exactly the
        # started vertices other than v that are adjacent... every
        # neighbour must have started, and every started non-neighbour
        # (other than v) must already be finished before v started --
        # equivalently no open/finished-after-start non-neighbour.
        for v in range(n):
            if (open_mask >> v) & 1:
                nbrs = adj[v]
                if nbrs & ~started:
                    continue  # a neighbour has not started yet
                # started non-neighbours must have finished before v
                # started; if such a w is still open now it overlaps v.
                bad = started & ~nbrs & ~(1 << v) & ~finished
                if bad:
                    continue
                if rec(started, finished | (1 << v)):
                    return True
        # start a new interval v: it must not be adjacent to any
        # finished vertex (they ended before v starts).
        for v in range(n):
            if not (started >> v) & 1:
                if adj[v] & finished:
                    continue
                if rec(started | (1 << v), finished):
                    return True
        return False

    ok = rec(0, 0)
    return (ok, nodes[0]) if count_nodes else ok


def respects_order(adj, order):
    """Does this snapshot have an interval representation whose left
    endpoints follow `order`?  Equivalent condition: for each vertex,
    its neighbours later in the order form a consecutive block starting
    immediately after it (its right endpoint is a threshold)."""
    pos = {v: i for i, v in enumerate(order)}
    n = len(adj)
    for v in range(n):
        later = [u for u in range(n) if pos[u] > pos[v] and (adj[v] >> u) & 1]
        if later:
            far = max(pos[u] for u in later)
            if far - pos[v] != len(later):
                return False
    return True


def find_order(g, count_nodes=False):
    """Order-preserving recognition by permutation search (the paper
    leaves its complexity open).  Returns an order or None."""
    nodes = 0
    for order in itertools.permutations(range(g.n)):
        nodes += 1
        if all(respects_order(snap, order) for snap in g.snapshots):
            return (list(order), nodes) if count_nodes else list(order)
    return (None, nodes) if count_nodes else None


def is_unit_interval_graph(adj):
    """Proper/unit interval graphs: some ordering with
    i<j<k and i-k adjacent => i-j and j-k adjacent."""
    n = len(adj)
    for order in itertools.permutations(range(n)):
        ok = True
        for a in range(n):
            for c in range(a + 2, n):
                if (adj[order[a]] >> order[c]) & 1:
                    for b in range(a + 1, c):
                        if not ((adj[order[a]] >> order[b]) & 1
                                and (adj[order[b]] >> order[c]) & 1):
                            ok = False
                            break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            return True
    return False


def is_unit_temporal(g):
    return all(is_unit_interval_graph(snap) for snap in g.snapshots)


def is_temporal_interval(g):
    return all(is_interval_graph(snap) for snap in g.snapshots)


# ----------------------------------------------------------------------
# Fixed-length realisability via difference constraints
# ----------------------------------------------------------------------

def _diff_feasible(nvars, constraints):
    """constraints: list of (i, j, c) meaning x_j - x_i <= c (Fractions).
    Bellman-Ford from a super-source; feasible iff no negative cycle in
    the dual shortest-path formulation."""
    dist = [0.0] * nvars
    for _ in range(nvars):
        updated = False
        for i, j, c in constraints:
            if dist[j] > dist[i] + c:
                dist[j] = dist[i] + c
                updated = True
        if not updated:
            return True, dist
    return False, None


def realisable_with_lengths(g, lengths, eps=Fraction(1, 1000), order=None):
    """Given exact lengths, can positions be chosen per snapshot?
    Edge i-j: a_i < a_j + l_j and a_j < a_i + l_i.
    Non-edge: a_i + l_i <= a_j OR a_j + l_j <= a_i (backtracking with
    difference-constraint pruning).  If `order` is given, positions are
    restricted to respect it (sufficient for the Lemma-4 lengths)."""
    n, T = g.n, g.T
    lengths = [float(l) for l in lengths]
    eps = float(eps)
    pos = {v: i for i, v in enumerate(order)} if order else None
    for t in range(T):
        adj = g.snapshots[t]
        base = []
        nonedges = []
        for i in range(n):
            for j in range(i + 1, n):
                if (adj[i] >> j) & 1:
                    base.append((j, i, lengths[j] - eps))
                    base.append((i, j, lengths[i] - eps))
                elif pos is not None:
                    lo, hi = (i, j) if pos[i] < pos[j] else (j, i)
                    base.append((hi, lo, -lengths[lo]))  # a_lo+l_lo<=a_hi
                    base.append((lo, hi, 1e9))  # a_lo<=a_hi slack
                else:
                    nonedges.append((i, j))
        if pos is not None:
            # enforce start order a_{order[k]} < a_{order[k+1]}
            for k in range(n - 1):
                base.append((order[k + 1], order[k], -eps))
            ok, _ = _diff_feasible(n, base)
            if not ok:
                return False
            continue
        # order non-edges: those sharing a vertex first (prune early)
        nonedges.sort(key=lambda e: -sum(1 for f in nonedges
                                         if f[0] in e or f[1] in e))
        found = [False]

        def rec(k, cons):
            if found[0]:
                return
            ok, _ = _diff_feasible(n, cons)
            if not ok:
                return
            if k == len(nonedges):
                found[0] = True
                return
            i, j = nonedges[k]
            rec(k + 1, cons + [(j, i, -lengths[i])])
            rec(k + 1, cons + [(i, j, -lengths[j])])

        rec(0, base)
        if not found[0]:
            return False
    return True


def fixed_length_grid_search(g, values=(1, 2, 3, 4, 5, 6), count_nodes=False):
    """Search length assignments from a small grid.  Sound (a found
    assignment is a certificate) but not complete: lengths outside the
    grid are missed.  Used to measure search effort and to corroborate
    non-membership of the Lemma-2 gadget on the grid."""
    nodes = 0
    for lengths in itertools.product(values, repeat=g.n):
        nodes += 1
        if realisable_with_lengths(g, lengths):
            return (list(lengths), nodes) if count_nodes else list(lengths)
    return (None, nodes) if count_nodes else None


def op_fixed_lengths(n):
    """Paper Lemma 4: order-preserving graphs are fixed-length with
    l(v_i) = 2^{n-i} (vertices labelled by the order)."""
    return [Fraction(2) ** (n - 1 - i) for i in range(n)]


def fixed_start_positions(g, order):
    """Paper Lemma 7: order-preserving = fixed-start.  With starts
    a_i = i (in order), choose each right endpoint just past the
    farthest neighbour; verify it reproduces every snapshot."""
    pos = {v: i for i, v in enumerate(order)}
    out = []
    for snap in g.snapshots:
        ivs = [None] * g.n
        for v in range(g.n):
            later = [pos[u] for u in range(g.n)
                     if pos[u] > pos[v] and (snap[v] >> u) & 1]
            end = (max(later) + Fraction(1, 2)) if later else pos[v] + Fraction(1, 2)
            ivs[v] = (Fraction(pos[v]), end)
        out.append(ivs)
    return out


# ----------------------------------------------------------------------
# Separation witnesses
# ----------------------------------------------------------------------

def claw():
    return TemporalGraph.from_edges(4, [[(0, 1), (0, 2), (0, 3)]])


def lemma2_gadget():
    """Temporal interval but not fixed-length (paper Lemma 3 via
    Lemma 2).  Snapshot 1: path 0-1-2-3-4 plus vertex 5 attached only
    to 2, forcing len(2) > len(5).  Snapshot 2 swaps the roles of 2
    and 5, forcing len(5) > len(2)."""
    s1 = [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5)]
    s2 = [(0, 1), (1, 5), (5, 3), (3, 4), (5, 2)]
    return TemporalGraph.from_edges(6, [s1, s2])


def find_unit_not_op(rng, n=4, T=2, trials=4000):
    for _ in range(trials):
        g = gen_unit(n, T, rng, span=2.2)
        if find_order(g) is None:
            return g
    return None


def find_fl_not_op_not_unit(rng, trials=4000):
    for _ in range(trials):
        g, lengths = gen_fixed_length(6, 3, rng)
        if find_order(g) is None and not is_unit_temporal(g):
            return g, lengths
    return None, None


# ----------------------------------------------------------------------
# Temporal dominating set
# ----------------------------------------------------------------------

def pair_coverage(g):
    """pairs[(v,t)] -> mask of vertices dominated by choosing (v,t):
    closed neighbourhood of v at time t (v itself always included)."""
    pairs = []
    for t in range(g.T):
        for v in range(g.n):
            pairs.append(((v, t), g.snapshots[t][v] | (1 << v)))
    return pairs


def tds_oracle(g):
    """Exact minimum via DP over dominated masks (n<=16)."""
    pairs = pair_coverage(g)
    full = (1 << g.n) - 1
    INF = 10 ** 9
    dp = [INF] * (1 << g.n)
    parent = [None] * (1 << g.n)
    dp[0] = 0
    for mask in range(1 << g.n):
        if dp[mask] == INF:
            continue
        for idx, (pair, cov) in enumerate(pairs):
            nm = mask | cov
            if dp[nm] > dp[mask] + 1:
                dp[nm] = dp[mask] + 1
                parent[nm] = (mask, idx)
    chosen = []
    mask = full
    while mask:
        prev, idx = parent[mask]
        chosen.append(pairs[idx][0])
        mask = prev
    return dp[full], chosen


def tds_greedy(g, rng=None, randomised=0.0):
    pairs = pair_coverage(g)
    full = (1 << g.n) - 1
    covered = 0
    chosen = []
    while covered != full:
        scored = sorted(pairs, key=lambda pc: -bin(pc[1] & ~covered).count("1"))
        best_gain = bin(scored[0][1] & ~covered).count("1")
        cands = [pc for pc in scored
                 if bin(pc[1] & ~covered).count("1") >= best_gain * (1 - randomised)]
        pair, cov = rng.choice(cands) if (rng and randomised) else scored[0]
        chosen.append(pair)
        covered |= cov
    return len(chosen), chosen


def tds_per_snapshot_union(g):
    """Dominate each snapshot separately (static greedy) and union."""
    chosen = []
    for t in range(g.T):
        adj = g.snapshots[t]
        covered = 0
        full = (1 << g.n) - 1
        while covered != full:
            v = max(range(g.n),
                    key=lambda x: bin((adj[x] | (1 << x)) & ~covered).count("1"))
            chosen.append((v, t))
            covered |= adj[v] | (1 << v)
    return len(chosen), chosen


def tds_local_search(g, rng, restarts=30):
    pairs = pair_coverage(g)
    cov_of = dict(pairs)
    full = (1 << g.n) - 1
    best = None
    for r in range(restarts):
        _, chosen = tds_greedy(g, rng, randomised=0.34 if r else 0.0)
        chosen = list(dict.fromkeys(chosen))
        improved = True
        while improved:
            improved = False
            # drop redundant pairs
            for p in list(chosen):
                rest = [q for q in chosen if q != p]
                cov = 0
                for q in rest:
                    cov |= cov_of[q]
                if cov == full:
                    chosen = rest
                    improved = True
            # 2-for-1 swaps
            if len(chosen) >= 2:
                for a, b in itertools.combinations(chosen, 2):
                    rest = [q for q in chosen if q not in (a, b)]
                    cov = 0
                    for q in rest:
                        cov |= cov_of[q]
                    need = full & ~cov
                    for p, c in pairs:
                        if p not in chosen and c & need == need:
                            chosen = rest + [p]
                            improved = True
                            break
                    if improved:
                        break
        if best is None or len(chosen) < len(best):
            best = chosen
    return len(best), best


def dom_span(g, order, pair):
    """Paper: left/right(p) = extreme neighbours in the order;
    dom-span = order-interval between them."""
    pos = {v: i for i, v in enumerate(order)}
    v, t = pair
    nbrs = [u for u in range(g.n) if (g.snapshots[t][v] >> u) & 1] + [v]
    left = min(nbrs, key=lambda u: pos[u])
    right = max(nbrs, key=lambda u: pos[u])
    span = [u for u in range(g.n) if pos[left] <= pos[u] <= pos[right]]
    return left, right, span


def height_of(g, order, chosen):
    heights = [0] * g.n
    for pair in chosen:
        _, _, span = dom_span(g, order, pair)
        for u in span:
            heights[u] += 1
    return max(heights) if heights else 0


def tds_height_dp(g, order):
    """The paper's polynomial DP for order-preserving instances
    (Section 3): sweep vertices in the order; a state at v_i is a set
    P of <=4 pairs whose dom-spans contain v_i (Lemma 10: some minimum
    solution has height <=4), with c = min |D\\P| over partial
    solutions dominating v_1..v_i.  Returns (optimum, state_count)."""
    n, T = g.n, g.T
    pos = {v: i for i, v in enumerate(order)}
    pairs = [(v, t) for t in range(T) for v in range(n)]
    cov = {p: g.snapshots[p[1]][p[0]] | (1 << p[0]) for p in pairs}
    span_of = {}
    for p in pairs:
        left, right, span = dom_span(g, order, p)
        span_of[p] = (pos[left], pos[right])
    total_states = 0
    prev = None
    for i in range(n):
        vi = order[i]
        starting = [p for p in pairs if span_of[p][0] == i]
        cur = {}
        if i == 0:
            for size in range(1, 5):
                for P in itertools.combinations(starting, size):
                    if any((cov[p] >> vi) & 1 for p in P):
                        cur[frozenset(P)] = 0
        else:
            for Pp, cp in prev.items():
                kept = frozenset(p for p in Pp if span_of[p][1] >= i)
                dropped = len(Pp) - len(kept)
                room = 4 - len(kept)
                for size in range(room + 1):
                    for add in itertools.combinations(starting, size):
                        P = kept | frozenset(add)
                        if not P:
                            continue
                        if not any((cov[p] >> vi) & 1 for p in P):
                            continue
                        c = cp + dropped
                        if P not in cur or c < cur[P]:
                            cur[P] = c
        total_states += len(cur)
        prev = cur
        if not prev:
            return None, total_states
    return min(len(P) + c for P, c in prev.items()), total_states


def min_height_optimal(g, order):
    """Among minimum temporal dominating sets, the smallest height
    (brute force over pair subsets of optimum size; toy scale)."""
    opt, _ = tds_oracle(g)
    pairs = pair_coverage(g)
    full = (1 << g.n) - 1
    best = None
    for combo in itertools.combinations(pairs, opt):
        cov = 0
        for _, c in combo:
            cov |= c
        if cov == full:
            h = height_of(g, order, [p for p, _ in combo])
            if best is None or h < best:
                best = h
    return opt, best


# ----------------------------------------------------------------------
# Non-strict temporal feedback vertex set
# ----------------------------------------------------------------------

def _simple_cycles(adj):
    """All simple cycles (as vertex tuples) of a static graph, n<=10."""
    n = len(adj)
    cycles = set()
    for start in range(n):
        stack = [(start, [start])]
        while stack:
            v, path = stack.pop()
            for u in range(n):
                if not (adj[v] >> u) & 1:
                    continue
                if u == start and len(path) >= 3:
                    cyc = tuple(path)
                    rev = (path[0],) + tuple(reversed(path[1:]))
                    cycles.add(min(cyc, rev))
                elif u > start and u not in path:
                    stack.append((u, path + [u]))
    return cycles


def _cycle_is_temporal(g, cyc):
    """Exists a rotation/direction and edge times non-decreasing
    along the cycle (non-strict temporal cycle)."""
    q = len(cyc)
    edges = [(cyc[i], cyc[(i + 1) % q]) for i in range(q)]
    time_options = [g.edge_times(i, j) for i, j in edges]
    for direction in (1, -1):
        idx = list(range(q)) if direction == 1 else [(-i) % q for i in range(q)]
        # greedy earliest feasible times along this direction
        for start in range(q):
            order_idx = [idx[(start + k) % q] for k in range(q)]
            t_prev = -1
            ok = True
            for ei in order_idx:
                cand = [t for t in time_options[ei] if t >= t_prev]
                if not cand:
                    ok = False
                    break
                t_prev = min(cand)
            if ok:
                return True
    return False


def temporal_cycles(g, removed=frozenset()):
    adj = g.underlying()
    for v in removed:
        adj[v] = 0
        for u in range(g.n):
            adj[u] &= ~(1 << v)
    return [c for c in _simple_cycles(adj) if _cycle_is_temporal(g, c)]


def _min_hitting_set(n, sets):
    sets = [set(s) for s in sets]
    for k in range(n + 1):
        for X in itertools.combinations(range(n), k):
            xs = set(X)
            if all(xs & s for s in sets):
                return k, list(X)
    return n, list(range(n))


def tfvs_oracle(g):
    return _min_hitting_set(g.n, temporal_cycles(g))


def static_fvs_oracle(adj):
    return _min_hitting_set(len(adj), _simple_cycles(adj))


def tfvs_greedy(g):
    cycles = temporal_cycles(g)
    removed = []
    while cycles:
        counts = [0] * g.n
        for c in cycles:
            for v in c:
                counts[v] += 1
        v = max(range(g.n), key=lambda x: counts[x])
        removed.append(v)
        cycles = [c for c in cycles if v not in c]
    return len(removed), removed


# ----------------------------------------------------------------------
# Hill-climbing adversary for greedy TDS gap
# ----------------------------------------------------------------------

def adversarial_tds_gap(rng, n=9, T=3, steps=300, family="unit"):
    """Mutate a temporal graph (keeping it in the family by regenerating
    one snapshot from intervals) to maximise greedy/oracle ratio."""
    def fresh():
        if family == "unit":
            return gen_unit(n, T, rng, span=n * 0.55)
        if family == "star":
            return gen_star_temporal(n, T, rng, p=0.5)
        return gen_fixed_length(n, T, rng)[0]

    def score(g):
        opt, _ = tds_oracle(g)
        greedy, _ = tds_greedy(g)
        return greedy / opt, greedy, opt

    g = fresh()
    best = score(g)
    for _ in range(steps):
        cand = fresh() if rng.random() < 0.3 else None
        if cand is None:
            # resample one snapshot within the family
            if family == "star":
                cand = gen_star_temporal(n, T, rng, p=rng.uniform(0.3, 0.8))
            elif family == "unit":
                cand = gen_unit(n, T, rng, span=n * rng.uniform(0.4, 0.9))
            else:
                cand = gen_fixed_length(n, T, rng)[0]
            # splice: keep T-1 snapshots of g, one from cand
            t = rng.randrange(T)
            snaps = [list(s) for s in g.snapshots]
            snaps[t] = list(cand.snapshots[t])
            cand = TemporalGraph(n, snaps)
        s = score(cand)
        if s[0] >= best[0]:
            g, best = cand, s
    return best, g
