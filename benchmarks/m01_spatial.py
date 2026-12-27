"""Run M01 contracts and measure equivalent RGB region layouts."""
import argparse

from m01.contracts import check
from m01.experiment import benchmark
from m01.model import require


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=31)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    check()
    if not args.check:
        require(args.samples >= 1, "se requiere al menos una muestra")
        benchmark(args.samples)
