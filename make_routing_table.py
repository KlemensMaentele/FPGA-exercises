import csv


results = {}
with open("routing_experiment.csv", newline="") as file:
    for row in csv.DictReader(file):
        results[(row["corner"], row["algorithm"])] = row

lines = [
    "| Destination | BFS (lookups / peak) | Dijkstra (lookups / peak) | A* (lookups / peak) | Hops |",
    "|---|---:|---:|---:|---:|",
]

for corner in ("top-left", "bottom-left", "top-right", "bottom-right"):
    cells = [corner.capitalize()]
    for algorithm in ("bfs", "dijkstra", "a*"):
        row = results[(corner, algorithm)]
        cells.append(f'{int(row["lookups"]):,} / {int(row["peak_queue"]):,}')
    cells.append(results[(corner, "bfs")]["hops"])
    lines.append("| " + " | ".join(cells) + " |")

table = "\n".join(lines) + "\n"
with open("routing_experiment_table.md", "w") as file:
    file.write(table)

print(table)
