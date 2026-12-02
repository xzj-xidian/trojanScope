/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 06:52:25 2024
/////////////////////////////////////////////////////////////


module s510_bench ( blif_clk_net, blif_reset_net, john, cnt13, cnt21, cnt284, 
        pcnt6, cnt261, cnt44, pcnt12, pcnt17, cnt591, cnt45, cnt567, pcnt27, 
        cnt283, cnt272, cnt10, cnt511, pcnt241, cnt509, csm, pclr, pc, cclr, 
        vsync, cblank, csync );
  input blif_clk_net, blif_reset_net, john, cnt13, cnt21, cnt284, pcnt6,
         cnt261, cnt44, pcnt12, pcnt17, cnt591, cnt45, cnt567, pcnt27, cnt283,
         cnt272, cnt10, cnt511, pcnt241, cnt509;
  output csm, pclr, pc, cclr, vsync, cblank, csync;
  wire   st_5, st_4, st_3, st_2, st_1, st_0, n109, n110, n111, n112, n113,
         n114, n115, n116, n117, n118, n119, n120, n121, n122, n123, n124,
         n125, n126, n127, n128, n129, n130, n131, n132, n133, n134, n135,
         n136, n137, n138, n139, n140, n141, n142, n143, n144, n145, n146,
         n147, n148, n149, n150, n151, n152, n153, n154, n155, n156, n157,
         n158, n159, n160, n161, n162, n163, n164, n165, n166, n167, n168,
         n169, n170, n171, n172, n173, n174, n175, n176, n177, n178, n179,
         n180, n181, n182, n183, n184, n185, n186, n187, n188, n189, n190,
         n191, n192, n193, n194, n195, n196, n197, n198, n199, n200, n201,
         n202, n203, n204, n205, n206, n207, n208, n209, n210, n211, n212,
         n213, n214, n215, n216, n217, n218, n219, n220, n221;

  DFFSX1 st_4_reg ( .D(n114), .CK(blif_clk_net), .SN(n109), .Q(n221), .QN(st_4) );
  DFFSX1 st_0_reg ( .D(n115), .CK(blif_clk_net), .SN(n109), .Q(n220), .QN(st_0) );
  DFFSX1 st_1_reg ( .D(n111), .CK(blif_clk_net), .SN(n109), .Q(n219), .QN(st_1) );
  DFFSX1 st_5_reg ( .D(n112), .CK(blif_clk_net), .SN(n109), .Q(n218), .QN(st_5) );
  DFFSX1 st_3_reg ( .D(n110), .CK(blif_clk_net), .SN(n109), .Q(n217), .QN(st_3) );
  DFFSX1 st_2_reg ( .D(n113), .CK(blif_clk_net), .SN(n109), .Q(n116), .QN(st_2) );
  INVXL U125 ( .A(blif_reset_net), .Y(n109) );
  NOR2XL U126 ( .A(st_1), .B(n116), .Y(n140) );
  AOI21XL U127 ( .A0(n116), .A1(st_1), .B0(n140), .Y(n131) );
  NOR2XL U128 ( .A(n131), .B(n220), .Y(n127) );
  NAND2XL U129 ( .A(n218), .B(n221), .Y(n210) );
  NAND2XL U130 ( .A(st_0), .B(n116), .Y(n194) );
  NOR2XL U131 ( .A(n210), .B(n194), .Y(n199) );
  AOI22XL U132 ( .A0(st_5), .A1(n127), .B0(n199), .B1(n219), .Y(n125) );
  INVXL U133 ( .A(pcnt17), .Y(n117) );
  NAND2XL U134 ( .A(st_0), .B(n218), .Y(n181) );
  AOI21XL U135 ( .A0(cnt284), .A1(n117), .B0(n181), .Y(n118) );
  NAND2XL U136 ( .A(st_0), .B(st_4), .Y(n188) );
  NAND2XL U137 ( .A(n188), .B(n194), .Y(n185) );
  OAI21XL U138 ( .A0(n118), .A1(n185), .B0(n217), .Y(n119) );
  OAI21XL U139 ( .A0(n194), .A1(n221), .B0(n119), .Y(n123) );
  NAND2XL U140 ( .A(n140), .B(n218), .Y(n192) );
  NOR2XL U141 ( .A(n116), .B(n219), .Y(n206) );
  NAND2XL U142 ( .A(cnt13), .B(n218), .Y(n120) );
  AOI22XL U143 ( .A0(st_2), .A1(st_4), .B0(n206), .B1(n120), .Y(n121) );
  OAI21XL U144 ( .A0(cnt284), .A1(n192), .B0(n121), .Y(n122) );
  AOI22XL U145 ( .A0(st_1), .A1(n123), .B0(n220), .B1(n122), .Y(n124) );
  NAND2XL U146 ( .A(st_3), .B(n140), .Y(n150) );
  NOR3XL U147 ( .A(st_4), .B(n116), .C(n217), .Y(n213) );
  INVXL U148 ( .A(n213), .Y(n198) );
  AND4XL U149 ( .A(n125), .B(n124), .C(n150), .D(n198), .Y(n113) );
  NOR2XL U150 ( .A(st_3), .B(n220), .Y(n126) );
  AOI211XL U151 ( .A0(st_3), .A1(n220), .B0(n126), .C0(st_2), .Y(n130) );
  NAND2XL U152 ( .A(st_3), .B(n206), .Y(n145) );
  INVXL U153 ( .A(n145), .Y(n161) );
  INVXL U154 ( .A(n210), .Y(n189) );
  AOI22XL U155 ( .A0(st_5), .A1(n161), .B0(n189), .B1(n127), .Y(n128) );
  OAI21XL U156 ( .A0(st_0), .A1(n221), .B0(n128), .Y(n129) );
  AOI31XL U157 ( .A0(n130), .A1(n218), .A2(n219), .B0(n129), .Y(n114) );
  NAND2XL U158 ( .A(st_5), .B(n140), .Y(n183) );
  INVXL U159 ( .A(n131), .Y(n205) );
  OAI22XL U160 ( .A0(cnt261), .A1(n183), .B0(n205), .B1(n210), .Y(n153) );
  AOI22XL U161 ( .A0(st_5), .A1(cnt509), .B0(n189), .B1(cnt272), .Y(n132) );
  OAI21XL U162 ( .A0(st_0), .A1(n132), .B0(n188), .Y(n133) );
  AOI21XL U163 ( .A0(st_4), .A1(cnt21), .B0(n133), .Y(n151) );
  OAI21XL U164 ( .A0(n217), .A1(n221), .B0(n218), .Y(n196) );
  OAI221XL U165 ( .A0(st_1), .A1(cnt591), .B0(n219), .B1(cnt567), .C0(st_3), 
        .Y(n135) );
  NOR2XL U166 ( .A(n217), .B(n219), .Y(n204) );
  AOI22XL U167 ( .A0(cnt283), .A1(n204), .B0(cnt21), .B1(n217), .Y(n134) );
  OAI22XL U168 ( .A0(n135), .A1(n210), .B0(n134), .B1(n221), .Y(n136) );
  AOI31XL U169 ( .A0(cnt45), .A1(n219), .A2(n196), .B0(n136), .Y(n139) );
  OAI21XL U170 ( .A0(st_3), .A1(st_4), .B0(n218), .Y(n137) );
  NAND3XL U171 ( .A(cnt44), .B(st_1), .C(n137), .Y(n138) );
  AOI21XL U172 ( .A0(n139), .A1(n138), .B0(st_2), .Y(n148) );
  AOI22XL U173 ( .A0(st_4), .A1(cnt10), .B0(n189), .B1(cnt511), .Y(n146) );
  AOI22XL U174 ( .A0(n140), .A1(cnt45), .B0(n206), .B1(john), .Y(n142) );
  NAND4XL U175 ( .A(n140), .B(n189), .C(cnt284), .D(pcnt6), .Y(n141) );
  OAI21XL U176 ( .A0(n142), .A1(n221), .B0(n141), .Y(n143) );
  AOI31XL U177 ( .A0(st_5), .A1(n206), .A2(cnt10), .B0(n143), .Y(n144) );
  OAI22XL U178 ( .A0(n146), .A1(n145), .B0(st_3), .B1(n144), .Y(n147) );
  OAI21XL U179 ( .A0(n148), .A1(n147), .B0(n220), .Y(n149) );
  OAI21XL U180 ( .A0(n151), .A1(n150), .B0(n149), .Y(n152) );
  AOI31XL U181 ( .A0(st_0), .A1(n217), .A2(n153), .B0(n152), .Y(n115) );
  NAND2XL U182 ( .A(n206), .B(n217), .Y(n187) );
  AOI211XL U183 ( .A0(cnt284), .A1(pcnt17), .B0(n187), .C0(n181), .Y(n170) );
  NOR2XL U184 ( .A(st_3), .B(n116), .Y(n158) );
  INVXL U185 ( .A(n188), .Y(n201) );
  NOR2XL U186 ( .A(st_0), .B(n219), .Y(n209) );
  AOI22XL U187 ( .A0(n158), .A1(n201), .B0(n209), .B1(n210), .Y(n168) );
  NOR2XL U188 ( .A(st_1), .B(n188), .Y(n212) );
  NOR3XL U189 ( .A(n204), .B(n218), .C(n194), .Y(n166) );
  INVXL U190 ( .A(cnt44), .Y(n154) );
  OAI21XL U191 ( .A0(pcnt12), .A1(n154), .B0(st_1), .Y(n157) );
  INVXL U192 ( .A(cnt567), .Y(n155) );
  OAI21XL U193 ( .A0(pcnt27), .A1(n155), .B0(n204), .Y(n156) );
  OAI21XL U194 ( .A0(st_3), .A1(n157), .B0(n156), .Y(n160) );
  NOR2XL U195 ( .A(st_3), .B(st_1), .Y(n178) );
  AND3XL U196 ( .A(n116), .B(n189), .C(n178), .Y(n200) );
  OAI2BB2XL U197 ( .B0(cnt13), .B1(n187), .A0N(st_5), .A1N(n158), .Y(n159) );
  AOI211XL U198 ( .A0(n116), .A1(n160), .B0(n200), .C0(n159), .Y(n164) );
  INVXL U199 ( .A(cnt511), .Y(n162) );
  OAI21XL U200 ( .A0(pcnt241), .A1(n162), .B0(n161), .Y(n163) );
  AOI21XL U201 ( .A0(n164), .A1(n163), .B0(st_0), .Y(n165) );
  AOI211XL U202 ( .A0(st_3), .A1(n212), .B0(n166), .C0(n165), .Y(n167) );
  NAND2XL U203 ( .A(n168), .B(n167), .Y(n169) );
  AOI211XL U204 ( .A0(n213), .A1(st_0), .B0(n170), .C0(n169), .Y(n111) );
  INVXL U205 ( .A(n209), .Y(n172) );
  OAI21XL U206 ( .A0(st_0), .A1(n116), .B0(n194), .Y(n171) );
  OAI221XL U207 ( .A0(n209), .A1(n217), .B0(n172), .B1(st_3), .C0(n171), .Y(
        n173) );
  NOR2XL U208 ( .A(st_4), .B(n194), .Y(n174) );
  NOR2XL U209 ( .A(n220), .B(n116), .Y(n179) );
  AOI222XL U210 ( .A0(n173), .A1(st_5), .B0(n178), .B1(n174), .C0(n204), .C1(
        n179), .Y(n112) );
  NOR3XL U211 ( .A(n220), .B(n218), .C(n219), .Y(n186) );
  AOI22XL U212 ( .A0(n220), .A1(n218), .B0(n116), .B1(n210), .Y(n176) );
  AOI22XL U213 ( .A0(st_1), .A1(n174), .B0(n213), .B1(n219), .Y(n175) );
  OAI21XL U214 ( .A0(n176), .A1(n217), .B0(n175), .Y(n177) );
  AOI211XL U215 ( .A0(n178), .A1(n201), .B0(n186), .C0(n177), .Y(n110) );
  OAI211XL U216 ( .A0(n206), .A1(n179), .B0(st_5), .C0(st_3), .Y(n180) );
  INVXL U217 ( .A(n180), .Y(csm) );
  INVXL U218 ( .A(n181), .Y(n207) );
  AOI22XL U219 ( .A0(st_0), .A1(n204), .B0(n207), .B1(n219), .Y(n182) );
  OAI31XL U220 ( .A0(st_0), .A1(st_3), .A2(n183), .B0(n182), .Y(n184) );
  OR4XL U221 ( .A(n200), .B(n186), .C(n185), .D(n184), .Y(cclr) );
  OAI2BB2XL U222 ( .B0(n188), .B1(n187), .A0N(n204), .A1N(n199), .Y(pclr) );
  OAI21XL U223 ( .A0(st_0), .A1(st_1), .B0(n189), .Y(n190) );
  AOI22XL U224 ( .A0(n206), .A1(n221), .B0(n116), .B1(n190), .Y(n193) );
  NAND2XL U225 ( .A(st_0), .B(st_1), .Y(n191) );
  NAND4XL U226 ( .A(n193), .B(n217), .C(n192), .D(n191), .Y(vsync) );
  INVXL U227 ( .A(n194), .Y(n208) );
  NOR3XL U228 ( .A(n217), .B(n218), .C(n116), .Y(n195) );
  AOI31XL U229 ( .A0(st_1), .A1(n208), .A2(n196), .B0(n195), .Y(n197) );
  OAI21XL U230 ( .A0(st_0), .A1(n198), .B0(n197), .Y(cblank) );
  INVXL U231 ( .A(n199), .Y(n203) );
  AOI31XL U232 ( .A0(n204), .A1(st_2), .A2(n201), .B0(n200), .Y(n202) );
  OAI21XL U233 ( .A0(n204), .A1(n203), .B0(n202), .Y(pc) );
  AOI22XL U234 ( .A0(n207), .A1(n206), .B0(n220), .B1(n205), .Y(n216) );
  AOI22XL U235 ( .A0(st_5), .A1(n209), .B0(n208), .B1(n210), .Y(n214) );
  AOI211XL U236 ( .A0(n219), .A1(n210), .B0(st_0), .C0(n217), .Y(n211) );
  NOR4BXL U237 ( .AN(n214), .B(n213), .C(n212), .D(n211), .Y(n215) );
  OAI21XL U238 ( .A0(st_4), .A1(n216), .B0(n215), .Y(csync) );
endmodule

