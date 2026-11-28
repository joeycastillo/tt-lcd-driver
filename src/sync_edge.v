/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module sync_edge #(
    parameter [0:0] RESET_VAL = 1'b0
) (
    input  wire clk,
    input  wire rst_n,
    input  wire d,
    output wire q,
    output wire rise,
    output wire fall
);

  reg [2:0] shift;                      // holds the last three values of d

  always @(posedge clk) begin
    if (!rst_n)                         // if reset is asserted...
    begin
        shift <= {3{RESET_VAL}};        // fill the shift register with the reset value
    end
    else
    begin
        shift <= {shift[1:0], d};       // otherwise continuously sample D into the rightmost bit
    end
  end

  assign q = shift[1];                  // q gets the value of d at the previous clock sample
  assign rise = shift[1] & ~shift[2];   // this is a rising edge if were low and went high
  assign fall = ~shift[1] & shift[2];   // or a falling edge if were high and went low

endmodule
