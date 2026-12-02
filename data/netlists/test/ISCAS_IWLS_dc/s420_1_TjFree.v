/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:47:15 2024
/////////////////////////////////////////////////////////////


module s420_1_bench ( blif_clk_net, blif_reset_net, P_0, C_16, C_15, C_14, 
        C_13, C_12, C_11, C_10, C_9, C_8, C_7, C_6, C_5, C_4, C_3, C_2, C_1, 
        C_0, Z );
  input blif_clk_net, blif_reset_net, P_0, C_16, C_15, C_14, C_13, C_12, C_11,
         C_10, C_9, C_8, C_7, C_6, C_5, C_4, C_3, C_2, C_1, C_0;
  output Z;
  wire   X_3, X_2, X_1, X_8, X_7, X_6, X_5, X_12, X_11, X_10, X_9, X_16, X_15,
         X_14, X_13, n56, n57, n58, n59, n60, n61, n62, n63, n64, n65, n66,
         n67, n68, n69, n70, n71, n72, n73, n74, n75, n76, n77, n78, n79, n80,
         n81, n82, n83, n84, n85, n86, n87, n88, n89, n90, n91, n92, n93, n94,
         n95, n96, n97, n98, n99, n100, n101, n102, n103, n104, n105, n106,
         n107, n108, n109, n110, n111, n112, n113, n114, n115, n116, n117,
         n118, n119, n120, n121, n122, n123, n124;

  DFFSX1 X_5_reg ( .D(n71), .CK(blif_clk_net), .SN(n56), .Q(n124), .QN(X_5) );
  DFFSX1 X_15_reg ( .D(n62), .CK(blif_clk_net), .SN(n56), .Q(n123), .QN(X_15)
         );
  DFFSX1 X_2_reg ( .D(n57), .CK(blif_clk_net), .SN(n56), .Q(n122), .QN(X_2) );
  DFFSX1 X_9_reg ( .D(n70), .CK(blif_clk_net), .SN(n56), .Q(n121), .QN(X_9) );
  DFFSX1 X_7_reg ( .D(n60), .CK(blif_clk_net), .SN(n56), .Q(n120), .QN(X_7) );
  DFFSX1 X_13_reg ( .D(n65), .CK(blif_clk_net), .SN(n56), .Q(n119), .QN(X_13)
         );
  DFFSX1 X_11_reg ( .D(n68), .CK(blif_clk_net), .SN(n56), .Q(n118), .QN(X_11)
         );
  DFFSX1 X_4_reg ( .D(n64), .CK(blif_clk_net), .SN(n56), .Q(n117) );
  DFFSX1 X_1_reg ( .D(n69), .CK(blif_clk_net), .SN(n56), .QN(X_1) );
  DFFSX1 X_3_reg ( .D(n67), .CK(blif_clk_net), .SN(n56), .QN(X_3) );
  DFFSX1 X_6_reg ( .D(n66), .CK(blif_clk_net), .SN(n56), .QN(X_6) );
  DFFSX1 X_8_reg ( .D(n61), .CK(blif_clk_net), .SN(n56), .QN(X_8) );
  DFFSX1 X_10_reg ( .D(n59), .CK(blif_clk_net), .SN(n56), .QN(X_10) );
  DFFSX1 X_12_reg ( .D(n63), .CK(blif_clk_net), .SN(n56), .QN(X_12) );
  DFFSX1 X_14_reg ( .D(n72), .CK(blif_clk_net), .SN(n56), .QN(X_14) );
  DFFSX1 X_16_reg ( .D(n58), .CK(blif_clk_net), .SN(n56), .QN(X_16) );
  NAND3XL U76 ( .A(P_0), .B(X_1), .C(X_2), .Y(n79) );
  INVXL U77 ( .A(n79), .Y(n108) );
  NAND2XL U78 ( .A(X_3), .B(n108), .Y(n107) );
  NOR2XL U79 ( .A(n117), .B(n107), .Y(n105) );
  NAND2XL U80 ( .A(X_5), .B(n105), .Y(n104) );
  INVXL U81 ( .A(n104), .Y(n110) );
  NAND2XL U82 ( .A(X_6), .B(n110), .Y(n109) );
  NOR2XL U83 ( .A(n120), .B(n109), .Y(n114) );
  NAND2XL U84 ( .A(X_8), .B(n114), .Y(n113) );
  NOR2XL U85 ( .A(n121), .B(n113), .Y(n116) );
  NAND2XL U86 ( .A(X_10), .B(n116), .Y(n115) );
  NOR2XL U87 ( .A(n118), .B(n115), .Y(n112) );
  NAND2XL U88 ( .A(X_12), .B(n112), .Y(n111) );
  NOR2XL U89 ( .A(n119), .B(n111), .Y(n103) );
  NAND2XL U90 ( .A(X_14), .B(n103), .Y(n102) );
  NOR2XL U91 ( .A(n123), .B(n102), .Y(n73) );
  XNOR2XL U92 ( .A(X_16), .B(n73), .Y(n58) );
  INVXL U93 ( .A(blif_reset_net), .Y(n56) );
  AOI21XL U94 ( .A0(n117), .A1(n107), .B0(n105), .Y(n74) );
  INVXL U95 ( .A(n74), .Y(n64) );
  AOI21XL U96 ( .A0(n118), .A1(n115), .B0(n112), .Y(n75) );
  INVXL U97 ( .A(n75), .Y(n68) );
  AOI21XL U98 ( .A0(n119), .A1(n111), .B0(n103), .Y(n76) );
  INVXL U99 ( .A(n76), .Y(n65) );
  AOI21XL U100 ( .A0(n120), .A1(n109), .B0(n114), .Y(n77) );
  INVXL U101 ( .A(n77), .Y(n60) );
  AOI21XL U102 ( .A0(n121), .A1(n113), .B0(n116), .Y(n78) );
  INVXL U103 ( .A(n78), .Y(n70) );
  NAND2XL U104 ( .A(P_0), .B(X_1), .Y(n106) );
  OAI2BB1XL U105 ( .A0N(n122), .A1N(n106), .B0(n79), .Y(n57) );
  AOI2BB2XL U106 ( .B0(X_15), .B1(n102), .A0N(n102), .A1N(X_15), .Y(n62) );
  AOI32XL U107 ( .A0(X_16), .A1(n123), .A2(C_16), .B0(X_15), .B1(C_15), .Y(n81) );
  NAND2XL U108 ( .A(X_14), .B(C_14), .Y(n80) );
  OAI21XL U109 ( .A0(n81), .A1(X_14), .B0(n80), .Y(n82) );
  AOI22XL U110 ( .A0(X_13), .A1(C_13), .B0(n82), .B1(n119), .Y(n84) );
  NAND2XL U111 ( .A(X_12), .B(C_12), .Y(n83) );
  OAI21XL U112 ( .A0(n84), .A1(X_12), .B0(n83), .Y(n85) );
  AOI22XL U113 ( .A0(X_11), .A1(C_11), .B0(n85), .B1(n118), .Y(n87) );
  NAND2XL U114 ( .A(X_10), .B(C_10), .Y(n86) );
  OAI21XL U115 ( .A0(n87), .A1(X_10), .B0(n86), .Y(n88) );
  AOI22XL U116 ( .A0(X_9), .A1(C_9), .B0(n88), .B1(n121), .Y(n90) );
  NAND2XL U117 ( .A(X_8), .B(C_8), .Y(n89) );
  OAI21XL U118 ( .A0(n90), .A1(X_8), .B0(n89), .Y(n91) );
  AOI22XL U119 ( .A0(X_7), .A1(C_7), .B0(n91), .B1(n120), .Y(n93) );
  NAND2XL U120 ( .A(X_6), .B(C_6), .Y(n92) );
  OAI21XL U121 ( .A0(n93), .A1(X_6), .B0(n92), .Y(n94) );
  AOI22XL U122 ( .A0(X_5), .A1(C_5), .B0(n94), .B1(n124), .Y(n96) );
  NOR2XL U123 ( .A(n117), .B(C_4), .Y(n95) );
  AOI211XL U124 ( .A0(n96), .A1(n117), .B0(X_3), .C0(n95), .Y(n97) );
  AOI21XL U125 ( .A0(X_3), .A1(C_3), .B0(n97), .Y(n99) );
  NOR2XL U126 ( .A(C_2), .B(n122), .Y(n98) );
  AOI211XL U127 ( .A0(n122), .A1(n99), .B0(X_1), .C0(n98), .Y(n100) );
  AOI211XL U128 ( .A0(X_1), .A1(C_1), .B0(C_0), .C0(n100), .Y(n101) );
  NOR2BXL U129 ( .AN(P_0), .B(n101), .Y(Z) );
  OAI21XL U130 ( .A0(X_14), .A1(n103), .B0(n102), .Y(n72) );
  OAI21XL U131 ( .A0(X_5), .A1(n105), .B0(n104), .Y(n71) );
  OAI21XL U132 ( .A0(P_0), .A1(X_1), .B0(n106), .Y(n69) );
  OAI21XL U133 ( .A0(X_3), .A1(n108), .B0(n107), .Y(n67) );
  OAI21XL U134 ( .A0(X_6), .A1(n110), .B0(n109), .Y(n66) );
  OAI21XL U135 ( .A0(X_12), .A1(n112), .B0(n111), .Y(n63) );
  OAI21XL U136 ( .A0(X_8), .A1(n114), .B0(n113), .Y(n61) );
  OAI21XL U137 ( .A0(X_10), .A1(n116), .B0(n115), .Y(n59) );
endmodule

