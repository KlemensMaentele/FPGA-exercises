# FPGA Routing Experiments

## Features

- Routes between FPGA pins with BFS, Dijkstra, or A*.
- Supports LUT input swapping with A*.
- Runs routing tests between the four corner LUT tiles.
- Creates randomized routing problems from LUT outputs and LUT inputs.
- Uses Pathfinder congestion negotiation across up to 50 iterations.
- Runs 20 predefined random routing experiments in one command.

## Requirements

Run the commands from the repository directory so the default PIP file
(`pips.txt`) is found:

```sh
cd /path/to/FPGA-exercises
```

Python 3 is required. The scripts use the Python standard library, so no
third-party package installation is needed.

## Routing a single connection

The general command is:

```sh
python PiPi.py [PIP_FILE] -i SOURCE_PIN -o DESTINATION_PIN -r ALGORITHM
```

- `PIP_FILE` is optional and defaults to `pips.txt`.
- `-i`, `--input` sets the source pin.
- `-o`, `--output` sets the destination pin.
- `-r`, `--routing` selects `bfs`, `dijkstra`, or `a*`.
- A* is the default when `-r` is omitted.
- `--swap` enables LUT input swapping. It only works with `-r a*`.

Examples:

```sh
python PiPi.py --help

python PiPi.py -i X1Y1.LA_O -o X1Y1.LH_I0 -r bfs
python PiPi.py -i X1Y1.LA_O -o X1Y1.LH_I0 -r dijkstra
python PiPi.py -i X1Y1.LA_O -o X1Y1.LH_I0 -r a*

# The PIP file can be passed as the first positional argument.
python PiPi.py pips.txt -i X1Y1.LA_O -o X1Y1.LH_I0 -r dijkstra

# A* with LUT input swapping.
python PiPi.py -i X1Y1.LA_O -o X1Y1.LH_I0 -r a* --swap
```

When a route is found, the program prints the hop count, route, number of
routing-map lookups, and largest search queue. It also prints whether the route
was found or not.

## Running built-in routing tests

Run all algorithms on routes from `X1Y1.LA_O` to the lower-LUT input in each of
the four corner LUT tiles:

```sh
python PiPi.py --test-routing
```

The A* run prints target-cost progression information for each corner route.
The test does not require `-i` or `-o`.

## Running one random routing experiment

Use `--random-test` to randomly select LUT outputs and route each selected
output to a number of random LUT inputs:

```sh
python PiPi.py --random-test PERCENT SINKS_PER_OUTPUT
```

- `PERCENT` is the percentage of LUT outputs to select. It accepts `20` or
  `20%` and must be greater than `0` and at most `100`.
- `SINKS_PER_OUTPUT` is the positive number of unique LUT inputs assigned to
  each selected output.
- All source and destination pins are sampled without replacement.
- The test uses Pathfinder with LUT input swapping.

Examples:

```sh
python PiPi.py --random-test 20% 3
python PiPi.py --random-test 100% 4
python PiPi.py pips.txt --random-test 40 2
```

Do not combine `--random-test` with `--test-routing`. It also has to be a
single, complete run; it does not accept a custom PIP file after
`--random-test`.

Each random run prints every Pathfinder iteration. An iteration reports:

- Number of overused wires.
- Total traffic on overused wires.
- Sum of route costs, including congestion penalties.
- Total path length in hops.

For a wire, traffic is counted by distinct source pins. A routing is legal
when no wire is used by more than one source. Pathfinder stops after 50
iterations if it does not converge.

## Running all random experiments

The batch script runs every combination of:

- Output percentages: `20`, `40`, `60`, `80`, and `100`.
- Sinks per output: `1`, `2`, `3`, and `4`.

That is 5 percentages x 4 sink counts = 20 complete experiments.

### Use the default output file

```sh
python run_random_experiments.py
```

The script writes to:

```text
random_routing_experiments.txt
```

The file is created in the repository directory and replaced on every run.

### Use a custom output file

Pass one optional output path:

```sh
python run_random_experiments.py results.txt
python run_random_experiments.py experiment-results/random.txt
python run_random_experiments.py /tmp/random-routing.txt
```

Relative paths are resolved from the current directory where the command is
started. The log file is opened with write mode, so an existing file is
overwritten. The directory containing a custom log file must already exist.

The wrapper does not accept `--help` or any other option. Pass at most one
argument, the output file:

```sh
# Valid
python run_random_experiments.py
python run_random_experiments.py results.txt

# Invalid: more than one argument
python run_random_experiments.py results.txt extra.txt
```

The random pin selection varies between runs. Run the batch script several times
to collect multiple random samples.

README file written using AI.