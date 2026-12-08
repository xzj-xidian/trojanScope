/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:30:09 2024
/////////////////////////////////////////////////////////////


module s208_1_bench ( blif_clk_net, blif_reset_net, P_0, C_8, C_7, C_6, C_5, 
        C_4, C_3, C_2, C_1, C_0, Z );
  input blif_clk_net, blif_reset_net, P_0, C_8, C_7, C_6, C_5, C_4, C_3, C_2,
         C_1, C_0;
  output Z;
  wire   X_4, X_3, X_2, X_1, X_8, X_7, X_6, X_5, n27, n28, n29, n30, n31, n32,
         n33, n34, n35, n36, n37, n38, n39, n40, n41, n42, n43, n44, n45, n46,
         n47, n48, n49, n50, n51, n52, n53, n54, n55, n56, n57, n58, n59;

  DFFSX1 X_3_reg ( .D(n30), .CK(blif_clk_net), .SN(n27), .Q(n59), .QN(X_3) );
  DFFSX1 X_7_reg ( .D(n31), .CK(blif_clk_net), .SN(n27), .Q(n58), .QN(X_7) );
  DFFSX1 X_5_reg ( .D(n34), .CK(blif_clk_net), .SN(n27), .Q(n57), .QN(X_5) );
  DFFSX1 X_2_reg ( .D(n29), .CK(blif_clk_net), .SN(n27), .Q(n56), .QN(X_2) );
  DFFSX1 X_1_reg ( .D(n33), .CK(blif_clk_net), .SN(n27), .QN(X_1) );
  DFFSX1 X_4_reg ( .D(n35), .CK(blif_clk_net), .SN(n27), .QN(X_4) );
  DFFSX1 X_6_reg ( .D(n28), .CK(blif_clk_net), .SN(n27), .QN(X_6) );
  DFFSX1 X_8_reg ( .D(n32), .CK(blif_clk_net), .SN(n27), .QN(X_8) );
  AND3XL U39 ( .A(P_0), .B(X_1), .C(X_2), .Y(n53) );
  NAND2XL U40 ( .A(X_3), .B(n53), .Y(n52) );
  INVXL U41 ( .A(n52), .Y(n50) );
  NAND2XL U42 ( .A(X_4), .B(n50), .Y(n49) );
  NOR2XL U43 ( .A(n57), .B(n49), .Y(n55) );
  NAND2XL U44 ( .A(X_6), .B(n55), .Y(n54) );
  NOR2XL U45 ( .A(n58), .B(n54), .Y(n36) );
  XNOR2XL U46 ( .A(X_8), .B(n36), .Y(n32) );
  INVXL U47 ( .A(blif_reset_net), .Y(n27) );
  AOI21XL U48 ( .A0(n57), .A1(n49), .B0(n55), .Y(n37) );
  INVXL U49 ( .A(n37), .Y(n34) );
  NAND2XL U50 ( .A(P_0), .B(X_1), .Y(n51) );
  AOI21XL U51 ( .A0(n56), .A1(n51), .B0(n53), .Y(n38) );
  INVXL U52 ( .A(n38), .Y(n29) );
  AOI2BB2XL U53 ( .B0(X_7), .B1(n54), .A0N(n54), .A1N(X_7), .Y(n31) );
  AOI32XL U54 ( .A0(X_4), .A1(n59), .A2(C_4), .B0(C_3), .B1(X_3), .Y(n40) );
  NOR2XL U55 ( .A(C_2), .B(n56), .Y(n39) );
  AOI211XL U56 ( .A0(n56), .A1(n40), .B0(X_1), .C0(n39), .Y(n41) );
  AOI211XL U57 ( .A0(X_1), .A1(C_1), .B0(C_0), .C0(n41), .Y(n48) );
  AOI32XL U58 ( .A0(X_8), .A1(n58), .A2(C_8), .B0(X_7), .B1(C_7), .Y(n43) );
  NAND2XL U59 ( .A(X_6), .B(C_6), .Y(n42) );
  OAI21XL U60 ( .A0(n43), .A1(X_6), .B0(n42), .Y(n45) );
  NOR4BXL U61 ( .AN(n56), .B(X_3), .C(X_1), .D(X_4), .Y(n44) );
  OAI221XL U62 ( .A0(X_5), .A1(n45), .B0(n57), .B1(C_5), .C0(n44), .Y(n47) );
  INVXL U63 ( .A(P_0), .Y(n46) );
  AOI21XL U64 ( .A0(n48), .A1(n47), .B0(n46), .Y(Z) );
  OAI21XL U65 ( .A0(X_4), .A1(n50), .B0(n49), .Y(n35) );
  OAI21XL U66 ( .A0(P_0), .A1(X_1), .B0(n51), .Y(n33) );
  OAI21XL U67 ( .A0(X_3), .A1(n53), .B0(n52), .Y(n30) );
  OAI21XL U68 ( .A0(X_6), .A1(n55), .B0(n54), .Y(n28) );
endmodule

