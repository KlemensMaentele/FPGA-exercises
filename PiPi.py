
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
        metavar=("PERCENT", "SINKS_PER_OUTPUT"),
        help="Route to random LUT inputs for this percentage of LUT outputs; "
             "PERCENT may include a trailing %% (example: --random-test 20%% 3)"
    )

    parser.add_argument(
        "--swap",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Use LUT input swapping (a* only)."
    )

    args = parser.parse_args()
    routemap = parse_file(args.filename)

    if args.random_test is not None:
        if args.test_routing:
            parser.error("--random-test and --test-routing cannot be used together")
        try:
            percentage = float(args.random_test[0].removesuffix("%"))
        except ValueError:
            parser.error("PERCENT must be a number between 0 and 100")
        try:
            destinations_per_source = int(args.random_test[1])
        except ValueError:
            parser.error("SINKS_PER_OUTPUT must be a positive integer")
        try:
            test_random_routes(routemap, percentage, destinations_per_source)
        except ValueError as error:
            parser.error(str(error))
        return

    routing_algorithms = {
        "bfs": bfs,
        "dijkstra": dijkstra,
        "a*": a_star,
    }


    if args.test_routing:
        test_setup(routing_algorithms, routemap)
        return

    if not args.source or not args.dest:
        parser.error("--input and --output are required unless --test-routing is enabled")

    if args.swap:
        if args.routing != "a*":
            parser.error("--swap only works together with -r a*")
        route_dict, biggest_queue, routing_map_accesses, cost, reached = a_star_swap(
            routemap, args.source, args.dest
        )
        final_pin = reached
    else:
        route_dict, biggest_queue, routing_map_accesses, cost = routing_algorithms[args.routing](
            routemap, args.source, args.dest
        )
        final_pin = args.dest if args.dest in route_dict else None

    if final_pin is not None:
        path = reconstruct_path(route_dict, final_pin)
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
    test_routes = (           # top left to the different corners of the fpga
        ("X1Y1.LA_O", "X1Y1.LH_I0"),
        ("X1Y1.LA_O", "X1Y4.LH_I0"),
        ("X1Y1.LA_O", "X3Y1.LH_I0"),
        ("X1Y1.LA_O", "X3Y4.LH_I0"),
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
               # f"Path: {path}; "
                "\n"
                f"Path length: {path_length}; "
                "\n"
            )


