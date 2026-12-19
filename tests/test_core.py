import itertools
import random
import unittest
from fractions import Fraction

from tempint_lab.core import (
    TemporalGraph, adversarial_tds_gap, claw, dom_span, find_fl_not_op_not_unit,
    find_order, find_unit_not_op, fixed_length_grid_search,
    fixed_start_positions, gen_fixed_length, gen_general, gen_order_preserving,
    gen_star_temporal, gen_unit, height_of, is_interval_graph,
    is_temporal_interval, is_unit_interval_graph, is_unit_temporal,
    lemma2_gadget, min_height_optimal, realisable_with_lengths,
    respects_order, static_fvs_oracle, tds_greedy, tds_height_dp,
    tds_local_search, tds_oracle, tds_per_snapshot_union, temporal_cycles,
    tfvs_greedy, tfvs_oracle,
)


class TestRecognition(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(42)

    def test_interval_recognition_known_graphs(self):
        c4 = TemporalGraph.from_edges(4, [[(0, 1), (1, 2), (2, 3), (3, 0)]])
        self.assertFalse(is_interval_graph(c4.snapshots[0]))
        self.assertTrue(is_interval_graph(claw().snapshots[0]))
        p5 = TemporalGraph.from_edges(5, [[(0, 1), (1, 2), (2, 3), (3, 4)]])
        self.assertTrue(is_interval_graph(p5.snapshots[0]))

    def test_claw_not_unit_but_order_preserving(self):
        g = claw()
        self.assertFalse(is_unit_interval_graph(g.snapshots[0]))
        self.assertIsNotNone(find_order(g))

    def test_unit_not_order_preserving_witness(self):
        g = find_unit_not_op(self.rng)
        self.assertIsNotNone(g)
        self.assertTrue(is_unit_temporal(g))
        self.assertIsNone(find_order(g))

    def test_fixed_length_not_op_not_unit_witness(self):
        g, lengths = find_fl_not_op_not_unit(self.rng)
        self.assertIsNotNone(g)
        self.assertIsNone(find_order(g))
        self.assertFalse(is_unit_temporal(g))
        self.assertTrue(realisable_with_lengths(g, lengths))

    def test_lemma2_gadget_not_fixed_length_on_grid(self):
        g = lemma2_gadget()
        self.assertTrue(is_temporal_interval(g))
        self.assertIsNone(fixed_length_grid_search(g, values=(1, 2, 3)))

    def test_generated_families_are_temporal_interval(self):
        for gen in (lambda: gen_order_preserving(7, 3, self.rng),
                    lambda: gen_unit(7, 3, self.rng),
                    lambda: gen_general(7, 3, self.rng),
                    lambda: gen_fixed_length(7, 3, self.rng)[0]):
            self.assertTrue(is_temporal_interval(gen()))

    def test_order_preserving_generator_has_order(self):
        for _ in range(10):
            g = gen_order_preserving(8, 4, self.rng)
            order = find_order(g)
            self.assertIsNotNone(order)
            self.assertTrue(all(respects_order(s, order) for s in g.snapshots))

    def test_lemma4_exponential_lengths(self):
        for _ in range(8):
            g = gen_order_preserving(8, 3, self.rng, scale=1.5)
            order = find_order(g)
            lengths = [0] * 8
            for i, v in enumerate(order):
                lengths[v] = Fraction(2) ** (7 - i)
            self.assertTrue(realisable_with_lengths(g, lengths, order=order))

    def test_lemma7_fixed_start(self):
        for _ in range(8):
            g = gen_order_preserving(8, 3, self.rng, scale=1.5)
            order = find_order(g)
            ivs = fixed_start_positions(g, order)
            self.assertEqual(TemporalGraph.from_intervals(ivs).snapshots,
                             g.snapshots)

    def test_star_is_fixed_length(self):
        g = gen_star_temporal(6, 4, self.rng, p=0.6)
        lengths = [10.0] + [1.0] * 5
        self.assertTrue(realisable_with_lengths(g, lengths))


class TestDominatingSet(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(7)

    def test_oracle_dominates(self):
        g = gen_unit(10, 3, self.rng)
        opt, chosen = tds_oracle(g)
        covered = set()
        for v, t in chosen:
            covered.add(v)
            covered.update(u for u in range(g.n)
                           if (g.snapshots[t][v] >> u) & 1)
        self.assertEqual(covered, set(range(g.n)))
        self.assertEqual(opt, len(chosen))

    def test_height_dp_matches_oracle(self):
        for _ in range(12):
            g = gen_order_preserving(8, 3, self.rng, scale=1.2)
            order = find_order(g)
            opt, _ = tds_oracle(g)
            dp, states = tds_height_dp(g, order)
            self.assertEqual(opt, dp)
            self.assertGreater(states, 0)

    def test_min_height_at_most_four(self):
        for _ in range(8):
            g = gen_order_preserving(7, 3, self.rng, scale=1.0)
            order = find_order(g)
            _, h = min_height_optimal(g, order)
            self.assertLessEqual(h, 4)

    def test_dom_span_lemma(self):
        # dom-span(p) is dominated by {(left(p),t), p}
        for _ in range(10):
            g = gen_order_preserving(9, 3, self.rng, scale=1.5)
            order = find_order(g)
            for t in range(g.T):
                for v in range(g.n):
                    left, _, span = dom_span(g, order, (v, t))
                    dominated = {v, left}
                    for u in (v, left):
                        dominated.update(
                            w for w in range(g.n)
                            if (g.snapshots[t][u] >> w) & 1)
                    self.assertTrue(set(span) <= dominated)

    def test_greedy_and_union_at_least_optimal(self):
        for gen in (lambda: gen_unit(11, 4, self.rng),
                    lambda: gen_star_temporal(11, 4, self.rng),
                    lambda: gen_order_preserving(11, 4, self.rng)):
            g = gen()
            opt, _ = tds_oracle(g)
            self.assertGreaterEqual(tds_greedy(g)[0], opt)
            self.assertGreaterEqual(tds_per_snapshot_union(g)[0], opt)
            self.assertGreaterEqual(
                tds_local_search(g, self.rng, restarts=8)[0], opt)

    def test_local_search_not_worse_than_greedy(self):
        for _ in range(6):
            g = gen_unit(11, 4, self.rng)
            self.assertLessEqual(
                tds_local_search(g, self.rng, restarts=10)[0],
                tds_greedy(g)[0])

    def test_single_snapshot_clique_optimum_one(self):
        g = TemporalGraph.from_edges(
            6, [list(itertools.combinations(range(6), 2))])
        self.assertEqual(tds_oracle(g)[0], 1)

    def test_empty_snapshots_need_every_vertex(self):
        g = TemporalGraph.from_edges(5, [[], []])
        self.assertEqual(tds_oracle(g)[0], 5)

    def test_adversarial_gap_at_least_one(self):
        (ratio, greedy, opt), _ = adversarial_tds_gap(
            self.rng, n=8, T=3, steps=40, family="unit")
        self.assertGreaterEqual(ratio, 1.0)
        self.assertGreaterEqual(greedy, opt)


class TestFeedbackVertexSet(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(3)

    def test_op_temporal_equals_static(self):
        for _ in range(8):
            g = gen_order_preserving(8, 3, self.rng, scale=2.0)
            self.assertEqual(tfvs_oracle(g)[0],
                             static_fvs_oracle(g.underlying())[0])

    def test_temporal_never_harder_than_static(self):
        for gen in (lambda: gen_unit(8, 3, self.rng, span=3.0),
                    lambda: gen_general(8, 3, self.rng, scale=2.0)):
            for _ in range(6):
                g = gen()
                self.assertLessEqual(tfvs_oracle(g)[0],
                                     static_fvs_oracle(g.underlying())[0])

    def test_triangle_always_temporal_cycle(self):
        # edges at distinct times 0,1,2 around the triangle
        g = TemporalGraph.from_edges(3, [[(0, 1)], [(1, 2)], [(0, 2)]])
        self.assertEqual(len(temporal_cycles(g)), 1)
        self.assertEqual(tfvs_oracle(g)[0], 1)

    def test_acyclic_underlying_needs_nothing(self):
        g = gen_star_temporal(7, 4, self.rng)
        self.assertEqual(tfvs_oracle(g)[0], 0)

    def test_greedy_at_least_optimal(self):
        for _ in range(6):
            g = gen_unit(9, 3, self.rng, span=3.5)
            self.assertGreaterEqual(tfvs_greedy(g)[0], tfvs_oracle(g)[0])

    def test_height_of_empty(self):
        g = gen_order_preserving(6, 2, self.rng)
        self.assertEqual(height_of(g, find_order(g), []), 0)


if __name__ == "__main__":
    unittest.main()
