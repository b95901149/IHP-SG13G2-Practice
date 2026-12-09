#!/bin/bash
# bash tools/flow_all.sh name1 name2 ...   (DRC+LVS of several blocks)
cd "$(dirname "$0")/.."
for b in "$@"; do bash tools/flow.sh $b | grep -E "DRC|LVS"; done
