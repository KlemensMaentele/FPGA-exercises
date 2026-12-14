
import argparse
from dataclasses import dataclass
import heapq
import math
import random

@dataclass   #this is like a struct
class Connection:
    source_tile: str
    source_wire: str
    destination_tile: str
    destination_wire: str
    mux: str
    name: str


def main():
    parser = argparse.ArgumentParser(description="FPGA Routing Tool")

    parser.add_argument(
        "filename",
        nargs="?",
        default="pips.txt",
        help="Path to the PIP file (default: pips.txt)"
    )

    parser.add_argument(
        "-i", "--input",
        dest="source",
        help="Source pin to start the routing from"
    )

    parser.add_argument(
        "-o", "--output",
        dest="dest",
        help="Destination pin to end the routing at"
    )

    parser.add_argument(
        "-r", "--routing",
        choices=("bfs", "dijkstra", "a*"),
        default="a*",
        help="Routing algorithm to use (default: a*)"
    )

    parser.add_argument(
        "--test-routing",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Run every routing algorithm on the built-in pin pairs"
    )

    parser.add_argument(
        "--random-test",
        nargs=2,
        type=int,
        metavar=("PERCENT", "DESTINATIONS"),
        help="Route a random percentage of LUT outputs to this many inputs each"
    )
    args = parser.parse_args()
    routemap = parse_file(args.filename)

    routing_algorithms = {
        "bfs": bfs,
        "dijkstra": dijkstra,
        "a*": a_star,
    }


    if args.test_routing:
        test_setup(routing_algorithms, routemap)
        return

    if args.random_test:
        percentage, destinations = args.random_test
        try:
            test_random_routes(routemap, percentage, destinations)
        except ValueError as error:
            parser.error(str(error))
        return

    if not args.source or not args.dest:
        parser.error("--input and --output are required unless a test mode is enabled")

    route_dict, biggest_queue, routing_map_accesses, cost = routing_algorithms[args.routing](
        routemap, args.source, args.dest
    )

    if args.dest in route_dict:
        path = reconstruct_path(route_dict, args.dest)
        print(
            f"Found a path ({len(path) - 1} hops): {path}; "
            f"{routing_map_accesses} routing-map accesses; "
            f"largest queue: {biggest_queue}"
        )
    else:
        print(
            f"Could not find a connection; {routing_map_accesses} routing-map "
            f"accesses; largest queue: {biggest_queue}"
        )

def test_setup(routing_algorithms, routemap):
    test_routes = (
        ("X2Y3.N2MID5", "X2Y3.W1END1"),
        ("X3Y4.W2END3", "X2Y3.N2MID5"),
        ("X3Y4.W2END3", "X1Y0.N4END4"),
        ("X1Y0.N4END4", "X2Y3.W1END1"),
        ("X2Y3.W1END1", "X2Y4.W6BEG11"),
        ("X2Y4.W6BEG11", "X3Y1.E1BEG3"),
    )

    for algorithm_name, algorithm in routing_algorithms.items():
        print(f"\n{algorithm_name}:")

        for source, destination in test_routes:
            route_dict, peak_queue, dictionary_lookups, cost = algorithm(
                routemap, source, destination
            )
            result = "found" if destination in route_dict else "not found"
            path = reconstruct_path(route_dict, destination)
            path_length = len(path)

            print(
                f"  {source} -> {destination}: {result}; "
                f"{dictionary_lookups} dictionary lookups; "
                f"peak queue: {peak_queue}; "
                f"route cost: {cost}; "
                f"Path: {path}; "
                f"Path length: {path_length}; "
            )


def test_random_routes(routing_map, percentage, destinations_per_source):
    if not 0 < percentage <= 100:
        raise ValueError("percentage must be between 1 and 100")
    if destinations_per_source < 1:
        raise ValueError("destinations per source must be at least 1")

    input_pins, output_pins = get_lut_pins(routing_map)
    source_count = round(len(output_pins) * percentage / 100)
    if source_count == 0:
        raise ValueError("percentage selects no LUT outputs")
    if source_count * destinations_per_source > len(input_pins):
        raise ValueError("not enough unique LUT inputs for these connections")

    sources = random.sample(output_pins, source_count)
    destinations = random.sample(input_pins, source_count * destinations_per_source)

    pairs = []
    for source_index, source in enumerate(sources):
        start = source_index * destinations_per_source
        for destination in destinations[start:start + destinations_per_source]:
            pairs.append((source, destination))

    print(f"Routing {len(pairs)} connections from {source_count} LUT outputs "
          f"({percentage}%)")
    try:
        routes, iterations = path_finder(routing_map, pairs, verbose=True)
    except ValueError as error:
        print(f"Routing failed: {error}")
        return None, 0

    if routes is None:
        print(f"Routing did not converge after {iterations} iterations")
    else:
        print(f"Routed all {len(routes)} connections in {iterations} iterations")
    return routes, iterations

