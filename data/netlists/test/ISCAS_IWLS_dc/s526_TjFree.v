/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:54:36 2024
/////////////////////////////////////////////////////////////


module s526_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G198, G213, G147, 
        G199, G214, G148 );
  input blif_clk_net, blif_reset_net, G0, G1, G2;
  output G198, G213, G147, G199, G214, G148;
  wire   G10, G11, G12, G13, G14, G15, G16, G17, G18, G19, G20, G21, G23, G24,
         G25, G26, G27, G28, G29, G30, n54, n55, n56, n57, n58, n59, n60, n61,
         n62, n63, n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75,
         n76, n77, n78, n79, n80, n81, n82, n83, n84, n85, n86, n87, n88, n89,
         n90, n91, n92, n93, n94, n95, n96, n97, n98, n99, n100, n101, n102,
         n103, n104, n105, n106, n107, n108, n109, n110, n111, n112, n113,
         n114, n115, n116, n117, n118, n119, n120, n121, n122, n123, n124,
         n125, n126, n127, n128, n129, n130, n131;
  assign G147 = G23;
  assign G148 = G24;
  assign G198 = G25;
  assign G199 = G26;
  assign G213 = G27;
  assign G214 = G28;

  DFFSX1 G22_reg ( .D(n71), .CK(blif_clk_net), .SN(n54), .Q(n131) );
  DFFSX1 G17_reg ( .D(n60), .CK(blif_clk_net), .SN(n54), .Q(n130), .QN(G17) );
  DFFSX1 G10_reg ( .D(n64), .CK(blif_clk_net), .SN(n54), .Q(n129), .QN(G10) );
  DFFSX1 G18_reg ( .D(n67), .CK(blif_clk_net), .SN(n54), .Q(n128), .QN(G18) );
  DFFSX1 G21_reg ( .D(n58), .CK(blif_clk_net), .SN(n54), .Q(n127), .QN(G21) );
  DFFSX1 G20_reg ( .D(n70), .CK(blif_clk_net), .SN(n54), .Q(n126), .QN(G20) );
  DFFSX1 G14_reg ( .D(n74), .CK(blif_clk_net), .SN(n54), .Q(n125), .QN(G14) );
  DFFSX1 G13_reg ( .D(n69), .CK(blif_clk_net), .SN(n54), .Q(n124), .QN(G13) );
  DFFSX1 G15_reg ( .D(n62), .CK(blif_clk_net), .SN(n54), .QN(G15) );
  DFFSX1 G11_reg ( .D(n73), .CK(blif_clk_net), .SN(n54), .QN(G11) );
  DFFSX1 G29_reg ( .D(n72), .CK(blif_clk_net), .SN(n54), .QN(G29) );
  DFFSX1 G30_reg ( .D(n68), .CK(blif_clk_net), .SN(n54), .QN(G30) );
  DFFSX1 G16_reg ( .D(n61), .CK(blif_clk_net), .SN(n54), .QN(G16) );
  DFFSX1 G19_reg ( .D(n55), .CK(blif_clk_net), .SN(n54), .QN(G19) );
  DFFSX1 G12_reg ( .D(n65), .CK(blif_clk_net), .SN(n54), .QN(G12) );
  DFFSX1 G23_reg ( .D(n75), .CK(blif_clk_net), .SN(n54), .QN(G23) );
  DFFSX1 G26_reg ( .D(n59), .CK(blif_clk_net), .SN(n54), .QN(G26) );
  DFFSX1 G25_reg ( .D(n66), .CK(blif_clk_net), .SN(n54), .QN(G25) );
  DFFSX1 G27_reg ( .D(n63), .CK(blif_clk_net), .SN(n54), .QN(G27) );
  DFFSX1 G24_reg ( .D(n57), .CK(blif_clk_net), .SN(n54), .QN(G24) );
  DFFSX1 G28_reg ( .D(n56), .CK(blif_clk_net), .SN(n54), .QN(G28) );
  AND4XL U78 ( .A(n118), .B(n117), .C(n116), .D(n115), .Y(n119) );
  INVXL U79 ( .A(blif_reset_net), .Y(n54) );
  NOR3XL U80 ( .A(n129), .B(G11), .C(G14), .Y(n102) );
  AOI21XL U81 ( .A0(n102), .A1(G15), .B0(G30), .Y(n76) );
  INVXL U82 ( .A(n76), .Y(n89) );
  NAND2XL U83 ( .A(G16), .B(n89), .Y(n88) );
  AOI21XL U84 ( .A0(n130), .A1(n88), .B0(G0), .Y(n77) );
  NOR2XL U85 ( .A(G18), .B(n88), .Y(n120) );
  NAND2XL U86 ( .A(G19), .B(n120), .Y(n81) );
  NAND2BXL U87 ( .AN(n88), .B(G17), .Y(n78) );
  NAND3XL U88 ( .A(n77), .B(n81), .C(n78), .Y(n60) );
  NOR2XL U89 ( .A(n128), .B(n78), .Y(n123) );
  AOI211XL U90 ( .A0(n128), .A1(n78), .B0(G0), .C0(n123), .Y(n79) );
  INVXL U91 ( .A(n79), .Y(n67) );
  INVXL U92 ( .A(G0), .Y(n90) );
  NAND2XL U93 ( .A(n90), .B(n129), .Y(n64) );
  NAND2XL U94 ( .A(G11), .B(G10), .Y(n86) );
  NOR2XL U95 ( .A(n125), .B(n86), .Y(n104) );
  AOI211XL U96 ( .A0(n125), .A1(n86), .B0(G0), .C0(n104), .Y(n80) );
  INVXL U97 ( .A(n80), .Y(n74) );
  NOR2XL U98 ( .A(G17), .B(n81), .Y(n82) );
  NAND2XL U99 ( .A(G20), .B(n82), .Y(n113) );
  OAI211XL U100 ( .A0(G20), .A1(n82), .B0(n90), .C0(n113), .Y(n70) );
  NOR2XL U101 ( .A(n126), .B(G29), .Y(n85) );
  NAND2XL U102 ( .A(G12), .B(n124), .Y(n116) );
  NOR2XL U103 ( .A(G21), .B(n116), .Y(n84) );
  NAND3XL U104 ( .A(n84), .B(G29), .C(n126), .Y(n83) );
  AOI22XL U105 ( .A0(n85), .A1(n84), .B0(n131), .B1(n83), .Y(n110) );
  NAND2XL U106 ( .A(n90), .B(n110), .Y(n71) );
  AOI31XL U107 ( .A0(G10), .A1(G15), .A2(n125), .B0(G0), .Y(n87) );
  OAI211XL U108 ( .A0(G11), .A1(G10), .B0(n87), .C0(n86), .Y(n73) );
  OAI211XL U109 ( .A0(G16), .A1(n89), .B0(n90), .C0(n88), .Y(n61) );
  NOR2XL U110 ( .A(n127), .B(n113), .Y(n112) );
  NAND2XL U111 ( .A(G12), .B(n112), .Y(n98) );
  OAI211XL U112 ( .A0(G12), .A1(n112), .B0(n90), .C0(n98), .Y(n65) );
  AOI21XL U113 ( .A0(G13), .A1(G21), .B0(G12), .Y(n92) );
  NOR2XL U114 ( .A(G12), .B(G21), .Y(n108) );
  NAND2XL U115 ( .A(G13), .B(n108), .Y(n91) );
  INVXL U116 ( .A(n110), .Y(n118) );
  OAI21XL U117 ( .A0(G20), .A1(n91), .B0(n118), .Y(n93) );
  INVXL U118 ( .A(n93), .Y(n95) );
  OAI211XL U119 ( .A0(G25), .A1(n92), .B0(n95), .C0(n116), .Y(n66) );
  NAND2XL U120 ( .A(G18), .B(n110), .Y(n109) );
  NOR2XL U121 ( .A(n108), .B(n124), .Y(n105) );
  AOI32XL U122 ( .A0(G27), .A1(n109), .A2(n105), .B0(n93), .B1(n109), .Y(n63)
         );
  NAND2XL U123 ( .A(n124), .B(n126), .Y(n115) );
  AOI21XL U124 ( .A0(G21), .A1(n115), .B0(G12), .Y(n94) );
  AOI32XL U125 ( .A0(G13), .A1(n95), .A2(G24), .B0(n94), .B1(n95), .Y(n57) );
  NOR2XL U126 ( .A(G12), .B(G13), .Y(n107) );
  NOR3XL U127 ( .A(n107), .B(n108), .C(n110), .Y(n96) );
  OAI21XL U128 ( .A0(G23), .A1(n124), .B0(n96), .Y(n75) );
  AOI21XL U129 ( .A0(G29), .A1(G2), .B0(G0), .Y(n97) );
  OAI21XL U130 ( .A0(G29), .A1(G2), .B0(n97), .Y(n72) );
  INVXL U131 ( .A(n108), .Y(n117) );
  OAI21XL U132 ( .A0(n113), .A1(n117), .B0(n98), .Y(n99) );
  AOI211XL U133 ( .A0(G13), .A1(n99), .B0(G0), .C0(n107), .Y(n100) );
  OAI21XL U134 ( .A0(G13), .A1(n112), .B0(n100), .Y(n69) );
  AOI21XL U135 ( .A0(G30), .A1(G1), .B0(G0), .Y(n101) );
  OAI21XL U136 ( .A0(G30), .A1(G1), .B0(n101), .Y(n68) );
  AOI211XL U137 ( .A0(n104), .A1(G15), .B0(n102), .C0(G0), .Y(n103) );
  OAI21XL U138 ( .A0(n104), .A1(G15), .B0(n103), .Y(n62) );
  NOR2BXL U139 ( .AN(n105), .B(G26), .Y(n106) );
  AOI211XL U140 ( .A0(G20), .A1(n108), .B0(n107), .C0(n106), .Y(n111) );
  OAI21XL U141 ( .A0(n111), .A1(n110), .B0(n109), .Y(n59) );
  AOI211XL U142 ( .A0(n127), .A1(n113), .B0(G0), .C0(n112), .Y(n114) );
  OAI21XL U143 ( .A0(n124), .A1(n117), .B0(n114), .Y(n58) );
  OAI21XL U144 ( .A0(G28), .A1(n124), .B0(n119), .Y(n56) );
  AND2XL U145 ( .A(n120), .B(n130), .Y(n121) );
  AOI211XL U146 ( .A0(n123), .A1(G19), .B0(n121), .C0(G0), .Y(n122) );
  OAI21XL U147 ( .A0(n123), .A1(G19), .B0(n122), .Y(n55) );
endmodule

