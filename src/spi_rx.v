/*
 * Copyright (c) 2026 Joey Castillo
 * SPDX-License-Identifier: CERN-OHL-P-2.0
 */

`default_nettype none

module spi_rx (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sck,
    input  wire        mosi,
    input  wire        cs_n,
    output reg  [47:0] data,
    output reg         load
);

  reg [5:0] count;  // bits received this frame. we want exactly 48.

  wire sck_rise;    // rising edge of SCK
  wire mosi_sync;   // sampled value on MOSI
  wire cs_n_sync;   // sampled value on CS
  wire cs_n_rise;   // rising edge of CS

  // unused wires
  wire spi_unused_1, spi_unused_2, spi_unused_3, spi_unused_4, spi_unused_5;

  sync_edge #(.RESET_VAL(1'b1)) se_csn (
    .clk(clk),
    .rst_n(rst_n),
    .d(cs_n),
    .q(cs_n_sync),
    .rise(cs_n_rise),
    .fall(spi_unused_1)
  );

  sync_edge se_sck (
    .clk(clk),
    .rst_n(rst_n),
    .d(sck),
    .q(spi_unused_2),
    .rise(sck_rise),
    .fall(spi_unused_3)
  );

  sync_edge se_mosi (
    .clk(clk),
    .rst_n(rst_n),
    .d(mosi),
    .q(mosi_sync),
    .rise(spi_unused_4),
    .fall(spi_unused_5)
  );

  always @(posedge clk)
  begin
    if (!rst_n)                             // if reset is asserted
    begin
      load <= 1'b0;                         // set load to 0
      count <= 6'b0;                        // set count to 0
    end
    else if (cs_n_rise)                     // if CS rose, that ended the transaction
    begin
      if (count == 48) load <= 1'b1;        // strobe load high if we got exactly 48 bits.
      else load <= 1'b0;                    // otherwise, load remains low.
      count <= 6'b0;                        // either way, reset the count
    end
    else if (!cs_n_sync)                    // otherwise if chip select is active
    begin
      load <= 1'b0;                         // set load to 0
      if (sck_rise)                         // and if we caught the rising edge of SCK...
      begin
        data <= {data[46:0], mosi_sync};    // ...shift latest bit into data.
        if (count != 6'b111111)             // then, as long as the counter isn't about to overflow,
          count <= count + 1'b1;            // increment the count
      end
    end
    else                                    // otherwise chip select is inactive
    begin
      load <= 1'b0;                         // set load to 0
      count <= 6'b0;                        // reset count
    end
  end

endmodule
