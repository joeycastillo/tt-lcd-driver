# Makefile
# See https://docs.cocotb.org/en/stable/quickstart.html for more info

# defaults
SIM ?= icarus
FST ?= -fst # Use more efficient FST format
TOPLEVEL_LANG ?= verilog
SRC_DIR = $(PWD)/../src
PROJECT_SOURCES = prescaler.v phase_seq.v lcd_out.v sync_edge.v spi_rx.v frame_buffer.v project.v

ifeq ($(SYNTH),yes)

# Post-synthesis simulation of Yosys's generic netlist (no PDK needed).
# Make the netlist first:
#   yosys -q -p "read_verilog $(SRC_DIR)/*.v; synth -top tt_um_joeycastillo_lcd -flatten; write_verilog -noattr synth_netlist.v"
SIM_BUILD				= sim_build/synth
VERILOG_SOURCES += $(PWD)/synth_netlist.v
YOSYS_SHARE ?= $(shell yosys-config --datdir 2>/dev/null || echo $(dir $(shell which yosys))../share/yosys)
VERILOG_SOURCES += $(YOSYS_SHARE)/simcells.v

else ifneq ($(GATES),yes)

# RTL simulation:
SIM_BUILD				= sim_build/rtl
VERILOG_SOURCES += $(addprefix $(SRC_DIR)/,$(PROJECT_SOURCES))

else

# Gate level simulation:
SIM_BUILD				= sim_build/gl
COMPILE_ARGS    += -DGL_TEST
COMPILE_ARGS    += -DFUNCTIONAL
COMPILE_ARGS    += -DUSE_POWER_PINS
COMPILE_ARGS    += -DSIM
COMPILE_ARGS    += -DUNIT_DELAY=\#1
VERILOG_SOURCES += $(PDK_ROOT)/sky130A/libs.ref/sky130_fd_sc_hd/verilog/primitives.v
VERILOG_SOURCES += $(PDK_ROOT)/sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v

# this gets copied in by the GDS action workflow
VERILOG_SOURCES += $(PWD)/gate_level_netlist.v

endif

# Allow sharing configuration between design and testbench via `include`:
COMPILE_ARGS 		+= -I$(SRC_DIR)

# Include the testbench sources:
VERILOG_SOURCES += $(PWD)/tb.v
TOPLEVEL = tb

# List test modules to run, separated by commas and without the .py suffix:
COCOTB_TEST_MODULES = test

# include cocotb's make rules to take care of the simulator setup
include $(shell cocotb-config --makefiles)/Makefile.sim
