# Corner routing experiment

## Setup

Source: `X1Y1.LA_O` (ALUT output in the top-left LUT tile). Destinations:
`X1Y1.LH_I0` (top-left), `X1Y4.LH_I0` (bottom-left),
`X3Y1.LH_I0` (top-right), and `X3Y4.LH_I0` (bottom-right).
The experiment runs BFS, Dijkstra, and A* on each pair.

A lookup means one access to the routing-map dictionary when expanding a pin.
The peak search front is the largest number of entries waiting in the queue or
heap. It does not include the visited set or predecessor dictionary. One PIP
has cost 8 throughout this file, so BFS and Dijkstra both minimize hop count.
A* uses Manhattan tile distance multiplied by 6. PIPs cross at most one tile,
so this heuristic does not overestimate the remaining cost.

## Estimate before running

The file contains 9,889 distinct pins and 22,774 PIPs. A search can therefore
make at most about 9,889 routing-map lookups. BFS queues each pin at most once,
so its queue needs at most 9,889 entries. Dijkstra and A* can have duplicate
heap entries; a loose upper bound is about 22,775 entries (one per PIP plus the
source). These are entry counts, not byte estimates for Python memory.

I expect the nearby top-left destination to take under 2,000 lookups and the
bottom-right destination to take several thousand. I expect the other corners
to lie between those extremes. The peak queue will likely be hundreds of
entries, well below the upper bounds. A* should generally expand fewer pins
than Dijkstra because it searches toward the destination.

## Measured results

Each algorithm's entry is **lookups / peak queue size**.

| Destination | BFS (lookups / peak) | Dijkstra (lookups / peak) | A* (lookups / peak) | Hops |
|---|---:|---:|---:|---:|
| Top-left | 348 / 227 | 354 / 226 | 320 / 226 | 5 |
| Bottom-left | 3,840 / 675 | 3,676 / 696 | 2,700 / 675 | 13 |
| Top-right | 1,633 / 559 | 1,807 / 564 | 1,059 / 424 | 9 |
| Bottom-right | 7,102 / 675 | 7,245 / 696 | 6,626 / 800 | 19 |

All 12 searches found a path. All three algorithms found the same hop count
for each destination. Because each PIP costs 8, Dijkstra and A* also found
equal-cost paths.

The lookup estimates were broadly correct: the nearby case required hundreds
of lookups, while the bottom-right case required about 6,500–7,200. The peak
queue sizes were hundreds, as estimated. A* used fewer map lookups in every
case. Its bottom-right heap peak was 800 entries, however, higher than BFS or
Dijkstra there. Dijkstra and BFS explore in different orders when many paths
have the same cost, which explains their small differences in lookup counts.

The [CSV file](./routing_experiment.csv) contains the exact values. Run
[`make_routing_table.py`](./make_routing_table.py) to regenerate a
[copyable Markdown table](./routing_experiment_table.md) from it.

## A* target cost progression

The table gives the search iteration when A* first discovered each target.
None of these four cases found a lower target cost afterward.

| Destination | First discovery iteration | Cost |
|---|---:|---:|
| Top-left | 198 | 40 |
| Bottom-left | 2,016 | 104 |
| Top-right | 780 | 72 |
| Bottom-right | 6,045 | 152 |

The current heuristic is `6 × Manhattan tile distance`. Increasing that
multiplier, for example to 16, may search faster but can produce a path using
more wires. Comparing lookup count and hop count would show the tradeoff.
