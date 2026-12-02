/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Sun Sep 15 23:07:16 2024
/////////////////////////////////////////////////////////////


module cavlc ( \totalcoeffs[0] , \totalcoeffs[1] , \totalcoeffs[2] , 
        \totalcoeffs[3] , \totalcoeffs[4] , \ctable[0] , \ctable[1] , 
        \ctable[2] , \trailingones[0] , \trailingones[1] , \coeff_token[0] , 
        \coeff_token[1] , \coeff_token[2] , \coeff_token[3] , \coeff_token[4] , 
        \coeff_token[5] , \ctoken_len[0] , \ctoken_len[1] , \ctoken_len[2] , 
        \ctoken_len[3] , \ctoken_len[4]  );
  input \totalcoeffs[0] , \totalcoeffs[1] , \totalcoeffs[2] , \totalcoeffs[3] ,
         \totalcoeffs[4] , \ctable[0] , \ctable[1] , \ctable[2] ,
         \trailingones[0] , \trailingones[1] ;
  output \coeff_token[0] , \coeff_token[1] , \coeff_token[2] ,
         \coeff_token[3] , \coeff_token[4] , \coeff_token[5] , \ctoken_len[0] ,
         \ctoken_len[1] , \ctoken_len[2] , \ctoken_len[3] , \ctoken_len[4] ;
  wire   n362, n363, n364, n365, n366, n367, n368, n369, n370, n371, n372,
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
         n494, n495, n496, n497, n498, n499, n500, n501, n502, n503, n504,
         n505, n506, n507, n508, n509, n510, n511, n512, n513, n514, n515,
         n516, n517, n518, n519, n520, n521, n522, n523, n524, n525, n526,
         n527, n528, n529, n530, n531, n532, n533, n534, n535, n536, n537,
         n538, n539, n540, n541, n542, n543, n544, n545, n546, n547, n548,
         n549, n550, n551, n552, n553, n554, n555, n556, n557, n558, n559,
         n560, n561, n562, n563, n564, n565, n566, n567, n568, n569, n570,
         n571, n572, n573, n574, n575, n576, n577, n578, n579, n580, n581,
         n582, n583, n584, n585, n586, n587, n588, n589, n590, n591, n592,
         n593, n594, n595, n596, n597, n598, n599, n600, n601, n602, n603,
         n604, n605, n606, n607, n608, n609, n610, n611, n612, n613, n614,
         n615, n616, n617, n618, n619, n620, n621, n622, n623, n624, n625,
         n626, n627, n628, n629, n630, n631, n632, n633, n634, n635, n636,
         n637, n638, n639, n640, n641, n642, n643, n644, n645, n646, n647,
         n648, n649, n650, n651, n652, n653, n654, n655, n656, n657, n658,
         n659, n660, n661, n662, n663, n664, n665, n666, n667, n668, n669,
         n670, n671, n672, n673, n674, n675, n676, n677, n678, n679, n680,
         n681, n682, n683, n684, n685, n686, n687, n688, n689, n690, n691,
         n692, n693, n694, n695, n696, n697, n698, n699, n700, n701, n702,
         n703, n704, n705, n706, n707, n708, n709, n710, n711, n712, n713,
         n714, n715, n716, n717, n718, n719, n720, n721, n722, n723, n724,
         n725;

  INVXL U373 ( .A(\ctable[2] ), .Y(n575) );
  INVXL U374 ( .A(\totalcoeffs[4] ), .Y(n634) );
  NAND2XL U375 ( .A(n575), .B(n634), .Y(n709) );
  INVXL U376 ( .A(n709), .Y(n653) );
  INVXL U377 ( .A(\totalcoeffs[0] ), .Y(n641) );
  INVXL U378 ( .A(\totalcoeffs[1] ), .Y(n718) );
  NAND2XL U379 ( .A(n641), .B(n718), .Y(n377) );
  INVXL U380 ( .A(n377), .Y(n637) );
  INVXL U381 ( .A(\totalcoeffs[2] ), .Y(n610) );
  NAND2XL U382 ( .A(n637), .B(n610), .Y(n645) );
  NOR2XL U383 ( .A(n634), .B(n645), .Y(n549) );
  INVXL U384 ( .A(\totalcoeffs[3] ), .Y(n689) );
  NAND2XL U385 ( .A(n549), .B(n689), .Y(n628) );
  NAND2XL U386 ( .A(n634), .B(\totalcoeffs[3] ), .Y(n666) );
  INVXL U387 ( .A(n666), .Y(n665) );
  NAND2XL U388 ( .A(n575), .B(n665), .Y(n711) );
  OAI22XL U389 ( .A0(\ctable[2] ), .A1(n628), .B0(n711), .B1(n645), .Y(n362)
         );
  AOI31XL U390 ( .A0(\totalcoeffs[2] ), .A1(n653), .A2(n377), .B0(n362), .Y(
        n363) );
  NAND2XL U391 ( .A(\ctable[0] ), .B(\ctable[1] ), .Y(n493) );
  NOR2XL U392 ( .A(n363), .B(n493), .Y(\coeff_token[4] ) );
  INVXL U393 ( .A(n711), .Y(n647) );
  NAND2XL U394 ( .A(n647), .B(n645), .Y(n364) );
  NAND2XL U395 ( .A(n610), .B(n689), .Y(n697) );
  INVXL U396 ( .A(n697), .Y(n529) );
  NAND2XL U397 ( .A(n718), .B(n529), .Y(n460) );
  INVXL U398 ( .A(n460), .Y(n588) );
  NOR2XL U399 ( .A(\ctable[2] ), .B(\totalcoeffs[0] ), .Y(n715) );
  NAND3XL U400 ( .A(\totalcoeffs[4] ), .B(n588), .C(n715), .Y(n725) );
  AOI21XL U401 ( .A0(n364), .A1(n725), .B0(n493), .Y(\coeff_token[5] ) );
  INVXL U402 ( .A(\ctable[1] ), .Y(n703) );
  INVXL U403 ( .A(\ctable[0] ), .Y(n669) );
  NAND2XL U404 ( .A(n669), .B(\totalcoeffs[2] ), .Y(n552) );
  NAND2XL U405 ( .A(n703), .B(n552), .Y(n365) );
  INVXL U406 ( .A(\trailingones[1] ), .Y(n550) );
  NOR2XL U407 ( .A(\totalcoeffs[0] ), .B(n550), .Y(n719) );
  NOR2BXL U408 ( .AN(n719), .B(\trailingones[0] ), .Y(n492) );
  NOR2XL U409 ( .A(\totalcoeffs[2] ), .B(n689), .Y(n681) );
  NOR2XL U410 ( .A(n550), .B(\trailingones[0] ), .Y(n636) );
  NOR2XL U411 ( .A(\trailingones[0] ), .B(\trailingones[1] ), .Y(n619) );
  NOR2XL U412 ( .A(n619), .B(n610), .Y(n394) );
  AOI222XL U413 ( .A0(n365), .A1(n492), .B0(n681), .B1(n636), .C0(\ctable[1] ), 
        .C1(n394), .Y(n376) );
  INVXL U414 ( .A(\trailingones[0] ), .Y(n679) );
  NOR2XL U415 ( .A(n610), .B(n679), .Y(n399) );
  NOR2XL U416 ( .A(n703), .B(n679), .Y(n597) );
  NOR2XL U417 ( .A(\totalcoeffs[2] ), .B(\trailingones[0] ), .Y(n568) );
  NAND2XL U418 ( .A(n718), .B(n550), .Y(n667) );
  INVXL U419 ( .A(n667), .Y(n546) );
  NAND2XL U420 ( .A(n568), .B(n546), .Y(n528) );
  INVXL U421 ( .A(n528), .Y(n498) );
  AOI31XL U422 ( .A0(n597), .A1(\trailingones[1] ), .A2(n681), .B0(n498), .Y(
        n366) );
  NOR2XL U423 ( .A(n703), .B(n550), .Y(n577) );
  NAND2XL U424 ( .A(\totalcoeffs[0] ), .B(n577), .Y(n579) );
  NAND2XL U425 ( .A(\totalcoeffs[1] ), .B(\trailingones[0] ), .Y(n390) );
  OAI22XL U426 ( .A0(n366), .A1(n641), .B0(n579), .B1(n390), .Y(n367) );
  AOI31XL U427 ( .A0(n399), .A1(n719), .A2(n718), .B0(n367), .Y(n375) );
  NAND2XL U428 ( .A(n669), .B(\totalcoeffs[0] ), .Y(n602) );
  NOR2XL U429 ( .A(n602), .B(n667), .Y(n435) );
  NOR2XL U430 ( .A(n718), .B(\trailingones[1] ), .Y(n691) );
  NAND2XL U431 ( .A(n641), .B(n679), .Y(n503) );
  INVXL U432 ( .A(n503), .Y(n567) );
  INVXL U433 ( .A(n602), .Y(n459) );
  OAI21XL U434 ( .A0(n567), .A1(n459), .B0(n552), .Y(n368) );
  NOR2XL U435 ( .A(n641), .B(n718), .Y(n708) );
  AOI22XL U436 ( .A0(n691), .A1(n368), .B0(n708), .B1(n636), .Y(n371) );
  NOR2XL U437 ( .A(n679), .B(\totalcoeffs[0] ), .Y(n544) );
  NOR2XL U438 ( .A(\totalcoeffs[0] ), .B(n718), .Y(n554) );
  NOR2XL U439 ( .A(n718), .B(n550), .Y(n672) );
  INVXL U440 ( .A(n672), .Y(n429) );
  NAND2XL U441 ( .A(n429), .B(n667), .Y(n595) );
  INVXL U442 ( .A(n595), .Y(n436) );
  NOR2XL U443 ( .A(\ctable[0] ), .B(\ctable[1] ), .Y(n657) );
  OAI211XL U444 ( .A0(n544), .A1(n554), .B0(n436), .C0(n657), .Y(n370) );
  NAND2XL U445 ( .A(n718), .B(n619), .Y(n694) );
  INVXL U446 ( .A(n694), .Y(n607) );
  OAI21XL U447 ( .A0(n672), .A1(n607), .B0(n459), .Y(n369) );
  AOI31XL U448 ( .A0(n371), .A1(n370), .A2(n369), .B0(n689), .Y(n373) );
  AOI22XL U449 ( .A0(\totalcoeffs[0] ), .A1(n672), .B0(n691), .B1(n641), .Y(
        n499) );
  NAND2XL U450 ( .A(\ctable[0] ), .B(n568), .Y(n530) );
  OAI22XL U451 ( .A0(n499), .A1(n530), .B0(n703), .B1(n528), .Y(n372) );
  AOI211XL U452 ( .A0(n435), .A1(n610), .B0(n373), .C0(n372), .Y(n374) );
  OAI211XL U453 ( .A0(n376), .A1(n718), .B0(n375), .C0(n374), .Y(n389) );
  NAND2XL U454 ( .A(n550), .B(\totalcoeffs[2] ), .Y(n687) );
  INVXL U455 ( .A(n619), .Y(n642) );
  NAND2XL U456 ( .A(n610), .B(\trailingones[0] ), .Y(n547) );
  INVXL U457 ( .A(n547), .Y(n566) );
  NAND2XL U458 ( .A(\totalcoeffs[0] ), .B(n566), .Y(n522) );
  OAI222XL U459 ( .A0(n687), .A1(n377), .B0(n642), .B1(\totalcoeffs[2] ), .C0(
        n522), .C1(n429), .Y(n378) );
  INVXL U460 ( .A(n691), .Y(n553) );
  NOR2XL U461 ( .A(\totalcoeffs[2] ), .B(n553), .Y(n545) );
  AOI22XL U462 ( .A0(\ctable[2] ), .A1(n378), .B0(n545), .B1(n641), .Y(n379)
         );
  OAI31XL U463 ( .A0(\totalcoeffs[1] ), .A1(n610), .A2(n503), .B0(n379), .Y(
        n385) );
  NAND2XL U464 ( .A(n669), .B(n550), .Y(n675) );
  AOI22XL U465 ( .A0(\ctable[0] ), .A1(n719), .B0(n544), .B1(n675), .Y(n383)
         );
  INVXL U466 ( .A(n687), .Y(n573) );
  AOI21XL U467 ( .A0(n610), .A1(\trailingones[1] ), .B0(n573), .Y(n400) );
  NOR2XL U468 ( .A(n679), .B(n550), .Y(n656) );
  NOR2XL U469 ( .A(n619), .B(n656), .Y(n683) );
  INVXL U470 ( .A(n683), .Y(n622) );
  NAND2XL U471 ( .A(n550), .B(\totalcoeffs[0] ), .Y(n571) );
  NOR2XL U472 ( .A(\totalcoeffs[1] ), .B(\ctable[1] ), .Y(n678) );
  INVXL U473 ( .A(n678), .Y(n520) );
  NOR2XL U474 ( .A(n571), .B(n520), .Y(n698) );
  NOR2XL U475 ( .A(\ctable[0] ), .B(n679), .Y(n521) );
  INVXL U476 ( .A(n571), .Y(n690) );
  NAND2XL U477 ( .A(n690), .B(n566), .Y(n450) );
  AOI2BB2XL U478 ( .B0(n698), .B1(n521), .A0N(n450), .A1N(\ctable[1] ), .Y(
        n380) );
  NAND4XL U479 ( .A(\totalcoeffs[0] ), .B(\ctable[0] ), .C(\trailingones[0] ), 
        .D(n672), .Y(n620) );
  OAI211XL U480 ( .A0(n694), .A1(n669), .B0(n380), .C0(n620), .Y(n381) );
  AOI31XL U481 ( .A0(\ctable[1] ), .A1(n400), .A2(n622), .B0(n381), .Y(n382)
         );
  OAI21XL U482 ( .A0(n383), .A1(n610), .B0(n382), .Y(n384) );
  AOI22XL U483 ( .A0(n657), .A1(n385), .B0(n575), .B1(n384), .Y(n386) );
  NOR3XL U484 ( .A(\totalcoeffs[4] ), .B(\totalcoeffs[3] ), .C(n386), .Y(n388)
         );
  OAI21XL U485 ( .A0(\ctable[2] ), .A1(n493), .B0(n725), .Y(n387) );
  AOI211XL U486 ( .A0(n653), .A1(n389), .B0(n388), .C0(n387), .Y(
        \ctoken_len[0] ) );
  NAND2XL U487 ( .A(\totalcoeffs[2] ), .B(\trailingones[1] ), .Y(n585) );
  INVXL U488 ( .A(n585), .Y(n502) );
  INVXL U489 ( .A(n390), .Y(n611) );
  AOI22XL U490 ( .A0(n566), .A1(n708), .B0(n502), .B1(n611), .Y(n415) );
  NOR2XL U491 ( .A(\totalcoeffs[3] ), .B(\ctable[0] ), .Y(n582) );
  INVXL U492 ( .A(n582), .Y(n454) );
  INVXL U493 ( .A(n577), .Y(n533) );
  NOR2XL U494 ( .A(\totalcoeffs[2] ), .B(n533), .Y(n551) );
  AOI22XL U495 ( .A0(n551), .A1(n708), .B0(n498), .B1(n641), .Y(n398) );
  INVXL U496 ( .A(n568), .Y(n674) );
  NOR2XL U497 ( .A(n674), .B(n429), .Y(n453) );
  AOI31XL U498 ( .A0(\totalcoeffs[3] ), .A1(n637), .A2(n622), .B0(n453), .Y(
        n391) );
  OAI2BB1XL U499 ( .A0N(n619), .A1N(n681), .B0(n391), .Y(n393) );
  INVXL U500 ( .A(n544), .Y(n464) );
  OAI33XL U501 ( .A0(n429), .A1(\ctable[1] ), .A2(n464), .B0(n520), .B1(n656), 
        .B2(n690), .Y(n392) );
  AOI22XL U502 ( .A0(\ctable[1] ), .A1(n393), .B0(n681), .B1(n392), .Y(n397)
         );
  NOR2XL U503 ( .A(n641), .B(n667), .Y(n526) );
  OAI21XL U504 ( .A0(n526), .A1(n545), .B0(n597), .Y(n396) );
  NOR2XL U505 ( .A(\totalcoeffs[3] ), .B(\trailingones[0] ), .Y(n596) );
  OAI211XL U506 ( .A0(\ctable[1] ), .A1(n596), .B0(n394), .C0(n718), .Y(n395)
         );
  NAND4XL U507 ( .A(n398), .B(n397), .C(n396), .D(n395), .Y(n413) );
  INVXL U508 ( .A(n399), .Y(n448) );
  INVXL U509 ( .A(n657), .Y(n724) );
  INVXL U510 ( .A(n708), .Y(n570) );
  NOR3XL U511 ( .A(n448), .B(n724), .C(n570), .Y(n412) );
  NOR2XL U512 ( .A(n610), .B(n689), .Y(n601) );
  INVXL U513 ( .A(n601), .Y(n500) );
  NAND2XL U514 ( .A(\ctable[0] ), .B(\trailingones[1] ), .Y(n670) );
  NAND3BXL U515 ( .AN(n400), .B(n708), .C(n689), .Y(n401) );
  OAI21XL U516 ( .A0(n500), .A1(n670), .B0(n401), .Y(n408) );
  NOR2XL U517 ( .A(n689), .B(n669), .Y(n680) );
  OAI21XL U518 ( .A0(\totalcoeffs[2] ), .A1(n656), .B0(n503), .Y(n402) );
  NOR2XL U519 ( .A(n669), .B(n585), .Y(n661) );
  AOI22XL U520 ( .A0(n680), .A1(n402), .B0(n596), .B1(n661), .Y(n406) );
  NAND2XL U521 ( .A(n567), .B(n573), .Y(n480) );
  NAND2XL U522 ( .A(n601), .B(n619), .Y(n604) );
  INVXL U523 ( .A(n604), .Y(n447) );
  OAI21XL U524 ( .A0(n601), .A1(n622), .B0(\ctable[0] ), .Y(n403) );
  OAI21XL U525 ( .A0(n529), .A1(n403), .B0(n718), .Y(n404) );
  AOI22XL U526 ( .A0(\totalcoeffs[0] ), .A1(n447), .B0(n404), .B1(n645), .Y(
        n405) );
  AOI31XL U527 ( .A0(\totalcoeffs[1] ), .A1(n406), .A2(n480), .B0(n405), .Y(
        n407) );
  AOI21XL U528 ( .A0(\trailingones[0] ), .A1(n408), .B0(n407), .Y(n410) );
  NAND4XL U529 ( .A(\ctable[0] ), .B(n544), .C(n691), .D(n689), .Y(n409) );
  AOI21XL U530 ( .A0(n410), .A1(n409), .B0(\ctable[1] ), .Y(n411) );
  AOI211XL U531 ( .A0(n669), .A1(n413), .B0(n412), .C0(n411), .Y(n414) );
  OAI21XL U532 ( .A0(n415), .A1(n454), .B0(n414), .Y(n424) );
  NAND3XL U533 ( .A(\totalcoeffs[2] ), .B(n657), .C(n647), .Y(n722) );
  NOR3XL U534 ( .A(n656), .B(n718), .C(n722), .Y(n423) );
  NOR2XL U535 ( .A(\totalcoeffs[4] ), .B(n520), .Y(n635) );
  NOR2BXL U536 ( .AN(n635), .B(n503), .Y(n418) );
  NAND2XL U537 ( .A(n544), .B(n573), .Y(n416) );
  OAI21XL U538 ( .A0(n450), .A1(n575), .B0(n416), .Y(n417) );
  AOI22XL U539 ( .A0(n502), .A1(n418), .B0(n635), .B1(n417), .Y(n421) );
  NOR2XL U540 ( .A(\totalcoeffs[4] ), .B(\ctable[1] ), .Y(n660) );
  NAND4XL U541 ( .A(\totalcoeffs[1] ), .B(n619), .C(n660), .D(n575), .Y(n420)
         );
  NAND4XL U542 ( .A(\totalcoeffs[4] ), .B(n678), .C(n715), .D(n610), .Y(n419)
         );
  AOI31XL U543 ( .A0(n421), .A1(n420), .A2(n419), .B0(n454), .Y(n422) );
  AOI211XL U544 ( .A0(n653), .A1(n424), .B0(n423), .C0(n422), .Y(
        \ctoken_len[1] ) );
  NOR2XL U545 ( .A(\ctable[2] ), .B(n454), .Y(n458) );
  INVXL U546 ( .A(n552), .Y(n696) );
  NAND2XL U547 ( .A(n718), .B(\trailingones[1] ), .Y(n594) );
  INVXL U548 ( .A(n594), .Y(n701) );
  NOR2XL U549 ( .A(n703), .B(\ctable[0] ), .Y(n658) );
  INVXL U550 ( .A(n658), .Y(n692) );
  AOI211XL U551 ( .A0(n544), .A1(n553), .B0(n701), .C0(n692), .Y(n425) );
  AOI31XL U552 ( .A0(\totalcoeffs[1] ), .A1(n696), .A2(n464), .B0(n425), .Y(
        n427) );
  NAND2XL U553 ( .A(\ctable[0] ), .B(n641), .Y(n523) );
  NAND4XL U554 ( .A(n566), .B(n701), .C(n703), .D(n523), .Y(n426) );
  AOI21XL U555 ( .A0(n427), .A1(n426), .B0(n689), .Y(n446) );
  INVXL U556 ( .A(n680), .Y(n608) );
  OAI211XL U557 ( .A0(\ctable[0] ), .A1(n544), .B0(n691), .C0(n608), .Y(n428)
         );
  OAI21XL U558 ( .A0(n429), .A1(n454), .B0(n428), .Y(n443) );
  NOR2XL U559 ( .A(\totalcoeffs[3] ), .B(n550), .Y(n618) );
  NOR2XL U560 ( .A(\totalcoeffs[3] ), .B(n610), .Y(n623) );
  OAI21XL U561 ( .A0(\totalcoeffs[1] ), .A1(\ctable[0] ), .B0(n436), .Y(n430)
         );
  AOI22XL U562 ( .A0(n618), .A1(n554), .B0(n623), .B1(n430), .Y(n434) );
  NOR2XL U563 ( .A(\totalcoeffs[2] ), .B(n669), .Y(n684) );
  AOI22XL U564 ( .A0(n529), .A1(n669), .B0(n684), .B1(n718), .Y(n431) );
  NOR3XL U565 ( .A(n618), .B(n431), .C(n546), .Y(n432) );
  AOI31XL U566 ( .A0(n684), .A1(n546), .A2(n641), .B0(n432), .Y(n433) );
  AOI21XL U567 ( .A0(n434), .A1(n433), .B0(\trailingones[0] ), .Y(n442) );
  INVXL U568 ( .A(n675), .Y(n659) );
  INVXL U569 ( .A(n522), .Y(n438) );
  AOI22XL U570 ( .A0(\trailingones[0] ), .A1(n435), .B0(n659), .B1(n438), .Y(
        n440) );
  NOR3XL U571 ( .A(n436), .B(n547), .C(n608), .Y(n437) );
  AOI31XL U572 ( .A0(n546), .A1(\ctable[0] ), .A2(n438), .B0(n437), .Y(n439)
         );
  OAI21XL U573 ( .A0(\totalcoeffs[3] ), .A1(n440), .B0(n439), .Y(n441) );
  AOI211XL U574 ( .A0(\totalcoeffs[2] ), .A1(n443), .B0(n442), .C0(n441), .Y(
        n444) );
  OAI22XL U575 ( .A0(\ctable[1] ), .A1(n444), .B0(n692), .B1(n500), .Y(n445)
         );
  AOI211XL U576 ( .A0(n447), .A1(n459), .B0(n446), .C0(n445), .Y(n456) );
  NAND2XL U577 ( .A(n641), .B(n550), .Y(n586) );
  INVXL U578 ( .A(n586), .Y(n532) );
  NAND2XL U579 ( .A(n674), .B(n448), .Y(n449) );
  AOI22XL U580 ( .A0(n502), .A1(n567), .B0(n532), .B1(n449), .Y(n451) );
  AOI21XL U581 ( .A0(n451), .A1(n450), .B0(n520), .Y(n452) );
  AOI31XL U582 ( .A0(n453), .A1(n641), .A2(n703), .B0(n452), .Y(n455) );
  OAI22XL U583 ( .A0(\ctable[2] ), .A1(n456), .B0(n455), .B1(n454), .Y(n457)
         );
  AOI22XL U584 ( .A0(n458), .A1(n549), .B0(n634), .B1(n457), .Y(
        \ctoken_len[2] ) );
  NOR2XL U585 ( .A(\ctable[1] ), .B(n500), .Y(n700) );
  AOI21XL U586 ( .A0(n459), .A1(n700), .B0(\ctable[2] ), .Y(n469) );
  INVXL U587 ( .A(n469), .Y(n478) );
  NOR2XL U588 ( .A(n634), .B(n460), .Y(n461) );
  AOI22XL U589 ( .A0(n461), .A1(n724), .B0(n634), .B1(n460), .Y(n477) );
  INVXL U590 ( .A(n656), .Y(n466) );
  AOI21XL U591 ( .A0(n669), .A1(n466), .B0(n619), .Y(n463) );
  AOI22XL U592 ( .A0(n670), .A1(n703), .B0(n533), .B1(n464), .Y(n462) );
  AOI22XL U593 ( .A0(n623), .A1(n463), .B0(n681), .B1(n462), .Y(n475) );
  AOI21XL U594 ( .A0(n659), .A1(n464), .B0(n697), .Y(n465) );
  AOI31XL U595 ( .A0(n657), .A1(n601), .A2(n466), .B0(n465), .Y(n470) );
  OAI21XL U596 ( .A0(n679), .A1(n670), .B0(n703), .Y(n467) );
  AOI22XL U597 ( .A0(n551), .A1(n544), .B0(n689), .B1(n467), .Y(n468) );
  AOI31XL U598 ( .A0(n470), .A1(n469), .A2(n468), .B0(n718), .Y(n473) );
  NAND2XL U599 ( .A(n623), .B(n641), .Y(n505) );
  OAI21XL U600 ( .A0(\ctable[2] ), .A1(n588), .B0(n505), .Y(n471) );
  OAI21XL U601 ( .A0(n715), .A1(n471), .B0(n493), .Y(n472) );
  AOI211XL U602 ( .A0(n623), .A1(\ctable[1] ), .B0(n473), .C0(n472), .Y(n474)
         );
  OAI21XL U603 ( .A0(\totalcoeffs[1] ), .A1(n475), .B0(n474), .Y(n476) );
  AOI211XL U604 ( .A0(n619), .A1(n478), .B0(n477), .C0(n476), .Y(
        \ctoken_len[3] ) );
  NOR2XL U605 ( .A(n641), .B(n675), .Y(n479) );
  NOR2XL U606 ( .A(n697), .B(n570), .Y(n589) );
  AOI22XL U607 ( .A0(n529), .A1(n479), .B0(n521), .B1(n589), .Y(n489) );
  NAND4XL U608 ( .A(n582), .B(n544), .C(n573), .D(n718), .Y(n488) );
  NAND2XL U609 ( .A(n718), .B(n571), .Y(n721) );
  INVXL U610 ( .A(n480), .Y(n484) );
  AOI22XL U611 ( .A0(\totalcoeffs[1] ), .A1(n573), .B0(\ctable[0] ), .B1(n532), 
        .Y(n482) );
  NAND2XL U612 ( .A(n701), .B(n697), .Y(n693) );
  NAND3XL U613 ( .A(\totalcoeffs[0] ), .B(\totalcoeffs[3] ), .C(n718), .Y(n481) );
  AOI31XL U614 ( .A0(n482), .A1(n693), .A2(n481), .B0(\trailingones[0] ), .Y(
        n483) );
  AOI211XL U615 ( .A0(\totalcoeffs[1] ), .A1(n596), .B0(n484), .C0(n483), .Y(
        n485) );
  OAI2BB1XL U616 ( .A0N(\trailingones[1] ), .A1N(n589), .B0(n485), .Y(n486) );
  AOI31XL U617 ( .A0(n568), .A1(n553), .A2(n721), .B0(n486), .Y(n487) );
  AOI32XL U618 ( .A0(n489), .A1(\ctable[2] ), .A2(n488), .B0(n487), .B1(n575), 
        .Y(n490) );
  AOI31XL U619 ( .A0(\totalcoeffs[0] ), .A1(n659), .A2(n588), .B0(n490), .Y(
        n519) );
  INVXL U620 ( .A(n660), .Y(n630) );
  AOI21XL U621 ( .A0(n660), .A1(n719), .B0(n635), .Y(n491) );
  NOR2XL U622 ( .A(n674), .B(n491), .Y(n517) );
  INVXL U623 ( .A(n493), .Y(n682) );
  AOI22XL U624 ( .A0(n682), .A1(n544), .B0(n492), .B1(n493), .Y(n495) );
  NAND4XL U625 ( .A(n619), .B(n641), .C(n724), .D(n493), .Y(n494) );
  OAI21XL U626 ( .A0(n634), .A1(n495), .B0(n494), .Y(n513) );
  AOI22XL U627 ( .A0(n681), .A1(n701), .B0(n502), .B1(n689), .Y(n496) );
  OAI21XL U628 ( .A0(n553), .A1(n697), .B0(n496), .Y(n497) );
  AOI22XL U629 ( .A0(n529), .A1(n607), .B0(n597), .B1(n497), .Y(n511) );
  AOI22XL U630 ( .A0(n582), .A1(n607), .B0(n658), .B1(n498), .Y(n510) );
  AOI211XL U631 ( .A0(n500), .A1(n697), .B0(n499), .C0(n679), .Y(n508) );
  OAI21XL U632 ( .A0(n697), .A1(n690), .B0(n597), .Y(n501) );
  INVXL U633 ( .A(n501), .Y(n507) );
  AOI221XL U634 ( .A0(\totalcoeffs[1] ), .A1(\totalcoeffs[3] ), .B0(n719), 
        .B1(\totalcoeffs[3] ), .C0(n502), .Y(n504) );
  OAI222XL U635 ( .A0(n505), .A1(n594), .B0(\trailingones[0] ), .B1(n504), 
        .C0(n718), .C1(n503), .Y(n506) );
  OAI32XL U636 ( .A0(n669), .A1(n508), .A2(n507), .B0(\ctable[0] ), .B1(n506), 
        .Y(n509) );
  OAI211XL U637 ( .A0(\totalcoeffs[0] ), .A1(n511), .B0(n510), .C0(n509), .Y(
        n512) );
  AOI22XL U638 ( .A0(n588), .A1(n513), .B0(n634), .B1(n512), .Y(n515) );
  NAND4XL U639 ( .A(n690), .B(n696), .C(n665), .D(n718), .Y(n514) );
  AOI21XL U640 ( .A0(n515), .A1(n514), .B0(\ctable[2] ), .Y(n516) );
  AOI31XL U641 ( .A0(n582), .A1(n594), .A2(n517), .B0(n516), .Y(n518) );
  OAI21XL U642 ( .A0(n519), .A1(n630), .B0(n518), .Y(\coeff_token[0] ) );
  NAND4XL U643 ( .A(n659), .B(n610), .C(n520), .D(n570), .Y(n543) );
  NOR2XL U644 ( .A(n521), .B(n596), .Y(n688) );
  AOI31XL U645 ( .A0(n602), .A1(n523), .A2(n522), .B0(n553), .Y(n525) );
  AOI21XL U646 ( .A0(n610), .A1(n608), .B0(n586), .Y(n524) );
  AOI211XL U647 ( .A0(n526), .A1(n688), .B0(n525), .C0(n524), .Y(n527) );
  OAI21XL U648 ( .A0(n669), .A1(n528), .B0(n527), .Y(n541) );
  AOI211XL U649 ( .A0(n529), .A1(n570), .B0(n669), .C0(n533), .Y(n540) );
  INVXL U650 ( .A(n530), .Y(n699) );
  NAND2XL U651 ( .A(\totalcoeffs[0] ), .B(\trailingones[0] ), .Y(n535) );
  INVXL U652 ( .A(n535), .Y(n531) );
  AOI22XL U653 ( .A0(n532), .A1(n699), .B0(n531), .B1(n661), .Y(n538) );
  INVXL U654 ( .A(n636), .Y(n536) );
  AOI211XL U655 ( .A0(\totalcoeffs[0] ), .A1(n679), .B0(n610), .C0(n533), .Y(
        n534) );
  AOI31XL U656 ( .A0(n696), .A1(n536), .A2(n535), .B0(n534), .Y(n537) );
  AOI211XL U657 ( .A0(n538), .A1(n537), .B0(\totalcoeffs[1] ), .C0(
        \totalcoeffs[3] ), .Y(n539) );
  AOI211XL U658 ( .A0(n703), .A1(n541), .B0(n540), .C0(n539), .Y(n542) );
  OAI21XL U659 ( .A0(n544), .A1(n543), .B0(n542), .Y(n565) );
  AOI21XL U660 ( .A0(n597), .A1(n546), .B0(n545), .Y(n548) );
  OAI22XL U661 ( .A0(\ctable[0] ), .A1(n548), .B0(n675), .B1(n547), .Y(n564)
         );
  AOI22XL U662 ( .A0(\totalcoeffs[1] ), .A1(n619), .B0(\trailingones[0] ), 
        .B1(n573), .Y(n562) );
  INVXL U663 ( .A(n549), .Y(n561) );
  NAND2XL U664 ( .A(n669), .B(n679), .Y(n606) );
  AOI31XL U665 ( .A0(n703), .A1(n550), .A2(n606), .B0(n577), .Y(n560) );
  NOR2XL U666 ( .A(\totalcoeffs[0] ), .B(n553), .Y(n558) );
  AOI21XL U667 ( .A0(n566), .A1(n669), .B0(n551), .Y(n556) );
  NOR3XL U668 ( .A(n679), .B(n553), .C(n552), .Y(n613) );
  AOI31XL U669 ( .A0(n554), .A1(n684), .A2(n636), .B0(n613), .Y(n555) );
  OAI31XL U670 ( .A0(n597), .A1(n556), .A2(n570), .B0(n555), .Y(n557) );
  AOI31XL U671 ( .A0(n597), .A1(n558), .A2(n669), .B0(n557), .Y(n559) );
  OAI222XL U672 ( .A0(n630), .A1(n562), .B0(n561), .B1(n560), .C0(n559), .C1(
        \totalcoeffs[4] ), .Y(n563) );
  AOI222XL U673 ( .A0(n634), .A1(n565), .B0(n564), .B1(n665), .C0(n563), .C1(
        n689), .Y(n584) );
  NAND2XL U674 ( .A(n566), .B(n691), .Y(n603) );
  INVXL U675 ( .A(n603), .Y(n614) );
  AOI22XL U676 ( .A0(n568), .A1(n660), .B0(n567), .B1(n635), .Y(n569) );
  AOI31XL U677 ( .A0(n610), .A1(n571), .A2(n570), .B0(n569), .Y(n572) );
  AOI21XL U678 ( .A0(n660), .A1(n614), .B0(n572), .Y(n576) );
  NAND3XL U679 ( .A(n635), .B(n573), .C(n641), .Y(n574) );
  OAI21XL U680 ( .A0(n576), .A1(n575), .B0(n574), .Y(n581) );
  AOI22XL U681 ( .A0(\totalcoeffs[2] ), .A1(n577), .B0(n661), .B1(n679), .Y(
        n578) );
  OAI32XL U682 ( .A0(\totalcoeffs[1] ), .A1(n674), .A2(n579), .B0(n578), .B1(
        n718), .Y(n580) );
  AOI22XL U683 ( .A0(n582), .A1(n581), .B0(n647), .B1(n580), .Y(n583) );
  OAI21XL U684 ( .A0(\ctable[2] ), .A1(n584), .B0(n583), .Y(\coeff_token[1] )
         );
  NOR2XL U685 ( .A(\totalcoeffs[3] ), .B(n585), .Y(n593) );
  NOR3XL U686 ( .A(n718), .B(n586), .C(n697), .Y(n587) );
  AOI31XL U687 ( .A0(n690), .A1(n588), .A2(n679), .B0(n587), .Y(n591) );
  NAND3XL U688 ( .A(\ctable[2] ), .B(n589), .C(n656), .Y(n590) );
  AOI21XL U689 ( .A0(n591), .A1(n590), .B0(\totalcoeffs[4] ), .Y(n592) );
  AOI31XL U690 ( .A0(n593), .A1(\totalcoeffs[1] ), .A2(n653), .B0(n592), .Y(
        n655) );
  AOI22XL U691 ( .A0(n596), .A1(n595), .B0(n597), .B1(n594), .Y(n599) );
  AOI22XL U692 ( .A0(\trailingones[0] ), .A1(n687), .B0(n597), .B1(n718), .Y(
        n598) );
  OAI22XL U693 ( .A0(\totalcoeffs[2] ), .A1(n599), .B0(n598), .B1(n689), .Y(
        n600) );
  AOI31XL U694 ( .A0(\ctable[1] ), .A1(n672), .A2(n601), .B0(n600), .Y(n605)
         );
  AOI31XL U695 ( .A0(n605), .A1(n604), .A2(n603), .B0(n602), .Y(n652) );
  AOI22XL U696 ( .A0(n658), .A1(n607), .B0(n691), .B1(n606), .Y(n617) );
  NOR2XL U697 ( .A(\trailingones[0] ), .B(n703), .Y(n627) );
  NOR3XL U698 ( .A(\totalcoeffs[1] ), .B(n679), .C(n608), .Y(n609) );
  AOI31XL U699 ( .A0(n618), .A1(\totalcoeffs[1] ), .A2(n627), .B0(n609), .Y(
        n616) );
  AOI211XL U700 ( .A0(n611), .A1(n703), .B0(n669), .C0(n610), .Y(n612) );
  AOI211XL U701 ( .A0(\ctable[0] ), .A1(n614), .B0(n613), .C0(n612), .Y(n615)
         );
  OAI211XL U702 ( .A0(\totalcoeffs[3] ), .A1(n617), .B0(n616), .C0(n615), .Y(
        n633) );
  NOR2XL U703 ( .A(\totalcoeffs[0] ), .B(n618), .Y(n625) );
  AOI21XL U704 ( .A0(n619), .A1(\ctable[0] ), .B0(n625), .Y(n621) );
  OAI21XL U705 ( .A0(n621), .A1(n718), .B0(n620), .Y(n626) );
  NAND2XL U706 ( .A(n667), .B(n622), .Y(n624) );
  AOI222XL U707 ( .A0(n626), .A1(n689), .B0(n625), .B1(n636), .C0(n624), .C1(
        n623), .Y(n631) );
  AOI2BB1XL U708 ( .A0N(n656), .A1N(n627), .B0(\ctable[0] ), .Y(n629) );
  OAI22XL U709 ( .A0(n631), .A1(n630), .B0(n629), .B1(n628), .Y(n632) );
  AOI31XL U710 ( .A0(n634), .A1(n641), .A2(n633), .B0(n632), .Y(n640) );
  NAND4XL U711 ( .A(\totalcoeffs[0] ), .B(n635), .C(n656), .D(n697), .Y(n639)
         );
  NAND3XL U712 ( .A(n637), .B(n665), .C(n636), .Y(n638) );
  AOI31XL U713 ( .A0(n640), .A1(n639), .A2(n638), .B0(\ctable[2] ), .Y(n651)
         );
  AOI22XL U714 ( .A0(n678), .A1(n647), .B0(n657), .B1(n653), .Y(n643) );
  NOR3XL U715 ( .A(n643), .B(n642), .C(n641), .Y(n644) );
  AOI21XL U716 ( .A0(n647), .A1(n719), .B0(n644), .Y(n649) );
  OAI21XL U717 ( .A0(\totalcoeffs[0] ), .A1(n674), .B0(n645), .Y(n646) );
  NAND3XL U718 ( .A(n647), .B(\ctable[1] ), .C(n646), .Y(n648) );
  OAI21XL U719 ( .A0(\totalcoeffs[2] ), .A1(n649), .B0(n648), .Y(n650) );
  AOI211XL U720 ( .A0(n653), .A1(n652), .B0(n651), .C0(n650), .Y(n654) );
  OAI21XL U721 ( .A0(n655), .A1(n724), .B0(n654), .Y(\coeff_token[2] ) );
  AOI21XL U722 ( .A0(n657), .A1(n656), .B0(n682), .Y(n717) );
  AOI21XL U723 ( .A0(\totalcoeffs[2] ), .A1(n659), .B0(n658), .Y(n663) );
  AOI22XL U724 ( .A0(n661), .A1(n660), .B0(n665), .B1(n703), .Y(n662) );
  OAI32XL U725 ( .A0(\trailingones[0] ), .A1(\totalcoeffs[4] ), .A2(n663), 
        .B0(n662), .B1(n679), .Y(n664) );
  AOI21XL U726 ( .A0(n665), .A1(n669), .B0(n664), .Y(n668) );
  OAI22XL U727 ( .A0(n668), .A1(n718), .B0(n667), .B1(n666), .Y(n714) );
  NOR2XL U728 ( .A(n669), .B(n679), .Y(n671) );
  OAI21XL U729 ( .A0(n672), .A1(n671), .B0(n670), .Y(n673) );
  AOI21XL U730 ( .A0(n674), .A1(n673), .B0(\ctable[1] ), .Y(n677) );
  NOR2XL U731 ( .A(\totalcoeffs[2] ), .B(n675), .Y(n676) );
  AOI211XL U732 ( .A0(n678), .A1(n679), .B0(n677), .C0(n676), .Y(n712) );
  AOI22XL U733 ( .A0(n680), .A1(n679), .B0(\ctable[1] ), .B1(n689), .Y(n686)
         );
  AOI211XL U734 ( .A0(n684), .A1(n683), .B0(n682), .C0(n681), .Y(n685) );
  OAI211XL U735 ( .A0(n688), .A1(n687), .B0(n686), .C0(n685), .Y(n707) );
  AOI22XL U736 ( .A0(n691), .A1(\trailingones[0] ), .B0(n690), .B1(n689), .Y(
        n695) );
  AOI31XL U737 ( .A0(n695), .A1(n694), .A2(n693), .B0(n692), .Y(n706) );
  AOI21XL U738 ( .A0(n718), .A1(n697), .B0(n696), .Y(n704) );
  AOI22XL U739 ( .A0(n701), .A1(n700), .B0(n699), .B1(n698), .Y(n702) );
  OAI31XL U740 ( .A0(\totalcoeffs[0] ), .A1(n704), .A2(n703), .B0(n702), .Y(
        n705) );
  AOI211XL U741 ( .A0(n708), .A1(n707), .B0(n706), .C0(n705), .Y(n710) );
  OAI22XL U742 ( .A0(n712), .A1(n711), .B0(n710), .B1(n709), .Y(n713) );
  AOI21XL U743 ( .A0(n715), .A1(n714), .B0(n713), .Y(n716) );
  OAI21XL U744 ( .A0(n717), .A1(n725), .B0(n716), .Y(\coeff_token[3] ) );
  OAI21XL U745 ( .A0(n719), .A1(n718), .B0(\trailingones[0] ), .Y(n720) );
  NAND3BXL U746 ( .AN(n722), .B(n721), .C(n720), .Y(n723) );
  OAI21XL U747 ( .A0(n725), .A1(n724), .B0(n723), .Y(\ctoken_len[4] ) );
endmodule

