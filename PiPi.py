
import argparse
from dataclasses import dataclass
import heapq
import math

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
        "source",
        nargs="?",
        help="Source pin to start the routing from"
    )

    parser.add_argument(
        "dest",
        nargs="?",
        help="Dest pin to end the routing at"
    )


    args = parser.parse_args()
    routemap = parse_file(args.filename)
    
    route_dict, biggest_queue, routing_map_accesses = bfs(routemap, args.source, args.dest)
    if args.dest in route_dict:
        path = reconstruct_path(route_dict, args.dest)
        print("Found a path: ", path , " took ", routing_map_accesses, " routing map accesses and ", biggest_queue, " was the biggest queue")
    else:
        print("Could not find a connection!")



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


def dijkstra(routing_map, src, dest):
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
            return route_dict, biggest_queue, routing_map_accesses


        current_node_neighbours = routing_map.get(current_node_name, [])
        routing_map_accesses += 1

        for current_node_neighbour in current_node_neighbours:
            current_node_neighbour_name = (
                f"{current_node_neighbour.destination_tile}."
                f"{current_node_neighbour.destination_wire}"
            )
            if current_node_neighbour_name in done_nodes:
                continue

            new_dist = current_node_dist + 1
            if new_dist < unvisited_dict.get(current_node_neighbour_name, math.inf):
                unvisited_dict[current_node_neighbour_name] = new_dist
                route_dict[current_node_neighbour_name] = current_node_name
                heapq.heappush(
                    unvisited_list,
                    (new_dist, current_node_neighbour_name)
                )
                biggest_queue = max(biggest_queue, len(unvisited_list))

    print("Could not find a connection!")
    return route_dict, biggest_queue, routing_map_accesses


def a_star(routing_map, src, dest):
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

    route_dict = {src: None}
    done_nodes = set()
    unvisited_dict = {src: 0}
    unvisited_list = [(manhattan_distance(src, dest), 0, src)]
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

        if current_node_name == dest:
            return route_dict, biggest_queue, routing_map_accesses


        current_node_neighbours = routing_map.get(current_node_name, [])
        routing_map_accesses += 1

        for current_node_neighbour in current_node_neighbours:
            current_node_neighbour_name = (
                f"{current_node_neighbour.destination_tile}."
                f"{current_node_neighbour.destination_wire}"
            )
            if current_node_neighbour_name in done_nodes:
                continue

            new_dist = current_node_dist + 1
            if new_dist < unvisited_dict.get(current_node_neighbour_name, math.inf):
                unvisited_dict[current_node_neighbour_name] = new_dist
                route_dict[current_node_neighbour_name] = current_node_name
                estimated_total_dist = (
                    new_dist + manhattan_distance(current_node_neighbour_name, dest)
                )
                heapq.heappush(
                    unvisited_list,
                    (estimated_total_dist, new_dist, current_node_neighbour_name)
                )
                biggest_queue = max(biggest_queue, len(unvisited_list))
    print("Couldn't find a connections")
    return route_dict, biggest_queue, routing_map_accesses



def bfs(routing_map, src, dest):
    if(src == dest):
        return [], 0, 0
    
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
        print(pin_to_check)
        
        connections_list = routing_map[pin_to_check]
        print(connections_list)
        routing_map_accesses += 1
        # going through all the cnnections that it has.
        for r in range (0, len(connections_list)):
            dest_name = f"{connections_list[r].destination_tile}.{connections_list[r].destination_wire}"
            print(dest_name)
            print(dest)
            print(dest_name == dest)
            if dest_name == dest:
                route_dict[dest_name] = pin_to_check
                return  route_dict, biggest_queue, routing_map_accesses                 ## found a connection 
            elif dest_name not in route_dict:
                next_queue.append(dest_name)
                route_dict[dest_name] = pin_to_check          # Add it to the 

        if(len(queue) == 0):
            queue = next_queue   # this prob does not work because of pointers      sikkkkkkkkkeeeeeee
            next_queue = []

    print("Could not find a connection!")
    return route_dict, biggest_queue, routing_map_accesses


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