# Big picture Idea, connects the src_dest_pairs one by one using the algorithm and the 
# routing_map given(which also stores the weights for the connections)
# Stores the wire usage in: usage_dict. 
def path_finder(routing_map, src_dest_pairs, pfac_init=0.5, pfac_growth=1.6,
                hfac=0.5, max_iter=50, capacity=1, verbose=False, swap=True):
    hist = {}         # history of overuse             damn
    pfac = pfac_init

    for iteration in range(1, max_iter + 1):
        usage = {}       # wire -> set of source pins using the wire
        routes = {}
        total_route_cost = 0
        total_path_length = 0

        for pair in src_dest_pairs:
            src, dest = pair[0], pair[1]
            if swap:   # LUT input swapping: may end on any pin of dest's LUT
                route_dict, _, _, route_cost, reached = a_star_swap(
                    routing_map, src, dest, usage, hist, pfac
                )
            else:
                route_dict, _, _, route_cost = a_star(
                    routing_map, src, dest, usage, hist, pfac
                )
                reached = dest if dest in route_dict else None
            if reached is None:
                raise ValueError(f"No path from {src} to {dest}")
            total_route_cost += route_cost
            path = reconstruct_path(route_dict, reached)
            total_path_length += len(path) - 1
            routes[pair] = path
            for wire in path:
                usage.setdefault(wire, set()).add(src)

        overused = {}
        for wire, source_pins in usage.items():
            usage_count = len(source_pins)
            if usage_count > capacity:
                overused[wire] = usage_count

        if verbose:
            overused_wire_count = len(overused)
            overused_wire_traffic = sum(overused.values())
            print(
                f"run {iteration}: "
                f"overused_wires={overused_wire_count}; "
                f"traffic_on_overused_wires={overused_wire_traffic}; "
                f"total_route_cost={total_route_cost:.2f}; "
                f"total_path_length={total_path_length}; "
                #f"details={overused}"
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

    print(
        f"Routing {len(pairs)} connections from {source_count} LUT outputs "
        f"({percentage:g}%), {destinations_per_source} sinks per output"
    )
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




def a_star(routing_map, src, dest, usage=None, hist=None, pfac=0.0):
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
        source_count = len(usage.get(neighbour_name, ()))
        return (base + hist.get(neighbour_name, 0)) * (1 + pfac * source_count)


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
            print(progression_list)                                                                    #progression list is needed for the a* exercise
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



def lut_input_group(pin):
    """LUT input swapping: all 4 input pins of the LUT that 'pin' belongs to.
    'X2Y3.LA_I2' -> ['X2Y3.LA_I0', 'X2Y3.LA_I1', 'X2Y3.LA_I2', 'X2Y3.LA_I3']
    The 4 pins are logically interchangeable (the LUT truth table is permuted)."""
    tile, wire = pin.split(".", 1)
    lut = wire[:2]                      # e.g. 'LA'
    return [f"{tile}.{lut}_I{i}" for i in range(4)]


def a_star_swap(routing_map, src, dest, usage=None, hist=None, pfac=0.0, h_weight=3):
    #Like a_star, but with LUT input swapping: the search stops at the first
    #(= cheapest) pin of dest's LUT that it reaches, not only at dest itself.
    #Pin congestion is part of the cost (usage/hist), so a busy pin is avoided.

    usage = usage if usage is not None else {}
    hist = hist if hist is not None else {}
    targets = set(lut_input_group(dest))

    # all 4 pins are in the same tile -> one heuristic target is enough
    dest_tile = dest.split(".", 1)[0]
    dest_y_index = dest_tile.index("Y")
    dest_x = int(dest_tile[1:dest_y_index])
    dest_y = int(dest_tile[dest_y_index + 1:])

    def manhattan_distance(node_name):
        tile = node_name.split(".", 1)[0]
        y_index = tile.index("Y")
        return abs(int(tile[1:y_index]) - dest_x) + abs(int(tile[y_index + 1:]) - dest_y)

    def step_cost(neighbour_name):
        source_count = len(usage.get(neighbour_name, ()))
        return (1 + hist.get(neighbour_name, 0)) * (1 + pfac * source_count)

    route_dict = {src: None}
    done_nodes = set()
    unvisited_dict = {src: 0}
    unvisited_list = [(manhattan_distance(src), 0, src)]
    biggest_queue = 1
    routing_map_accesses = 0

    while unvisited_list:
        _, current_node_dist, current_node_name = heapq.heappop(unvisited_list)

        # Ignore an older heap entry if a shorter route was found later.
        if current_node_dist != unvisited_dict.get(current_node_name, math.inf):
            continue
        if current_node_name in done_nodes:
            continue
        done_nodes.add(current_node_name)

        if current_node_name in targets:      # first pin of the LUT wins
            return route_dict, biggest_queue, routing_map_accesses, current_node_dist, current_node_name

        routing_map_accesses += 1
        for conn in routing_map.get(current_node_name, []):
            neighbour_name = f"{conn.destination_tile}.{conn.destination_wire}"
            if neighbour_name in done_nodes:
                continue
            new_dist = current_node_dist + step_cost(neighbour_name)
            if new_dist < unvisited_dict.get(neighbour_name, math.inf):
                unvisited_dict[neighbour_name] = new_dist
                route_dict[neighbour_name] = current_node_name
                heapq.heappush(
                    unvisited_list,
                    (new_dist + h_weight * manhattan_distance(neighbour_name), new_dist, neighbour_name)
                )
                biggest_queue = max(biggest_queue, len(unvisited_list))

    return route_dict, biggest_queue, routing_map_accesses, math.inf, None



def bfs(routing_map, src, dest):
    if(src == dest):
        return {src: None}, 0, 0, 0
    
    routing_map_accesses = 0          # accesses
    biggest_queue = 0
    route_dict = {}
    route_dict[src] = None
    queue = []
    next_queue = []
    queue.append(src) 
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