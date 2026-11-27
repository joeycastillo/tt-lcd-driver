#!/bin/sh
# See the gates: an RTL diagram and a gate count for one module.
#   scripts/gates.sh prescaler src/prescaler.v
#   PRE="chparam -set DIV 5 prescaler" scripts/gates.sh prescaler src/prescaler.v
#   scripts/gates.sh spi_rx src/sync_edge.v src/spi_rx.v
set -e
top=$1; shift
mkdir -p build
yosys -q -p "read_verilog $*; ${PRE:+$PRE;} hierarchy -top $top; proc; opt; show -format svg -prefix build/${top}_rtl $top"
yosys -q -p "read_verilog $*; ${PRE:+$PRE;} synth -top $top -flatten; tee -q -o build/${top}.stat stat"
# Yosys <= 0.4x prints "Number of cells:"; newer versions print "N cells".
sed -nE '/Number of cells| cells$/,/^$/p' "build/${top}.stat"
echo "RTL diagram: build/${top}_rtl.svg"
