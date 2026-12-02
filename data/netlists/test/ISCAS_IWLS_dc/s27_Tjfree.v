/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:27:48 2024
/////////////////////////////////////////////////////////////


module s27_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G3, G17 );
  input blif_clk_net, blif_reset_net, G0, G1, G2, G3;
  output G17;
  wire   G5, G6, G7, n4, n5, n6, n8, n9, n10;

  DFFSX1 G7_reg ( .D(n6), .CK(blif_clk_net), .SN(n4), .QN(G7) );
  DFFSX1 G5_reg ( .D(n5), .CK(blif_clk_net), .SN(n4), .QN(G5) );
  DFFSX1 G6_reg ( .D(G17), .CK(blif_clk_net), .SN(n4), .QN(G6) );
  NOR2XL U10 ( .A(G7), .B(G1), .Y(n9) );
  AOI22XL U11 ( .A0(G3), .A1(n9), .B0(G6), .B1(n8), .Y(n10) );
  INVXL U12 ( .A(G0), .Y(n8) );
  INVXL U13 ( .A(blif_reset_net), .Y(n4) );
  OR2XL U14 ( .A(n9), .B(G2), .Y(n6) );
  OR2X2 U15 ( .A(G5), .B(n10), .Y(G17) );
  NAND2XL U16 ( .A(G0), .B(G17), .Y(n5) );
endmodule

