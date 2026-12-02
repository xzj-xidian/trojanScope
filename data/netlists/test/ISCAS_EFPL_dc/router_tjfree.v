/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Sun Sep 15 23:46:59 2024
/////////////////////////////////////////////////////////////


module router ( \dest_x[0] , \dest_x[1] , \dest_x[2] , \dest_x[3] , 
        \dest_x[4] , \dest_x[5] , \dest_x[6] , \dest_x[7] , \dest_x[8] , 
        \dest_x[9] , \dest_x[10] , \dest_x[11] , \dest_x[12] , \dest_x[13] , 
        \dest_x[14] , \dest_x[15] , \dest_x[16] , \dest_x[17] , \dest_x[18] , 
        \dest_x[19] , \dest_x[20] , \dest_x[21] , \dest_x[22] , \dest_x[23] , 
        \dest_x[24] , \dest_x[25] , \dest_x[26] , \dest_x[27] , \dest_x[28] , 
        \dest_x[29] , \dest_y[0] , \dest_y[1] , \dest_y[2] , \dest_y[3] , 
        \dest_y[4] , \dest_y[5] , \dest_y[6] , \dest_y[7] , \dest_y[8] , 
        \dest_y[9] , \dest_y[10] , \dest_y[11] , \dest_y[12] , \dest_y[13] , 
        \dest_y[14] , \dest_y[15] , \dest_y[16] , \dest_y[17] , \dest_y[18] , 
        \dest_y[19] , \dest_y[20] , \dest_y[21] , \dest_y[22] , \dest_y[23] , 
        \dest_y[24] , \dest_y[25] , \dest_y[26] , \dest_y[27] , \dest_y[28] , 
        \dest_y[29] , \outport[0] , \outport[1] , \outport[2] , \outport[3] , 
        \outport[4] , \outport[5] , \outport[6] , \outport[7] , \outport[8] , 
        \outport[9] , \outport[10] , \outport[11] , \outport[12] , 
        \outport[13] , \outport[14] , \outport[15] , \outport[16] , 
        \outport[17] , \outport[18] , \outport[19] , \outport[20] , 
        \outport[21] , \outport[22] , \outport[23] , \outport[24] , 
        \outport[25] , \outport[26] , \outport[27] , \outport[28] , 
        \outport[29]  );
  input \dest_x[0] , \dest_x[1] , \dest_x[2] , \dest_x[3] , \dest_x[4] ,
         \dest_x[5] , \dest_x[6] , \dest_x[7] , \dest_x[8] , \dest_x[9] ,
         \dest_x[10] , \dest_x[11] , \dest_x[12] , \dest_x[13] , \dest_x[14] ,
         \dest_x[15] , \dest_x[16] , \dest_x[17] , \dest_x[18] , \dest_x[19] ,
         \dest_x[20] , \dest_x[21] , \dest_x[22] , \dest_x[23] , \dest_x[24] ,
         \dest_x[25] , \dest_x[26] , \dest_x[27] , \dest_x[28] , \dest_x[29] ,
         \dest_y[0] , \dest_y[1] , \dest_y[2] , \dest_y[3] , \dest_y[4] ,
         \dest_y[5] , \dest_y[6] , \dest_y[7] , \dest_y[8] , \dest_y[9] ,
         \dest_y[10] , \dest_y[11] , \dest_y[12] , \dest_y[13] , \dest_y[14] ,
         \dest_y[15] , \dest_y[16] , \dest_y[17] , \dest_y[18] , \dest_y[19] ,
         \dest_y[20] , \dest_y[21] , \dest_y[22] , \dest_y[23] , \dest_y[24] ,
         \dest_y[25] , \dest_y[26] , \dest_y[27] , \dest_y[28] , \dest_y[29] ;
  output \outport[0] , \outport[1] , \outport[2] , \outport[3] , \outport[4] ,
         \outport[5] , \outport[6] , \outport[7] , \outport[8] , \outport[9] ,
         \outport[10] , \outport[11] , \outport[12] , \outport[13] ,
         \outport[14] , \outport[15] , \outport[16] , \outport[17] ,
         \outport[18] , \outport[19] , \outport[20] , \outport[21] ,
         \outport[22] , \outport[23] , \outport[24] , \outport[25] ,
         \outport[26] , \outport[27] , \outport[28] , \outport[29] ;
  wire   n50, n51, n52, n53, n54, n55, n56, n57, n58, n59, n60, n61, n62, n63,
         n64, n65, n66, n67, n68, n69, n70, n71, n72, n73, n74, n75, n76, n77,
         n78, n79, n80, n81, n82, n83, n84, n85, n86, n87, n88, n89, n90, n91,
         n92, n93, n94, n95, n96, n97, n98;
  assign \outport[29]  = 1'b0;
  assign \outport[28]  = 1'b0;
  assign \outport[27]  = 1'b0;
  assign \outport[26]  = 1'b0;
  assign \outport[25]  = 1'b0;
  assign \outport[24]  = 1'b0;
  assign \outport[23]  = 1'b0;
  assign \outport[22]  = 1'b0;
  assign \outport[21]  = 1'b0;
  assign \outport[20]  = 1'b0;
  assign \outport[19]  = 1'b0;
  assign \outport[18]  = 1'b0;
  assign \outport[17]  = 1'b0;
  assign \outport[16]  = 1'b0;
  assign \outport[15]  = 1'b0;
  assign \outport[14]  = 1'b0;
  assign \outport[13]  = 1'b0;
  assign \outport[12]  = 1'b0;
  assign \outport[11]  = 1'b0;
  assign \outport[10]  = 1'b0;
  assign \outport[9]  = 1'b0;
  assign \outport[8]  = 1'b0;
  assign \outport[7]  = 1'b0;
  assign \outport[6]  = 1'b0;
  assign \outport[5]  = 1'b0;
  assign \outport[4]  = 1'b0;
  assign \outport[3]  = 1'b0;

  AOI221XL U55 ( .A0(\dest_x[16] ), .A1(\dest_x[17] ), .B0(n55), .B1(
        \dest_x[17] ), .C0(\dest_x[18] ), .Y(n57) );
  AOI21XL U56 ( .A0(n62), .A1(n54), .B0(n53), .Y(n55) );
  NAND2XL U57 ( .A(\dest_x[14] ), .B(\dest_x[15] ), .Y(n53) );
  NAND4XL U58 ( .A(\dest_x[2] ), .B(\dest_x[1] ), .C(\dest_x[11] ), .D(
        \dest_x[17] ), .Y(n65) );
  NAND4XL U59 ( .A(\dest_x[6] ), .B(\dest_x[3] ), .C(\dest_x[27] ), .D(
        \dest_x[28] ), .Y(n64) );
  NAND4XL U60 ( .A(\dest_x[14] ), .B(\dest_x[15] ), .C(\dest_x[19] ), .D(
        \dest_x[20] ), .Y(n63) );
  AND3XL U61 ( .A(\dest_x[25] ), .B(\dest_x[23] ), .C(\dest_x[24] ), .Y(n67)
         );
  NOR2XL U62 ( .A(\dest_x[12] ), .B(\dest_x[13] ), .Y(n62) );
  NOR2XL U63 ( .A(\dest_x[21] ), .B(\dest_x[22] ), .Y(n61) );
  AOI21XL U64 ( .A0(n67), .A1(n58), .B0(\dest_x[26] ), .Y(n59) );
  NAND2XL U65 ( .A(\dest_x[19] ), .B(\dest_x[20] ), .Y(n56) );
  NAND4XL U66 ( .A(n67), .B(\dest_x[29] ), .C(\dest_x[0] ), .D(n66), .Y(n69)
         );
  NAND4XL U67 ( .A(\dest_x[7] ), .B(\dest_x[5] ), .C(\dest_x[4] ), .D(
        \dest_x[8] ), .Y(n70) );
  NOR3XL U68 ( .A(n65), .B(n64), .C(n63), .Y(n66) );
  AOI31XL U69 ( .A0(n62), .A1(n61), .A2(n60), .B0(n68), .Y(n96) );
  NOR3XL U70 ( .A(n52), .B(n51), .C(n50), .Y(n60) );
  NAND2BXL U71 ( .AN(n96), .B(n98), .Y(\outport[0] ) );
  OR4X2 U72 ( .A(\dest_x[10] ), .B(\dest_x[18] ), .C(\dest_x[16] ), .D(
        \dest_x[26] ), .Y(n52) );
  OR4X2 U73 ( .A(\dest_x[6] ), .B(\dest_x[3] ), .C(\dest_x[7] ), .D(
        \dest_x[5] ), .Y(n51) );
  OR4X2 U74 ( .A(\dest_x[4] ), .B(\dest_x[8] ), .C(\dest_x[2] ), .D(
        \dest_x[1] ), .Y(n50) );
  OAI21XL U75 ( .A0(\dest_x[10] ), .A1(\dest_x[9] ), .B0(\dest_x[11] ), .Y(n54) );
  OAI21XL U76 ( .A0(n57), .A1(n56), .B0(n61), .Y(n58) );
  NAND4BXL U77 ( .AN(n59), .B(\dest_x[27] ), .C(\dest_x[28] ), .D(\dest_x[29] ), .Y(n68) );
  OAI21XL U78 ( .A0(n70), .A1(n69), .B0(n68), .Y(n98) );
  OR4XL U79 ( .A(\dest_y[26] ), .B(\dest_y[18] ), .C(\dest_y[16] ), .D(
        \dest_y[10] ), .Y(n83) );
  NOR2XL U80 ( .A(\dest_y[12] ), .B(\dest_y[13] ), .Y(n75) );
  NOR2XL U81 ( .A(\dest_y[21] ), .B(\dest_y[22] ), .Y(n77) );
  NOR4XL U82 ( .A(\dest_y[1] ), .B(\dest_y[7] ), .C(\dest_y[4] ), .D(
        \dest_y[3] ), .Y(n72) );
  NOR4XL U83 ( .A(\dest_y[8] ), .B(\dest_y[2] ), .C(\dest_y[6] ), .D(
        \dest_y[5] ), .Y(n71) );
  NAND4XL U84 ( .A(n75), .B(n77), .C(n72), .D(n71), .Y(n82) );
  NAND3XL U85 ( .A(\dest_y[29] ), .B(\dest_y[27] ), .C(\dest_y[28] ), .Y(n89)
         );
  OAI21XL U86 ( .A0(\dest_y[9] ), .A1(\dest_y[10] ), .B0(\dest_y[11] ), .Y(n74) );
  NAND2XL U87 ( .A(\dest_y[14] ), .B(\dest_y[15] ), .Y(n73) );
  AOI21XL U88 ( .A0(n75), .A1(n74), .B0(n73), .Y(n76) );
  AOI221XL U89 ( .A0(\dest_y[16] ), .A1(\dest_y[17] ), .B0(n76), .B1(
        \dest_y[17] ), .C0(\dest_y[18] ), .Y(n78) );
  NAND2XL U90 ( .A(\dest_y[19] ), .B(\dest_y[20] ), .Y(n85) );
  OAI21XL U91 ( .A0(n78), .A1(n85), .B0(n77), .Y(n80) );
  NAND3XL U92 ( .A(\dest_y[25] ), .B(\dest_y[24] ), .C(\dest_y[23] ), .Y(n90)
         );
  INVXL U93 ( .A(n90), .Y(n79) );
  AOI21XL U94 ( .A0(n80), .A1(n79), .B0(\dest_y[26] ), .Y(n81) );
  NOR2XL U95 ( .A(n89), .B(n81), .Y(n93) );
  OAI21XL U96 ( .A0(n83), .A1(n82), .B0(n93), .Y(n94) );
  NAND3XL U97 ( .A(\dest_x[0] ), .B(n93), .C(\dest_y[0] ), .Y(n84) );
  AOI21XL U98 ( .A0(n94), .A1(n84), .B0(\outport[0] ), .Y(\outport[2] ) );
  NAND4XL U99 ( .A(\dest_y[3] ), .B(\dest_y[8] ), .C(\dest_y[2] ), .D(
        \dest_y[6] ), .Y(n87) );
  NAND4BXL U100 ( .AN(n85), .B(\dest_y[14] ), .C(\dest_y[15] ), .D(\dest_y[5] ), .Y(n86) );
  NOR4BXL U101 ( .AN(\dest_y[11] ), .B(\dest_x[0] ), .C(n87), .D(n86), .Y(n91)
         );
  NAND4XL U102 ( .A(\dest_y[17] ), .B(\dest_y[1] ), .C(\dest_y[7] ), .D(
        \dest_y[4] ), .Y(n88) );
  NOR4BXL U103 ( .AN(n91), .B(n90), .C(n89), .D(n88), .Y(n92) );
  AOI222XL U104 ( .A0(\dest_y[0] ), .A1(n93), .B0(\dest_y[0] ), .B1(n92), .C0(
        n93), .C1(\dest_x[0] ), .Y(n95) );
  NAND2XL U105 ( .A(n95), .B(n94), .Y(n97) );
  AOI21XL U106 ( .A0(n98), .A1(n97), .B0(n96), .Y(\outport[1] ) );
endmodule

