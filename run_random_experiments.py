from pathlib import Path
import subprocess
import sys


PERCENTAGES = (20, 40, 60, 80, 100)
SINK_COUNTS = (1, 2, 3, 4)


def run_experiments(output_path):
    project_dir = Path(__file__).resolve().parent
    output_path = Path(output_path).expanduser().resolve()

    with output_path.open("w", encoding="utf-8") as output_file:
        for percentage in PERCENTAGES:
            for sinks_per_output in SINK_COUNTS:
                print(
                    f"\n=== {percentage}% of outputs, "
                    f"{sinks_per_output} sinks per output ===",
                    file=output_file,
                    flush=True,
                )
                print(
                    f"Running {percentage}% / {sinks_per_output} sinks "
                    f"(logging to {output_path})",
                    flush=True,
                )
                result = subprocess.run(
                    [
                        sys.executable,
                        str(project_dir / "PiPi.py"),
                        "--random-test",
                        f"{percentage}%",
                        str(sinks_per_output),
                    ],
                    cwd=project_dir,
                    stdout=output_file,
                    stderr=subprocess.STDOUT,
                    check=False,
                )
                print(f"Process exit code: {result.returncode}", file=output_file)
                output_file.flush()


def main():
    if len(sys.argv) > 2:
        raise SystemExit(f"Usage: {Path(sys.argv[0]).name} [OUTPUT_FILE]")

    output_path = (
        Path(sys.argv[1])
        if len(sys.argv) == 2
        else Path(__file__).resolve().parent / "random_routing_experiments.txt"
    )
    run_experiments(output_path)


if __name__ == "__main__":
    main()
