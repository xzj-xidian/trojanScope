/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 07:26:22 2024
/////////////////////////////////////////////////////////////


module s713_bench ( blif_clk_net, blif_reset_net, G1, G2, G3, G4, G5, G6, G8, 
        G9, G10, G11, G12, G13, G14, G15, G16, G17, G18, G19, G20, G21, G22, 
        G23, G24, G25, G26, G27, G28, G29, G30, G31, G32, G33, G34, G35, G36, 
        G103BF, G104BF, G105BF, G106BF, G107, G83, G84, G85, G86BF, G87BF, 
        G88BF, G89BF, G90, G91, G92, G94, G95BF, G96BF, G97BF, G98BF, G99BF, 
        G100BF, G101BF );
  input blif_clk_net, blif_reset_net, G1, G2, G3, G4, G5, G6, G8, G9, G10, G11,
         G12, G13, G14, G15, G16, G17, G18, G19, G20, G21, G22, G23, G24, G25,
         G26, G27, G28, G29, G30, G31, G32, G33, G34, G35, G36;
  output G103BF, G104BF, G105BF, G106BF, G107, G83, G84, G85, G86BF, G87BF,
         G88BF, G89BF, G90, G91, G92, G94, G95BF, G96BF, G97BF, G98BF, G99BF,
         G100BF, G101BF;
  wire   G27, G29, G64, G65, G66, G69, G70, G71, G72, G73, G74, G75, G76, G77,
         G79, G81, n43, n44, n45, n46, n47, n48, n49, n50, n51, n52, n53, n54,
         n55, n56, n57, n73, n74, n75, n76, n77, n78, n79, n80, n81, n82, n83,
         n84, n85, n86, n87, n88, n89, n90, n91, n92, n93, n94, n95, n96, n97,
         n98, n99, n100, n101, n102, n103, n104, n105, n106, n107, n108, n109,
         n110, n111, n112, n113;
  assign G91 = G27;
  assign G94 = G29;
  assign G101BF = 1'b1;
  assign G106BF = 1'b1;
  assign G85 = 1'b0;

  DFFSX1 G77_reg ( .D(n54), .CK(blif_clk_net), .SN(n43), .QN(G77) );
  DFFSX1 G66_reg ( .D(n53), .CK(blif_clk_net), .SN(n43), .QN(G66) );
  DFFSX1 G69_reg ( .D(n52), .CK(blif_clk_net), .SN(n43), .QN(G69) );
  DFFSX1 G70_reg ( .D(n51), .CK(blif_clk_net), .SN(n43), .QN(G70) );
  DFFSX1 G73_reg ( .D(n50), .CK(blif_clk_net), .SN(n43), .QN(G73) );
  DFFSX1 G75_reg ( .D(n49), .CK(blif_clk_net), .SN(n43), .QN(G75) );
  DFFSX1 G76_reg ( .D(n48), .CK(blif_clk_net), .SN(n43), .QN(G76) );
  DFFSX1 G65_reg ( .D(n55), .CK(blif_clk_net), .SN(n43), .QN(G65) );
  DFFSX1 G71_reg ( .D(n47), .CK(blif_clk_net), .SN(n43), .QN(G71) );
  DFFSX1 G72_reg ( .D(n46), .CK(blif_clk_net), .SN(n43), .QN(G72) );
  DFFSX1 G64_reg ( .D(n45), .CK(blif_clk_net), .SN(n43), .QN(G64) );
  DFFSX1 G74_reg ( .D(n44), .CK(blif_clk_net), .SN(n43), .QN(G74) );
  DFFSX1 G79_reg ( .D(n56), .CK(blif_clk_net), .SN(n43), .QN(G79) );
  DFFSX1 G81_reg ( .D(n57), .CK(blif_clk_net), .SN(n43), .QN(G81) );
  NAND2XL U80 ( .A(G9), .B(n73), .Y(n110) );
  NOR2XL U81 ( .A(G13), .B(G3), .Y(n73) );
  NOR2XL U82 ( .A(G3), .B(G11), .Y(n108) );
  NOR3XL U83 ( .A(G13), .B(G9), .C(G3), .Y(n76) );
  INVXL U84 ( .A(n53), .Y(n112) );
  OAI2BB1XL U85 ( .A0N(n79), .A1N(G87BF), .B0(G76), .Y(n86) );
  INVXL U86 ( .A(G2), .Y(n91) );
  NOR2XL U87 ( .A(n112), .B(n113), .Y(n92) );
  INVXL U88 ( .A(G3), .Y(n79) );
  INVXL U89 ( .A(n86), .Y(n113) );
  OAI211XL U90 ( .A0(G10), .A1(n110), .B0(G24), .C0(n74), .Y(G88BF) );
  AOI21XL U91 ( .A0(G66), .A1(n91), .B0(n108), .Y(n74) );
  NAND2XL U92 ( .A(G23), .B(n75), .Y(G87BF) );
  AOI211XL U93 ( .A0(G10), .A1(n76), .B0(n108), .C0(G65), .Y(n75) );
  OAI211XL U94 ( .A0(G10), .A1(n78), .B0(G22), .C0(n77), .Y(G86BF) );
  INVXL U95 ( .A(n76), .Y(n78) );
  AOI31XL U96 ( .A0(n92), .A1(G64), .A2(n91), .B0(n108), .Y(n77) );
  OAI2BB1XL U97 ( .A0N(n79), .A1N(G88BF), .B0(G77), .Y(n53) );
  AND4XL U98 ( .A(G13), .B(G11), .C(G12), .D(G28), .Y(G92) );
  INVXL U99 ( .A(blif_reset_net), .Y(n43) );
  OAI2BB1XL U100 ( .A0N(n79), .A1N(G86BF), .B0(G75), .Y(n45) );
  INVXL U101 ( .A(G4), .Y(n105) );
  AND3XL U102 ( .A(G20), .B(G81), .C(n105), .Y(G84) );
  AND3XL U103 ( .A(G65), .B(G19), .C(n105), .Y(G83) );
  AND3XL U104 ( .A(G79), .B(G18), .C(n105), .Y(G107) );
  NOR2BXL U105 ( .AN(G70), .B(G88BF), .Y(n97) );
  NAND2XL U106 ( .A(G69), .B(n105), .Y(n80) );
  NOR2XL U107 ( .A(n97), .B(n80), .Y(n51) );
  NAND2XL U108 ( .A(G73), .B(n105), .Y(n90) );
  INVXL U109 ( .A(n90), .Y(n96) );
  NOR2BXL U110 ( .AN(G74), .B(G86BF), .Y(n98) );
  AOI21XL U111 ( .A0(n96), .A1(G86BF), .B0(n98), .Y(n50) );
  INVXL U112 ( .A(n80), .Y(n93) );
  AOI21XL U113 ( .A0(n93), .A1(G88BF), .B0(n97), .Y(n52) );
  NAND2XL U114 ( .A(n112), .B(n91), .Y(n57) );
  NAND3XL U115 ( .A(n97), .B(n93), .C(n45), .Y(n81) );
  OAI21XL U116 ( .A0(n113), .A1(n81), .B0(n53), .Y(n83) );
  INVXL U117 ( .A(n57), .Y(n82) );
  AOI21XL U118 ( .A0(G6), .A1(n83), .B0(n82), .Y(n54) );
  NAND2XL U119 ( .A(n92), .B(n98), .Y(n84) );
  OAI21XL U120 ( .A0(n90), .A1(n84), .B0(n45), .Y(n85) );
  INVXL U121 ( .A(n45), .Y(n94) );
  AOI22XL U122 ( .A0(G8), .A1(n85), .B0(n94), .B1(n91), .Y(n49) );
  NAND2XL U123 ( .A(G71), .B(n105), .Y(n89) );
  NOR2BXL U124 ( .AN(G72), .B(G87BF), .Y(n100) );
  NAND3XL U125 ( .A(n100), .B(n53), .C(n45), .Y(n87) );
  OAI21XL U126 ( .A0(n89), .A1(n87), .B0(n86), .Y(n88) );
  AOI22XL U127 ( .A0(G5), .A1(n88), .B0(n113), .B1(n91), .Y(n48) );
  NAND3XL U128 ( .A(n113), .B(n91), .C(n53), .Y(n55) );
  INVXL U129 ( .A(n89), .Y(n95) );
  AOI21XL U130 ( .A0(n95), .A1(G87BF), .B0(n100), .Y(n47) );
  NOR2XL U131 ( .A(n100), .B(n89), .Y(n46) );
  NOR2XL U132 ( .A(n98), .B(n90), .Y(n44) );
  NAND3XL U133 ( .A(n92), .B(n94), .C(n91), .Y(n56) );
  NAND2XL U134 ( .A(n93), .B(G35), .Y(G100BF) );
  NAND2XL U135 ( .A(n94), .B(G14), .Y(G103BF) );
  NAND2XL U136 ( .A(n95), .B(G33), .Y(G98BF) );
  NAND2XL U137 ( .A(n100), .B(G32), .Y(G97BF) );
  NAND2XL U138 ( .A(n96), .B(G31), .Y(G96BF) );
  NAND2XL U139 ( .A(n98), .B(G30), .Y(G95BF) );
  NAND2XL U140 ( .A(n97), .B(G34), .Y(G99BF) );
  INVXL U141 ( .A(G9), .Y(n99) );
  AOI21XL U142 ( .A0(n97), .A1(G69), .B0(n99), .Y(n103) );
  AOI21XL U143 ( .A0(n98), .A1(G73), .B0(G9), .Y(n102) );
  INVXL U144 ( .A(G10), .Y(n111) );
  NAND3XL U145 ( .A(n100), .B(G71), .C(n99), .Y(n101) );
  OAI32XL U146 ( .A0(G10), .A1(n103), .A2(n102), .B0(n111), .B1(n101), .Y(n107) );
  INVXL U147 ( .A(G13), .Y(n106) );
  NAND2XL U148 ( .A(G26), .B(G12), .Y(n104) );
  AOI31XL U149 ( .A0(n107), .A1(n106), .A2(n105), .B0(n104), .Y(G90) );
  INVXL U150 ( .A(n108), .Y(n109) );
  OAI211XL U151 ( .A0(n111), .A1(n110), .B0(G25), .C0(n109), .Y(G89BF) );
  NAND2XL U152 ( .A(n112), .B(G16), .Y(G105BF) );
  NAND2XL U153 ( .A(n113), .B(G15), .Y(G104BF) );
endmodule

