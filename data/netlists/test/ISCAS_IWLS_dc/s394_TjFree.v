/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:37:03 2024
/////////////////////////////////////////////////////////////


module s349_bench ( blif_clk_net, blif_reset_net, START, B0, B1, B2, B3, A0, 
        A1, A2, A3, CNTVCO2, CNTVCON2, READY, P0, P1, P2, P3, P4, P5, P6, P7
 );
  input blif_clk_net, blif_reset_net, START, B0, B1, B2, B3, A0, A1, A2, A3;
  output CNTVCO2, CNTVCON2, READY, P0, P1, P2, P3, P4, P5, P6, P7;
  wire   CT2, CT1, CT0, ACVQN3, ACVQN2, ACVQN1, ACVQN0, AX3, AX2, AX1, AX0,
         n26, n27, n28, n29, n30, n31, n32, n33, n34, n35, n36, n37, n38, n39,
         n40, n41, n51, n52, n53, n54, n55, n56, n57, n58, n59, n60, n61, n62,
         n63, n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75, n76,
         n77, n78, n79, n80, n81, n82, n83, n84, n86, n91;

  DFFSX1 ACVQN0_reg ( .D(n32), .CK(blif_clk_net), .SN(n26), .Q(P4), .QN(ACVQN0) );
  DFFSX1 ACVQN3_reg ( .D(n27), .CK(blif_clk_net), .SN(n26), .Q(P7), .QN(ACVQN3) );
  DFFSX1 ACVQN2_reg ( .D(n34), .CK(blif_clk_net), .SN(n26), .Q(P6), .QN(ACVQN2) );
  DFFSX1 CT0_reg ( .D(n41), .CK(blif_clk_net), .SN(n26), .Q(n91), .QN(CT0) );
  DFFSX1 MRVQN1_reg ( .D(n29), .CK(blif_clk_net), .SN(n26), .Q(P1) );
  DFFSX1 MRVQN3_reg ( .D(n31), .CK(blif_clk_net), .SN(n26), .Q(P3) );
  DFFSX1 ACVQN1_reg ( .D(n33), .CK(blif_clk_net), .SN(n26), .Q(P5), .QN(ACVQN1) );
  DFFSX1 MRVQN2_reg ( .D(n30), .CK(blif_clk_net), .SN(n26), .Q(P2) );
  DFFSX1 CT1_reg ( .D(n39), .CK(blif_clk_net), .SN(n26), .Q(n86), .QN(CT1) );
  DFFSX1 MRVQN0_reg ( .D(n28), .CK(blif_clk_net), .SN(n26), .Q(P0) );
  DFFSX1 CT2_reg ( .D(n40), .CK(blif_clk_net), .SN(n26), .QN(CT2) );
  DFFSX1 AX3_reg ( .D(n38), .CK(blif_clk_net), .SN(n26), .QN(AX3) );
  DFFSX1 AX2_reg ( .D(n37), .CK(blif_clk_net), .SN(n26), .QN(AX2) );
  DFFSX1 AX1_reg ( .D(n36), .CK(blif_clk_net), .SN(n26), .QN(AX1) );
  DFFSX1 AX0_reg ( .D(n35), .CK(blif_clk_net), .SN(n26), .QN(AX0) );
  NAND3XL U52 ( .A(n86), .B(CT0), .C(CT2), .Y(n64) );
  INVXL U53 ( .A(n64), .Y(READY) );
  NAND3XL U54 ( .A(CT1), .B(CT0), .C(CT2), .Y(CNTVCON2) );
  INVXL U55 ( .A(blif_reset_net), .Y(n26) );
  NOR3XL U56 ( .A(CT1), .B(CT0), .C(CT2), .Y(n63) );
  INVXL U57 ( .A(n63), .Y(n62) );
  NAND2XL U58 ( .A(n64), .B(n62), .Y(n66) );
  OAI222XL U59 ( .A0(P1), .A1(n66), .B0(n62), .B1(B0), .C0(n64), .C1(P0), .Y(
        n51) );
  INVXL U60 ( .A(n51), .Y(n28) );
  INVXL U61 ( .A(START), .Y(n65) );
  OAI21XL U62 ( .A0(CT1), .A1(CT2), .B0(CT0), .Y(n52) );
  OAI211XL U63 ( .A0(CT1), .A1(CT0), .B0(n65), .C0(n52), .Y(n39) );
  OAI222XL U64 ( .A0(P3), .A1(n66), .B0(n62), .B1(B2), .C0(n64), .C1(P2), .Y(
        n53) );
  INVXL U65 ( .A(n53), .Y(n30) );
  NAND2XL U66 ( .A(AX0), .B(P0), .Y(n54) );
  NOR2XL U67 ( .A(ACVQN0), .B(n54), .Y(n78) );
  AOI21XL U68 ( .A0(ACVQN0), .A1(n54), .B0(n78), .Y(n55) );
  OAI222XL U69 ( .A0(P3), .A1(n64), .B0(n66), .B1(n55), .C0(n62), .C1(B3), .Y(
        n56) );
  INVXL U70 ( .A(n56), .Y(n31) );
  AOI22XL U71 ( .A0(n63), .A1(A3), .B0(AX3), .B1(n62), .Y(n38) );
  OAI222XL U72 ( .A0(P2), .A1(n66), .B0(n62), .B1(B1), .C0(n64), .C1(P1), .Y(
        n57) );
  INVXL U73 ( .A(n57), .Y(n29) );
  NOR2XL U74 ( .A(n86), .B(n91), .Y(n58) );
  OAI211XL U75 ( .A0(CT2), .A1(n58), .B0(CNTVCON2), .C0(n65), .Y(n40) );
  AOI22XL U76 ( .A0(n63), .A1(A2), .B0(AX2), .B1(n62), .Y(n37) );
  AOI22XL U77 ( .A0(n63), .A1(A1), .B0(AX1), .B1(n62), .Y(n36) );
  NAND2XL U78 ( .A(AX2), .B(P0), .Y(n75) );
  AND2XL U79 ( .A(AX1), .B(P0), .Y(n82) );
  AOI222XL U80 ( .A0(n82), .A1(n78), .B0(n82), .B1(P5), .C0(n78), .C1(P5), .Y(
        n73) );
  AOI222XL U81 ( .A0(ACVQN2), .A1(n75), .B0(ACVQN2), .B1(n73), .C0(n75), .C1(
        n73), .Y(n71) );
  INVXL U82 ( .A(n71), .Y(n61) );
  NAND2XL U83 ( .A(AX3), .B(P0), .Y(n67) );
  INVXL U84 ( .A(n66), .Y(n59) );
  NAND2XL U85 ( .A(n59), .B(n65), .Y(n79) );
  INVXL U86 ( .A(n67), .Y(n68) );
  NOR3XL U87 ( .A(n71), .B(n68), .C(n66), .Y(n60) );
  OAI33XL U88 ( .A0(n61), .A1(n67), .A2(n79), .B0(ACVQN3), .B1(START), .B2(n60), .Y(n27) );
  AOI22XL U89 ( .A0(n63), .A1(A0), .B0(AX0), .B1(n62), .Y(n35) );
  INVXL U90 ( .A(CNTVCON2), .Y(CNTVCO2) );
  OAI21XL U91 ( .A0(READY), .A1(n91), .B0(n65), .Y(n41) );
  NAND2XL U92 ( .A(n66), .B(n65), .Y(n84) );
  AOI22XL U93 ( .A0(n68), .A1(P7), .B0(ACVQN3), .B1(n67), .Y(n70) );
  AOI21XL U94 ( .A0(n71), .A1(n70), .B0(n79), .Y(n69) );
  OAI21XL U95 ( .A0(n71), .A1(n70), .B0(n69), .Y(n72) );
  OAI21XL U96 ( .A0(ACVQN2), .A1(n84), .B0(n72), .Y(n34) );
  AOI2BB2XL U97 ( .B0(n73), .B1(P6), .A0N(P6), .A1N(n73), .Y(n76) );
  AOI21XL U98 ( .A0(n76), .A1(n75), .B0(n79), .Y(n74) );
  OAI21XL U99 ( .A0(n76), .A1(n75), .B0(n74), .Y(n77) );
  OAI21XL U100 ( .A0(ACVQN1), .A1(n84), .B0(n77), .Y(n33) );
  AOI2BB2XL U101 ( .B0(n78), .B1(P5), .A0N(P5), .A1N(n78), .Y(n81) );
  AOI21XL U102 ( .A0(n82), .A1(n81), .B0(n79), .Y(n80) );
  OAI21XL U103 ( .A0(n82), .A1(n81), .B0(n80), .Y(n83) );
  OAI21XL U104 ( .A0(ACVQN0), .A1(n84), .B0(n83), .Y(n32) );
endmodule

