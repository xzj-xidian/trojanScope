/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:49:39 2024
/////////////////////////////////////////////////////////////


module s444_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G118, G167, G107, 
        G119, G168, G108 );
  input blif_clk_net, blif_reset_net, G0, G1, G2;
  output G118, G167, G107, G119, G168, G108;
  wire   G11, G12, G14, G15, G16, G17, G18, G19, G20, G21, G22, G23, G24, G25,
         G26, G27, G30, G31, n53, n54, n55, n56, n57, n58, n59, n60, n61, n62,
         n63, n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n77, n78,
         n79, n80, n81, n82, n83, n84, n85, n86, n87, n88, n89, n90, n91, n92,
         n93, n94, n95, n96, n97, n98, n99, n100, n101, n102, n103, n104, n105,
         n106, n107, n108, n109, n110, n111, n112, n113, n114, n115, n116,
         n117, n118, n119, n120, n121, n122, n123, n124, n125, n126, n127,
         n128, n129;
  assign G107 = G25;
  assign G108 = G26;
  assign G118 = G27;
  assign G168 = G30;

  DFFSX1 G29_reg ( .D(n55), .CK(blif_clk_net), .SN(n53), .Q(G167) );
  DFFSX1 G28_reg ( .D(n54), .CK(blif_clk_net), .SN(n53), .Q(G119) );
  DFFSX1 G14_reg ( .D(n71), .CK(blif_clk_net), .SN(n53), .Q(n129), .QN(G14) );
  DFFSX1 G22_reg ( .D(n58), .CK(blif_clk_net), .SN(n53), .Q(n128), .QN(G22) );
  DFFSX1 G16_reg ( .D(n65), .CK(blif_clk_net), .SN(n53), .Q(n127), .QN(G16) );
  DFFSX1 G19_reg ( .D(n61), .CK(blif_clk_net), .SN(n53), .Q(n126), .QN(G19) );
  DFFSX1 G21_reg ( .D(n59), .CK(blif_clk_net), .SN(n53), .Q(n125), .QN(G21) );
  DFFSX1 G24_reg ( .D(n57), .CK(blif_clk_net), .SN(n53), .Q(n124), .QN(G24) );
  DFFSX1 G13_reg ( .D(n64), .CK(blif_clk_net), .SN(n53), .Q(n123) );
  DFFSX1 G20_reg ( .D(n60), .CK(blif_clk_net), .SN(n53), .Q(n122), .QN(G20) );
  DFFSX1 G11_reg ( .D(n68), .CK(blif_clk_net), .SN(n53), .QN(G11) );
  DFFSX1 G12_reg ( .D(n74), .CK(blif_clk_net), .SN(n53), .QN(G12) );
  DFFSX1 G23_reg ( .D(n70), .CK(blif_clk_net), .SN(n53), .QN(G23) );
  DFFSX1 G31_reg ( .D(n66), .CK(blif_clk_net), .SN(n53), .QN(G31) );
  DFFSX1 G18_reg ( .D(n62), .CK(blif_clk_net), .SN(n53), .QN(G18) );
  DFFSX1 G30_reg ( .D(n72), .CK(blif_clk_net), .SN(n53), .QN(G30) );
  DFFSX1 G27_reg ( .D(n56), .CK(blif_clk_net), .SN(n53), .QN(G27) );
  DFFSX1 G25_reg ( .D(n69), .CK(blif_clk_net), .SN(n53), .QN(G25) );
  DFFSX1 G26_reg ( .D(n63), .CK(blif_clk_net), .SN(n53), .QN(G26) );
  DFFSX1 G15_reg ( .D(n73), .CK(blif_clk_net), .SN(n53), .QN(G15) );
  DFFSX1 G17_reg ( .D(n67), .CK(blif_clk_net), .SN(n53), .QN(G17) );
  INVXL U79 ( .A(blif_reset_net), .Y(n53) );
  NOR2XL U80 ( .A(G0), .B(n125), .Y(n104) );
  NAND2XL U81 ( .A(n122), .B(n126), .Y(n95) );
  INVXL U82 ( .A(n95), .Y(n102) );
  NOR4BXL U83 ( .AN(G19), .B(G20), .C(G22), .D(G23), .Y(n105) );
  AOI211XL U84 ( .A0(G21), .A1(n105), .B0(G0), .C0(n124), .Y(n88) );
  AOI31XL U85 ( .A0(n104), .A1(n102), .A2(G23), .B0(n88), .Y(n57) );
  INVXL U86 ( .A(G0), .Y(n100) );
  OAI21XL U87 ( .A0(G21), .A1(G24), .B0(n100), .Y(n106) );
  NAND2XL U88 ( .A(G22), .B(n100), .Y(n121) );
  NOR2BXL U89 ( .AN(G17), .B(n57), .Y(n91) );
  AOI221XL U90 ( .A0(n95), .A1(n106), .B0(n121), .B1(n106), .C0(n91), .Y(n54)
         );
  NOR2XL U91 ( .A(n122), .B(n126), .Y(n101) );
  NOR3XL U92 ( .A(G15), .B(G17), .C(G16), .Y(n77) );
  NOR2XL U93 ( .A(G12), .B(G11), .Y(n99) );
  AOI21XL U94 ( .A0(n99), .A1(n123), .B0(n129), .Y(n92) );
  NOR2XL U95 ( .A(G31), .B(n92), .Y(n85) );
  NOR2XL U96 ( .A(n77), .B(n85), .Y(n78) );
  NAND2XL U97 ( .A(G18), .B(n78), .Y(n81) );
  OAI21XL U98 ( .A0(G21), .A1(n95), .B0(G22), .Y(n79) );
  NAND2XL U99 ( .A(n100), .B(n79), .Y(n94) );
  NOR2XL U100 ( .A(n81), .B(n94), .Y(n97) );
  AND2XL U101 ( .A(n101), .B(n97), .Y(n83) );
  NAND2XL U102 ( .A(n100), .B(n81), .Y(n114) );
  AOI21XL U103 ( .A0(n114), .A1(n94), .B0(n128), .Y(n80) );
  AOI21XL U104 ( .A0(n83), .A1(G21), .B0(n80), .Y(n58) );
  INVXL U105 ( .A(n81), .Y(n82) );
  OAI21XL U106 ( .A0(n101), .A1(G22), .B0(n82), .Y(n84) );
  AOI22XL U107 ( .A0(n104), .A1(n84), .B0(n83), .B1(n125), .Y(n59) );
  INVXL U108 ( .A(n114), .Y(n118) );
  AOI22XL U109 ( .A0(G19), .A1(n118), .B0(n97), .B1(n126), .Y(n61) );
  INVXL U110 ( .A(n85), .Y(n110) );
  NAND2XL U111 ( .A(G15), .B(n110), .Y(n109) );
  NOR2XL U112 ( .A(n127), .B(n109), .Y(n117) );
  AOI21XL U113 ( .A0(n127), .A1(n109), .B0(n117), .Y(n86) );
  NAND2XL U114 ( .A(n118), .B(n86), .Y(n65) );
  NAND2XL U115 ( .A(n104), .B(G23), .Y(n87) );
  OAI22XL U116 ( .A0(G21), .A1(n121), .B0(G22), .B1(n87), .Y(n89) );
  AOI21XL U117 ( .A0(n102), .A1(n89), .B0(n88), .Y(n90) );
  NOR2XL U118 ( .A(n91), .B(n90), .Y(n55) );
  NOR2XL U119 ( .A(G0), .B(n92), .Y(n111) );
  NAND2XL U120 ( .A(G12), .B(G11), .Y(n98) );
  NOR2XL U121 ( .A(n123), .B(n98), .Y(n112) );
  AOI21XL U122 ( .A0(n123), .A1(n98), .B0(n112), .Y(n93) );
  NAND2XL U123 ( .A(n111), .B(n93), .Y(n64) );
  OAI21XL U124 ( .A0(n101), .A1(n94), .B0(n114), .Y(n96) );
  OAI211XL U125 ( .A0(G20), .A1(n97), .B0(n96), .C0(n95), .Y(n60) );
  NAND2BXL U126 ( .AN(G11), .B(n111), .Y(n68) );
  NAND3BXL U127 ( .AN(n99), .B(n111), .C(n98), .Y(n74) );
  NAND2XL U128 ( .A(n101), .B(n100), .Y(n108) );
  NAND3BXL U129 ( .AN(n108), .B(n125), .C(n124), .Y(n72) );
  OAI21XL U130 ( .A0(n102), .A1(G22), .B0(G23), .Y(n103) );
  OAI211XL U131 ( .A0(n105), .A1(n124), .B0(n104), .C0(n103), .Y(n69) );
  OAI21XL U132 ( .A0(n121), .A1(G19), .B0(n106), .Y(n107) );
  INVXL U133 ( .A(n107), .Y(n120) );
  NAND2XL U134 ( .A(n120), .B(n108), .Y(n63) );
  OAI211XL U135 ( .A0(G15), .A1(n110), .B0(n118), .C0(n109), .Y(n73) );
  OAI21XL U136 ( .A0(G14), .A1(n112), .B0(n111), .Y(n71) );
  AOI21XL U137 ( .A0(G23), .A1(G2), .B0(G0), .Y(n113) );
  OAI21XL U138 ( .A0(G23), .A1(G2), .B0(n113), .Y(n70) );
  AOI21XL U139 ( .A0(G17), .A1(n117), .B0(n114), .Y(n115) );
  OAI21XL U140 ( .A0(G17), .A1(n117), .B0(n115), .Y(n67) );
  AOI21XL U141 ( .A0(G31), .A1(G1), .B0(G0), .Y(n116) );
  OAI21XL U142 ( .A0(G31), .A1(G1), .B0(n116), .Y(n66) );
  AND2XL U143 ( .A(G17), .B(n117), .Y(n119) );
  OAI21XL U144 ( .A0(G18), .A1(n119), .B0(n118), .Y(n62) );
  OAI21XL U145 ( .A0(n122), .A1(n121), .B0(n120), .Y(n56) );
endmodule

