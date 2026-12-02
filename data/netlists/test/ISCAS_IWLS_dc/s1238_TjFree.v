/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Thu Oct 17 07:55:37 2024
/////////////////////////////////////////////////////////////


module s1238_bench ( blif_clk_net, blif_reset_net, G0, G1, G2, G3, G4, G5, G6, 
        G7, G8, G9, G10, G11, G12, G13, G549, G550, G551, G552, G542, G546, 
        G547, G548, G530, G532, G535, G537, G45, G539 );
  input blif_clk_net, blif_reset_net, G0, G1, G2, G3, G4, G5, G6, G7, G8, G9,
         G10, G11, G12, G13;
  output G549, G550, G551, G552, G542, G546, G547, G548, G530, G532, G535,
         G537, G45, G539;
  wire   G29, G30, G31, G32, G33, G34, G35, G36, G37, G38, G39, G40, G42, G43,
         G44, G46, n241, n242, n243, n244, n245, n246, n247, n248, n249, n250,
         n251, n252, n253, n254, n255, n256, n257, n258, n259, n261, n262,
         n263, n264, n265, n266, n267, n268, n269, n270, n271, n272, n273,
         n274, n275, n276, n277, n278, n279, n280, n281, n282, n283, n284,
         n285, n286, n287, n288, n289, n290, n291, n292, n293, n294, n295,
         n296, n297, n298, n299, n300, n301, n302, n303, n304, n305, n306,
         n307, n308, n309, n310, n311, n312, n313, n314, n315, n316, n317,
         n318, n319, n320, n321, n322, n323, n324, n325, n326, n327, n328,
         n329, n330, n331, n332, n333, n334, n335, n336, n337, n338, n339,
         n340, n341, n342, n343, n344, n345, n346, n347, n348, n349, n350,
         n351, n352, n353, n354, n355, n356, n357, n358, n359, n360, n361,
         n362, n363, n364, n365, n366, n367, n368, n369, n370, n371, n372,
         n373, n374, n375, n376, n377, n378, n379, n380, n381, n382, n383,
         n384, n385, n386, n387, n388, n389, n390, n391, n392, n393, n394,
         n395, n396, n397, n398, n399, n400, n401, n402, n403, n404, n405,
         n406, n407, n408, n409, n410, n411, n412, n413, n414, n415, n416,
         n417, n418, n419, n420, n421, n422, n423, n424, n425, n426, n427,
         n428, n429, n430, n431, n432, n433, n434, n435, n436, n437, n438,
         n439, n440, n441, n442, n443, n444, n445, n446, n447, n448, n449,
         n450, n451, n452, n453, n454, n455, n456, n457, n458, n459, n460,
         n461, n462, n463, n464, n465, n466, n467, n468, n469, n470, n471,
         n472, n473, n474, n475, n476, n477, n478, n479, n480, n481, n482,
         n483, n484, n485, n486, n487, n488, n489, n490, n491, n492, n493,
         n494, n495;

  DFFSX1 G41_reg ( .D(n251), .CK(blif_clk_net), .SN(n241), .Q(G546) );
  DFFSX1 G30_reg ( .D(n250), .CK(blif_clk_net), .SN(n241), .Q(n495), .QN(G30)
         );
  DFFSX1 G34_reg ( .D(n247), .CK(blif_clk_net), .SN(n241), .Q(n494), .QN(G34)
         );
  DFFSX1 G29_reg ( .D(n253), .CK(blif_clk_net), .SN(n241), .QN(G29) );
  DFFSX1 G31_reg ( .D(n249), .CK(blif_clk_net), .SN(n241), .QN(G31) );
  DFFSX1 G32_reg ( .D(n248), .CK(blif_clk_net), .SN(n241), .QN(G32) );
  DFFSX1 G35_reg ( .D(n246), .CK(blif_clk_net), .SN(n241), .QN(G35) );
  DFFSX1 G36_reg ( .D(n245), .CK(blif_clk_net), .SN(n241), .QN(G36) );
  DFFSX1 G37_reg ( .D(n244), .CK(blif_clk_net), .SN(n241), .QN(G37) );
  DFFSX1 G38_reg ( .D(n243), .CK(blif_clk_net), .SN(n241), .QN(G38) );
  DFFSX1 G39_reg ( .D(n254), .CK(blif_clk_net), .SN(n241), .QN(G39) );
  DFFSX1 G40_reg ( .D(n252), .CK(blif_clk_net), .SN(n241), .QN(G40) );
  DFFSX1 G42_reg ( .D(n256), .CK(blif_clk_net), .SN(n241), .QN(G42) );
  DFFSX1 G43_reg ( .D(n257), .CK(blif_clk_net), .SN(n241), .QN(G43) );
  DFFSX1 G44_reg ( .D(n258), .CK(blif_clk_net), .SN(n241), .QN(G44) );
  DFFSX1 G46_reg ( .D(n255), .CK(blif_clk_net), .SN(n241), .QN(G46) );
  DFFSX1 G33_reg ( .D(n259), .CK(blif_clk_net), .SN(n241), .QN(G33) );
  DFFSX1 G45_reg ( .D(n242), .CK(blif_clk_net), .SN(n241), .QN(G45) );
  AND2XL U275 ( .A(n484), .B(G2), .Y(n292) );
  INVXL U276 ( .A(blif_reset_net), .Y(n241) );
  INVXL U277 ( .A(G4), .Y(n482) );
  INVXL U278 ( .A(G10), .Y(n312) );
  INVXL U279 ( .A(G0), .Y(n423) );
  NAND4XL U280 ( .A(G7), .B(n482), .C(n312), .D(n423), .Y(n243) );
  NAND2XL U281 ( .A(G4), .B(G6), .Y(n393) );
  INVXL U282 ( .A(n393), .Y(n460) );
  INVXL U283 ( .A(G8), .Y(n464) );
  INVXL U284 ( .A(G9), .Y(n390) );
  INVXL U285 ( .A(G11), .Y(n416) );
  NOR2XL U286 ( .A(n390), .B(n416), .Y(n414) );
  INVXL U287 ( .A(n414), .Y(n342) );
  NAND2XL U288 ( .A(G7), .B(G10), .Y(n413) );
  NOR3XL U289 ( .A(n464), .B(n342), .C(n413), .Y(n466) );
  INVXL U290 ( .A(G5), .Y(n392) );
  INVXL U291 ( .A(G3), .Y(n409) );
  NOR2XL U292 ( .A(n392), .B(n409), .Y(n483) );
  NAND4XL U293 ( .A(n460), .B(n466), .C(n483), .D(G0), .Y(n265) );
  INVXL U294 ( .A(G7), .Y(n354) );
  NAND2XL U295 ( .A(n354), .B(n464), .Y(n310) );
  INVXL U296 ( .A(n310), .Y(n266) );
  NAND2XL U297 ( .A(G10), .B(n266), .Y(n267) );
  NAND2XL U298 ( .A(G6), .B(n482), .Y(n474) );
  NAND4XL U299 ( .A(n392), .B(n409), .C(n390), .D(n423), .Y(n261) );
  NOR3XL U300 ( .A(n267), .B(n474), .C(n261), .Y(n263) );
  NAND2XL U301 ( .A(n483), .B(G37), .Y(n453) );
  NOR3XL U302 ( .A(n464), .B(n243), .C(n453), .Y(n262) );
  OAI21XL U303 ( .A0(n263), .A1(n262), .B0(G11), .Y(n264) );
  INVXL U304 ( .A(G1), .Y(n418) );
  INVXL U305 ( .A(G2), .Y(n382) );
  AOI211XL U306 ( .A0(n265), .A1(n264), .B0(n418), .C0(n382), .Y(n406) );
  INVXL U307 ( .A(G13), .Y(n397) );
  NAND2XL U308 ( .A(G5), .B(n409), .Y(n369) );
  NAND2XL U309 ( .A(G3), .B(G0), .Y(n432) );
  INVXL U310 ( .A(G6), .Y(n426) );
  AOI22XL U311 ( .A0(n266), .A1(n390), .B0(n426), .B1(n495), .Y(n273) );
  NAND2XL U312 ( .A(G9), .B(n312), .Y(n337) );
  NAND3XL U313 ( .A(G7), .B(G30), .C(n426), .Y(n269) );
  NAND4BXL U314 ( .AN(G31), .B(G8), .C(n337), .D(n269), .Y(n272) );
  AOI211XL U315 ( .A0(G8), .A1(G31), .B0(G10), .C0(G9), .Y(n270) );
  NOR2XL U316 ( .A(n390), .B(n267), .Y(n278) );
  NOR2XL U317 ( .A(G7), .B(n464), .Y(n277) );
  INVXL U318 ( .A(n277), .Y(n347) );
  NOR3XL U319 ( .A(G31), .B(n347), .C(n390), .Y(n268) );
  AOI211XL U320 ( .A0(n270), .A1(n269), .B0(n278), .C0(n268), .Y(n271) );
  AOI32XL U321 ( .A0(n273), .A1(G11), .A2(n272), .B0(n271), .B1(n416), .Y(n274) );
  AOI31XL U322 ( .A0(n482), .A1(n369), .A2(n432), .B0(n274), .Y(n275) );
  NAND2XL U323 ( .A(G46), .B(n275), .Y(n396) );
  NAND4XL U324 ( .A(G12), .B(n406), .C(n397), .D(n396), .Y(n462) );
  NOR2XL U325 ( .A(n354), .B(n337), .Y(n296) );
  AOI21XL U326 ( .A0(G8), .A1(n414), .B0(n413), .Y(n276) );
  AOI211XL U327 ( .A0(n277), .A1(G30), .B0(n296), .C0(n276), .Y(n303) );
  NAND2BXL U328 ( .AN(n303), .B(G32), .Y(n320) );
  INVXL U329 ( .A(G12), .Y(n318) );
  NAND2XL U330 ( .A(n397), .B(n318), .Y(n305) );
  NOR2BXL U331 ( .AN(n320), .B(n305), .Y(n402) );
  NOR3XL U332 ( .A(G11), .B(n310), .C(n337), .Y(n333) );
  NAND2XL U333 ( .A(G5), .B(G2), .Y(n443) );
  NOR2XL U334 ( .A(n409), .B(n443), .Y(n430) );
  NOR2XL U335 ( .A(n409), .B(G5), .Y(n484) );
  NAND2XL U336 ( .A(n460), .B(n484), .Y(n452) );
  INVXL U337 ( .A(n452), .Y(n470) );
  NAND3XL U338 ( .A(G7), .B(n312), .C(n390), .Y(n284) );
  NOR2XL U339 ( .A(n464), .B(n284), .Y(n450) );
  NOR2XL U340 ( .A(n278), .B(n450), .Y(n481) );
  OAI21XL U341 ( .A0(n337), .A1(n347), .B0(n481), .Y(n280) );
  NOR2XL U342 ( .A(n393), .B(n369), .Y(n434) );
  INVXL U343 ( .A(n481), .Y(n469) );
  AOI33XL U344 ( .A0(n426), .A1(n409), .A2(G36), .B0(n434), .B1(G11), .B2(n469), .Y(n493) );
  INVXL U345 ( .A(n493), .Y(n279) );
  AOI31XL U346 ( .A0(n470), .A1(G11), .A2(n280), .B0(n279), .Y(n282) );
  INVXL U347 ( .A(n483), .Y(n419) );
  NOR3XL U348 ( .A(n393), .B(n382), .C(n419), .Y(n334) );
  NAND3XL U349 ( .A(n482), .B(G11), .C(n292), .Y(n322) );
  INVXL U350 ( .A(n322), .Y(n285) );
  AOI22XL U351 ( .A0(n466), .A1(n334), .B0(n285), .B1(G35), .Y(n281) );
  OAI21XL U352 ( .A0(G2), .A1(n282), .B0(n281), .Y(n283) );
  AOI31XL U353 ( .A0(n460), .A1(n333), .A2(n430), .B0(n283), .Y(n403) );
  NOR2BXL U354 ( .AN(n402), .B(n403), .Y(n327) );
  AOI22XL U355 ( .A0(G1), .A1(n474), .B0(n393), .B1(n418), .Y(n291) );
  INVXL U356 ( .A(n450), .Y(n473) );
  NOR3XL U357 ( .A(G8), .B(n312), .C(n342), .Y(n353) );
  NAND2XL U358 ( .A(n353), .B(n354), .Y(n391) );
  OAI21XL U359 ( .A0(n416), .A1(n473), .B0(n391), .Y(n290) );
  OAI21XL U360 ( .A0(n466), .A1(n333), .B0(n334), .Y(n288) );
  NOR4BXL U361 ( .AN(G2), .B(G10), .C(n342), .D(n347), .Y(n286) );
  NOR3XL U362 ( .A(G6), .B(G8), .C(n284), .Y(n309) );
  AOI22XL U363 ( .A0(n470), .A1(n286), .B0(n285), .B1(n309), .Y(n287) );
  AOI22XL U364 ( .A0(G1), .A1(n288), .B0(n287), .B1(n418), .Y(n289) );
  AOI31XL U365 ( .A0(n292), .A1(n291), .A2(n290), .B0(n289), .Y(n401) );
  NAND2XL U366 ( .A(n318), .B(G13), .Y(n398) );
  NOR2XL U367 ( .A(n401), .B(n398), .Y(n328) );
  NOR2XL U368 ( .A(n327), .B(n328), .Y(n475) );
  INVXL U369 ( .A(n475), .Y(n332) );
  NOR2BXL U370 ( .AN(n462), .B(n332), .Y(n242) );
  NAND2XL U371 ( .A(G10), .B(G8), .Y(n349) );
  INVXL U372 ( .A(n349), .Y(n411) );
  NAND2XL U373 ( .A(G34), .B(n411), .Y(n298) );
  NOR3XL U374 ( .A(G13), .B(n318), .C(n396), .Y(n373) );
  INVXL U375 ( .A(n373), .Y(n368) );
  INVXL U376 ( .A(n413), .Y(n293) );
  NAND2XL U377 ( .A(n390), .B(n293), .Y(n338) );
  NAND3XL U378 ( .A(n293), .B(n373), .C(n426), .Y(n294) );
  OAI21XL U379 ( .A0(G7), .A1(n298), .B0(n294), .Y(n348) );
  AOI2BB1XL U380 ( .A0N(n368), .A1N(n338), .B0(n348), .Y(n297) );
  NAND2XL U381 ( .A(G6), .B(n373), .Y(n351) );
  OAI21XL U382 ( .A0(n464), .A1(n494), .B0(n351), .Y(n295) );
  NAND2XL U383 ( .A(n296), .B(n295), .Y(n359) );
  OAI211XL U384 ( .A0(G9), .A1(n298), .B0(n297), .C0(n359), .Y(n251) );
  INVXL U385 ( .A(n443), .Y(n364) );
  NAND2XL U386 ( .A(n364), .B(n482), .Y(n362) );
  NAND2XL U387 ( .A(G4), .B(G2), .Y(n437) );
  NOR2XL U388 ( .A(G1), .B(n437), .Y(n376) );
  NAND2XL U389 ( .A(G3), .B(n376), .Y(n299) );
  NOR2XL U390 ( .A(G2), .B(n409), .Y(n308) );
  NAND2XL U391 ( .A(G4), .B(n392), .Y(n421) );
  NAND2XL U392 ( .A(n308), .B(n421), .Y(n361) );
  OAI211XL U393 ( .A0(G1), .A1(n362), .B0(n299), .C0(n361), .Y(n253) );
  NAND2XL U394 ( .A(n312), .B(n416), .Y(n343) );
  NAND2XL U395 ( .A(n337), .B(n343), .Y(n250) );
  AOI22XL U396 ( .A0(G10), .A1(n342), .B0(G11), .B1(n354), .Y(n249) );
  NOR2XL U397 ( .A(n482), .B(n418), .Y(n384) );
  AOI211XL U398 ( .A0(n392), .A1(n474), .B0(G1), .C0(n382), .Y(n300) );
  AOI31XL U399 ( .A0(G2), .A1(n384), .A2(n426), .B0(n300), .Y(n410) );
  NOR2XL U400 ( .A(G3), .B(n421), .Y(n420) );
  NOR3XL U401 ( .A(n392), .B(G4), .C(G6), .Y(n433) );
  AOI22XL U402 ( .A0(G6), .A1(n308), .B0(n483), .B1(n393), .Y(n407) );
  NOR2XL U403 ( .A(G3), .B(n382), .Y(n435) );
  AOI22XL U404 ( .A0(G6), .A1(n435), .B0(n460), .B1(n419), .Y(n301) );
  NAND3BXL U405 ( .AN(n433), .B(n407), .C(n301), .Y(n302) );
  OAI21XL U406 ( .A0(n420), .A1(n302), .B0(G1), .Y(n304) );
  AOI21XL U407 ( .A0(n410), .A1(n304), .B0(n303), .Y(n399) );
  NAND2BXL U408 ( .AN(n398), .B(n399), .Y(n438) );
  INVXL U409 ( .A(n438), .Y(n386) );
  NOR2XL U410 ( .A(n320), .B(n305), .Y(n381) );
  NOR2XL U411 ( .A(n386), .B(n381), .Y(n247) );
  INVXL U412 ( .A(n474), .Y(n436) );
  NOR2XL U413 ( .A(G2), .B(n419), .Y(n374) );
  NOR2XL U414 ( .A(n409), .B(n393), .Y(n306) );
  INVXL U415 ( .A(n421), .Y(n467) );
  NAND2XL U416 ( .A(G2), .B(n467), .Y(n439) );
  OAI21XL U417 ( .A0(n306), .A1(n443), .B0(n439), .Y(n307) );
  AOI211XL U418 ( .A0(n308), .A1(n436), .B0(n374), .C0(n307), .Y(n248) );
  NAND2XL U419 ( .A(G6), .B(n469), .Y(n321) );
  NOR2BXL U420 ( .AN(n321), .B(n309), .Y(n246) );
  NOR3XL U421 ( .A(G5), .B(n310), .C(n343), .Y(n465) );
  AND2XL U422 ( .A(n466), .B(n392), .Y(n389) );
  NOR2XL U423 ( .A(n465), .B(n389), .Y(n245) );
  NOR2XL U424 ( .A(G9), .B(n426), .Y(n461) );
  AOI21XL U425 ( .A0(G9), .A1(n426), .B0(n461), .Y(n244) );
  NOR2XL U426 ( .A(n354), .B(n495), .Y(n316) );
  AOI211XL U427 ( .A0(G6), .A1(G11), .B0(n461), .C0(n354), .Y(n311) );
  NOR2XL U428 ( .A(G31), .B(n311), .Y(n314) );
  NAND2XL U429 ( .A(n414), .B(n312), .Y(n313) );
  NAND2XL U430 ( .A(n314), .B(n313), .Y(n315) );
  OAI21XL U431 ( .A0(G6), .A1(n316), .B0(n315), .Y(n317) );
  NOR2XL U432 ( .A(n317), .B(n464), .Y(n252) );
  NAND4BXL U433 ( .AN(n396), .B(G1), .C(G0), .D(n482), .Y(n319) );
  OAI32XL U434 ( .A0(G12), .A1(n320), .A2(n439), .B0(n319), .B1(n318), .Y(n259) );
  NOR3XL U435 ( .A(n475), .B(n322), .C(n321), .Y(n455) );
  NOR3XL U436 ( .A(G2), .B(n369), .C(n418), .Y(n372) );
  AOI21XL U437 ( .A0(n421), .A1(n437), .B0(G3), .Y(n323) );
  AOI211XL U438 ( .A0(G4), .A1(n374), .B0(n372), .C0(n323), .Y(n325) );
  AOI31XL U439 ( .A0(G3), .A1(G1), .A2(n482), .B0(n376), .Y(n324) );
  NAND2XL U440 ( .A(G0), .B(n373), .Y(n485) );
  AOI21XL U441 ( .A0(n325), .A1(n324), .B0(n485), .Y(n326) );
  NOR2XL U442 ( .A(n455), .B(n326), .Y(n336) );
  NAND2XL U443 ( .A(n327), .B(n382), .Y(n492) );
  OR2XL U444 ( .A(n391), .B(n452), .Y(n330) );
  NAND2XL U445 ( .A(n328), .B(n418), .Y(n480) );
  AOI31XL U446 ( .A0(G5), .A1(G6), .A2(n450), .B0(n482), .Y(n329) );
  AOI222XL U447 ( .A0(n492), .A1(n330), .B0(n492), .B1(n480), .C0(n330), .C1(
        n329), .Y(n331) );
  AOI31XL U448 ( .A0(n334), .A1(n333), .A2(n332), .B0(n331), .Y(n335) );
  OAI211XL U449 ( .A0(G43), .A1(n438), .B0(n336), .C0(n335), .Y(G532) );
  INVXL U450 ( .A(n337), .Y(n451) );
  OAI21XL U451 ( .A0(n451), .A1(n347), .B0(n338), .Y(n340) );
  NOR2XL U452 ( .A(n411), .B(n354), .Y(n339) );
  AOI22XL U453 ( .A0(G11), .A1(n340), .B0(n414), .B1(n339), .Y(n341) );
  OAI22XL U454 ( .A0(n341), .A1(n494), .B0(G42), .B1(n368), .Y(G548) );
  NOR2XL U455 ( .A(G8), .B(n342), .Y(n346) );
  INVXL U456 ( .A(n343), .Y(n344) );
  AOI211XL U457 ( .A0(G10), .A1(n390), .B0(n344), .C0(n347), .Y(n345) );
  AOI211XL U458 ( .A0(n451), .A1(n347), .B0(n346), .C0(n345), .Y(n352) );
  AOI31XL U459 ( .A0(G7), .A1(G34), .A2(n349), .B0(n348), .Y(n350) );
  OAI22XL U460 ( .A0(n352), .A1(n351), .B0(n350), .B1(n390), .Y(G547) );
  AOI21XL U461 ( .A0(n411), .A1(n354), .B0(n353), .Y(n356) );
  OAI21XL U462 ( .A0(G10), .A1(n464), .B0(n461), .Y(n355) );
  OAI21XL U463 ( .A0(n356), .A1(n426), .B0(n355), .Y(n358) );
  AOI21XL U464 ( .A0(G9), .A1(G8), .B0(n413), .Y(n357) );
  AOI22XL U465 ( .A0(n373), .A1(n358), .B0(G34), .B1(n357), .Y(n360) );
  NAND2XL U466 ( .A(n360), .B(n359), .Y(G542) );
  INVXL U467 ( .A(n381), .Y(n442) );
  AOI31XL U468 ( .A0(n362), .A1(n439), .A2(n361), .B0(n426), .Y(n363) );
  AOI21XL U469 ( .A0(n435), .A1(n460), .B0(n363), .Y(n367) );
  INVXL U470 ( .A(n384), .Y(n383) );
  OAI22XL U471 ( .A0(n364), .A1(n393), .B0(n419), .B1(n474), .Y(n365) );
  AOI31XL U472 ( .A0(G6), .A1(G2), .A2(n383), .B0(n365), .Y(n366) );
  OAI222XL U473 ( .A0(n368), .A1(G40), .B0(n442), .B1(n367), .C0(n438), .C1(
        n366), .Y(G552) );
  NOR4BXL U474 ( .AN(n373), .B(G0), .C(n418), .D(n369), .Y(n490) );
  AOI31XL U475 ( .A0(G4), .A1(n381), .A2(G39), .B0(n490), .Y(n380) );
  INVXL U476 ( .A(n485), .Y(n371) );
  OAI22XL U477 ( .A0(n384), .A1(n419), .B0(n369), .B1(n437), .Y(n370) );
  AOI22XL U478 ( .A0(n373), .A1(n372), .B0(n371), .B1(n370), .Y(n379) );
  NAND2XL U479 ( .A(n384), .B(n373), .Y(n448) );
  NOR2XL U480 ( .A(G0), .B(n448), .Y(n489) );
  AOI22XL U481 ( .A0(n484), .A1(n382), .B0(n384), .B1(n374), .Y(n375) );
  NAND4BXL U482 ( .AN(n376), .B(n375), .C(n393), .D(n421), .Y(n377) );
  AOI22XL U483 ( .A0(G5), .A1(n489), .B0(n386), .B1(n377), .Y(n378) );
  NAND3XL U484 ( .A(n380), .B(n379), .C(n378), .Y(G551) );
  NOR3XL U485 ( .A(G13), .B(G33), .C(n409), .Y(n445) );
  AOI31XL U486 ( .A0(n483), .A1(n381), .A2(n437), .B0(n445), .Y(n388) );
  AOI221XL U487 ( .A0(G5), .A1(n384), .B0(n392), .B1(n383), .C0(n382), .Y(n385) );
  AOI22XL U488 ( .A0(G3), .A1(n489), .B0(n386), .B1(n385), .Y(n387) );
  OAI211XL U489 ( .A0(G29), .A1(n485), .B0(n388), .C0(n387), .Y(G550) );
  AOI22XL U490 ( .A0(n465), .A1(n390), .B0(n389), .B1(n482), .Y(n395) );
  NOR3XL U491 ( .A(n393), .B(n392), .C(n391), .Y(n468) );
  INVXL U492 ( .A(n468), .Y(n394) );
  OAI21XL U493 ( .A0(G6), .A1(n395), .B0(n394), .Y(n258) );
  NAND3XL U494 ( .A(G12), .B(n397), .C(n396), .Y(n405) );
  NOR2XL U495 ( .A(n399), .B(n398), .Y(n400) );
  AOI22XL U496 ( .A0(n403), .A1(n402), .B0(n401), .B1(n400), .Y(n404) );
  OAI21XL U497 ( .A0(n406), .A1(n405), .B0(n404), .Y(G539) );
  OAI2BB1XL U498 ( .A0N(n407), .A1N(n452), .B0(G1), .Y(n408) );
  OAI21XL U499 ( .A0(n410), .A1(n409), .B0(n408), .Y(n257) );
  OAI22XL U500 ( .A0(G6), .A1(n451), .B0(G8), .B1(G9), .Y(n412) );
  AOI22XL U501 ( .A0(G7), .A1(n412), .B0(n461), .B1(n411), .Y(n417) );
  NAND3XL U502 ( .A(n414), .B(G6), .C(n413), .Y(n415) );
  OAI21XL U503 ( .A0(n417), .A1(n416), .B0(n415), .Y(n256) );
  AOI22XL U504 ( .A0(G4), .A1(n419), .B0(G5), .B1(n418), .Y(n487) );
  AOI211XL U505 ( .A0(G3), .A1(n421), .B0(G2), .C0(n420), .Y(n422) );
  AOI211XL U506 ( .A0(G2), .A1(n487), .B0(n422), .C0(n423), .Y(n429) );
  INVXL U507 ( .A(n435), .Y(n424) );
  AOI21XL U508 ( .A0(n424), .A1(n437), .B0(n423), .Y(n427) );
  OAI21XL U509 ( .A0(G10), .A1(G30), .B0(G7), .Y(n425) );
  AOI22XL U510 ( .A0(n427), .A1(n487), .B0(n426), .B1(n425), .Y(n428) );
  OAI21XL U511 ( .A0(G1), .A1(n429), .B0(n428), .Y(n255) );
  INVXL U512 ( .A(n430), .Y(n431) );
  OAI21XL U513 ( .A0(G2), .A1(n483), .B0(n431), .Y(n254) );
  INVXL U514 ( .A(n432), .Y(n449) );
  AOI211XL U515 ( .A0(n436), .A1(n435), .B0(n434), .C0(n433), .Y(n441) );
  NAND2XL U516 ( .A(n483), .B(n437), .Y(n440) );
  AOI31XL U517 ( .A0(n441), .A1(n440), .A2(n439), .B0(n438), .Y(n446) );
  AOI211XL U518 ( .A0(G4), .A1(G3), .B0(n443), .C0(n442), .Y(n444) );
  AOI211XL U519 ( .A0(G1), .A1(n446), .B0(n445), .C0(n444), .Y(n447) );
  OAI21XL U520 ( .A0(n449), .A1(n448), .B0(n447), .Y(G549) );
  NOR2XL U521 ( .A(n451), .B(n450), .Y(n459) );
  INVXL U522 ( .A(n492), .Y(n457) );
  OAI22XL U523 ( .A0(G3), .A1(G44), .B0(n459), .B1(n452), .Y(n456) );
  NOR3BXL U524 ( .AN(G38), .B(n453), .C(n462), .Y(n454) );
  AOI211XL U525 ( .A0(n457), .A1(n456), .B0(n455), .C0(n454), .Y(n458) );
  OAI21XL U526 ( .A0(n459), .A1(n480), .B0(n458), .Y(G535) );
  AOI21XL U527 ( .A0(n461), .A1(G38), .B0(n460), .Y(n463) );
  OAI22XL U528 ( .A0(n475), .A1(n464), .B0(n463), .B1(n462), .Y(n478) );
  AOI22XL U529 ( .A0(n467), .A1(n466), .B0(n465), .B1(n482), .Y(n472) );
  AOI21XL U530 ( .A0(n470), .A1(n469), .B0(n468), .Y(n471) );
  AOI21XL U531 ( .A0(n472), .A1(n471), .B0(n492), .Y(n477) );
  NOR3XL U532 ( .A(n475), .B(n474), .C(n473), .Y(n476) );
  AOI211XL U533 ( .A0(n483), .A1(n478), .B0(n477), .C0(n476), .Y(n479) );
  OAI21XL U534 ( .A0(n481), .A1(n480), .B0(n479), .Y(G537) );
  AOI22XL U535 ( .A0(G1), .A1(n484), .B0(n483), .B1(n482), .Y(n486) );
  AOI21XL U536 ( .A0(n487), .A1(n486), .B0(n485), .Y(n488) );
  OAI31XL U537 ( .A0(n490), .A1(n489), .A2(n488), .B0(G2), .Y(n491) );
  OAI21XL U538 ( .A0(n493), .A1(n492), .B0(n491), .Y(G530) );
endmodule

