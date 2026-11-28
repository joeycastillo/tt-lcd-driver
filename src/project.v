/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module tt_um_joeycastillo_lcd (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire _unused = &{ena, uio_in, ui_in[7:3], 1'b0};

  wire tick;
  prescaler #(.DIV(64)) u_prescaler (
    .clk (clk),
    .rst_n (rst_n),
    .tick (tick)
  );

  wire [1:0] com;
  wire pol;
  phase_seq u_phase_seq (
    .clk (clk),
    .rst_n (rst_n),
    .tick (tick),
    .com (com),
    .pol (pol)
  );

  wire [47:0] data;
  wire load;
  spi_rx u_spi_rx (
    .clk (clk),
    .rst_n (rst_n),
    .sck (ui_in[0]),
    .mosi (ui_in[1]),
    .cs_n (ui_in[2]),
    .data (data),
    .load (load)
  );

  wire [11:0] row;
  frame_buffer u_framebuffer (
    .clk (clk),
    .rst_n (rst_n),
    .load (load),
    .data (data),
    .tick (tick),
    .com (com),
    .pol (pol),
    .row (row)
  );

  wire [11:0] seg_out;
  lcd_out u_lcd_out (
    .com (com),
    .pol (pol),
    .row (row),
    .com_out (uio_out[3:0]),
    .com_oe (uio_oe[3:0]),
    .seg (seg_out)
  );

assign uio_oe[7:4] = 4'b1111;
assign {uio_out[7:4], uo_out[7:0]} = seg_out;

endmodule
