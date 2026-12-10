# Routing the FPGA
####
This program features BFS, Dijkstra and A* algorithms for routing.
... For routing .... TODO


Choose the routing algorithm with `-r` and specify the source and destination
pins with `-i` and `-o`. The PIP file is an optional positional argument
and defaults to `pips.txt`.

```sh
Feel free to use python PiPi.py --help

Usage examples:
python PiPi.py -i SOURCE_PIN -o DESTINATION_PIN -r bfs
python PiPi.py pips.txt -i SOURCE_PIN -o DESTINATION_PIN -r dijkstra
python PiPi.py -i SOURCE_PIN -o DESTINATION_PIN -r 'a*'
python PiPi.py --test-routing
python PiPi.py --no-test-routing -i SOURCE_PIN -o DESTINATION_PIN
```
Also use 
The routing algorithm defaults to A* when `-r` is omitted.

`--test-routing` runs BFS, Dijkstra, and A* on the same six predetermined pin
pairs already defined in `test_setup`. For each run it reports whether a path
was found, dictionary lookups, and peak queue size. The test mode does not
require `-i` or `-o`; use `--no-test-routing` to explicitly disable it.

