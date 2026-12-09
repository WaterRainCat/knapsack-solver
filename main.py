#!/usr/bin/env python3
"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads one batch from /input/<id>.in (the only file in /input) and writes one
answer per case to /output/<id>.out. Standard input is closed and standard
output is not read, so this program never uses either for its answers.

Input: first line T, then per case a line "N W", then N lines "weight value".
Output: one line per case, the exact optimal total value.

Every case meets at least one of four bounds (n = usable items, i.e. weight
<= W, value > 0; items of value 0 can never help and are dropped, items
heavier than W can never be taken):
  (1) n * W <= 2,000,000            -> DP over capacities
  (2) n * total usable value <= 2M  -> DP over values (min weight per value)
  (3) n <= 30                       -> meet in the middle
  (4) total usable weight <= W      -> every usable item fits, answer is
                                       their total value
The cheapest applicable method is picked per case. All four are exact, so
every answer is the true optimum, not an approximation.
"""

import os
import sys
from bisect import bisect_right

LIMIT = 2_000_000
BLOCK = 8192


def solve_capacity(items, W):
    """0/1 DP over capacities; dp[c] = best value with weight at most c.

    The inner step is a list comprehension over the whole row (faster than
    map(max, ...) or a Python loop over capacities), so ~1.2M cells cost
    well under a tenth of a second locally.
    """
    dp = [0] * (W + 1)
    for wt, v in items:
        dp[wt:] = [a if a >= b else b
                   for a, b in zip(dp[wt:], map(v.__add__, dp[:W + 1 - wt]))]
    return dp[W]


def solve_value(items, W, total_value):
    """0/1 DP over values; dp[x] = min weight achieving total value x.

    INF is larger than any achievable total weight (n * 1e12 <= 2e16).
    The answer is the largest x with dp[x] <= W, found by scanning blocks
    from the top with C-speed min() and only looping in Python inside the
    single block that holds the answer.
    """
    INF = 1 << 62
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for wt, v in items:
        dp[v:] = [a if a <= b else b
                  for a, b in zip(dp[v:], map(wt.__add__, dp[:total_value + 1 - v]))]
    x = total_value
    while x >= 0:
        lo = x - BLOCK + 1
        if lo < 0:
            lo = 0
        if min(dp[lo:x + 1]) <= W:
            for y in range(x, lo - 1, -1):
                if dp[y] <= W:
                    return y
        x = lo - 1
    return 0


def _subsets(part, W):
    """All (weight, value) pairs of subsets of part that fit in W."""
    subs = [(0, 0)]
    for wt, v in part:
        subs += [(w + wt, val + v) for w, val in subs if w + wt <= W]
    return subs


def solve_mitm(items, W):
    """Meet in the middle: enumerate both halves, keep the left half's
    Pareto-optimal (weight, best value) pairs, and binary-search the best
    left complement for each right subset. Exact, including pairs that
    fill W exactly (bisect_right)."""
    half = len(items) // 2
    left = _subsets(items[:half], W)
    left.sort()
    ws = []
    best = []
    m = -1
    for w, v in left:
        if v > m:
            m = v
            ws.append(w)
            best.append(v)
    ans = 0
    for w, v in _subsets(items[half:], W):
        i = bisect_right(ws, W - w) - 1
        if i >= 0:
            t = v + best[i]
            if t > ans:
                ans = t
    return ans


def solve_frontier(items, W):
    """Fallback exact method (Pareto frontier of (weight, value) pairs),
    used only if a case met none of the four bounds, which the spec says
    never happens. Kept so correctness never depends on that promise."""
    pairs = [(0, 0)]
    for wt, v in items:
        cand = [(w + wt, val + v) for w, val in pairs if w + wt <= W]
        merged = sorted(pairs + cand)
        pairs = []
        m = -1
        for w, val in merged:
            if val > m:
                m = val
                pairs.append((w, val))
    return pairs[-1][1]


def solve_case(nums, pos, n_items, W):
    """Solve one case; items are the flat ints nums[pos:pos+2*n_items]."""
    usable = []
    total_w = 0
    total_v = 0
    for j in range(pos, pos + 2 * n_items, 2):
        w = nums[j]
        v = nums[j + 1]
        if v and w <= W:
            usable.append((w, v))
            total_w += w
            total_v += v
    n = len(usable)
    if n == 0:
        return 0
    if total_w <= W:
        return total_v
    cap_cost = n * W
    val_cost = n * total_v
    method = None
    best = None
    if cap_cost <= LIMIT:
        method, best = 0, cap_cost
    if val_cost <= LIMIT and (best is None or val_cost < best):
        method, best = 1, val_cost
    if n <= 30:
        # Enumeration is Python-level tuple work, so weight it above the
        # C-speed DP element ops when comparing costs.
        mitm_cost = (1 << ((n + 1) // 2)) * 8
        if best is None or mitm_cost < best:
            method = 2
    if method == 0:
        return solve_capacity(usable, W)
    if method == 1:
        return solve_value(usable, W, total_v)
    if method == 2:
        return solve_mitm(usable, W)
    return solve_frontier(usable, W)


def discover():
    """Return (input bytes, output path or None for stdout).

    The grader mounts the case at MAKEFUN_INPUT_DIR/<id>.in and reads the
    answer from MAKEFUN_OUTPUT_DIR/<id>.out (in its sandbox those are
    /input and /output). A ./input layout is accepted too, so the entry can
    be run locally the same way.
    """
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    for in_d, out_d in ((in_dir, out_dir), ("input", "output")):
        try:
            names = sorted(os.listdir(in_d))
        except OSError:
            continue
        ins = [nm for nm in names if nm.endswith(".in")]
        if ins:
            cid = ins[0][:-3]
            with open(os.path.join(in_d, ins[0]), "rb") as f:
                data = f.read()
            os.makedirs(out_d, exist_ok=True)
            return data, os.path.join(out_d, cid + ".out")
    data = sys.stdin.buffer.read()
    if data:
        return data, None
    raise SystemExit("no input file found in /input or ./input")


def main():
    data, out_path = discover()
    nums = list(map(int, data.split()))
    answers = []
    if nums:
        t = nums[0]
        idx = 1
        for _ in range(t):
            n_items = nums[idx]
            W = nums[idx + 1]
            idx += 2
            answers.append(str(solve_case(nums, idx, n_items, W)))
            idx += 2 * n_items
    text = "\n".join(answers)
    if text:
        text += "\n"
    if out_path is None:
        sys.stdout.write(text)
    else:
        with open(out_path, "w", encoding="ascii") as f:
            f.write(text)


if __name__ == "__main__":
    main()
