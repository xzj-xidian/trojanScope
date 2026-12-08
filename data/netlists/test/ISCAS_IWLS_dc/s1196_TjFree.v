/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 07:53:19 2024
/////////////////////////////////////////////////////////////


module s1196_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G3, G4, G5, G6, 
        G7, G8, G9, G10, G11, G12, G13, G546, G539, G550, G551, G552, G547, 
        G548, G549, G530, G45, G542, G532, G535, G537 );
  input blif_clk_net, blif_reset_net, G0, G1, G2, G3, G4, G5, G6, G7, G8, G9,
         G10, G11, G12, G13;
  output G546, G539, G550, G551, G552, G547, G548, G549, G530, G45, G542, G532,
         G535, G537;
  wire   G29, G30, G31, G32, G33, G34, G35, G36, G37, G38, G39, G40, G42, G43,
         G44, G46, n231, n232, n233, n234, n235, n236, n237, n238, n239, n240,
         n241, n242, n243, n244, n245, n246, n247, n248, n249, n251, n252,
         n253, n254, n255, n256, n257, n258, n259, n260, n261, n262, n263,
         n264, n265, n266, n267, n268, n269, n270, n271, n272, n273, n274,
         n275, n276, n277, n278, n279, n280, n281, n282, n283, n284, n285,
         n286, n287, n288, n289, n290, n291, n292, n293, n294, n295, n296,
         n297, n298, n299, n300, n301, n302, n303, n304, n305, n306, n307,
         n308, n309, n310, n311, n312, n313, n314, n315, n316, n317, n318,
         n319, n320, n321, n322, n323, n324, n325, n326, n327, n328, n329,
         n330, n331, n332, n333, n334, n335, n336, n337, n338, n339, n340,
         n341, n342, n343, n344, n345, n346, n347, n348, n349, n350, n351,
         n352, n353, n354, n355, n356, n357, n358, n359, n360, n361, n362,
         n363, n364, n365, n366, n367, n368, n369, n370, n371, n372, n373,
         n374, n375, n376, n377, n378, n379, n380, n381, n382, n383, n384,
         n385, n386, n387, n388, n389, n390, n391, n392, n393, n394, n395,
         n396, n397, n398, n399, n400, n401, n402, n403, n404, n405, n406,
         n407, n408, n409, n410, n411, n412, n413, n414, n415, n416, n417,
         n418, n419, n420, n421, n422, n423, n424, n425, n426, n427, n428,
         n429, n430, n431, n432, n433, n434, n435, n436, n437, n438, n439,
         n440, n441, n442, n443, n444, n445, n446, n447, n448, n449, n450,
         n451, n452, n453, n454, n455, n456, n457, n458, n459, n460, n461,
         n462, n463, n464, n465, n466, n467, n468, n469, n470, n471, n472,
         n473, n474, n475, n476, n477, n478, n479, n480, n481, n482, n483,
         n484, n485;

  DFFSX1 G41_reg ( .D(n246), .CK(blif_clk_net), .SN(n231), .Q(G546) );
  DFFSX1 G34_reg ( .D(n238), .CK(blif_clk_net), .SN(n231), .Q(n485), .QN(G34)
         );
  DFFSX1 G31_reg ( .D(n240), .CK(blif_clk_net), .SN(n231), .Q(n484), .QN(G31)
         );
  DFFSX1 G29_reg ( .D(n242), .CK(blif_clk_net), .SN(n231), .QN(G29) );
  DFFSX1 G30_reg ( .D(n241), .CK(blif_clk_net), .SN(n231), .QN(G30) );
  DFFSX1 G32_reg ( .D(n239), .CK(blif_clk_net), .SN(n231), .QN(G32) );
  DFFSX1 G35_reg ( .D(n237), .CK(blif_clk_net), .SN(n231), .QN(G35) );
  DFFSX1 G36_reg ( .D(n236), .CK(blif_clk_net), .SN(n231), .QN(G36) );
  DFFSX1 G37_reg ( .D(n235), .CK(blif_clk_net), .SN(n231), .QN(G37) );
  DFFSX1 G38_reg ( .D(n234), .CK(blif_clk_net), .SN(n231), .QN(G38) );
  DFFSX1 G39_reg ( .D(n248), .CK(blif_clk_net), .SN(n231), .QN(G39) );
  DFFSX1 G40_reg ( .D(n247), .CK(blif_clk_net), .SN(n231), .QN(G40) );
  DFFSX1 G42_reg ( .D(n249), .CK(blif_clk_net), .SN(n231), .QN(G42) );
  DFFSX1 G43_reg ( .D(n244), .CK(blif_clk_net), .SN(n231), .QN(G43) );
  DFFSX1 G44_reg ( .D(n245), .CK(blif_clk_net), .SN(n231), .QN(G44) );
  DFFSX1 G46_reg ( .D(n243), .CK(blif_clk_net), .SN(n231), .QN(G46) );
  DFFSX1 G33_reg ( .D(n233), .CK(blif_clk_net), .SN(n231), .QN(G33) );
  DFFSX1 G45_reg ( .D(n232), .CK(blif_clk_net), .SN(n231), .QN(G45) );
  INVXL U265 ( .A(blif_reset_net), .Y(n231) );
  INVXL U266 ( .A(G4), .Y(n358) );
  INVXL U267 ( .A(G10), .Y(n312) );
  INVXL U268 ( .A(G0), .Y(n475) );
  NAND4XL U269 ( .A(G7), .B(n358), .C(n312), .D(n475), .Y(n234) );
  INVXL U270 ( .A(G13), .Y(n440) );
  INVXL U271 ( .A(G11), .Y(n318) );
  NOR2XL U272 ( .A(n318), .B(G7), .Y(n304) );
  INVXL U273 ( .A(n304), .Y(n263) );
  INVXL U274 ( .A(G8), .Y(n334) );
  INVXL U275 ( .A(G9), .Y(n459) );
  NAND2XL U276 ( .A(n334), .B(n459), .Y(n456) );
  INVXL U277 ( .A(G3), .Y(n470) );
  AOI22XL U278 ( .A0(G3), .A1(G0), .B0(G5), .B1(n470), .Y(n258) );
  NOR2XL U279 ( .A(G10), .B(n459), .Y(n403) );
  INVXL U280 ( .A(n403), .Y(n408) );
  INVXL U281 ( .A(G6), .Y(n384) );
  NAND3XL U282 ( .A(G7), .B(G30), .C(n384), .Y(n253) );
  NAND4XL U283 ( .A(G8), .B(n484), .C(n408), .D(n253), .Y(n256) );
  OR2XL U284 ( .A(G30), .B(G6), .Y(n324) );
  AOI211XL U285 ( .A0(G8), .A1(G31), .B0(G10), .C0(G9), .Y(n254) );
  INVXL U286 ( .A(G7), .Y(n454) );
  NAND4XL U287 ( .A(G9), .B(G10), .C(n334), .D(n454), .Y(n268) );
  INVXL U288 ( .A(n268), .Y(n252) );
  NOR2XL U289 ( .A(G7), .B(n334), .Y(n284) );
  INVXL U290 ( .A(n284), .Y(n374) );
  NOR3XL U291 ( .A(G31), .B(n374), .C(n459), .Y(n251) );
  AOI211XL U292 ( .A0(n254), .A1(n253), .B0(n252), .C0(n251), .Y(n255) );
  AOI32XL U293 ( .A0(n256), .A1(G11), .A2(n324), .B0(n255), .B1(n318), .Y(n257) );
  AOI21XL U294 ( .A0(n358), .A1(n258), .B0(n257), .Y(n259) );
  OAI211XL U295 ( .A0(n263), .A1(n456), .B0(G46), .C0(n259), .Y(n325) );
  NAND3XL U296 ( .A(G12), .B(n440), .C(n325), .Y(n447) );
  NAND2XL U297 ( .A(G4), .B(G6), .Y(n388) );
  INVXL U298 ( .A(n388), .Y(n294) );
  NAND2XL U299 ( .A(G11), .B(G9), .Y(n370) );
  NAND2XL U300 ( .A(G10), .B(G7), .Y(n460) );
  NOR3XL U301 ( .A(n334), .B(n370), .C(n460), .Y(n451) );
  NAND2XL U302 ( .A(G3), .B(G5), .Y(n390) );
  NOR2XL U303 ( .A(n390), .B(n475), .Y(n473) );
  NAND2XL U304 ( .A(n358), .B(n475), .Y(n262) );
  NOR2XL U305 ( .A(G3), .B(G5), .Y(n260) );
  NOR2XL U306 ( .A(G9), .B(n384), .Y(n330) );
  NAND4XL U307 ( .A(G10), .B(n260), .C(n330), .D(n334), .Y(n261) );
  NOR3XL U308 ( .A(n263), .B(n262), .C(n261), .Y(n264) );
  AOI31XL U309 ( .A0(n294), .A1(n451), .A2(n473), .B0(n264), .Y(n267) );
  NOR3XL U310 ( .A(n390), .B(n334), .C(n234), .Y(n265) );
  NAND3XL U311 ( .A(G11), .B(G37), .C(n265), .Y(n266) );
  INVXL U312 ( .A(G1), .Y(n478) );
  INVXL U313 ( .A(G2), .Y(n377) );
  AOI211XL U314 ( .A0(n267), .A1(n266), .B0(n478), .C0(n377), .Y(n448) );
  NAND2BXL U315 ( .AN(n447), .B(n448), .Y(n328) );
  NOR2XL U316 ( .A(G13), .B(G12), .Y(n303) );
  NAND2XL U317 ( .A(n358), .B(G3), .Y(n278) );
  INVXL U318 ( .A(G5), .Y(n472) );
  NAND2XL U319 ( .A(n472), .B(G2), .Y(n395) );
  NOR4BXL U320 ( .AN(G35), .B(n318), .C(n278), .D(n395), .Y(n275) );
  NAND2XL U321 ( .A(G4), .B(G2), .Y(n392) );
  NOR3XL U322 ( .A(n390), .B(n384), .C(n392), .Y(n285) );
  NAND3XL U323 ( .A(G7), .B(n459), .C(n312), .Y(n407) );
  OAI21XL U324 ( .A0(n334), .A1(n407), .B0(n268), .Y(n336) );
  AOI21XL U325 ( .A0(n403), .A1(n284), .B0(n336), .Y(n270) );
  NOR2XL U326 ( .A(n470), .B(n388), .Y(n337) );
  NAND3XL U327 ( .A(G11), .B(n337), .C(n472), .Y(n404) );
  NOR2XL U328 ( .A(G3), .B(n388), .Y(n428) );
  AND4XL U329 ( .A(n336), .B(G11), .C(G5), .D(n428), .Y(n269) );
  AOI31XL U330 ( .A0(G36), .A1(n470), .A2(n384), .B0(n269), .Y(n483) );
  OAI21XL U331 ( .A0(n270), .A1(n404), .B0(n483), .Y(n271) );
  AOI22XL U332 ( .A0(n451), .A1(n285), .B0(n377), .B1(n271), .Y(n274) );
  NAND2XL U333 ( .A(n334), .B(n454), .Y(n272) );
  NOR3XL U334 ( .A(G11), .B(n408), .C(n272), .Y(n353) );
  NOR2XL U335 ( .A(n472), .B(n377), .Y(n389) );
  NAND3XL U336 ( .A(n337), .B(n353), .C(n389), .Y(n273) );
  NAND3BXL U337 ( .AN(n275), .B(n274), .C(n273), .Y(n441) );
  NOR2XL U338 ( .A(n334), .B(n370), .Y(n277) );
  AOI22XL U339 ( .A0(G7), .A1(n403), .B0(n284), .B1(G30), .Y(n276) );
  OAI21XL U340 ( .A0(n277), .A1(n460), .B0(n276), .Y(n300) );
  NAND2XL U341 ( .A(G32), .B(n300), .Y(n327) );
  NAND3XL U342 ( .A(n303), .B(n441), .C(n327), .Y(n482) );
  INVXL U343 ( .A(G12), .Y(n445) );
  NOR3XL U344 ( .A(G10), .B(G1), .C(n370), .Y(n283) );
  NOR2XL U345 ( .A(n278), .B(n478), .Y(n320) );
  AOI22XL U346 ( .A0(G6), .A1(n320), .B0(n337), .B1(n478), .Y(n281) );
  NOR3XL U347 ( .A(G6), .B(G1), .C(n278), .Y(n279) );
  INVXL U348 ( .A(n407), .Y(n402) );
  OAI211XL U349 ( .A0(G8), .A1(n279), .B0(G11), .C0(n402), .Y(n280) );
  NOR3XL U350 ( .A(G8), .B(n370), .C(n312), .Y(n458) );
  NAND2XL U351 ( .A(n458), .B(n454), .Y(n331) );
  AOI222XL U352 ( .A0(n281), .A1(n280), .B0(n281), .B1(G8), .C0(n280), .C1(
        n331), .Y(n282) );
  AOI31XL U353 ( .A0(n337), .A1(n284), .A2(n283), .B0(n282), .Y(n288) );
  INVXL U354 ( .A(n285), .Y(n287) );
  OAI21XL U355 ( .A0(n451), .A1(n353), .B0(G1), .Y(n286) );
  OAI22XL U356 ( .A0(n288), .A1(n395), .B0(n287), .B1(n286), .Y(n438) );
  NAND3XL U357 ( .A(G13), .B(n445), .C(n438), .Y(n406) );
  NAND2XL U358 ( .A(n482), .B(n406), .Y(n352) );
  INVXL U359 ( .A(n352), .Y(n351) );
  AND2XL U360 ( .A(n328), .B(n351), .Y(n232) );
  NOR3XL U361 ( .A(G13), .B(n445), .C(n325), .Y(n480) );
  NAND2XL U362 ( .A(G6), .B(n480), .Y(n464) );
  NAND2XL U363 ( .A(G8), .B(G34), .Y(n289) );
  AOI211XL U364 ( .A0(n464), .A1(n289), .B0(n408), .C0(n454), .Y(n461) );
  NAND2XL U365 ( .A(G8), .B(G10), .Y(n455) );
  INVXL U366 ( .A(n455), .Y(n364) );
  NAND2XL U367 ( .A(n364), .B(G34), .Y(n290) );
  INVXL U368 ( .A(n460), .Y(n329) );
  NAND2XL U369 ( .A(n329), .B(n480), .Y(n291) );
  AOI21XL U370 ( .A0(n290), .A1(n291), .B0(G9), .Y(n292) );
  OAI22XL U371 ( .A0(G6), .A1(n291), .B0(G7), .B1(n290), .Y(n369) );
  OR3XL U372 ( .A(n461), .B(n292), .C(n369), .Y(n246) );
  NAND2XL U373 ( .A(n389), .B(n358), .Y(n381) );
  NOR2XL U374 ( .A(G1), .B(n392), .Y(n425) );
  NAND2XL U375 ( .A(G3), .B(n425), .Y(n293) );
  NOR2XL U376 ( .A(G2), .B(n470), .Y(n427) );
  NOR2XL U377 ( .A(G5), .B(n358), .Y(n410) );
  INVXL U378 ( .A(n410), .Y(n430) );
  NAND2XL U379 ( .A(n427), .B(n430), .Y(n379) );
  OAI211XL U380 ( .A0(G1), .A1(n381), .B0(n293), .C0(n379), .Y(n242) );
  NAND2XL U381 ( .A(G6), .B(n427), .Y(n423) );
  OAI21XL U382 ( .A0(n294), .A1(n390), .B0(n423), .Y(n467) );
  AOI21XL U383 ( .A0(G2), .A1(G6), .B0(n410), .Y(n296) );
  NOR2XL U384 ( .A(G4), .B(G6), .Y(n450) );
  AOI22XL U385 ( .A0(G5), .A1(n450), .B0(n294), .B1(n390), .Y(n295) );
  OAI21XL U386 ( .A0(G3), .A1(n296), .B0(n295), .Y(n297) );
  OAI21XL U387 ( .A0(n467), .A1(n297), .B0(G1), .Y(n302) );
  OAI21XL U388 ( .A0(G1), .A1(n410), .B0(G6), .Y(n299) );
  NAND2XL U389 ( .A(G4), .B(G1), .Y(n421) );
  NAND3XL U390 ( .A(n472), .B(n384), .C(n421), .Y(n298) );
  NAND3XL U391 ( .A(G2), .B(n299), .C(n298), .Y(n471) );
  INVXL U392 ( .A(n300), .Y(n301) );
  AOI21XL U393 ( .A0(n302), .A1(n471), .B0(n301), .Y(n439) );
  NAND3XL U394 ( .A(G13), .B(n439), .C(n445), .Y(n429) );
  INVXL U395 ( .A(n429), .Y(n397) );
  INVXL U396 ( .A(n327), .Y(n442) );
  NAND2XL U397 ( .A(n303), .B(n442), .Y(n378) );
  INVXL U398 ( .A(n378), .Y(n434) );
  NOR2XL U399 ( .A(n397), .B(n434), .Y(n238) );
  NOR2XL U400 ( .A(G11), .B(G10), .Y(n371) );
  INVXL U401 ( .A(n371), .Y(n308) );
  NAND2XL U402 ( .A(n408), .B(n308), .Y(n241) );
  AOI21XL U403 ( .A0(G10), .A1(n370), .B0(n304), .Y(n240) );
  INVXL U404 ( .A(n337), .Y(n466) );
  NOR2XL U405 ( .A(G2), .B(n390), .Y(n356) );
  NAND2XL U406 ( .A(G2), .B(n410), .Y(n380) );
  INVXL U407 ( .A(n380), .Y(n357) );
  NOR2XL U408 ( .A(n356), .B(n357), .Y(n305) );
  OAI21XL U409 ( .A0(G4), .A1(n423), .B0(n305), .Y(n306) );
  AOI21XL U410 ( .A0(n389), .A1(n466), .B0(n306), .Y(n239) );
  NAND2XL U411 ( .A(G6), .B(n336), .Y(n350) );
  INVXL U412 ( .A(n350), .Y(n307) );
  AOI31XL U413 ( .A0(n402), .A1(n334), .A2(n384), .B0(n307), .Y(n237) );
  AOI21XL U414 ( .A0(G2), .A1(n390), .B0(n356), .Y(n248) );
  NOR3XL U415 ( .A(G5), .B(G8), .C(n308), .Y(n309) );
  AOI22XL U416 ( .A0(n309), .A1(n454), .B0(n451), .B1(n472), .Y(n236) );
  AOI21XL U417 ( .A0(G9), .A1(n384), .B0(n330), .Y(n235) );
  NOR2XL U418 ( .A(G11), .B(n459), .Y(n310) );
  OAI21XL U419 ( .A0(n384), .A1(n310), .B0(G7), .Y(n311) );
  OAI21XL U420 ( .A0(n384), .A1(n484), .B0(n311), .Y(n313) );
  NOR2XL U421 ( .A(n370), .B(n384), .Y(n317) );
  AOI22XL U422 ( .A0(n313), .A1(n324), .B0(n317), .B1(n312), .Y(n314) );
  NOR2XL U423 ( .A(n314), .B(n334), .Y(n247) );
  NOR2XL U424 ( .A(n454), .B(n456), .Y(n316) );
  NOR3XL U425 ( .A(G6), .B(n403), .C(n454), .Y(n315) );
  AOI211XL U426 ( .A0(n364), .A1(n330), .B0(n316), .C0(n315), .Y(n319) );
  OAI2BB2XL U427 ( .B0(n319), .B1(n318), .A0N(n317), .A1N(n460), .Y(n249) );
  AOI22XL U428 ( .A0(G4), .A1(n390), .B0(G5), .B1(n478), .Y(n474) );
  NOR2XL U429 ( .A(n377), .B(n475), .Y(n417) );
  INVXL U430 ( .A(n320), .Y(n343) );
  NOR2XL U431 ( .A(G7), .B(G6), .Y(n332) );
  AOI31XL U432 ( .A0(n474), .A1(n417), .A2(n343), .B0(n332), .Y(n323) );
  AOI221XL U433 ( .A0(G3), .A1(n430), .B0(n470), .B1(n410), .C0(G2), .Y(n321)
         );
  OAI21XL U434 ( .A0(n475), .A1(n321), .B0(n478), .Y(n322) );
  OAI211XL U435 ( .A0(G10), .A1(n324), .B0(n323), .C0(n322), .Y(n243) );
  OR4XL U436 ( .A(n325), .B(n478), .C(n475), .D(G4), .Y(n326) );
  OAI32XL U437 ( .A0(G12), .A1(n327), .A2(n380), .B0(n326), .B1(n445), .Y(n233) );
  NOR2XL U438 ( .A(n390), .B(n328), .Y(n414) );
  INVXL U439 ( .A(n414), .Y(n341) );
  AOI21XL U440 ( .A0(n330), .A1(G38), .B0(n329), .Y(n340) );
  NOR3XL U441 ( .A(n472), .B(n388), .C(n331), .Y(n449) );
  NAND4XL U442 ( .A(n371), .B(n332), .C(n472), .D(n334), .Y(n453) );
  NOR2XL U443 ( .A(G4), .B(n453), .Y(n333) );
  AOI211XL U444 ( .A0(n410), .A1(n451), .B0(n449), .C0(n333), .Y(n339) );
  NAND2XL U445 ( .A(G6), .B(n402), .Y(n342) );
  AOI211XL U446 ( .A0(n390), .A1(n342), .B0(n334), .C0(n377), .Y(n335) );
  AOI21XL U447 ( .A0(n337), .A1(n336), .B0(n335), .Y(n338) );
  OAI222XL U448 ( .A0(n341), .A1(n340), .B0(n482), .B1(n339), .C0(n338), .C1(
        n351), .Y(G537) );
  OAI21XL U449 ( .A0(n482), .A1(n466), .B0(n406), .Y(n349) );
  AOI211XL U450 ( .A0(G4), .A1(n342), .B0(G3), .C0(n482), .Y(n348) );
  INVXL U451 ( .A(n392), .Y(n418) );
  AOI211XL U452 ( .A0(G1), .A1(n377), .B0(n410), .C0(n418), .Y(n344) );
  OAI21XL U453 ( .A0(G3), .A1(n344), .B0(n343), .Y(n345) );
  AOI211XL U454 ( .A0(G4), .A1(n356), .B0(n425), .C0(n345), .Y(n346) );
  NAND2XL U455 ( .A(G0), .B(n480), .Y(n401) );
  OAI22XL U456 ( .A0(n346), .A1(n401), .B0(G43), .B1(n429), .Y(n347) );
  AOI211XL U457 ( .A0(n458), .A1(n349), .B0(n348), .C0(n347), .Y(n355) );
  NOR3XL U458 ( .A(G4), .B(n351), .C(n350), .Y(n413) );
  AOI31XL U459 ( .A0(n353), .A1(G6), .A2(n352), .B0(n413), .Y(n354) );
  NAND2XL U460 ( .A(n355), .B(n354), .Y(G532) );
  AOI211XL U461 ( .A0(n358), .A1(n470), .B0(n357), .C0(n356), .Y(n360) );
  OAI21XL U462 ( .A0(n428), .A1(n358), .B0(G5), .Y(n359) );
  AOI211XL U463 ( .A0(n360), .A1(n359), .B0(n429), .C0(n478), .Y(n363) );
  NOR3XL U464 ( .A(G13), .B(G33), .C(n470), .Y(n391) );
  INVXL U465 ( .A(n389), .Y(n394) );
  AOI211XL U466 ( .A0(G4), .A1(G3), .B0(n394), .C0(n378), .Y(n362) );
  INVXL U467 ( .A(n480), .Y(n436) );
  AOI211XL U468 ( .A0(G0), .A1(G3), .B0(n436), .C0(n421), .Y(n361) );
  OR4XL U469 ( .A(n363), .B(n391), .C(n362), .D(n361), .Y(G549) );
  OAI22XL U470 ( .A0(n403), .A1(n374), .B0(G9), .B1(n460), .Y(n367) );
  INVXL U471 ( .A(n370), .Y(n366) );
  NOR2XL U472 ( .A(n364), .B(n454), .Y(n365) );
  AOI22XL U473 ( .A0(G11), .A1(n367), .B0(n366), .B1(n365), .Y(n368) );
  OAI22XL U474 ( .A0(n368), .A1(n485), .B0(G42), .B1(n436), .Y(G548) );
  AOI31XL U475 ( .A0(G7), .A1(G34), .A2(n455), .B0(n369), .Y(n376) );
  NOR2XL U476 ( .A(G8), .B(n370), .Y(n373) );
  AOI211XL U477 ( .A0(G10), .A1(n459), .B0(n371), .C0(n374), .Y(n372) );
  AOI211XL U478 ( .A0(n403), .A1(n374), .B0(n373), .C0(n372), .Y(n375) );
  OAI22XL U479 ( .A0(n376), .A1(n459), .B0(n375), .B1(n464), .Y(G547) );
  INVXL U480 ( .A(n421), .Y(n426) );
  OAI21XL U481 ( .A0(n426), .A1(n377), .B0(n390), .Y(n383) );
  AOI31XL U482 ( .A0(n381), .A1(n380), .A2(n379), .B0(n378), .Y(n382) );
  AOI21XL U483 ( .A0(n397), .A1(n383), .B0(n382), .Y(n385) );
  OAI22XL U484 ( .A0(n385), .A1(n384), .B0(G40), .B1(n436), .Y(n386) );
  AOI31XL U485 ( .A0(G2), .A1(n428), .A2(n434), .B0(n386), .Y(n387) );
  OAI31XL U486 ( .A0(n389), .A1(n388), .A2(n429), .B0(n387), .Y(G552) );
  INVXL U487 ( .A(n390), .Y(n393) );
  AOI31XL U488 ( .A0(n393), .A1(n434), .A2(n392), .B0(n391), .Y(n400) );
  NOR3XL U489 ( .A(G0), .B(n436), .C(n421), .Y(n398) );
  AOI22XL U490 ( .A0(n426), .A1(n395), .B0(n394), .B1(n421), .Y(n396) );
  AOI22XL U491 ( .A0(G3), .A1(n398), .B0(n397), .B1(n396), .Y(n399) );
  OAI211XL U492 ( .A0(G29), .A1(n401), .B0(n400), .C0(n399), .Y(G550) );
  INVXL U493 ( .A(n482), .Y(n412) );
  NOR2XL U494 ( .A(n403), .B(n402), .Y(n405) );
  OAI22XL U495 ( .A0(G3), .A1(G44), .B0(n405), .B1(n404), .Y(n411) );
  AOI21XL U496 ( .A0(n408), .A1(n407), .B0(n406), .Y(n409) );
  AOI22XL U497 ( .A0(n412), .A1(n411), .B0(n410), .B1(n409), .Y(n416) );
  AOI31XL U498 ( .A0(G37), .A1(G38), .A2(n414), .B0(n413), .Y(n415) );
  NAND2XL U499 ( .A(n416), .B(n415), .Y(G535) );
  AOI2BB2XL U500 ( .B0(n418), .B1(G0), .A0N(n478), .A1N(n417), .Y(n420) );
  NAND2XL U501 ( .A(n426), .B(n475), .Y(n419) );
  OAI21XL U502 ( .A0(G3), .A1(n420), .B0(n419), .Y(n422) );
  AOI22XL U503 ( .A0(G5), .A1(n422), .B0(n473), .B1(n421), .Y(n437) );
  NOR2XL U504 ( .A(G5), .B(n423), .Y(n424) );
  AOI211XL U505 ( .A0(n427), .A1(n426), .B0(n425), .C0(n424), .Y(n432) );
  INVXL U506 ( .A(n428), .Y(n431) );
  AOI31XL U507 ( .A0(n432), .A1(n431), .A2(n430), .B0(n429), .Y(n433) );
  AOI31XL U508 ( .A0(n434), .A1(G4), .A2(G39), .B0(n433), .Y(n435) );
  OAI21XL U509 ( .A0(n437), .A1(n436), .B0(n435), .Y(G551) );
  OAI21XL U510 ( .A0(n439), .A1(n438), .B0(G13), .Y(n444) );
  OAI21XL U511 ( .A0(n442), .A1(n441), .B0(n440), .Y(n443) );
  NAND3XL U512 ( .A(n445), .B(n444), .C(n443), .Y(n446) );
  OAI21XL U513 ( .A0(n448), .A1(n447), .B0(n446), .Y(G539) );
  AOI31XL U514 ( .A0(n451), .A1(n450), .A2(n472), .B0(n449), .Y(n452) );
  OAI21XL U515 ( .A0(G9), .A1(n453), .B0(n452), .Y(n245) );
  AOI22XL U516 ( .A0(G7), .A1(n456), .B0(n455), .B1(n454), .Y(n457) );
  AOI211XL U517 ( .A0(G10), .A1(n459), .B0(n458), .C0(n457), .Y(n465) );
  AOI21XL U518 ( .A0(G8), .A1(G9), .B0(n460), .Y(n462) );
  AOI21XL U519 ( .A0(G34), .A1(n462), .B0(n461), .Y(n463) );
  OAI21XL U520 ( .A0(n465), .A1(n464), .B0(n463), .Y(G542) );
  NOR2XL U521 ( .A(G5), .B(n466), .Y(n468) );
  OAI21XL U522 ( .A0(n468), .A1(n467), .B0(G1), .Y(n469) );
  OAI21XL U523 ( .A0(n471), .A1(n470), .B0(n469), .Y(n244) );
  NOR2XL U524 ( .A(n472), .B(n475), .Y(n477) );
  INVXL U525 ( .A(n473), .Y(n476) );
  OAI222XL U526 ( .A0(n478), .A1(n477), .B0(n476), .B1(G4), .C0(n475), .C1(
        n474), .Y(n479) );
  NAND3XL U527 ( .A(n480), .B(G2), .C(n479), .Y(n481) );
  OAI21XL U528 ( .A0(n483), .A1(n482), .B0(n481), .Y(G530) );
endmodule

