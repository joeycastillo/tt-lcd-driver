/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module phase_seq (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       tick,
    output wire [1:0] com,
    output wire       pol
);

  reg [1:0] act_com;
  reg act_pol;

  always @(posedge clk)
  begin
    if (!rst_n)                     // if reset is asserted
    begin
      act_com <= 0;                 // start with COM0
      act_pol <= 0;                 // driven low
    end
    else if (tick)                  // otherwise, did the prescaler tick?
    begin                           // then move the signals.
      if (act_pol)                  // if polarity is high (we already had a low beat)...
      begin
        act_com <= act_com + 1'b1;  // ...increment COM, wrapping if needed.
      end
      act_pol <= ~act_pol;          // either way, invert polarity for the next tick
    end
  end

  assign com = act_com;
  assign pol = act_pol;

endmodule
