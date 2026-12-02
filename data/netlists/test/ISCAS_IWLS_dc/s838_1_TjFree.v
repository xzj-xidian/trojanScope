/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 07:40:56 2024
/////////////////////////////////////////////////////////////


module s838_1_bench ( blif_clk_net, blif_reset_net, P_0, C_32, C_31, C_30, 
        C_29, C_28, C_27, C_26, C_25, C_24, C_23, C_22, C_21, C_20, C_19, C_18, 
        C_17, C_16, C_15, C_14, C_13, C_12, C_11, C_10, C_9, C_8, C_7, C_6, 
        C_5, C_4, C_3, C_2, C_1, C_0, Z );
  input blif_clk_net, blif_reset_net, P_0, C_32, C_31, C_30, C_29, C_28, C_27,
         C_26, C_25, C_24, C_23, C_22, C_21, C_20, C_19, C_18, C_17, C_16,
         C_15, C_14, C_13, C_12, C_11, C_10, C_9, C_8, C_7, C_6, C_5, C_4, C_3,
         C_2, C_1, C_0;
  output Z;
  wire   X_4, X_3, X_2, X_1, X_8, X_7, X_6, X_5, X_12, X_11, X_10, X_9, X_16,
         X_15, X_14, X_13, X_20, X_19, X_18, X_17, X_24, X_23, X_22, X_21,
         X_28, X_27, X_26, X_25, X_32, X_31, X_30, X_29, n117, n118, n119,
         n120, n121, n122, n123, n124, n125, n126, n127, n128, n129, n130,
         n131, n132, n133, n134, n135, n136, n137, n138, n139, n140, n141,
         n142, n143, n144, n145, n146, n147, n148, n149, n150, n151, n152,
         n153, n154, n155, n156, n157, n158, n159, n160, n161, n162, n163,
         n164, n165, n166, n167, n168, n169, n170, n171, n172, n173, n174,
         n175, n176, n177, n178, n179, n180, n181, n182, n183, n184, n185,
         n186, n187, n188, n189, n190, n191, n192, n193, n194, n195, n196,
         n197, n198, n199, n200, n201, n202, n203, n204, n205, n206, n207,
         n208, n209, n210, n211, n212, n213, n214, n215, n216, n217, n218,
         n219, n220, n221, n222, n223, n224, n225, n226, n227, n228, n229,
         n230, n231, n232, n233, n234, n235, n236, n237, n238, n239, n240,
         n241, n242, n243, n244, n245, n246, n247, n248, n249, n250, n251,
         n252, n253, n254, n255, n256, n257, n258, n259, n260, n261;

  DFFSX1 X_22_reg ( .D(n133), .CK(blif_clk_net), .SN(n261), .Q(n260), .QN(X_22) );
  DFFSX1 X_28_reg ( .D(n125), .CK(blif_clk_net), .SN(n261), .Q(n259), .QN(X_28) );
  DFFSX1 X_31_reg ( .D(n141), .CK(blif_clk_net), .SN(n261), .Q(n258), .QN(X_31) );
  DFFSX1 X_18_reg ( .D(n131), .CK(blif_clk_net), .SN(n261), .Q(n257), .QN(X_18) );
  DFFSX1 X_29_reg ( .D(n147), .CK(blif_clk_net), .SN(n261), .Q(n256), .QN(X_29) );
  DFFSX1 X_2_reg ( .D(n118), .CK(blif_clk_net), .SN(n261), .Q(n255), .QN(X_2)
         );
  DFFSX1 X_24_reg ( .D(n127), .CK(blif_clk_net), .SN(n261), .Q(n254), .QN(X_24) );
  DFFSX1 X_26_reg ( .D(n138), .CK(blif_clk_net), .SN(n261), .Q(n253), .QN(X_26) );
  DFFSX1 X_21_reg ( .D(n122), .CK(blif_clk_net), .SN(n261), .Q(n252), .QN(X_21) );
  DFFSX1 X_13_reg ( .D(n124), .CK(blif_clk_net), .SN(n261), .Q(n251), .QN(X_13) );
  DFFSX1 X_7_reg ( .D(n132), .CK(blif_clk_net), .SN(n261), .Q(n250), .QN(X_7)
         );
  DFFSX1 X_15_reg ( .D(n135), .CK(blif_clk_net), .SN(n261), .Q(n249), .QN(X_15) );
  DFFSX1 X_11_reg ( .D(n139), .CK(blif_clk_net), .SN(n261), .Q(n248), .QN(X_11) );
  DFFSX1 X_19_reg ( .D(n142), .CK(blif_clk_net), .SN(n261), .Q(n247), .QN(X_19) );
  DFFSX1 X_3_reg ( .D(n126), .CK(blif_clk_net), .SN(n261), .Q(n246), .QN(X_3)
         );
  DFFSX1 X_5_reg ( .D(n128), .CK(blif_clk_net), .SN(n261), .Q(n245), .QN(X_5)
         );
  DFFSX1 X_9_reg ( .D(n146), .CK(blif_clk_net), .SN(n261), .Q(n244), .QN(X_9)
         );
  DFFSX1 X_14_reg ( .D(n148), .CK(blif_clk_net), .SN(n261), .Q(n243), .QN(X_14) );
  DFFSX1 X_1_reg ( .D(n144), .CK(blif_clk_net), .SN(n261), .QN(X_1) );
  DFFSX1 X_4_reg ( .D(n123), .CK(blif_clk_net), .SN(n261), .QN(X_4) );
  DFFSX1 X_6_reg ( .D(n137), .CK(blif_clk_net), .SN(n261), .QN(X_6) );
  DFFSX1 X_8_reg ( .D(n134), .CK(blif_clk_net), .SN(n261), .QN(X_8) );
  DFFSX1 X_10_reg ( .D(n120), .CK(blif_clk_net), .SN(n261), .QN(X_10) );
  DFFSX1 X_12_reg ( .D(n136), .CK(blif_clk_net), .SN(n261), .QN(X_12) );
  DFFSX1 X_16_reg ( .D(n130), .CK(blif_clk_net), .SN(n261), .QN(X_16) );
  DFFSX1 X_17_reg ( .D(n145), .CK(blif_clk_net), .SN(n261), .QN(X_17) );
  DFFSX1 X_20_reg ( .D(n121), .CK(blif_clk_net), .SN(n261), .QN(X_20) );
  DFFSX1 X_23_reg ( .D(n143), .CK(blif_clk_net), .SN(n261), .QN(X_23) );
  DFFSX1 X_25_reg ( .D(n119), .CK(blif_clk_net), .SN(n261), .QN(X_25) );
  DFFSX1 X_27_reg ( .D(n129), .CK(blif_clk_net), .SN(n261), .QN(X_27) );
  DFFSX1 X_30_reg ( .D(n140), .CK(blif_clk_net), .SN(n261), .QN(X_30) );
  DFFSX1 X_32_reg ( .D(n117), .CK(blif_clk_net), .SN(n261), .QN(X_32) );
  INVX1 U152 ( .A(blif_reset_net), .Y(n261) );
  NAND2XL U153 ( .A(P_0), .B(X_1), .Y(n210) );
  INVXL U154 ( .A(n210), .Y(n242) );
  NAND2XL U155 ( .A(n242), .B(X_2), .Y(n241) );
  NOR2XL U156 ( .A(n241), .B(n246), .Y(n234) );
  NAND2XL U157 ( .A(n234), .B(X_4), .Y(n233) );
  NOR2XL U158 ( .A(n233), .B(n245), .Y(n218) );
  AOI21XL U159 ( .A0(n233), .A1(n245), .B0(n218), .Y(n149) );
  INVXL U160 ( .A(n149), .Y(n128) );
  NAND2XL U161 ( .A(n218), .B(X_6), .Y(n217) );
  NOR2XL U162 ( .A(n217), .B(n250), .Y(n222) );
  NAND2XL U163 ( .A(n222), .B(X_8), .Y(n221) );
  NOR2XL U164 ( .A(n221), .B(n244), .Y(n238) );
  NAND2XL U165 ( .A(n238), .B(X_10), .Y(n237) );
  NOR2XL U166 ( .A(n237), .B(n248), .Y(n220) );
  NAND2XL U167 ( .A(n220), .B(X_12), .Y(n219) );
  NOR2XL U168 ( .A(n219), .B(n251), .Y(n207) );
  NAND2XL U169 ( .A(n207), .B(X_14), .Y(n206) );
  NOR2XL U170 ( .A(n206), .B(n249), .Y(n228) );
  NAND2XL U171 ( .A(n228), .B(X_16), .Y(n227) );
  INVXL U172 ( .A(n227), .Y(n209) );
  NAND2XL U173 ( .A(n209), .B(X_17), .Y(n208) );
  INVXL U174 ( .A(n208), .Y(n226) );
  NAND2XL U175 ( .A(n226), .B(X_18), .Y(n225) );
  NOR2XL U176 ( .A(n225), .B(n247), .Y(n236) );
  AOI21XL U177 ( .A0(n225), .A1(n247), .B0(n236), .Y(n150) );
  INVXL U178 ( .A(n150), .Y(n142) );
  AOI21XL U179 ( .A0(n206), .A1(n249), .B0(n228), .Y(n151) );
  INVXL U180 ( .A(n151), .Y(n135) );
  AOI21XL U181 ( .A0(n219), .A1(n251), .B0(n207), .Y(n152) );
  INVXL U182 ( .A(n152), .Y(n124) );
  NAND2XL U183 ( .A(n236), .B(X_20), .Y(n235) );
  NOR2XL U184 ( .A(n235), .B(n252), .Y(n224) );
  AOI21XL U185 ( .A0(n235), .A1(n252), .B0(n224), .Y(n153) );
  INVXL U186 ( .A(n153), .Y(n122) );
  NAND2XL U187 ( .A(n224), .B(X_22), .Y(n223) );
  INVXL U188 ( .A(n223), .Y(n212) );
  NAND2XL U189 ( .A(n212), .B(X_23), .Y(n211) );
  NOR2XL U190 ( .A(n211), .B(n254), .Y(n240) );
  NAND2XL U191 ( .A(n240), .B(X_25), .Y(n239) );
  NOR2XL U192 ( .A(n239), .B(n253), .Y(n230) );
  AOI21XL U193 ( .A0(n239), .A1(n253), .B0(n230), .Y(n154) );
  INVXL U194 ( .A(n154), .Y(n138) );
  AOI21XL U195 ( .A0(n221), .A1(n244), .B0(n238), .Y(n155) );
  INVXL U196 ( .A(n155), .Y(n146) );
  AOI21XL U197 ( .A0(n211), .A1(n254), .B0(n240), .Y(n156) );
  INVXL U198 ( .A(n156), .Y(n127) );
  AOI21XL U199 ( .A0(n241), .A1(n246), .B0(n234), .Y(n157) );
  INVXL U200 ( .A(n157), .Y(n126) );
  NAND2XL U201 ( .A(n230), .B(X_27), .Y(n229) );
  INVXL U202 ( .A(n229), .Y(n232) );
  NAND2XL U203 ( .A(n232), .B(X_28), .Y(n231) );
  NOR2XL U204 ( .A(n231), .B(n256), .Y(n216) );
  AOI21XL U205 ( .A0(n231), .A1(n256), .B0(n216), .Y(n158) );
  INVXL U206 ( .A(n158), .Y(n147) );
  NAND2XL U207 ( .A(n216), .B(X_30), .Y(n215) );
  INVXL U208 ( .A(n215), .Y(n214) );
  NAND2XL U209 ( .A(n214), .B(X_31), .Y(n213) );
  XOR2XL U210 ( .A(X_32), .B(n213), .Y(n117) );
  AOI21XL U211 ( .A0(n237), .A1(n248), .B0(n220), .Y(n159) );
  INVXL U212 ( .A(n159), .Y(n139) );
  AOI21XL U213 ( .A0(n217), .A1(n250), .B0(n222), .Y(n160) );
  INVXL U214 ( .A(n160), .Y(n132) );
  AOI32XL U215 ( .A0(X_4), .A1(n246), .A2(C_4), .B0(C_3), .B1(X_3), .Y(n162)
         );
  NOR2XL U216 ( .A(C_2), .B(n255), .Y(n161) );
  AOI211XL U217 ( .A0(n255), .A1(n162), .B0(X_1), .C0(n161), .Y(n163) );
  AOI211XL U218 ( .A0(C_1), .A1(X_1), .B0(n163), .C0(C_0), .Y(n205) );
  AOI32XL U219 ( .A0(X_12), .A1(n248), .A2(C_12), .B0(X_11), .B1(C_11), .Y(
        n165) );
  NAND2XL U220 ( .A(X_10), .B(C_10), .Y(n164) );
  OAI21XL U221 ( .A0(n165), .A1(X_10), .B0(n164), .Y(n166) );
  AOI22XL U222 ( .A0(X_9), .A1(C_9), .B0(n166), .B1(n244), .Y(n197) );
  AOI32XL U223 ( .A0(X_32), .A1(n258), .A2(C_32), .B0(X_31), .B1(C_31), .Y(
        n167) );
  NOR2XL U224 ( .A(n167), .B(X_30), .Y(n168) );
  AOI211XL U225 ( .A0(X_30), .A1(C_30), .B0(X_29), .C0(n168), .Y(n169) );
  AOI2BB1XL U226 ( .A0N(C_29), .A1N(n256), .B0(n169), .Y(n170) );
  AOI22XL U227 ( .A0(X_28), .A1(C_28), .B0(n170), .B1(n259), .Y(n172) );
  NAND2XL U228 ( .A(X_27), .B(C_27), .Y(n171) );
  OAI21XL U229 ( .A0(n172), .A1(X_27), .B0(n171), .Y(n173) );
  AOI22XL U230 ( .A0(X_26), .A1(C_26), .B0(n173), .B1(n253), .Y(n175) );
  NAND2XL U231 ( .A(X_25), .B(C_25), .Y(n174) );
  OAI21XL U232 ( .A0(n175), .A1(X_25), .B0(n174), .Y(n176) );
  AOI22XL U233 ( .A0(X_24), .A1(C_24), .B0(n176), .B1(n254), .Y(n178) );
  NAND2XL U234 ( .A(X_23), .B(C_23), .Y(n177) );
  OAI21XL U235 ( .A0(n178), .A1(X_23), .B0(n177), .Y(n179) );
  AOI22XL U236 ( .A0(X_22), .A1(C_22), .B0(n179), .B1(n260), .Y(n180) );
  AOI211XL U237 ( .A0(n252), .A1(n180), .B0(X_19), .C0(X_20), .Y(n183) );
  INVXL U238 ( .A(C_21), .Y(n181) );
  AOI211XL U239 ( .A0(X_21), .A1(n181), .B0(X_17), .C0(X_18), .Y(n182) );
  AOI22XL U240 ( .A0(X_17), .A1(C_17), .B0(n183), .B1(n182), .Y(n187) );
  AOI32XL U241 ( .A0(X_20), .A1(n247), .A2(C_20), .B0(C_19), .B1(X_19), .Y(
        n184) );
  AOI21XL U242 ( .A0(n257), .A1(n184), .B0(X_17), .Y(n185) );
  OAI21XL U243 ( .A0(C_18), .A1(n257), .B0(n185), .Y(n186) );
  AOI211XL U244 ( .A0(n187), .A1(n186), .B0(X_15), .C0(X_16), .Y(n188) );
  AOI32XL U245 ( .A0(n188), .A1(n251), .A2(n243), .B0(C_13), .B1(X_13), .Y(
        n192) );
  AOI32XL U246 ( .A0(X_16), .A1(n249), .A2(C_16), .B0(C_15), .B1(X_15), .Y(
        n189) );
  AOI21XL U247 ( .A0(n243), .A1(n189), .B0(X_13), .Y(n190) );
  OAI21XL U248 ( .A0(C_14), .A1(n243), .B0(n190), .Y(n191) );
  AOI211XL U249 ( .A0(n192), .A1(n191), .B0(X_11), .C0(X_12), .Y(n193) );
  NAND3BXL U250 ( .AN(X_10), .B(n193), .C(n244), .Y(n196) );
  NOR4BXL U251 ( .AN(n255), .B(X_3), .C(X_1), .D(X_4), .Y(n200) );
  OR3XL U252 ( .A(X_5), .B(X_6), .C(X_8), .Y(n194) );
  NOR3BXL U253 ( .AN(n200), .B(X_7), .C(n194), .Y(n195) );
  OAI2BB1XL U254 ( .A0N(n197), .A1N(n196), .B0(n195), .Y(n204) );
  AOI32XL U255 ( .A0(X_8), .A1(n250), .A2(C_8), .B0(X_7), .B1(C_7), .Y(n199)
         );
  NAND2XL U256 ( .A(X_6), .B(C_6), .Y(n198) );
  OAI21XL U257 ( .A0(n199), .A1(X_6), .B0(n198), .Y(n201) );
  OAI221XL U258 ( .A0(X_5), .A1(n201), .B0(n245), .B1(C_5), .C0(n200), .Y(n203) );
  INVXL U259 ( .A(P_0), .Y(n202) );
  AOI31XL U260 ( .A0(n205), .A1(n204), .A2(n203), .B0(n202), .Y(Z) );
  OAI21XL U261 ( .A0(n207), .A1(X_14), .B0(n206), .Y(n148) );
  OAI21XL U262 ( .A0(n209), .A1(X_17), .B0(n208), .Y(n145) );
  OAI21XL U263 ( .A0(P_0), .A1(X_1), .B0(n210), .Y(n144) );
  OAI21XL U264 ( .A0(n212), .A1(X_23), .B0(n211), .Y(n143) );
  OAI21XL U265 ( .A0(n214), .A1(X_31), .B0(n213), .Y(n141) );
  OAI21XL U266 ( .A0(n216), .A1(X_30), .B0(n215), .Y(n140) );
  OAI21XL U267 ( .A0(n218), .A1(X_6), .B0(n217), .Y(n137) );
  OAI21XL U268 ( .A0(n220), .A1(X_12), .B0(n219), .Y(n136) );
  OAI21XL U269 ( .A0(n222), .A1(X_8), .B0(n221), .Y(n134) );
  OAI21XL U270 ( .A0(n224), .A1(X_22), .B0(n223), .Y(n133) );
  OAI21XL U271 ( .A0(n226), .A1(X_18), .B0(n225), .Y(n131) );
  OAI21XL U272 ( .A0(n228), .A1(X_16), .B0(n227), .Y(n130) );
  OAI21XL U273 ( .A0(n230), .A1(X_27), .B0(n229), .Y(n129) );
  OAI21XL U274 ( .A0(n232), .A1(X_28), .B0(n231), .Y(n125) );
  OAI21XL U275 ( .A0(n234), .A1(X_4), .B0(n233), .Y(n123) );
  OAI21XL U276 ( .A0(n236), .A1(X_20), .B0(n235), .Y(n121) );
  OAI21XL U277 ( .A0(n238), .A1(X_10), .B0(n237), .Y(n120) );
  OAI21XL U278 ( .A0(n240), .A1(X_25), .B0(n239), .Y(n119) );
  OAI21XL U279 ( .A0(n242), .A1(X_2), .B0(n241), .Y(n118) );
endmodule