def path_finder(routing_map, src_dest_pairs, pfac_init=0.5, pfac_growth=1.6,
                hfac=0.5, max_iter=50, capacity=1, verbose=False):
    """Route connections while increasing the cost of congested wires."""
    hist = {}
    pfac = pfac_init

    for iteration in range(1, max_iter + 1):
        usage = {}       # rip-up: every run starts empty
        wire_sources = {}
        routes = {}

        for pair in src_dest_pairs:
            src, dest = pair[0], pair[1]
            route_dict, _, _, _ = a_star(routing_map, src, dest, usage, hist, pfac)
            if dest not in route_dict:
                raise ValueError(f"No path from {src} to {dest}")
            path = reconstruct_path(route_dict, dest)
            routes[pair] = path
            for wire in path:
                if wire not in wire_sources:
                    wire_sources[wire] = set()                # use a set to filter out duplicates
                wire_sources[wire].add(src)
                usage[wire] = len(wire_sources[wire])         # this allows a wire to be used by multiple routings that share a signal. 

        overused = {}
        for wire, usage_count in usage.items():
            if usage_count > capacity:
                overused[wire] = usage_count

        if verbose:
            path_lengths = [len(path) - 1 for path in routes.values()]           # gets all the paths
            excess_usage = sum(count - capacity for count in overused.values())      # gets all overused 
            average_length = sum(path_lengths) / len(path_lengths) if path_lengths else 0       #
            longest_path = max(path_lengths, default=0)
            print(
                f"run {iteration}: overused wires={len(overused)}, "
                f"excess usage={excess_usage}, average hops={average_length:.1f}, "
                f"longest path={longest_path} hops"
            )
        if len(overused) == 0:
            return routes, iteration   # legal routing found

        for wire, usage_count in overused.items():
            extra_usage = usage_count - capacity
            penalty = hfac * extra_usage
            old_penalty = hist.get(wire, 0)
            hist[wire] = old_penalty + penalty

        pfac = pfac * pfac_growth

    return None, max_iter              # did not converge



def parse_file(filename):
    routing = {}
    print("Reading file:", filename)

    with open(filename, "r") as file:
        for line in file:
            line = line.strip()

            if not line:   #if emtpy
                continue
            elif (line[0] == '#'):
                continue

            parts = line.split(",")

            connection = Connection(
                source_tile=parts[0],
                source_wire=parts[1],
                destination_tile=parts[2],
                destination_wire=parts[3],
                mux=parts[4],
                name=parts[5]
            )

            # Create a unique key for the source
            source = f"{connection.source_tile}.{connection.source_wire}"

            # Create an empty list if this source doesn't exist yet
            if source not in routing:
                routing[source] = []

            # Add this connection to the source's list
            routing[source].append(connection)
    return routing


def get_lut_pins(routing_map): # returns all the input and output Lut pins. 
    input_pins = set()
    output_pins = set()

    for source, connections in routing_map.items():
        pins_in_entry = [source]
        for connection in connections:
            destination = (
                f"{connection.destination_tile}.{connection.destination_wire}"
            )
            pins_in_entry.append(destination)

        for pin in pins_in_entry:
            wire = pin.split(".", 1)[1]
            if (
                len(wire) == 5
                and wire[0] == "L"
                and wire[1] in "ABCDEFGH"
                and wire[2:4] == "_I"
                and wire[4] in "0123"
            ):
                input_pins.add(pin)
            elif (
                len(wire) == 4
                and wire[0] == "L"
                and wire[1] in "ABCDEFGH"
                and wire[2:] == "_O"
            ):
                output_pins.add(pin)

    return sorted(input_pins), sorted(output_pins)


def dijkstra(routing_map, src, dest):    #TODO weighing the routes might need to add smth to the connection.
    route_dict = {src: None}
    done_nodes = set()
    unvisited_dict = {src: 0}
    unvisited_list = [(0, src)]
    biggest_queue = 1
    routing_map_accesses = 0

    while unvisited_list:
        current_node_dist, current_node_name = heapq.heappop(unvisited_list)

        # Ignore an older heap entry if a shorter route was found later.
        if current_node_dist != unvisited_dict.get(current_node_name, math.inf):
            continue
        if current_node_name in done_nodes:
            continue
        done_nodes.add(current_node_name)

        if current_node_name == dest:
            return route_dict, biggest_queue, routing_map_accesses, current_node_dist


        current_node_neighbours = routing_map.get(current_node_name, [])
        routing_map_accesses += 1

        for current_node_neighbour in current_node_neighbours:
            current_node_neighbour_name = (
                f"{current_node_neighbour.destination_tile}."
                f"{current_node_neighbour.destination_wire}"
            )
            if current_node_neighbour_name in done_nodes:
                continue

            new_dist = current_node_dist + int(current_node_neighbour.mux)                      # this is the weight function currently uses the mux given in the pips
            if new_dist < unvisited_dict.get(current_node_neighbour_name, math.inf):
                unvisited_dict[current_node_neighbour_name] = new_dist
                route_dict[current_node_neighbour_name] = current_node_name
                heapq.heappush(
                    unvisited_list,
                    (new_dist, current_node_neighbour_name)
                )
                biggest_queue = max(biggest_queue, len(unvisited_list))

    return route_dict, biggest_queue, routing_map_accesses, math.inf




