/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Sun Sep 15 23:10:55 2024
/////////////////////////////////////////////////////////////


module ctrl ( \opcode[0] , \opcode[1] , \opcode[2] , \opcode[3] , \opcode[4] , 
        \op_ext[0] , \op_ext[1] , \sel_reg_dst[0] , \sel_reg_dst[1] , 
        \sel_alu_opB[0] , \sel_alu_opB[1] , \alu_op[0] , \alu_op[1] , 
        \alu_op[2] , \alu_op_ext[0] , \alu_op_ext[1] , \alu_op_ext[2] , 
        \alu_op_ext[3] , halt, reg_write, sel_pc_opA, sel_pc_opB, beqz, bnez, 
        bgez, bltz, jump, Cin, invA, invB, sign, mem_write, sel_wb );
  input \opcode[0] , \opcode[1] , \opcode[2] , \opcode[3] , \opcode[4] ,
         \op_ext[0] , \op_ext[1] ;
  output \sel_reg_dst[0] , \sel_reg_dst[1] , \sel_alu_opB[0] ,
         \sel_alu_opB[1] , \alu_op[0] , \alu_op[1] , \alu_op[2] ,
         \alu_op_ext[0] , \alu_op_ext[1] , \alu_op_ext[2] , \alu_op_ext[3] ,
         halt, reg_write, sel_pc_opA, sel_pc_opB, beqz, bnez, bgez, bltz, jump,
         Cin, invA, invB, sign, mem_write, sel_wb;
  wire   n54, n55, n56, n57, n58, n59, n60, n61, n62, n63, n64, n65, n66, n67,
         n68, n69, n70, n71, n72, n73, n74, n75, n76, n77, n78, n79, n80, n81,
         n82, n83, n84, n85, n86, n87, n88, n89, n90, n91, n92, n93, n94, n95,
         n96, n97, n98, n99, n100, n101, n102, n103, n104, n105, n106, n107;
  assign sign = 1'b1;

  NOR2XL U81 ( .A(\opcode[3] ), .B(\opcode[4] ), .Y(n65) );
  INVXL U82 ( .A(n65), .Y(n76) );
  INVXL U83 ( .A(\opcode[2] ), .Y(n80) );
  INVXL U84 ( .A(\opcode[1] ), .Y(n67) );
  NAND2XL U85 ( .A(n80), .B(n67), .Y(n95) );
  NOR2XL U86 ( .A(n80), .B(n76), .Y(jump) );
  NOR3XL U87 ( .A(\opcode[0] ), .B(n76), .C(n95), .Y(halt) );
  INVXL U88 ( .A(\opcode[0] ), .Y(n97) );
  NOR2XL U89 ( .A(n80), .B(n67), .Y(n71) );
  INVXL U90 ( .A(n71), .Y(n101) );
  NOR2XL U91 ( .A(n97), .B(n101), .Y(n85) );
  INVXL U92 ( .A(\opcode[3] ), .Y(n64) );
  NOR2XL U93 ( .A(\opcode[4] ), .B(n64), .Y(n81) );
  AND2XL U94 ( .A(n85), .B(n81), .Y(bgez) );
  NOR2XL U95 ( .A(\opcode[3] ), .B(n65), .Y(n98) );
  INVXL U96 ( .A(n98), .Y(n87) );
  NOR2XL U97 ( .A(n97), .B(n95), .Y(n56) );
  INVXL U98 ( .A(n56), .Y(n107) );
  NOR2XL U99 ( .A(n87), .B(n107), .Y(sel_wb) );
  NAND2XL U100 ( .A(\opcode[3] ), .B(\opcode[4] ), .Y(n88) );
  NAND2XL U101 ( .A(n76), .B(n88), .Y(n66) );
  NOR2XL U102 ( .A(\opcode[2] ), .B(n66), .Y(n61) );
  OAI21XL U103 ( .A0(n81), .A1(n97), .B0(n61), .Y(n54) );
  NOR2XL U104 ( .A(\opcode[0] ), .B(n88), .Y(n58) );
  NOR2XL U105 ( .A(\opcode[1] ), .B(n58), .Y(n96) );
  AOI21XL U106 ( .A0(n95), .A1(n54), .B0(n96), .Y(\sel_alu_opB[0] ) );
  INVXL U107 ( .A(n95), .Y(n73) );
  NOR2XL U108 ( .A(n98), .B(n73), .Y(n55) );
  AOI211XL U109 ( .A0(n56), .A1(n66), .B0(n55), .C0(halt), .Y(\sel_alu_opB[1] ) );
  NOR2XL U110 ( .A(n98), .B(n80), .Y(n68) );
  NAND2XL U111 ( .A(\opcode[1] ), .B(n80), .Y(n70) );
  NOR2BXL U112 ( .AN(\op_ext[0] ), .B(n70), .Y(n82) );
  AOI31XL U113 ( .A0(\op_ext[0] ), .A1(\opcode[3] ), .A2(\op_ext[1] ), .B0(n81), .Y(n57) );
  OAI31XL U114 ( .A0(n57), .A1(n67), .A2(n97), .B0(n80), .Y(n84) );
  AOI22XL U115 ( .A0(n82), .A1(n58), .B0(\opcode[0] ), .B1(n84), .Y(n59) );
  NOR2XL U116 ( .A(n68), .B(n59), .Y(\alu_op[0] ) );
  AOI21XL U117 ( .A0(\op_ext[1] ), .A1(\opcode[3] ), .B0(n81), .Y(n60) );
  AOI211XL U118 ( .A0(n60), .A1(n80), .B0(n68), .C0(n67), .Y(\alu_op[1] ) );
  NOR2XL U119 ( .A(n70), .B(n97), .Y(n103) );
  AOI21XL U120 ( .A0(n103), .A1(n76), .B0(n61), .Y(n62) );
  INVXL U121 ( .A(n88), .Y(n104) );
  NAND2XL U122 ( .A(\opcode[2] ), .B(n104), .Y(n92) );
  NAND2XL U123 ( .A(n62), .B(n92), .Y(\alu_op[2] ) );
  NAND2XL U124 ( .A(n65), .B(n71), .Y(n91) );
  OAI21XL U125 ( .A0(n98), .A1(n67), .B0(n80), .Y(n90) );
  NOR2XL U126 ( .A(n104), .B(n95), .Y(n63) );
  AOI211XL U127 ( .A0(n91), .A1(n90), .B0(n63), .C0(n103), .Y(\alu_op_ext[2] )
         );
  OAI21XL U128 ( .A0(n65), .A1(n97), .B0(n64), .Y(n72) );
  INVXL U129 ( .A(n66), .Y(n102) );
  AOI22XL U130 ( .A0(\opcode[1] ), .A1(n72), .B0(n102), .B1(n67), .Y(n69) );
  AOI21XL U131 ( .A0(n69), .A1(n80), .B0(n68), .Y(\alu_op_ext[3] ) );
  INVXL U132 ( .A(n81), .Y(n106) );
  INVXL U133 ( .A(n70), .Y(n99) );
  AOI22XL U134 ( .A0(n71), .A1(n106), .B0(n99), .B1(n76), .Y(n75) );
  NOR2XL U135 ( .A(\opcode[1] ), .B(n80), .Y(n78) );
  AOI22XL U136 ( .A0(\opcode[4] ), .A1(n78), .B0(n73), .B1(n72), .Y(n74) );
  NAND2XL U137 ( .A(n75), .B(n74), .Y(reg_write) );
  INVXL U138 ( .A(jump), .Y(n77) );
  NOR2XL U139 ( .A(n97), .B(n77), .Y(sel_pc_opA) );
  NOR2XL U140 ( .A(\opcode[0] ), .B(n77), .Y(sel_pc_opB) );
  INVXL U141 ( .A(n78), .Y(n79) );
  NOR3XL U142 ( .A(\opcode[0] ), .B(n106), .C(n79), .Y(beqz) );
  NOR3XL U143 ( .A(n97), .B(n106), .C(n79), .Y(bnez) );
  NOR3XL U144 ( .A(\opcode[0] ), .B(n106), .C(n101), .Y(bltz) );
  AOI22XL U145 ( .A0(n82), .A1(\opcode[3] ), .B0(n81), .B1(n80), .Y(n83) );
  OAI22XL U146 ( .A0(n83), .A1(n97), .B0(n85), .B1(n92), .Y(Cin) );
  INVXL U147 ( .A(n84), .Y(n86) );
  AOI211XL U148 ( .A0(\opcode[2] ), .A1(n88), .B0(n86), .C0(n85), .Y(invB) );
  NOR2XL U149 ( .A(\opcode[0] ), .B(n95), .Y(n89) );
  AOI2BB1XL U150 ( .A0N(n103), .A1N(n89), .B0(n87), .Y(mem_write) );
  OAI21XL U151 ( .A0(n89), .A1(n88), .B0(n91), .Y(\sel_reg_dst[0] ) );
  OAI21XL U152 ( .A0(n96), .A1(n90), .B0(n91), .Y(\sel_reg_dst[1] ) );
  OAI21XL U153 ( .A0(n97), .A1(n92), .B0(n91), .Y(n93) );
  INVXL U154 ( .A(n93), .Y(n94) );
  OAI21XL U155 ( .A0(n96), .A1(n95), .B0(n94), .Y(\alu_op_ext[0] ) );
  NAND3XL U156 ( .A(n99), .B(n98), .C(n97), .Y(n100) );
  OAI21XL U157 ( .A0(n102), .A1(n101), .B0(n100), .Y(\alu_op_ext[1] ) );
  NAND4BXL U158 ( .AN(\op_ext[1] ), .B(n104), .C(\op_ext[0] ), .D(n103), .Y(
        n105) );
  OAI21XL U159 ( .A0(n107), .A1(n106), .B0(n105), .Y(invA) );
endmodule

