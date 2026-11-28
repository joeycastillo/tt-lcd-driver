/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module frame_buffer (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        load,
    input  wire [47:0] data,
    input  wire        tick,
    input  wire [1:0]  com,
    input  wire        pol,
    output reg  [11:0] row
);

  reg [47:0] framebuffer;             // framebuffer holds the last full frame received
  wire [1:0] com_next = com + 2'd1;   // com_next follows the next COM line to be driven

  always @(posedge clk)
  begin
    if (!rst_n)                       // if reset is asserted
    begin
      framebuffer <= 0;               // set all pixels in the framebuffer off
      row <= 0;                       // set all pixels in the driven row off
    end
    else
    begin
      if (load) framebuffer <= data;  // if load was strobed, write data to the framebuffer.
      if (tick && pol)                // if pol has hit both 0 and then 1, the segments have been driven without DC bias.
        row <= framebuffer[com_next * 12 +: 12];  // now we can load the next row's segment data from the buffer.
    end
  end

endmodule
