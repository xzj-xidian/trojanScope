/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:45:05 2024
/////////////////////////////////////////////////////////////


module s400_bench ( blif_clk_net, blif_reset_net, FM, TEST, CLR, GRN2, YLW2, 
        RED2, GRN1, YLW1, RED1 );
  input blif_clk_net, blif_reset_net, FM, TEST, CLR;
  output GRN2, YLW2, RED2, GRN1, YLW1, RED1;
  wire   TESTL, FML, OLATCH_Y2L, OLATCH_R1L, OLATCH_G2L, OLATCH_G1L, C3_Q3,
         C3_Q2, C3_Q1, C3_Q0, UC_17, UC_18, UC_19, UC_8, UC_10, UC_11, n54,
         n55, n56, n57, n58, n59, n60, n61, n62, n63, n64, n65, n66, n67, n68,
         n69, n70, n71, n72, n73, n74, n75, n78, n79, n80, n81, n82, n83, n84,
         n85, n86, n87, n88, n89, n90, n91, n92, n93, n94, n95, n96, n97, n98,
         n99, n100, n101, n102, n103, n104, n105, n106, n107, n108, n109, n110,
         n111, n112, n113, n114, n115, n116, n117, n118, n119, n120, n121,
         n122, n123, n124, n125, n126, n127, n128, n129, n130, n131, n132;
  assign YLW2 = OLATCH_Y2L;
  assign RED1 = OLATCH_R1L;
  assign GRN2 = OLATCH_G2L;
  assign GRN1 = OLATCH_G1L;

  DFFSX1 OLATCHVUC_5_reg ( .D(n55), .CK(blif_clk_net), .SN(n54), .Q(RED2) );
  DFFSX1 OLATCHVUC_6_reg ( .D(n56), .CK(blif_clk_net), .SN(n54), .Q(YLW1) );
  DFFSX1 UC_8_reg ( .D(n64), .CK(blif_clk_net), .SN(n54), .Q(n132), .QN(UC_8)
         );
  DFFSX1 UC_16_reg ( .D(n61), .CK(blif_clk_net), .SN(n54), .Q(n131) );
  DFFSX1 C3_Q3_reg ( .D(n63), .CK(blif_clk_net), .SN(n54), .Q(n130), .QN(C3_Q3) );
  DFFSX1 C3_Q1_reg ( .D(n60), .CK(blif_clk_net), .SN(n54), .Q(n129), .QN(C3_Q1) );
  DFFSX1 OLATCH_FEL_reg ( .D(n58), .CK(blif_clk_net), .SN(n54), .Q(n128) );
  DFFSX1 UC_19_reg ( .D(n71), .CK(blif_clk_net), .SN(n54), .Q(n127), .QN(UC_19) );
  DFFSX1 UC_9_reg ( .D(n72), .CK(blif_clk_net), .SN(n54), .Q(n126) );
  DFFSX1 C3_Q0_reg ( .D(n67), .CK(blif_clk_net), .SN(n54), .Q(n125), .QN(C3_Q0) );
  DFFSX1 C3_Q2_reg ( .D(n59), .CK(blif_clk_net), .SN(n54), .Q(n124), .QN(C3_Q2) );
  DFFSX1 TESTL_reg ( .D(n73), .CK(blif_clk_net), .SN(n54), .QN(TESTL) );
  DFFSX1 FML_reg ( .D(n65), .CK(blif_clk_net), .SN(n54), .QN(FML) );
  DFFSX1 UC_11_reg ( .D(n69), .CK(blif_clk_net), .SN(n54), .QN(UC_11) );
  DFFSX1 UC_10_reg ( .D(n62), .CK(blif_clk_net), .SN(n54), .QN(UC_10) );
  DFFSX1 OLATCH_G1L_reg ( .D(n70), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_G1L) );
  DFFSX1 OLATCH_G2L_reg ( .D(n74), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_G2L) );
  DFFSX1 OLATCH_Y2L_reg ( .D(n66), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_Y2L) );
  DFFSX1 OLATCH_R1L_reg ( .D(n57), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_R1L) );
  DFFSX1 UC_17_reg ( .D(n75), .CK(blif_clk_net), .SN(n54), .QN(UC_17) );
  DFFSX1 UC_18_reg ( .D(n68), .CK(blif_clk_net), .SN(n54), .QN(UC_18) );
  INVXL U80 ( .A(blif_reset_net), .Y(n54) );
  NOR2XL U81 ( .A(UC_10), .B(UC_11), .Y(n103) );
  AOI21XL U82 ( .A0(n103), .A1(n126), .B0(n132), .Y(n102) );
  NOR2XL U83 ( .A(TESTL), .B(n102), .Y(n94) );
  NOR2XL U84 ( .A(n127), .B(n94), .Y(n79) );
  NOR2XL U85 ( .A(UC_17), .B(UC_18), .Y(n78) );
  AOI211XL U86 ( .A0(n78), .A1(n127), .B0(n94), .C0(n131), .Y(n88) );
  NOR2XL U87 ( .A(n88), .B(CLR), .Y(n111) );
  INVXL U88 ( .A(n94), .Y(n93) );
  NAND3XL U89 ( .A(n93), .B(UC_18), .C(UC_19), .Y(n84) );
  OAI211XL U90 ( .A0(UC_18), .A1(n79), .B0(n111), .C0(n84), .Y(n68) );
  INVXL U91 ( .A(CLR), .Y(n95) );
  NAND2XL U92 ( .A(n129), .B(n95), .Y(n98) );
  INVXL U93 ( .A(n98), .Y(n87) );
  AND4XL U94 ( .A(FML), .B(n87), .C(C3_Q2), .D(n125), .Y(n80) );
  NAND2XL U95 ( .A(C3_Q0), .B(n129), .Y(n107) );
  NOR3XL U96 ( .A(C3_Q3), .B(FML), .C(n107), .Y(n106) );
  AOI211XL U97 ( .A0(C3_Q2), .A1(n106), .B0(CLR), .C0(n128), .Y(n81) );
  NOR2XL U98 ( .A(n80), .B(n81), .Y(n58) );
  NOR3XL U99 ( .A(C3_Q0), .B(n98), .C(n130), .Y(n92) );
  AOI22XL U100 ( .A0(n80), .A1(n130), .B0(n92), .B1(n124), .Y(n83) );
  INVXL U101 ( .A(n81), .Y(n82) );
  NOR2BXL U102 ( .AN(UC_17), .B(n58), .Y(n91) );
  AOI21XL U103 ( .A0(n83), .A1(n82), .B0(n91), .Y(n56) );
  INVXL U104 ( .A(n84), .Y(n112) );
  NAND2XL U105 ( .A(UC_17), .B(n112), .Y(n110) );
  OAI2BB1XL U106 ( .A0N(n131), .A1N(n110), .B0(n111), .Y(n61) );
  NOR2XL U107 ( .A(C3_Q1), .B(C3_Q0), .Y(n104) );
  NAND2XL U108 ( .A(C3_Q3), .B(n88), .Y(n85) );
  AOI21XL U109 ( .A0(n104), .A1(n124), .B0(n85), .Y(n90) );
  INVXL U110 ( .A(n88), .Y(n96) );
  NOR2XL U111 ( .A(n90), .B(n96), .Y(n101) );
  INVXL U112 ( .A(n85), .Y(n97) );
  AOI21XL U113 ( .A0(n95), .A1(n125), .B0(n111), .Y(n99) );
  NOR3XL U114 ( .A(n97), .B(n99), .C(n129), .Y(n86) );
  AOI31XL U115 ( .A0(C3_Q0), .A1(n87), .A2(n101), .B0(n86), .Y(n60) );
  NOR3XL U116 ( .A(CLR), .B(n129), .C(n125), .Y(n113) );
  NOR2XL U117 ( .A(CLR), .B(n130), .Y(n108) );
  AOI31XL U118 ( .A0(n88), .A1(C3_Q2), .A2(n113), .B0(n108), .Y(n89) );
  OR2XL U119 ( .A(n90), .B(n89), .Y(n63) );
  AOI21XL U120 ( .A0(n124), .A1(n128), .B0(CLR), .Y(n114) );
  AOI2BB1XL U121 ( .A0N(n92), .A1N(n114), .B0(n91), .Y(n55) );
  OAI221XL U122 ( .A0(n94), .A1(n127), .B0(n93), .B1(UC_19), .C0(n111), .Y(n71) );
  OAI221XL U123 ( .A0(C3_Q0), .A1(n101), .B0(n125), .B1(n96), .C0(n95), .Y(n67) );
  AOI21XL U124 ( .A0(n99), .A1(n98), .B0(n97), .Y(n100) );
  AOI32XL U125 ( .A0(n101), .A1(n124), .A2(n113), .B0(C3_Q2), .B1(n100), .Y(
        n59) );
  NOR2XL U126 ( .A(n102), .B(CLR), .Y(n122) );
  INVXL U127 ( .A(n122), .Y(n118) );
  OR2XL U128 ( .A(UC_11), .B(n118), .Y(n69) );
  NAND2XL U129 ( .A(UC_10), .B(UC_11), .Y(n121) );
  NAND3BXL U130 ( .AN(n103), .B(n122), .C(n121), .Y(n62) );
  AOI221XL U131 ( .A0(C3_Q3), .A1(FML), .B0(n104), .B1(FML), .C0(CLR), .Y(n105) );
  OAI211XL U132 ( .A0(n106), .A1(n128), .B0(C3_Q2), .C0(n105), .Y(n70) );
  NAND3XL U133 ( .A(n113), .B(n124), .C(n128), .Y(n66) );
  AOI21XL U134 ( .A0(n108), .A1(n107), .B0(n114), .Y(n109) );
  INVXL U135 ( .A(n109), .Y(n57) );
  OAI211XL U136 ( .A0(UC_17), .A1(n112), .B0(n111), .C0(n110), .Y(n75) );
  NAND2XL U137 ( .A(C3_Q3), .B(n125), .Y(n116) );
  NOR2XL U138 ( .A(n114), .B(n113), .Y(n115) );
  OAI21XL U139 ( .A0(n116), .A1(CLR), .B0(n115), .Y(n74) );
  AOI21XL U140 ( .A0(TESTL), .A1(TEST), .B0(CLR), .Y(n117) );
  OAI21XL U141 ( .A0(TESTL), .A1(TEST), .B0(n117), .Y(n73) );
  AOI21XL U142 ( .A0(n126), .A1(n121), .B0(n118), .Y(n119) );
  OAI21XL U143 ( .A0(n126), .A1(n121), .B0(n119), .Y(n72) );
  AOI21XL U144 ( .A0(FML), .A1(FM), .B0(CLR), .Y(n120) );
  OAI21XL U145 ( .A0(FML), .A1(FM), .B0(n120), .Y(n65) );
  NOR2XL U146 ( .A(n126), .B(n121), .Y(n123) );
  OAI21XL U147 ( .A0(UC_8), .A1(n123), .B0(n122), .Y(n64) );
endmodule