def a_star(routing_map, src, dest, usage=None, hist=None, pfac=0.0, h_weight=1):
    usage = usage if usage is not None else {}   # this is just for the case when we do not input usage or hist.
    hist = hist if hist is not None else {}

    def manhattan_distance(node_name, destination_name):
        node_tile = node_name.split(".", 1)[0]
        destination_tile = destination_name.split(".", 1)[0]

        node_y_index = node_tile.index("Y")
        destination_y_index = destination_tile.index("Y")
        node_x = int(node_tile[1:node_y_index])
        node_y = int(node_tile[node_y_index + 1:])
        destination_x = int(destination_tile[1:destination_y_index])
        destination_y = int(destination_tile[destination_y_index + 1:])

        return abs(node_x - destination_x) + abs(node_y - destination_y)


    def step_cost(conn, neighbour_name):
        base = 1                       # or int(conn.mux)
        return (base + hist.get(neighbour_name, 0)) * (1 + pfac * usage.get(neighbour_name, 0))


    route_dict = {src: None}
    done_nodes = set()
    unvisited_dict = {src: 0}
    unvisited_list = [(manhattan_distance(src, dest), 0, src)]
    biggest_queue = 1
    routing_map_accesses = 0
    progression_list = []

    while unvisited_list:
        _, current_node_dist, current_node_name = heapq.heappop(unvisited_list)    # this ignores the manhatten distance thingy

        # Ignore an older heap entry if a shorter route was found later.
        if current_node_dist != unvisited_dict.get(current_node_name, math.inf):
            continue
        if current_node_name in done_nodes:
            continue
        done_nodes.add(current_node_name)

        if current_node_name == dest:
          #  print(progression_list)                                                                    progression list is needed for the a* exercise
            return route_dict, biggest_queue, routing_map_accesses, current_node_dist


        current_node_neighbours = routing_map.get(current_node_name, [])
        routing_map_accesses += 1

        for current_node_neighbour in current_node_neighbours:
            current_node_neighbour_name = (
                f"{current_node_neighbour.destination_tile}."
                f"{current_node_neighbour.destination_wire}"
            )
            if current_node_neighbour_name in done_nodes:
                continue
            elif current_node_neighbour_name == dest:
                progression_list.append(current_node_dist + 1)
            new_dist = current_node_dist + step_cost(current_node_neighbour, current_node_neighbour_name)
            #new_dist = current_node_dist + 1 # for 4.2.b we need the amount of wires as a heuristic    #   int(current_node_neighbour.mux)             # this is the weight function currently uses the mux given in the pips
            if new_dist < unvisited_dict.get(current_node_neighbour_name, math.inf):
                unvisited_dict[current_node_neighbour_name] = new_dist
                route_dict[current_node_neighbour_name] = current_node_name
                estimated_total_dist = (
                    new_dist + 3*manhattan_distance(current_node_neighbour_name, dest)      #smth*manhattan distance makes have more weight.  6 is just an idea. Might also not work well with small distances so be careful. 
                )
                heapq.heappush(
                    unvisited_list,
                    (estimated_total_dist, new_dist, current_node_neighbour_name)
                )
                biggest_queue = max(biggest_queue, len(unvisited_list))
    return route_dict, biggest_queue, routing_map_accesses, math.inf



def bfs(routing_map, src, dest):
    if(src == dest):
        return {src: None}, 0, 0, 0
    
    routing_map_accesses = 0          # accesses
    biggest_queue = 0
    route_dict = {}
    route_dict[src] = None
    queue = []
    next_queue = []
    queue.append(src)     # not really sure what src is 
    while(len(queue) != 0):
        if(len(queue) > biggest_queue):
            biggest_queue = len(queue)

        pin_to_check = queue.pop(0)
        connections_list = routing_map.get(pin_to_check, [])
        routing_map_accesses += 1
        # going through all the cnnections that it has.
        for r in range (0, len(connections_list)):
            dest_name = f"{connections_list[r].destination_tile}.{connections_list[r].destination_wire}"
            if dest_name == dest:
                route_dict[dest_name] = pin_to_check
                return  route_dict, biggest_queue, routing_map_accesses, 0                 ## found a connection 
            elif dest_name not in route_dict:
                next_queue.append(dest_name)
                route_dict[dest_name] = pin_to_check          # Add it to the 

        if(len(queue) == 0):
            queue = next_queue   # this prob does not work because of pointers      sikkkkkkkkkeeeeeee
            next_queue = []

    return route_dict, biggest_queue, routing_map_accesses, 0


def reconstruct_path(route_dict, dest):
    path = []
    current = dest

    while current is not None:
        path.append(current)
        current = route_dict[current]

    path.reverse()
    return path


if __name__ == "__main__":
    main()
