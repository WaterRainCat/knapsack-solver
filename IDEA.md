# Idea: exact 0/1 knapsack by picking the cheapest exact method per case

No single exact method is fast for every shape, so each case is solved by
whichever of four exact methods is cheapest for that case's bounds
(n = usable items, i.e. weight <= W and value > 0):

1. **Capacity DP** (n * W <= 2,000,000): classic 0/1 DP over capacities,
   one row, updated with C-speed slice/map/max steps instead of a Python
   loop over capacities.
2. **Value DP** (n * total value <= 2,000,000): DP over total value, storing
   the minimum weight that achieves each value; the answer is the largest
   value whose minimum weight fits in W.
3. **Meet in the middle** (n <= 30): enumerate both halves, keep the left
   half's Pareto-optimal (weight, best value) pairs, and binary-search the
   best left complement for each right subset.
4. **Take all** (total usable weight <= W): every usable item fits, so the
   answer is just their total value — no DP at all.

Why it is exact: methods 1–3 are the textbook exact algorithms for 0/1
knapsack (each item used at most once — the DP rows are read from a snapshot
taken before the item is applied, and the meet-in-the-middle split takes
each item in exactly one half), and method 4 is exact because taking
everything feasible is optimal when everything fits. Items heavier than W
can never be taken and items of value 0 can never raise the total, so
dropping both before solving changes nothing. The method choice only
affects speed, never the answer: all four compute the same optimum.
