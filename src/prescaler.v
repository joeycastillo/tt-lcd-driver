/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module prescaler #(
    parameter DIV = 64
) (
    input  wire clk,
    input  wire rst_n,
    output reg  tick
);

  localparam integer WIDTH = $clog2(DIV);
  localparam integer TOP = DIV - 1;

  reg [WIDTH-1:0] count;

  always @(posedge clk)
  begin
    if (!rst_n)                         // if reset is asserted
    begin
      count <= 0;                       // load the initial count
      tick  <= 1'b0;                    // and set tick low
    end
    else if (count == TOP[WIDTH-1:0])   // if counter is full
    begin
      count <= 0;                       // reset the count
      tick  <= 1'b1;                    // and set tick high
    end
    else
    begin                               // othewrwise we are just counting
      count <= count + 1'b1;            // increment the count
      tick  <= 1'b0;                    // and ensure tick is low
    end
  end


endmodule
