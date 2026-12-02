/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:41:11 2024
/////////////////////////////////////////////////////////////


module s382_bench ( blif_clk_net, blif_reset_net, FM, TEST, CLR, GRN1, GRN2, 
        RED1, YLW2, RED2, YLW1 );
  input blif_clk_net, blif_reset_net, FM, TEST, CLR;
  output GRN1, GRN2, RED1, YLW2, RED2, YLW1;
  wire   TESTL, FML, OLATCH_Y2L, OLATCH_R1L, OLATCH_G2L, OLATCH_G1L,
         OLATCH_FEL, C3_Q3, C3_Q2, C3_Q1, C3_Q0, UC_16, UC_17, UC_18, UC_19,
         UC_8, UC_10, UC_11, n54, n55, n56, n57, n58, n59, n60, n61, n62, n63,
         n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75, n78, n79,
         n80, n81, n82, n83, n84, n85, n86, n87, n88, n89, n90, n91, n92, n93,
         n94, n95, n96, n97, n98, n99, n100, n101, n102, n103, n104, n105,
         n106, n107, n108, n109, n110, n111, n112, n113, n114, n115, n116,
         n117, n118, n119, n120, n121, n122, n123, n124, n125, n126, n127,
         n128, n129, n130, n131, n132, n133, n134;
  assign YLW2 = OLATCH_Y2L;
  assign RED1 = OLATCH_R1L;
  assign GRN2 = OLATCH_G2L;
  assign GRN1 = OLATCH_G1L;

  DFFSX1 OLATCHVUC_5_reg ( .D(n55), .CK(blif_clk_net), .SN(n54), .Q(RED2) );
  DFFSX1 OLATCHVUC_6_reg ( .D(n56), .CK(blif_clk_net), .SN(n54), .Q(YLW1) );
  DFFSX1 UC_16_reg ( .D(n62), .CK(blif_clk_net), .SN(n54), .Q(n134), .QN(UC_16) );
  DFFSX1 UC_8_reg ( .D(n64), .CK(blif_clk_net), .SN(n54), .Q(n133), .QN(UC_8)
         );
  DFFSX1 UC_17_reg ( .D(n75), .CK(blif_clk_net), .SN(n54), .Q(n132), .QN(UC_17) );
  DFFSX1 OLATCH_FEL_reg ( .D(n58), .CK(blif_clk_net), .SN(n54), .Q(n131), .QN(
        OLATCH_FEL) );
  DFFSX1 C3_Q2_reg ( .D(n60), .CK(blif_clk_net), .SN(n54), .Q(n130), .QN(C3_Q2) );
  DFFSX1 C3_Q0_reg ( .D(n67), .CK(blif_clk_net), .SN(n54), .Q(n129), .QN(C3_Q0) );
  DFFSX1 C3_Q3_reg ( .D(n59), .CK(blif_clk_net), .SN(n54), .Q(n128), .QN(C3_Q3) );
  DFFSX1 C3_Q1_reg ( .D(n61), .CK(blif_clk_net), .SN(n54), .Q(n127), .QN(C3_Q1) );
  DFFSX1 UC_19_reg ( .D(n71), .CK(blif_clk_net), .SN(n54), .Q(n126), .QN(UC_19) );
  DFFSX1 UC_9_reg ( .D(n72), .CK(blif_clk_net), .SN(n54), .Q(n125) );
  DFFSX1 TESTL_reg ( .D(n73), .CK(blif_clk_net), .SN(n54), .QN(TESTL) );
  DFFSX1 FML_reg ( .D(n65), .CK(blif_clk_net), .SN(n54), .QN(FML) );
  DFFSX1 UC_11_reg ( .D(n69), .CK(blif_clk_net), .SN(n54), .QN(UC_11) );
  DFFSX1 UC_10_reg ( .D(n63), .CK(blif_clk_net), .SN(n54), .QN(UC_10) );
  DFFSX1 OLATCH_G1L_reg ( .D(n70), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_G1L) );
  DFFSX1 OLATCH_G2L_reg ( .D(n74), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_G2L) );
  DFFSX1 OLATCH_Y2L_reg ( .D(n66), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_Y2L) );
  DFFSX1 OLATCH_R1L_reg ( .D(n57), .CK(blif_clk_net), .SN(n54), .QN(OLATCH_R1L) );
  DFFSX1 UC_18_reg ( .D(n68), .CK(blif_clk_net), .SN(n54), .QN(UC_18) );
  INVXL U80 ( .A(blif_reset_net), .Y(n54) );
  NOR2XL U81 ( .A(UC_10), .B(UC_11), .Y(n97) );
  AOI21XL U82 ( .A0(n97), .A1(n125), .B0(n133), .Y(n96) );
  NOR2XL U83 ( .A(TESTL), .B(n96), .Y(n108) );
  NOR2XL U84 ( .A(n126), .B(n108), .Y(n79) );
  NAND3BXL U85 ( .AN(n108), .B(UC_18), .C(UC_19), .Y(n116) );
  NOR2XL U86 ( .A(UC_17), .B(UC_18), .Y(n78) );
  AOI211XL U87 ( .A0(n78), .A1(n126), .B0(n108), .C0(n134), .Y(n86) );
  NOR2XL U88 ( .A(n86), .B(CLR), .Y(n117) );
  OAI211XL U89 ( .A0(UC_18), .A1(n79), .B0(n116), .C0(n117), .Y(n68) );
  NAND2XL U90 ( .A(n127), .B(n129), .Y(n122) );
  NOR2XL U91 ( .A(CLR), .B(n122), .Y(n83) );
  NOR4BXL U92 ( .AN(n127), .B(n129), .C(C3_Q3), .D(FML), .Y(n111) );
  AOI211XL U93 ( .A0(C3_Q2), .A1(n111), .B0(CLR), .C0(n131), .Y(n81) );
  AOI31XL U94 ( .A0(FML), .A1(C3_Q2), .A2(n83), .B0(n81), .Y(n58) );
  NOR2XL U95 ( .A(n58), .B(n132), .Y(n90) );
  NAND2XL U96 ( .A(C3_Q2), .B(FML), .Y(n80) );
  AOI22XL U97 ( .A0(C3_Q3), .A1(C3_Q2), .B0(n80), .B1(n128), .Y(n82) );
  AOI21XL U98 ( .A0(n83), .A1(n82), .B0(n81), .Y(n84) );
  NOR2XL U99 ( .A(n90), .B(n84), .Y(n56) );
  INVXL U100 ( .A(CLR), .Y(n88) );
  NAND2XL U101 ( .A(n127), .B(n88), .Y(n85) );
  AOI21XL U102 ( .A0(n86), .A1(C3_Q0), .B0(CLR), .Y(n92) );
  INVXL U103 ( .A(n92), .Y(n120) );
  NOR2BXL U104 ( .AN(n86), .B(n128), .Y(n121) );
  AOI21XL U105 ( .A0(n85), .A1(n120), .B0(n121), .Y(n87) );
  OAI21XL U106 ( .A0(C3_Q2), .A1(n122), .B0(n121), .Y(n93) );
  NAND2XL U107 ( .A(n86), .B(n93), .Y(n119) );
  NAND3XL U108 ( .A(C3_Q0), .B(C3_Q1), .C(n88), .Y(n101) );
  NOR2XL U109 ( .A(n119), .B(n101), .Y(n95) );
  AOI22XL U110 ( .A0(C3_Q2), .A1(n87), .B0(n95), .B1(n130), .Y(n60) );
  NOR2XL U111 ( .A(n122), .B(n128), .Y(n89) );
  OAI21XL U112 ( .A0(n89), .A1(C3_Q2), .B0(n88), .Y(n91) );
  AOI21XL U113 ( .A0(n58), .A1(n91), .B0(n90), .Y(n55) );
  OAI2BB1XL U114 ( .A0N(n129), .A1N(n119), .B0(n92), .Y(n67) );
  NOR2XL U115 ( .A(CLR), .B(n128), .Y(n94) );
  AOI22XL U116 ( .A0(C3_Q2), .A1(n95), .B0(n94), .B1(n93), .Y(n59) );
  NOR2XL U117 ( .A(n96), .B(CLR), .Y(n114) );
  NAND2BXL U118 ( .AN(UC_11), .B(n114), .Y(n69) );
  NAND2XL U119 ( .A(UC_10), .B(UC_11), .Y(n113) );
  NAND3BXL U120 ( .AN(n97), .B(n114), .C(n113), .Y(n63) );
  OR3XL U121 ( .A(n101), .B(C3_Q2), .C(OLATCH_FEL), .Y(n66) );
  NAND2XL U122 ( .A(C3_Q1), .B(C3_Q3), .Y(n98) );
  AOI211XL U123 ( .A0(C3_Q3), .A1(n129), .B0(OLATCH_FEL), .C0(C3_Q2), .Y(n102)
         );
  AOI21XL U124 ( .A0(n98), .A1(n102), .B0(CLR), .Y(n57) );
  INVXL U125 ( .A(n116), .Y(n100) );
  INVXL U126 ( .A(n117), .Y(n106) );
  AOI21XL U127 ( .A0(UC_17), .A1(n100), .B0(n106), .Y(n99) );
  OAI21XL U128 ( .A0(UC_17), .A1(n100), .B0(n99), .Y(n75) );
  OAI21XL U129 ( .A0(CLR), .A1(n102), .B0(n101), .Y(n74) );
  AOI21XL U130 ( .A0(TESTL), .A1(TEST), .B0(CLR), .Y(n103) );
  OAI21XL U131 ( .A0(TESTL), .A1(TEST), .B0(n103), .Y(n73) );
  INVXL U132 ( .A(n114), .Y(n104) );
  AOI21XL U133 ( .A0(n125), .A1(n113), .B0(n104), .Y(n105) );
  OAI21XL U134 ( .A0(n125), .A1(n113), .B0(n105), .Y(n72) );
  AOI21XL U135 ( .A0(n108), .A1(n126), .B0(n106), .Y(n107) );
  OAI21XL U136 ( .A0(n108), .A1(n126), .B0(n107), .Y(n71) );
  NAND2XL U137 ( .A(n122), .B(n128), .Y(n109) );
  AOI211XL U138 ( .A0(FML), .A1(n109), .B0(CLR), .C0(n130), .Y(n110) );
  OAI21XL U139 ( .A0(n111), .A1(n131), .B0(n110), .Y(n70) );
  AOI21XL U140 ( .A0(FML), .A1(FM), .B0(CLR), .Y(n112) );
  OAI21XL U141 ( .A0(FML), .A1(FM), .B0(n112), .Y(n65) );
  NOR2XL U142 ( .A(n125), .B(n113), .Y(n115) );
  OAI21XL U143 ( .A0(UC_8), .A1(n115), .B0(n114), .Y(n64) );
  NOR2XL U144 ( .A(n132), .B(n116), .Y(n118) );
  OAI21XL U145 ( .A0(UC_16), .A1(n118), .B0(n117), .Y(n62) );
  NOR3XL U146 ( .A(C3_Q1), .B(CLR), .C(n119), .Y(n124) );
  NOR3XL U147 ( .A(n121), .B(n127), .C(n120), .Y(n123) );
  OAI21XL U148 ( .A0(n124), .A1(n123), .B0(n122), .Y(n61) );
endmodule

