#!/bin/bash
# Run sim.py self-test inside WSL; extra args are passed through.
cd "$(dirname "$0")" && python3 sim.py --selftest "$@"
