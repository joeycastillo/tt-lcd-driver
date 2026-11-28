/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module lcd_out (
    input  wire [1:0]  com,
    input  wire        pol,
    input  wire [11:0] row,
    output wire [3:0]  com_out,
    output wire [3:0]  com_oe,
    output wire [11:0] seg
);

  assign com_out = {4{pol}};      // we can duplicate the polarity bit on all four outputs
  assign com_oe = 1 << com;       // because only one output will be enabled.
  assign seg = pol ? ~row : row;  // then pass the row inverted when pol is 1, or unchanged for 0

endmodule
