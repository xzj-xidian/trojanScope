/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:58:09 2024
/////////////////////////////////////////////////////////////


module s526n_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G147, G148, 
        G198, G199, G213, G214 );
  input blif_clk_net, blif_reset_net, G0, G1, G2;
  output G147, G148, G198, G199, G213, G214;
  wire   G10, G11, G12, G13, G14, G15, G16, G17, G18, G19, G20, G21, G23, G24,
         G25, G26, G27, G28, G29, G30, n57, n58, n59, n60, n61, n62, n63, n64,
         n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75, n76, n77, n78,
         n79, n80, n81, n82, n83, n84, n85, n86, n87, n88, n89, n90, n91, n92,
         n93, n94, n95, n96, n97, n98, n99, n100, n101, n102, n103, n104, n105,
         n106, n107, n108, n109, n110, n111, n112, n113, n114, n115, n116,
         n117, n118, n119, n120, n121, n122, n123, n124, n125, n126, n127,
         n128, n129, n130, n131, n132, n133, n134;
  assign G147 = G23;
  assign G148 = G24;
  assign G198 = G25;
  assign G199 = G26;
  assign G213 = G27;
  assign G214 = G28;

  DFFSX1 G22_reg ( .D(n74), .CK(blif_clk_net), .SN(n57), .Q(n134) );
  DFFSX1 G17_reg ( .D(n63), .CK(blif_clk_net), .SN(n57), .Q(n133), .QN(G17) );
  DFFSX1 G10_reg ( .D(n67), .CK(blif_clk_net), .SN(n57), .Q(n132), .QN(G10) );
  DFFSX1 G18_reg ( .D(n70), .CK(blif_clk_net), .SN(n57), .Q(n131), .QN(G18) );
  DFFSX1 G21_reg ( .D(n61), .CK(blif_clk_net), .SN(n57), .Q(n130), .QN(G21) );
  DFFSX1 G20_reg ( .D(n73), .CK(blif_clk_net), .SN(n57), .Q(n129), .QN(G20) );
  DFFSX1 G14_reg ( .D(n77), .CK(blif_clk_net), .SN(n57), .Q(n128), .QN(G14) );
  DFFSX1 G13_reg ( .D(n72), .CK(blif_clk_net), .SN(n57), .Q(n127), .QN(G13) );
  DFFSX1 G15_reg ( .D(n65), .CK(blif_clk_net), .SN(n57), .QN(G15) );
  DFFSX1 G11_reg ( .D(n76), .CK(blif_clk_net), .SN(n57), .QN(G11) );
  DFFSX1 G29_reg ( .D(n75), .CK(blif_clk_net), .SN(n57), .QN(G29) );
  DFFSX1 G30_reg ( .D(n71), .CK(blif_clk_net), .SN(n57), .QN(G30) );
  DFFSX1 G16_reg ( .D(n64), .CK(blif_clk_net), .SN(n57), .QN(G16) );
  DFFSX1 G19_reg ( .D(n58), .CK(blif_clk_net), .SN(n57), .QN(G19) );
  DFFSX1 G12_reg ( .D(n68), .CK(blif_clk_net), .SN(n57), .QN(G12) );
  DFFSX1 G23_reg ( .D(n78), .CK(blif_clk_net), .SN(n57), .QN(G23) );
  DFFSX1 G26_reg ( .D(n62), .CK(blif_clk_net), .SN(n57), .QN(G26) );
  DFFSX1 G25_reg ( .D(n69), .CK(blif_clk_net), .SN(n57), .QN(G25) );
  DFFSX1 G27_reg ( .D(n66), .CK(blif_clk_net), .SN(n57), .QN(G27) );
  DFFSX1 G24_reg ( .D(n60), .CK(blif_clk_net), .SN(n57), .QN(G24) );
  DFFSX1 G28_reg ( .D(n59), .CK(blif_clk_net), .SN(n57), .QN(G28) );
  AND4XL U81 ( .A(n121), .B(n120), .C(n119), .D(n118), .Y(n122) );
  INVXL U82 ( .A(blif_reset_net), .Y(n57) );
  NOR3XL U83 ( .A(n132), .B(G11), .C(G14), .Y(n105) );
  AOI21XL U84 ( .A0(n105), .A1(G15), .B0(G30), .Y(n79) );
  INVXL U85 ( .A(n79), .Y(n92) );
  NAND2XL U86 ( .A(G16), .B(n92), .Y(n91) );
  AOI21XL U87 ( .A0(n133), .A1(n91), .B0(G0), .Y(n80) );
  NOR2XL U88 ( .A(G18), .B(n91), .Y(n123) );
  NAND2XL U89 ( .A(G19), .B(n123), .Y(n84) );
  NAND2BXL U90 ( .AN(n91), .B(G17), .Y(n81) );
  NAND3XL U91 ( .A(n80), .B(n84), .C(n81), .Y(n63) );
  NOR2XL U92 ( .A(n131), .B(n81), .Y(n126) );
  AOI211XL U93 ( .A0(n131), .A1(n81), .B0(G0), .C0(n126), .Y(n82) );
  INVXL U94 ( .A(n82), .Y(n70) );
  INVXL U95 ( .A(G0), .Y(n93) );
  NAND2XL U96 ( .A(n93), .B(n132), .Y(n67) );
  NAND2XL U97 ( .A(G11), .B(G10), .Y(n89) );
  NOR2XL U98 ( .A(n128), .B(n89), .Y(n107) );
  AOI211XL U99 ( .A0(n128), .A1(n89), .B0(G0), .C0(n107), .Y(n83) );
  INVXL U100 ( .A(n83), .Y(n77) );
  NOR2XL U101 ( .A(G17), .B(n84), .Y(n85) );
  NAND2XL U102 ( .A(G20), .B(n85), .Y(n116) );
  OAI211XL U103 ( .A0(G20), .A1(n85), .B0(n93), .C0(n116), .Y(n73) );
  NOR2XL U104 ( .A(n129), .B(G29), .Y(n88) );
  NAND2XL U105 ( .A(G12), .B(n127), .Y(n119) );
  NOR2XL U106 ( .A(G21), .B(n119), .Y(n87) );
  NAND3XL U107 ( .A(n87), .B(G29), .C(n129), .Y(n86) );
  AOI22XL U108 ( .A0(n88), .A1(n87), .B0(n134), .B1(n86), .Y(n113) );
  NAND2XL U109 ( .A(n93), .B(n113), .Y(n74) );
  AOI31XL U110 ( .A0(G10), .A1(G15), .A2(n128), .B0(G0), .Y(n90) );
  OAI211XL U111 ( .A0(G11), .A1(G10), .B0(n90), .C0(n89), .Y(n76) );
  OAI211XL U112 ( .A0(G16), .A1(n92), .B0(n93), .C0(n91), .Y(n64) );
  NOR2XL U113 ( .A(n130), .B(n116), .Y(n115) );
  NAND2XL U114 ( .A(G12), .B(n115), .Y(n101) );
  OAI211XL U115 ( .A0(G12), .A1(n115), .B0(n93), .C0(n101), .Y(n68) );
  AOI21XL U116 ( .A0(G13), .A1(G21), .B0(G12), .Y(n95) );
  NOR2XL U117 ( .A(G12), .B(G21), .Y(n111) );
  NAND2XL U118 ( .A(G13), .B(n111), .Y(n94) );
  INVXL U119 ( .A(n113), .Y(n121) );
  OAI21XL U120 ( .A0(G20), .A1(n94), .B0(n121), .Y(n96) );
  INVXL U121 ( .A(n96), .Y(n98) );
  OAI211XL U122 ( .A0(G25), .A1(n95), .B0(n98), .C0(n119), .Y(n69) );
  NAND2XL U123 ( .A(G18), .B(n113), .Y(n112) );
  NOR2XL U124 ( .A(n111), .B(n127), .Y(n108) );
  AOI32XL U125 ( .A0(G27), .A1(n112), .A2(n108), .B0(n96), .B1(n112), .Y(n66)
         );
  NAND2XL U126 ( .A(n127), .B(n129), .Y(n118) );
  AOI21XL U127 ( .A0(G21), .A1(n118), .B0(G12), .Y(n97) );
  AOI32XL U128 ( .A0(G13), .A1(n98), .A2(G24), .B0(n97), .B1(n98), .Y(n60) );
  NOR2XL U129 ( .A(G12), .B(G13), .Y(n110) );
  NOR3XL U130 ( .A(n110), .B(n111), .C(n113), .Y(n99) );
  OAI21XL U131 ( .A0(G23), .A1(n127), .B0(n99), .Y(n78) );
  AOI21XL U132 ( .A0(G29), .A1(G2), .B0(G0), .Y(n100) );
  OAI21XL U133 ( .A0(G29), .A1(G2), .B0(n100), .Y(n75) );
  INVXL U134 ( .A(n111), .Y(n120) );
  OAI21XL U135 ( .A0(n116), .A1(n120), .B0(n101), .Y(n102) );
  AOI211XL U136 ( .A0(G13), .A1(n102), .B0(G0), .C0(n110), .Y(n103) );
  OAI21XL U137 ( .A0(G13), .A1(n115), .B0(n103), .Y(n72) );
  AOI21XL U138 ( .A0(G30), .A1(G1), .B0(G0), .Y(n104) );
  OAI21XL U139 ( .A0(G30), .A1(G1), .B0(n104), .Y(n71) );
  AOI211XL U140 ( .A0(n107), .A1(G15), .B0(n105), .C0(G0), .Y(n106) );
  OAI21XL U141 ( .A0(n107), .A1(G15), .B0(n106), .Y(n65) );
  NOR2BXL U142 ( .AN(n108), .B(G26), .Y(n109) );
  AOI211XL U143 ( .A0(G20), .A1(n111), .B0(n110), .C0(n109), .Y(n114) );
  OAI21XL U144 ( .A0(n114), .A1(n113), .B0(n112), .Y(n62) );
  AOI211XL U145 ( .A0(n130), .A1(n116), .B0(G0), .C0(n115), .Y(n117) );
  OAI21XL U146 ( .A0(n127), .A1(n120), .B0(n117), .Y(n61) );
  OAI21XL U147 ( .A0(G28), .A1(n127), .B0(n122), .Y(n59) );
  AND2XL U148 ( .A(n123), .B(n133), .Y(n124) );
  AOI211XL U149 ( .A0(n126), .A1(G19), .B0(n124), .C0(G0), .Y(n125) );
  OAI21XL U150 ( .A0(n126), .A1(G19), .B0(n125), .Y(n58) );
endmodule

