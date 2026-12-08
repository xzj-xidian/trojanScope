/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:34:58 2024
/////////////////////////////////////////////////////////////


module s344_bench ( blif_clk_net, blif_reset_net, START, B0, B1, B2, B3, A0, 
        A1, A2, A3, P4, P5, P6, P7, P0, P1, P2, P3, CNTVCON2, CNTVCO2, READY
 );
  input blif_clk_net, blif_reset_net, START, B0, B1, B2, B3, A0, A1, A2, A3;
  output P4, P5, P6, P7, P0, P1, P2, P3, CNTVCON2, CNTVCO2, READY;
  wire   CT2, CT1, CT0, ACVQN3, ACVQN2, ACVQN1, ACVQN0, MRVQN3, MRVQN2, AX3,
         AX2, AX1, AX0, n28, n29, n30, n31, n32, n33, n34, n35, n36, n37, n38,
         n39, n40, n41, n42, n43, n53, n54, n55, n56, n57, n58, n59, n60, n61,
         n62, n63, n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75,
         n76, n77, n78, n79, n80, n81, n82, n83, n84, n85, n86, n88, n91;

  DFFSX1 ACVQN0_reg ( .D(n34), .CK(blif_clk_net), .SN(n28), .Q(P4), .QN(ACVQN0) );
  DFFSX1 MRVQN3_reg ( .D(n33), .CK(blif_clk_net), .SN(n28), .Q(P3), .QN(MRVQN3) );
  DFFSX1 MRVQN2_reg ( .D(n32), .CK(blif_clk_net), .SN(n28), .Q(P2), .QN(MRVQN2) );
  DFFSX1 ACVQN3_reg ( .D(n29), .CK(blif_clk_net), .SN(n28), .Q(P7), .QN(ACVQN3) );
  DFFSX1 ACVQN2_reg ( .D(n36), .CK(blif_clk_net), .SN(n28), .Q(P6), .QN(ACVQN2) );
  DFFSX1 CT0_reg ( .D(n43), .CK(blif_clk_net), .SN(n28), .Q(n91), .QN(CT0) );
  DFFSX1 MRVQN1_reg ( .D(n31), .CK(blif_clk_net), .SN(n28), .Q(P1) );
  DFFSX1 ACVQN1_reg ( .D(n35), .CK(blif_clk_net), .SN(n28), .Q(P5), .QN(ACVQN1) );
  DFFSX1 CT1_reg ( .D(n41), .CK(blif_clk_net), .SN(n28), .Q(n88), .QN(CT1) );
  DFFSX1 MRVQN0_reg ( .D(n30), .CK(blif_clk_net), .SN(n28), .Q(P0) );
  DFFSX1 CT2_reg ( .D(n42), .CK(blif_clk_net), .SN(n28), .QN(CT2) );
  DFFSX1 AX3_reg ( .D(n40), .CK(blif_clk_net), .SN(n28), .QN(AX3) );
  DFFSX1 AX2_reg ( .D(n39), .CK(blif_clk_net), .SN(n28), .QN(AX2) );
  DFFSX1 AX1_reg ( .D(n38), .CK(blif_clk_net), .SN(n28), .QN(AX1) );
  DFFSX1 AX0_reg ( .D(n37), .CK(blif_clk_net), .SN(n28), .QN(AX0) );
  NAND3XL U54 ( .A(n88), .B(CT2), .C(CT0), .Y(n63) );
  INVXL U55 ( .A(n63), .Y(READY) );
  NAND3XL U56 ( .A(CT2), .B(CT1), .C(CT0), .Y(CNTVCON2) );
  INVXL U57 ( .A(blif_reset_net), .Y(n28) );
  NOR3XL U58 ( .A(CT2), .B(CT1), .C(CT0), .Y(n66) );
  INVXL U59 ( .A(n66), .Y(n65) );
  NAND2XL U60 ( .A(n65), .B(n63), .Y(n68) );
  OAI222XL U61 ( .A0(P1), .A1(n68), .B0(n65), .B1(B0), .C0(n63), .C1(P0), .Y(
        n53) );
  INVXL U62 ( .A(n53), .Y(n30) );
  INVXL U63 ( .A(START), .Y(n67) );
  OAI21XL U64 ( .A0(CT1), .A1(CT2), .B0(CT0), .Y(n54) );
  OAI211XL U65 ( .A0(CT1), .A1(CT0), .B0(n67), .C0(n54), .Y(n41) );
  INVXL U66 ( .A(n68), .Y(n60) );
  AOI22XL U67 ( .A0(READY), .A1(P1), .B0(B1), .B1(n63), .Y(n55) );
  AOI22XL U68 ( .A0(n60), .A1(MRVQN2), .B0(n55), .B1(n68), .Y(n31) );
  AOI22XL U69 ( .A0(n66), .A1(A3), .B0(AX3), .B1(n65), .Y(n40) );
  NOR2XL U70 ( .A(n88), .B(n91), .Y(n56) );
  OAI211XL U71 ( .A0(CT2), .A1(n56), .B0(CNTVCON2), .C0(n67), .Y(n42) );
  NAND2XL U72 ( .A(AX2), .B(P0), .Y(n77) );
  AND2XL U73 ( .A(AX1), .B(P0), .Y(n84) );
  NAND2XL U74 ( .A(AX0), .B(P0), .Y(n61) );
  NOR2XL U75 ( .A(ACVQN0), .B(n61), .Y(n80) );
  AOI222XL U76 ( .A0(n84), .A1(n80), .B0(n84), .B1(P5), .C0(n80), .C1(P5), .Y(
        n75) );
  AOI222XL U77 ( .A0(ACVQN2), .A1(n77), .B0(ACVQN2), .B1(n75), .C0(n77), .C1(
        n75), .Y(n73) );
  INVXL U78 ( .A(n73), .Y(n58) );
  NAND2XL U79 ( .A(AX3), .B(P0), .Y(n69) );
  NAND2XL U80 ( .A(n60), .B(n67), .Y(n81) );
  INVXL U81 ( .A(n69), .Y(n70) );
  NOR3XL U82 ( .A(n73), .B(n70), .C(n68), .Y(n57) );
  OAI33XL U83 ( .A0(n58), .A1(n69), .A2(n81), .B0(ACVQN3), .B1(START), .B2(n57), .Y(n29) );
  AOI22XL U84 ( .A0(n66), .A1(A2), .B0(AX2), .B1(n65), .Y(n39) );
  AOI22XL U85 ( .A0(READY), .A1(P2), .B0(B2), .B1(n63), .Y(n59) );
  AOI22XL U86 ( .A0(n60), .A1(MRVQN3), .B0(n59), .B1(n68), .Y(n32) );
  AOI22XL U87 ( .A0(n66), .A1(A1), .B0(AX1), .B1(n65), .Y(n38) );
  AOI21XL U88 ( .A0(ACVQN0), .A1(n61), .B0(n80), .Y(n62) );
  OAI222XL U89 ( .A0(P3), .A1(n63), .B0(n68), .B1(n62), .C0(n65), .C1(B3), .Y(
        n64) );
  INVXL U90 ( .A(n64), .Y(n33) );
  AOI22XL U91 ( .A0(n66), .A1(A0), .B0(AX0), .B1(n65), .Y(n37) );
  INVXL U92 ( .A(CNTVCON2), .Y(CNTVCO2) );
  OAI21XL U93 ( .A0(READY), .A1(n91), .B0(n67), .Y(n43) );
  NAND2XL U94 ( .A(n68), .B(n67), .Y(n86) );
  AOI22XL U95 ( .A0(n70), .A1(P7), .B0(ACVQN3), .B1(n69), .Y(n72) );
  AOI21XL U96 ( .A0(n73), .A1(n72), .B0(n81), .Y(n71) );
  OAI21XL U97 ( .A0(n73), .A1(n72), .B0(n71), .Y(n74) );
  OAI21XL U98 ( .A0(ACVQN2), .A1(n86), .B0(n74), .Y(n36) );
  AOI2BB2XL U99 ( .B0(n75), .B1(P6), .A0N(P6), .A1N(n75), .Y(n78) );
  AOI21XL U100 ( .A0(n78), .A1(n77), .B0(n81), .Y(n76) );
  OAI21XL U101 ( .A0(n78), .A1(n77), .B0(n76), .Y(n79) );
  OAI21XL U102 ( .A0(ACVQN1), .A1(n86), .B0(n79), .Y(n35) );
  AOI2BB2XL U103 ( .B0(n80), .B1(P5), .A0N(P5), .A1N(n80), .Y(n83) );
  AOI21XL U104 ( .A0(n84), .A1(n83), .B0(n81), .Y(n82) );
  OAI21XL U105 ( .A0(n84), .A1(n83), .B0(n82), .Y(n85) );
  OAI21XL U106 ( .A0(ACVQN0), .A1(n86), .B0(n85), .Y(n34) );
endmodule

