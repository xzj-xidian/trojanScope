/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:43:38 2024
/////////////////////////////////////////////////////////////


module s386_bench ( blif_clk_net, blif_reset_net, v6, v5, v4, v3, v2, v1, v0, 
        v13_D_12, v13_D_11, v13_D_10, v13_D_9, v13_D_8, v13_D_7, v13_D_6 );
  input blif_clk_net, blif_reset_net, v6, v5, v4, v3, v2, v1, v0;
  output v13_D_12, v13_D_11, v13_D_10, v13_D_9, v13_D_8, v13_D_7, v13_D_6;
  wire   v12, v11, v10, v9, v8, v7, Lv13_D_9, Lv13_D_11, Lv13_D_7, Lv13_D_10,
         Lv13_D_8, Lv13_D_12, Lv13_D_6, n53, n54, n55, n56, n57, n58, n59, n60,
         n61, n62, n63, n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74,
         n75, n76, n77, n78, n79, n80, n81, n82, n83, n84, n85, n86, n87, n88,
         n89, n90, n91, n92, n93, n94, n95, n96, n97, n98, n99, n100, n101,
         n102, n103, n104, n105, n106, n107, n108;
  assign v13_D_9 = Lv13_D_9;
  assign v13_D_11 = Lv13_D_11;
  assign v13_D_7 = Lv13_D_7;
  assign v13_D_10 = Lv13_D_10;
  assign v13_D_8 = Lv13_D_8;
  assign v13_D_12 = Lv13_D_12;
  assign v13_D_6 = Lv13_D_6;

  DFFSX1 v8_reg ( .D(n59), .CK(blif_clk_net), .SN(n53), .Q(n108), .QN(v8) );
  DFFSX1 v10_reg ( .D(n54), .CK(blif_clk_net), .SN(n53), .Q(n107), .QN(v10) );
  DFFSX1 v7_reg ( .D(n58), .CK(blif_clk_net), .SN(n53), .Q(n106), .QN(v7) );
  DFFSX1 v11_reg ( .D(n56), .CK(blif_clk_net), .SN(n53), .Q(n105), .QN(v11) );
  DFFSX1 v9_reg ( .D(n57), .CK(blif_clk_net), .SN(n53), .QN(v9) );
  DFFSX1 v12_reg ( .D(n55), .CK(blif_clk_net), .SN(n53), .QN(v12) );
  INVXL U69 ( .A(blif_reset_net), .Y(n53) );
  NAND2XL U70 ( .A(v2), .B(n108), .Y(n78) );
  NAND2XL U71 ( .A(v4), .B(n105), .Y(n97) );
  AOI21XL U72 ( .A0(n106), .A1(n78), .B0(n97), .Y(n63) );
  NOR2XL U73 ( .A(n106), .B(n105), .Y(n90) );
  NAND2XL U74 ( .A(v2), .B(n106), .Y(n65) );
  AOI21XL U75 ( .A0(v3), .A1(n65), .B0(v11), .Y(n60) );
  INVXL U76 ( .A(n90), .Y(n64) );
  INVXL U77 ( .A(v5), .Y(n104) );
  OAI33XL U78 ( .A0(n90), .A1(n60), .A2(n108), .B0(n64), .B1(n104), .B2(v8), 
        .Y(n62) );
  NOR2XL U79 ( .A(v7), .B(v8), .Y(n72) );
  NAND2XL U80 ( .A(n72), .B(n105), .Y(n68) );
  NOR2XL U81 ( .A(v9), .B(v10), .Y(n70) );
  INVXL U82 ( .A(v1), .Y(n86) );
  NAND3XL U83 ( .A(v0), .B(n70), .C(n86), .Y(n66) );
  AOI21XL U84 ( .A0(v12), .A1(n68), .B0(n66), .Y(n61) );
  OAI31XL U85 ( .A0(v12), .A1(n63), .A2(n62), .B0(n61), .Y(n59) );
  NOR2XL U86 ( .A(v12), .B(n66), .Y(n100) );
  INVXL U87 ( .A(v3), .Y(n76) );
  OAI31XL U88 ( .A0(v11), .A1(n65), .A2(n76), .B0(n64), .Y(n67) );
  NAND4BXL U89 ( .AN(n66), .B(v12), .C(n72), .D(v11), .Y(n103) );
  INVXL U90 ( .A(n103), .Y(n79) );
  AOI31XL U91 ( .A0(n100), .A1(v8), .A2(n67), .B0(n79), .Y(n55) );
  NOR2XL U92 ( .A(v12), .B(n68), .Y(n91) );
  OAI21XL U93 ( .A0(v9), .A1(n86), .B0(v0), .Y(n75) );
  NAND2XL U94 ( .A(v10), .B(n91), .Y(n69) );
  NOR3XL U95 ( .A(v5), .B(n86), .C(n69), .Y(n74) );
  NAND2BXL U96 ( .AN(v12), .B(n70), .Y(n94) );
  AOI21XL U97 ( .A0(v0), .A1(n86), .B0(n94), .Y(n71) );
  AOI31XL U98 ( .A0(n72), .A1(n107), .A2(n75), .B0(n71), .Y(n92) );
  INVXL U99 ( .A(n92), .Y(n73) );
  AOI211XL U100 ( .A0(n91), .A1(n75), .B0(n74), .C0(n73), .Y(n54) );
  NAND2XL U101 ( .A(n76), .B(v8), .Y(n98) );
  OR2XL U102 ( .A(v4), .B(n98), .Y(n99) );
  AOI22XL U103 ( .A0(v8), .A1(n90), .B0(n105), .B1(n99), .Y(n77) );
  NAND2XL U104 ( .A(n100), .B(n77), .Y(n58) );
  NOR2XL U105 ( .A(v11), .B(n99), .Y(n89) );
  INVXL U106 ( .A(n89), .Y(n84) );
  OAI211XL U107 ( .A0(v11), .A1(n78), .B0(n106), .C0(n84), .Y(n80) );
  AOI22XL U108 ( .A0(n100), .A1(n80), .B0(n79), .B1(n104), .Y(n56) );
  NAND3BXL U109 ( .AN(v0), .B(v9), .C(n91), .Y(n82) );
  OAI21XL U110 ( .A0(v5), .A1(n82), .B0(n92), .Y(n81) );
  AOI31XL U111 ( .A0(v1), .A1(v0), .A2(n91), .B0(n81), .Y(n57) );
  NOR3XL U112 ( .A(n107), .B(n104), .C(n82), .Y(Lv13_D_12) );
  NAND2XL U113 ( .A(n90), .B(n108), .Y(n85) );
  INVXL U114 ( .A(n100), .Y(n83) );
  AOI21XL U115 ( .A0(n85), .A1(n84), .B0(n83), .Y(Lv13_D_7) );
  AOI21XL U116 ( .A0(v0), .A1(v5), .B0(n107), .Y(n88) );
  NAND2XL U117 ( .A(v9), .B(n91), .Y(n87) );
  NOR3XL U118 ( .A(n88), .B(n87), .C(n86), .Y(Lv13_D_10) );
  AOI21XL U119 ( .A0(n90), .A1(v8), .B0(n89), .Y(n93) );
  NAND4BXL U120 ( .AN(v9), .B(v0), .C(v10), .D(n91), .Y(n95) );
  OAI211XL U121 ( .A0(n93), .A1(n94), .B0(n92), .C0(n95), .Y(Lv13_D_11) );
  NOR2XL U122 ( .A(v6), .B(n95), .Y(Lv13_D_8) );
  OR4XL U123 ( .A(n98), .B(n94), .C(v1), .D(v7), .Y(n96) );
  OAI21XL U124 ( .A0(n97), .A1(n96), .B0(n95), .Y(Lv13_D_9) );
  AOI22XL U125 ( .A0(v7), .A1(n99), .B0(v2), .B1(n98), .Y(n101) );
  NAND3BXL U126 ( .AN(n101), .B(n100), .C(n105), .Y(n102) );
  OAI21XL U127 ( .A0(n104), .A1(n103), .B0(n102), .Y(Lv13_D_6) );
endmodule

