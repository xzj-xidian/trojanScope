/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 07:28:11 2024
/////////////////////////////////////////////////////////////


module s820_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G3, G4, G5, G6, 
        G7, G8, G9, G10, G11, G12, G13, G14, G15, G16, G18, G290, G327, G47, 
        G55, G288, G296, G310, G312, G325, G300, G43, G53, G298, G315, G322, 
        G49, G45, G292, G302 );
  input blif_clk_net, blif_reset_net, G0, G1, G2, G3, G4, G5, G6, G7, G8, G9,
         G10, G11, G12, G13, G14, G15, G16, G18;
  output G290, G327, G47, G55, G288, G296, G310, G312, G325, G300, G43, G53,
         G298, G315, G322, G49, G45, G292, G302;
  wire   G325, G38, G39, G40, G41, G42, n120, n121, n122, n123, n124, n125,
         n126, n127, n128, n129, n130, n131, n132, n133, n134, n135, n136,
         n137, n138, n139, n140, n141, n142, n143, n144, n145, n146, n147,
         n148, n149, n150, n151, n152, n153, n154, n155, n156, n157, n158,
         n159, n160, n161, n162, n163, n164, n165, n166, n167, n168, n169,
         n170, n171, n172, n173, n174, n175, n176, n177, n178, n179, n180,
         n181, n182, n183, n184, n185, n186, n187, n188, n189, n190, n191,
         n192, n193, n194, n195, n196, n197, n198, n199, n200, n201, n202,
         n203, n204, n205, n206, n207, n208, n209, n210, n211, n212, n213,
         n214, n215, n216, n217, n218, n219, n220, n221, n222, n223, n224,
         n225, n226, n227, n228, n229, n230, n231, n232, n233, n234, n235,
         n236, n237, n238;
  assign G310 = G325;

  DFFSX1 G39_reg ( .D(n125), .CK(blif_clk_net), .SN(n120), .Q(n238), .QN(G39)
         );
  DFFSX1 G38_reg ( .D(n124), .CK(blif_clk_net), .SN(n120), .Q(n237), .QN(G38)
         );
  DFFSX1 G41_reg ( .D(n122), .CK(blif_clk_net), .SN(n120), .Q(n236), .QN(G41)
         );
  DFFSX1 G42_reg ( .D(n123), .CK(blif_clk_net), .SN(n120), .Q(n235), .QN(G42)
         );
  DFFSX1 G40_reg ( .D(n121), .CK(blif_clk_net), .SN(n120), .Q(n234), .QN(G40)
         );
  NOR3XL U146 ( .A(G38), .B(G39), .C(n234), .Y(n172) );
  AND4XL U147 ( .A(G6), .B(G9), .C(G7), .D(G8), .Y(n167) );
  NOR2XL U148 ( .A(n238), .B(n234), .Y(n149) );
  AOI31XL U149 ( .A0(G38), .A1(G15), .A2(n167), .B0(n208), .Y(n213) );
  NOR2XL U150 ( .A(n142), .B(n172), .Y(n143) );
  AOI211XL U151 ( .A0(G38), .A1(n234), .B0(G39), .C0(n225), .Y(n142) );
  NAND4XL U152 ( .A(G38), .B(G39), .C(n235), .D(n236), .Y(n157) );
  NAND2XL U153 ( .A(n235), .B(n237), .Y(n151) );
  NAND2XL U154 ( .A(n238), .B(n234), .Y(n150) );
  INVXL U155 ( .A(G16), .Y(n208) );
  INVXL U156 ( .A(n149), .Y(n147) );
  NAND2XL U157 ( .A(n161), .B(n235), .Y(n141) );
  NAND2XL U158 ( .A(G39), .B(n234), .Y(n174) );
  INVXL U159 ( .A(n207), .Y(n225) );
  NAND2XL U160 ( .A(G53), .B(G15), .Y(n230) );
  NAND2XL U161 ( .A(G42), .B(n237), .Y(n190) );
  NOR2XL U162 ( .A(n235), .B(n236), .Y(n207) );
  NOR2XL U163 ( .A(G4), .B(n174), .Y(n203) );
  NOR2XL U164 ( .A(n234), .B(n236), .Y(n161) );
  NOR3BXL U165 ( .AN(n203), .B(n213), .C(n225), .Y(G292) );
  NAND3XL U166 ( .A(n143), .B(n174), .C(n157), .Y(G49) );
  NOR2BXL U167 ( .AN(G14), .B(n230), .Y(G298) );
  NOR3XL U168 ( .A(n151), .B(n150), .C(n236), .Y(G53) );
  NOR3XL U169 ( .A(G41), .B(n190), .C(n147), .Y(G325) );
  NOR3XL U170 ( .A(G38), .B(n238), .C(n141), .Y(G296) );
  INVXL U171 ( .A(blif_reset_net), .Y(n120) );
  NOR2XL U172 ( .A(G41), .B(n150), .Y(n209) );
  NOR2BXL U173 ( .AN(n209), .B(n151), .Y(n152) );
  INVXL U174 ( .A(n152), .Y(n165) );
  NOR2XL U175 ( .A(G1), .B(n165), .Y(n145) );
  AND3XL U176 ( .A(G3), .B(n145), .C(n208), .Y(G300) );
  NOR2XL U177 ( .A(G10), .B(G11), .Y(n158) );
  INVXL U178 ( .A(n158), .Y(n222) );
  AOI22XL U179 ( .A0(G10), .A1(G11), .B0(G12), .B1(n222), .Y(n126) );
  INVXL U180 ( .A(n126), .Y(n127) );
  NAND2XL U181 ( .A(G15), .B(n237), .Y(n224) );
  NOR2XL U182 ( .A(n224), .B(n141), .Y(n128) );
  NOR3XL U183 ( .A(G39), .B(G4), .C(n208), .Y(n228) );
  AND3XL U184 ( .A(n127), .B(n128), .C(n228), .Y(G45) );
  INVXL U185 ( .A(G18), .Y(n231) );
  AOI2BB2XL U186 ( .B0(G42), .B1(n149), .A0N(G39), .A1N(n161), .Y(n131) );
  OAI21XL U187 ( .A0(G11), .A1(G12), .B0(n128), .Y(n129) );
  NOR3XL U188 ( .A(G39), .B(n158), .C(n129), .Y(n130) );
  AOI31XL U189 ( .A0(G38), .A1(n131), .A2(n141), .B0(n130), .Y(n139) );
  INVXL U190 ( .A(G4), .Y(n199) );
  NAND2XL U191 ( .A(G16), .B(n199), .Y(n138) );
  NOR2XL U192 ( .A(G42), .B(n237), .Y(n132) );
  OAI21XL U193 ( .A0(G38), .A1(G1), .B0(n235), .Y(n178) );
  AOI22XL U194 ( .A0(n132), .A1(G0), .B0(n208), .B1(n178), .Y(n136) );
  NOR2XL U195 ( .A(G0), .B(n237), .Y(n133) );
  AOI21XL U196 ( .A0(G1), .A1(n236), .B0(n133), .Y(n134) );
  AOI211XL U197 ( .A0(n225), .A1(n190), .B0(n134), .C0(n147), .Y(n135) );
  AOI31XL U198 ( .A0(n209), .A1(n136), .A2(n190), .B0(n135), .Y(n137) );
  OAI21XL U199 ( .A0(n139), .A1(n138), .B0(n137), .Y(n140) );
  NAND2XL U200 ( .A(n231), .B(n140), .Y(n124) );
  OAI21XL U201 ( .A0(n207), .A1(n174), .B0(n143), .Y(n144) );
  AOI22XL U202 ( .A0(G16), .A1(n145), .B0(n144), .B1(n208), .Y(n146) );
  NAND2XL U203 ( .A(G4), .B(G49), .Y(n186) );
  NAND2XL U204 ( .A(n146), .B(n186), .Y(G302) );
  NAND2XL U205 ( .A(G42), .B(G15), .Y(n197) );
  NOR3XL U206 ( .A(G41), .B(n174), .C(n197), .Y(G327) );
  NOR2XL U207 ( .A(n151), .B(n147), .Y(n154) );
  NAND2XL U208 ( .A(n154), .B(n236), .Y(n148) );
  NOR2XL U209 ( .A(G5), .B(n148), .Y(G47) );
  INVXL U210 ( .A(G5), .Y(n198) );
  NOR2XL U211 ( .A(n198), .B(n148), .Y(G55) );
  INVXL U212 ( .A(n148), .Y(G288) );
  NAND2XL U213 ( .A(n207), .B(n149), .Y(n166) );
  NOR3XL U214 ( .A(G38), .B(n208), .C(n166), .Y(G312) );
  NAND2XL U215 ( .A(n235), .B(G15), .Y(n173) );
  NOR3XL U216 ( .A(G41), .B(n174), .C(n173), .Y(G290) );
  INVXL U217 ( .A(n230), .Y(G43) );
  OAI21XL U218 ( .A0(G325), .A1(n152), .B0(G1), .Y(n153) );
  INVXL U219 ( .A(n153), .Y(G322) );
  NAND2XL U220 ( .A(G40), .B(n199), .Y(n204) );
  NOR3XL U221 ( .A(G0), .B(n237), .C(n166), .Y(n205) );
  AOI211XL U222 ( .A0(n154), .A1(n198), .B0(G296), .C0(n205), .Y(n187) );
  INVXL U223 ( .A(G2), .Y(n183) );
  NOR3XL U224 ( .A(G16), .B(n183), .C(n165), .Y(n155) );
  NOR2XL U225 ( .A(G1), .B(G3), .Y(n210) );
  OAI21XL U226 ( .A0(G325), .A1(n155), .B0(n210), .Y(n156) );
  OAI211XL U227 ( .A0(n157), .A1(n204), .B0(n187), .C0(n156), .Y(n233) );
  AOI211XL U228 ( .A0(G11), .A1(G10), .B0(n158), .C0(G12), .Y(n159) );
  OAI21XL U229 ( .A0(G38), .A1(n159), .B0(n235), .Y(n160) );
  NAND4XL U230 ( .A(n161), .B(G15), .C(n228), .D(n160), .Y(n163) );
  OAI21XL U231 ( .A0(G16), .A1(n207), .B0(n203), .Y(n162) );
  NAND2XL U232 ( .A(n163), .B(n162), .Y(n164) );
  OAI21XL U233 ( .A0(n233), .A1(n164), .B0(n231), .Y(n125) );
  OAI21XL U234 ( .A0(G38), .A1(n166), .B0(n165), .Y(G315) );
  INVXL U235 ( .A(G15), .Y(n189) );
  OAI21XL U236 ( .A0(G40), .A1(n167), .B0(G38), .Y(n170) );
  NOR2XL U237 ( .A(G39), .B(n234), .Y(n169) );
  INVXL U238 ( .A(n197), .Y(n175) );
  AOI22XL U239 ( .A0(G13), .A1(n175), .B0(n235), .B1(n224), .Y(n168) );
  AOI22XL U240 ( .A0(G39), .A1(n170), .B0(n169), .B1(n168), .Y(n171) );
  AOI211XL U241 ( .A0(n234), .A1(n189), .B0(n171), .C0(n236), .Y(n182) );
  NAND4BXL U242 ( .AN(n173), .B(n172), .C(G6), .D(G9), .Y(n180) );
  AOI211XL U243 ( .A0(n235), .A1(n189), .B0(n175), .C0(n174), .Y(n177) );
  NOR3XL U244 ( .A(G39), .B(G15), .C(n190), .Y(n176) );
  AOI211XL U245 ( .A0(n209), .A1(n178), .B0(n177), .C0(n176), .Y(n179) );
  OAI31XL U246 ( .A0(G7), .A1(G8), .A2(n180), .B0(n179), .Y(n181) );
  OAI21XL U247 ( .A0(n182), .A1(n181), .B0(G16), .Y(n185) );
  NAND3XL U248 ( .A(G325), .B(n210), .C(n183), .Y(n184) );
  NAND4XL U249 ( .A(n187), .B(n186), .C(n185), .D(n184), .Y(n188) );
  OAI21XL U250 ( .A0(G298), .A1(n188), .B0(n231), .Y(n123) );
  NOR2XL U251 ( .A(G42), .B(G40), .Y(n196) );
  OAI21XL U252 ( .A0(G14), .A1(n189), .B0(G41), .Y(n195) );
  NAND2XL U253 ( .A(G40), .B(G15), .Y(n221) );
  NOR3XL U254 ( .A(G41), .B(n190), .C(n221), .Y(n193) );
  AOI2BB1XL U255 ( .A0N(n208), .A1N(n196), .B0(G38), .Y(n192) );
  OAI21XL U256 ( .A0(G40), .A1(n207), .B0(G4), .Y(n191) );
  OAI21XL U257 ( .A0(n193), .A1(n192), .B0(n191), .Y(n194) );
  AOI211XL U258 ( .A0(n196), .A1(n195), .B0(G39), .C0(n194), .Y(n220) );
  AOI31XL U259 ( .A0(G16), .A1(n236), .A2(n197), .B0(n207), .Y(n202) );
  AOI222XL U260 ( .A0(G42), .A1(n236), .B0(G42), .B1(G16), .C0(n236), .C1(n198), .Y(n201) );
  NAND2XL U261 ( .A(G41), .B(n199), .Y(n214) );
  AOI211XL U262 ( .A0(n238), .A1(n214), .B0(G38), .C0(n234), .Y(n200) );
  AOI22XL U263 ( .A0(n203), .A1(n202), .B0(n201), .B1(n200), .Y(n218) );
  AOI31XL U264 ( .A0(G15), .A1(G16), .A2(G13), .B0(n204), .Y(n206) );
  AOI31XL U265 ( .A0(n207), .A1(n206), .A2(n238), .B0(n205), .Y(n217) );
  AOI31XL U266 ( .A0(n209), .A1(n237), .A2(n208), .B0(G325), .Y(n211) );
  NAND3BXL U267 ( .AN(n211), .B(n210), .C(G2), .Y(n216) );
  OAI21XL U268 ( .A0(G38), .A1(G15), .B0(n238), .Y(n212) );
  NAND4BXL U269 ( .AN(n214), .B(n213), .C(n234), .D(n212), .Y(n215) );
  NAND4XL U270 ( .A(n218), .B(n217), .C(n216), .D(n215), .Y(n219) );
  OAI21XL U271 ( .A0(n220), .A1(n219), .B0(n231), .Y(n122) );
  AOI211XL U272 ( .A0(n235), .A1(n222), .B0(n236), .C0(n221), .Y(n223) );
  AOI21XL U273 ( .A0(G38), .A1(n225), .B0(n223), .Y(n227) );
  OAI21XL U274 ( .A0(n225), .A1(n224), .B0(n234), .Y(n226) );
  AOI31XL U275 ( .A0(n228), .A1(n227), .A2(n226), .B0(G292), .Y(n229) );
  OAI21XL U276 ( .A0(G14), .A1(n230), .B0(n229), .Y(n232) );
  OAI21XL U277 ( .A0(n233), .A1(n232), .B0(n231), .Y(n121) );
endmodule

