
import argparse
from dataclasses import dataclass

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
    parse_file(args.filename)

    print("Reading file:", args.filename)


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
        
        connections_list = routing_map[pin_to_check]
        routing_map_accesses += 1
        # going through all the cnnections that it has.
        for r in range (0, len(connections_list)):
            dest_name = f"{connections_list[r].destination_tile}.{connections_list[r].destination_wire}"
            if(dest_name == dest):
                return  route_dict, biggest_queue, routing_map_accesses                 ## found a connection 
            elif dest_name not in route_dict:
                next_queue.append(dest_name)
                route_dict[dest_name] = pin_to_check          # Add it to the 

        if(len(queue) == 0):
            queue = next_queue   # this prob does not work because of pointers      sikkkkkkkkkeeeeeee
            next_queue = []

    print("Could not find a connection!")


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
