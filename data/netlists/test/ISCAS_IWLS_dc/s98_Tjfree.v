/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:31:32 2024
/////////////////////////////////////////////////////////////


module s298_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G117, G132, G66, 
        G118, G133, G67 );
  input blif_clk_net, blif_reset_net, G0, G1, G2;
  output G117, G132, G66, G118, G133, G67;
  wire   G10, G11, G12, G13, G14, G15, G16, G17, G18, G19, G20, G21, G22, G23,
         n34, n35, n36, n37, n38, n39, n40, n41, n42, n43, n44, n45, n46, n47,
         n48, n49, n50, n51, n52, n53, n54, n55, n56, n57, n58, n59, n60, n61,
         n62, n63, n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75,
         n76, n77, n78, n79, n80, n81, n82;
  assign G66 = G16;
  assign G67 = G17;
  assign G117 = G18;
  assign G118 = G19;
  assign G132 = G20;
  assign G133 = G21;

  DFFSX1 G10_reg ( .D(n37), .CK(blif_clk_net), .SN(n34), .Q(n82), .QN(G10) );
  DFFSX1 G14_reg ( .D(n45), .CK(blif_clk_net), .SN(n34), .Q(n81), .QN(G14) );
  DFFSX1 G13_reg ( .D(n46), .CK(blif_clk_net), .SN(n34), .Q(n80), .QN(G13) );
  DFFSX1 G12_reg ( .D(n40), .CK(blif_clk_net), .SN(n34), .Q(n79), .QN(G12) );
  DFFSX1 G11_reg ( .D(n35), .CK(blif_clk_net), .SN(n34), .QN(G11) );
  DFFSX1 G22_reg ( .D(n36), .CK(blif_clk_net), .SN(n34), .QN(G22) );
  DFFSX1 G23_reg ( .D(n48), .CK(blif_clk_net), .SN(n34), .QN(G23) );
  DFFSX1 G21_reg ( .D(n43), .CK(blif_clk_net), .SN(n34), .QN(G21) );
  DFFSX1 G16_reg ( .D(n42), .CK(blif_clk_net), .SN(n34), .QN(G16) );
  DFFSX1 G15_reg ( .D(n47), .CK(blif_clk_net), .SN(n34), .QN(G15) );
  DFFSX1 G19_reg ( .D(n44), .CK(blif_clk_net), .SN(n34), .QN(G19) );
  DFFSX1 G17_reg ( .D(n41), .CK(blif_clk_net), .SN(n34), .QN(G17) );
  DFFSX1 G18_reg ( .D(n39), .CK(blif_clk_net), .SN(n34), .QN(G18) );
  DFFSX1 G20_reg ( .D(n38), .CK(blif_clk_net), .SN(n34), .QN(G20) );
  INVXL U51 ( .A(blif_reset_net), .Y(n34) );
  NAND2XL U52 ( .A(n79), .B(n80), .Y(n72) );
  NOR2XL U53 ( .A(n80), .B(G14), .Y(n50) );
  INVXL U54 ( .A(n50), .Y(n71) );
  NOR3XL U55 ( .A(G12), .B(G22), .C(n71), .Y(n49) );
  NOR2XL U56 ( .A(G12), .B(G11), .Y(n76) );
  AOI31XL U57 ( .A0(n50), .A1(G22), .A2(n76), .B0(G15), .Y(n73) );
  AOI21XL U58 ( .A0(n49), .A1(G11), .B0(n73), .Y(n70) );
  NOR2BXL U59 ( .AN(n72), .B(n70), .Y(n51) );
  AOI32XL U60 ( .A0(G14), .A1(n51), .A2(G16), .B0(n50), .B1(n51), .Y(n42) );
  INVXL U61 ( .A(G0), .Y(n61) );
  NAND2XL U62 ( .A(n70), .B(n61), .Y(n47) );
  AOI21XL U63 ( .A0(G13), .A1(n79), .B0(n82), .Y(n52) );
  NAND2XL U64 ( .A(G11), .B(G10), .Y(n56) );
  OAI211XL U65 ( .A0(G11), .A1(n52), .B0(n56), .C0(n61), .Y(n35) );
  NOR2XL U66 ( .A(G14), .B(G11), .Y(n53) );
  AOI22XL U67 ( .A0(G17), .A1(G14), .B0(n53), .B1(n80), .Y(n54) );
  AOI31XL U68 ( .A0(G14), .A1(n76), .A2(n80), .B0(n70), .Y(n60) );
  OAI2BB1XL U69 ( .A0N(n54), .A1N(n72), .B0(n60), .Y(n41) );
  AOI21XL U70 ( .A0(G12), .A1(G14), .B0(G13), .Y(n55) );
  OAI211XL U71 ( .A0(G18), .A1(n55), .B0(n60), .C0(n71), .Y(n39) );
  NOR2XL U72 ( .A(n79), .B(n56), .Y(n75) );
  AOI22XL U73 ( .A0(G13), .A1(n75), .B0(n56), .B1(n80), .Y(n58) );
  NAND2XL U74 ( .A(n76), .B(G10), .Y(n57) );
  NAND4XL U75 ( .A(n58), .B(n72), .C(n61), .D(n57), .Y(n46) );
  NAND3XL U76 ( .A(G20), .B(G14), .C(n72), .Y(n59) );
  NAND2XL U77 ( .A(n70), .B(G10), .Y(n68) );
  OAI2BB1XL U78 ( .A0N(n60), .A1N(n59), .B0(n68), .Y(n38) );
  NAND2XL U79 ( .A(n82), .B(n61), .Y(n37) );
  AOI21XL U80 ( .A0(G23), .A1(G1), .B0(G0), .Y(n62) );
  OAI21XL U81 ( .A0(G23), .A1(G1), .B0(n62), .Y(n48) );
  AOI31XL U82 ( .A0(n76), .A1(G13), .A2(G10), .B0(G23), .Y(n64) );
  AOI21XL U83 ( .A0(n64), .A1(n81), .B0(G0), .Y(n63) );
  OAI21XL U84 ( .A0(n64), .A1(n81), .B0(n63), .Y(n45) );
  AOI21XL U85 ( .A0(G12), .A1(G19), .B0(n76), .Y(n67) );
  NAND2XL U86 ( .A(G14), .B(n80), .Y(n66) );
  OAI21XL U87 ( .A0(G19), .A1(n81), .B0(G13), .Y(n65) );
  OAI21XL U88 ( .A0(n67), .A1(n66), .B0(n65), .Y(n69) );
  OAI21XL U89 ( .A0(n70), .A1(n69), .B0(n68), .Y(n44) );
  AOI22XL U90 ( .A0(G14), .A1(G21), .B0(G11), .B1(n81), .Y(n74) );
  NAND4BXL U91 ( .AN(n74), .B(n73), .C(n72), .D(n71), .Y(n43) );
  NOR3XL U92 ( .A(n76), .B(G0), .C(n75), .Y(n77) );
  OAI21XL U93 ( .A0(G12), .A1(G10), .B0(n77), .Y(n40) );
  AOI21XL U94 ( .A0(G22), .A1(G2), .B0(G0), .Y(n78) );
  OAI21XL U95 ( .A0(G22), .A1(G2), .B0(n78), .Y(n36) );
endmodule

