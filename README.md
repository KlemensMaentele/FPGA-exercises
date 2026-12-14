# Routing the FPGA
####
This program features BFS, Dijkstra and A* algorithms for routing.
... For routing .... TODO


Choose the routing algorithm with `-r` and specify the source and destination
pins with `-i` and `-o`. The PIP file is an optional positional argument
and defaults to `pips.txt`.

```sh
python PiPi.py --help
python PiPi.py -i SOURCE_PIN -o DESTINATION_PIN -r bfs
python PiPi.py pips.txt -i SOURCE_PIN -o DESTINATION_PIN -r dijkstra
python PiPi.py -i SOURCE_PIN -o DESTINATION_PIN -r 'a*'
python PiPi.py --test-routing
python PiPi.py --random-test 20 2
python PiPi.py --random-test 100 4
python PiPi.py --no-test-routing -i SOURCE_PIN -o DESTINATION_PIN
```

The routing algorithm defaults to A* when `-r` is omitted.

`--test-routing` routes from `X1Y1.LA_O` to `LH_I0` in each of the four corner
LUT tiles with BFS, Dijkstra, and A*. It prints routing-map lookups, peak queue
size, and path length, and saves the values in `routing_experiment.csv` for
plotting. It also prints the A* target-cost progression for each corner.
It prints the normal A* metrics first, then runs A* again for the progression.
It does not require `-i` or `-o`.
Run `python make_routing_table.py` to create a Markdown table from the CSV.

`--random-test PERCENT DESTINATIONS` selects that percentage of LUT outputs
and routes each selected output to the given number of random LUT inputs using
Pathfinder. Sources and destinations are unique within a test. For the exercise,
try percentages 20, 40, 60, 80, and 100 with 1 to 4 destinations each.
Each run reports overused wires, excess wire usage, average path length, and
longest path length. The final line reports success and the iteration count.
Pathfinder stops after 30 iterations if it has not found a legal routing.

