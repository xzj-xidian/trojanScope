/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Sun Sep 15 23:13:03 2024
/////////////////////////////////////////////////////////////


module dec ( \count[0] , \count[1] , \count[2] , \count[3] , \count[4] , 
        \count[5] , \count[6] , \count[7] , \selectp1[0] , \selectp1[1] , 
        \selectp1[2] , \selectp1[3] , \selectp1[4] , \selectp1[5] , 
        \selectp1[6] , \selectp1[7] , \selectp1[8] , \selectp1[9] , 
        \selectp1[10] , \selectp1[11] , \selectp1[12] , \selectp1[13] , 
        \selectp1[14] , \selectp1[15] , \selectp1[16] , \selectp1[17] , 
        \selectp1[18] , \selectp1[19] , \selectp1[20] , \selectp1[21] , 
        \selectp1[22] , \selectp1[23] , \selectp1[24] , \selectp1[25] , 
        \selectp1[26] , \selectp1[27] , \selectp1[28] , \selectp1[29] , 
        \selectp1[30] , \selectp1[31] , \selectp1[32] , \selectp1[33] , 
        \selectp1[34] , \selectp1[35] , \selectp1[36] , \selectp1[37] , 
        \selectp1[38] , \selectp1[39] , \selectp1[40] , \selectp1[41] , 
        \selectp1[42] , \selectp1[43] , \selectp1[44] , \selectp1[45] , 
        \selectp1[46] , \selectp1[47] , \selectp1[48] , \selectp1[49] , 
        \selectp1[50] , \selectp1[51] , \selectp1[52] , \selectp1[53] , 
        \selectp1[54] , \selectp1[55] , \selectp1[56] , \selectp1[57] , 
        \selectp1[58] , \selectp1[59] , \selectp1[60] , \selectp1[61] , 
        \selectp1[62] , \selectp1[63] , \selectp1[64] , \selectp1[65] , 
        \selectp1[66] , \selectp1[67] , \selectp1[68] , \selectp1[69] , 
        \selectp1[70] , \selectp1[71] , \selectp1[72] , \selectp1[73] , 
        \selectp1[74] , \selectp1[75] , \selectp1[76] , \selectp1[77] , 
        \selectp1[78] , \selectp1[79] , \selectp1[80] , \selectp1[81] , 
        \selectp1[82] , \selectp1[83] , \selectp1[84] , \selectp1[85] , 
        \selectp1[86] , \selectp1[87] , \selectp1[88] , \selectp1[89] , 
        \selectp1[90] , \selectp1[91] , \selectp1[92] , \selectp1[93] , 
        \selectp1[94] , \selectp1[95] , \selectp1[96] , \selectp1[97] , 
        \selectp1[98] , \selectp1[99] , \selectp1[100] , \selectp1[101] , 
        \selectp1[102] , \selectp1[103] , \selectp1[104] , \selectp1[105] , 
        \selectp1[106] , \selectp1[107] , \selectp1[108] , \selectp1[109] , 
        \selectp1[110] , \selectp1[111] , \selectp1[112] , \selectp1[113] , 
        \selectp1[114] , \selectp1[115] , \selectp1[116] , \selectp1[117] , 
        \selectp1[118] , \selectp1[119] , \selectp1[120] , \selectp1[121] , 
        \selectp1[122] , \selectp1[123] , \selectp1[124] , \selectp1[125] , 
        \selectp1[126] , \selectp1[127] , \selectp2[0] , \selectp2[1] , 
        \selectp2[2] , \selectp2[3] , \selectp2[4] , \selectp2[5] , 
        \selectp2[6] , \selectp2[7] , \selectp2[8] , \selectp2[9] , 
        \selectp2[10] , \selectp2[11] , \selectp2[12] , \selectp2[13] , 
        \selectp2[14] , \selectp2[15] , \selectp2[16] , \selectp2[17] , 
        \selectp2[18] , \selectp2[19] , \selectp2[20] , \selectp2[21] , 
        \selectp2[22] , \selectp2[23] , \selectp2[24] , \selectp2[25] , 
        \selectp2[26] , \selectp2[27] , \selectp2[28] , \selectp2[29] , 
        \selectp2[30] , \selectp2[31] , \selectp2[32] , \selectp2[33] , 
        \selectp2[34] , \selectp2[35] , \selectp2[36] , \selectp2[37] , 
        \selectp2[38] , \selectp2[39] , \selectp2[40] , \selectp2[41] , 
        \selectp2[42] , \selectp2[43] , \selectp2[44] , \selectp2[45] , 
        \selectp2[46] , \selectp2[47] , \selectp2[48] , \selectp2[49] , 
        \selectp2[50] , \selectp2[51] , \selectp2[52] , \selectp2[53] , 
        \selectp2[54] , \selectp2[55] , \selectp2[56] , \selectp2[57] , 
        \selectp2[58] , \selectp2[59] , \selectp2[60] , \selectp2[61] , 
        \selectp2[62] , \selectp2[63] , \selectp2[64] , \selectp2[65] , 
        \selectp2[66] , \selectp2[67] , \selectp2[68] , \selectp2[69] , 
        \selectp2[70] , \selectp2[71] , \selectp2[72] , \selectp2[73] , 
        \selectp2[74] , \selectp2[75] , \selectp2[76] , \selectp2[77] , 
        \selectp2[78] , \selectp2[79] , \selectp2[80] , \selectp2[81] , 
        \selectp2[82] , \selectp2[83] , \selectp2[84] , \selectp2[85] , 
        \selectp2[86] , \selectp2[87] , \selectp2[88] , \selectp2[89] , 
        \selectp2[90] , \selectp2[91] , \selectp2[92] , \selectp2[93] , 
        \selectp2[94] , \selectp2[95] , \selectp2[96] , \selectp2[97] , 
        \selectp2[98] , \selectp2[99] , \selectp2[100] , \selectp2[101] , 
        \selectp2[102] , \selectp2[103] , \selectp2[104] , \selectp2[105] , 
        \selectp2[106] , \selectp2[107] , \selectp2[108] , \selectp2[109] , 
        \selectp2[110] , \selectp2[111] , \selectp2[112] , \selectp2[113] , 
        \selectp2[114] , \selectp2[115] , \selectp2[116] , \selectp2[117] , 
        \selectp2[118] , \selectp2[119] , \selectp2[120] , \selectp2[121] , 
        \selectp2[122] , \selectp2[123] , \selectp2[124] , \selectp2[125] , 
        \selectp2[126] , \selectp2[127]  );
  input \count[0] , \count[1] , \count[2] , \count[3] , \count[4] , \count[5] ,
         \count[6] , \count[7] ;
  output \selectp1[0] , \selectp1[1] , \selectp1[2] , \selectp1[3] ,
         \selectp1[4] , \selectp1[5] , \selectp1[6] , \selectp1[7] ,
         \selectp1[8] , \selectp1[9] , \selectp1[10] , \selectp1[11] ,
         \selectp1[12] , \selectp1[13] , \selectp1[14] , \selectp1[15] ,
         \selectp1[16] , \selectp1[17] , \selectp1[18] , \selectp1[19] ,
         \selectp1[20] , \selectp1[21] , \selectp1[22] , \selectp1[23] ,
         \selectp1[24] , \selectp1[25] , \selectp1[26] , \selectp1[27] ,
         \selectp1[28] , \selectp1[29] , \selectp1[30] , \selectp1[31] ,
         \selectp1[32] , \selectp1[33] , \selectp1[34] , \selectp1[35] ,
         \selectp1[36] , \selectp1[37] , \selectp1[38] , \selectp1[39] ,
         \selectp1[40] , \selectp1[41] , \selectp1[42] , \selectp1[43] ,
         \selectp1[44] , \selectp1[45] , \selectp1[46] , \selectp1[47] ,
         \selectp1[48] , \selectp1[49] , \selectp1[50] , \selectp1[51] ,
         \selectp1[52] , \selectp1[53] , \selectp1[54] , \selectp1[55] ,
         \selectp1[56] , \selectp1[57] , \selectp1[58] , \selectp1[59] ,
         \selectp1[60] , \selectp1[61] , \selectp1[62] , \selectp1[63] ,
         \selectp1[64] , \selectp1[65] , \selectp1[66] , \selectp1[67] ,
         \selectp1[68] , \selectp1[69] , \selectp1[70] , \selectp1[71] ,
         \selectp1[72] , \selectp1[73] , \selectp1[74] , \selectp1[75] ,
         \selectp1[76] , \selectp1[77] , \selectp1[78] , \selectp1[79] ,
         \selectp1[80] , \selectp1[81] , \selectp1[82] , \selectp1[83] ,
         \selectp1[84] , \selectp1[85] , \selectp1[86] , \selectp1[87] ,
         \selectp1[88] , \selectp1[89] , \selectp1[90] , \selectp1[91] ,
         \selectp1[92] , \selectp1[93] , \selectp1[94] , \selectp1[95] ,
         \selectp1[96] , \selectp1[97] , \selectp1[98] , \selectp1[99] ,
         \selectp1[100] , \selectp1[101] , \selectp1[102] , \selectp1[103] ,
         \selectp1[104] , \selectp1[105] , \selectp1[106] , \selectp1[107] ,
         \selectp1[108] , \selectp1[109] , \selectp1[110] , \selectp1[111] ,
         \selectp1[112] , \selectp1[113] , \selectp1[114] , \selectp1[115] ,
         \selectp1[116] , \selectp1[117] , \selectp1[118] , \selectp1[119] ,
         \selectp1[120] , \selectp1[121] , \selectp1[122] , \selectp1[123] ,
         \selectp1[124] , \selectp1[125] , \selectp1[126] , \selectp1[127] ,
         \selectp2[0] , \selectp2[1] , \selectp2[2] , \selectp2[3] ,
         \selectp2[4] , \selectp2[5] , \selectp2[6] , \selectp2[7] ,
         \selectp2[8] , \selectp2[9] , \selectp2[10] , \selectp2[11] ,
         \selectp2[12] , \selectp2[13] , \selectp2[14] , \selectp2[15] ,
         \selectp2[16] , \selectp2[17] , \selectp2[18] , \selectp2[19] ,
         \selectp2[20] , \selectp2[21] , \selectp2[22] , \selectp2[23] ,
         \selectp2[24] , \selectp2[25] , \selectp2[26] , \selectp2[27] ,
         \selectp2[28] , \selectp2[29] , \selectp2[30] , \selectp2[31] ,
         \selectp2[32] , \selectp2[33] , \selectp2[34] , \selectp2[35] ,
         \selectp2[36] , \selectp2[37] , \selectp2[38] , \selectp2[39] ,
         \selectp2[40] , \selectp2[41] , \selectp2[42] , \selectp2[43] ,
         \selectp2[44] , \selectp2[45] , \selectp2[46] , \selectp2[47] ,
         \selectp2[48] , \selectp2[49] , \selectp2[50] , \selectp2[51] ,
         \selectp2[52] , \selectp2[53] , \selectp2[54] , \selectp2[55] ,
         \selectp2[56] , \selectp2[57] , \selectp2[58] , \selectp2[59] ,
         \selectp2[60] , \selectp2[61] , \selectp2[62] , \selectp2[63] ,
         \selectp2[64] , \selectp2[65] , \selectp2[66] , \selectp2[67] ,
         \selectp2[68] , \selectp2[69] , \selectp2[70] , \selectp2[71] ,
         \selectp2[72] , \selectp2[73] , \selectp2[74] , \selectp2[75] ,
         \selectp2[76] , \selectp2[77] , \selectp2[78] , \selectp2[79] ,
         \selectp2[80] , \selectp2[81] , \selectp2[82] , \selectp2[83] ,
         \selectp2[84] , \selectp2[85] , \selectp2[86] , \selectp2[87] ,
         \selectp2[88] , \selectp2[89] , \selectp2[90] , \selectp2[91] ,
         \selectp2[92] , \selectp2[93] , \selectp2[94] , \selectp2[95] ,
         \selectp2[96] , \selectp2[97] , \selectp2[98] , \selectp2[99] ,
         \selectp2[100] , \selectp2[101] , \selectp2[102] , \selectp2[103] ,
         \selectp2[104] , \selectp2[105] , \selectp2[106] , \selectp2[107] ,
         \selectp2[108] , \selectp2[109] , \selectp2[110] , \selectp2[111] ,
         \selectp2[112] , \selectp2[113] , \selectp2[114] , \selectp2[115] ,
         \selectp2[116] , \selectp2[117] , \selectp2[118] , \selectp2[119] ,
         \selectp2[120] , \selectp2[121] , \selectp2[122] , \selectp2[123] ,
         \selectp2[124] , \selectp2[125] , \selectp2[126] , \selectp2[127] ;
  wire   n54, n55, n56, n57, n58, n59, n60, n61, n62, n63, n64, n65, n66, n67,
         n68, n69, n70, n71, n72, n73, n74, n75, n76, n77, n78, n79, n80, n81,
         n82, n83, n84, n85, n86, n87, n88, n89, n90, n91, n92, n93, n94, n95,
         n96, n97, n98, n99, n100, n101, n102, n103, n104, n105, n106, n107,
         n108, n109;

  INVXL U310 ( .A(\count[0] ), .Y(n56) );
  INVXL U311 ( .A(\count[1] ), .Y(n54) );
  NOR2XL U312 ( .A(n56), .B(n54), .Y(n62) );
  INVXL U313 ( .A(\count[2] ), .Y(n60) );
  INVXL U314 ( .A(\count[3] ), .Y(n58) );
  NOR2XL U315 ( .A(n60), .B(n58), .Y(n57) );
  NAND2XL U316 ( .A(n62), .B(n57), .Y(n93) );
  INVXL U317 ( .A(\count[4] ), .Y(n69) );
  INVXL U318 ( .A(\count[5] ), .Y(n67) );
  NOR2XL U319 ( .A(n69), .B(n67), .Y(n84) );
  INVXL U320 ( .A(\count[6] ), .Y(n55) );
  NOR2XL U321 ( .A(\count[7] ), .B(n55), .Y(n82) );
  NAND2XL U322 ( .A(n84), .B(n82), .Y(n85) );
  NOR2XL U323 ( .A(n93), .B(n85), .Y(\selectp2[127] ) );
  NOR2XL U324 ( .A(\count[0] ), .B(n54), .Y(n63) );
  NAND2XL U325 ( .A(n63), .B(n57), .Y(n94) );
  INVXL U326 ( .A(\count[7] ), .Y(n74) );
  NOR2XL U327 ( .A(n74), .B(n55), .Y(n71) );
  NAND2XL U328 ( .A(n84), .B(n71), .Y(n73) );
  NOR2XL U329 ( .A(n94), .B(n73), .Y(\selectp1[126] ) );
  NOR2XL U330 ( .A(\count[1] ), .B(n56), .Y(n64) );
  NAND2XL U331 ( .A(n64), .B(n57), .Y(n95) );
  NOR2XL U332 ( .A(n95), .B(n73), .Y(\selectp1[125] ) );
  NOR2XL U333 ( .A(\count[0] ), .B(\count[1] ), .Y(n66) );
  NAND2XL U334 ( .A(n66), .B(n57), .Y(n96) );
  NOR2XL U335 ( .A(n96), .B(n73), .Y(\selectp1[124] ) );
  NOR2XL U336 ( .A(\count[2] ), .B(n58), .Y(n59) );
  NAND2XL U337 ( .A(n62), .B(n59), .Y(n97) );
  NOR2XL U338 ( .A(n97), .B(n73), .Y(\selectp1[123] ) );
  NAND2XL U339 ( .A(n63), .B(n59), .Y(n98) );
  NOR2XL U340 ( .A(n98), .B(n73), .Y(\selectp1[122] ) );
  NAND2XL U341 ( .A(n64), .B(n59), .Y(n99) );
  NOR2XL U342 ( .A(n99), .B(n73), .Y(\selectp1[121] ) );
  NAND2XL U343 ( .A(n66), .B(n59), .Y(n100) );
  NOR2XL U344 ( .A(n100), .B(n73), .Y(\selectp1[120] ) );
  NOR2XL U345 ( .A(\count[3] ), .B(n60), .Y(n61) );
  NAND2XL U346 ( .A(n62), .B(n61), .Y(n101) );
  NOR2XL U347 ( .A(n101), .B(n73), .Y(\selectp1[119] ) );
  NAND2XL U348 ( .A(n63), .B(n61), .Y(n102) );
  NOR2XL U349 ( .A(n102), .B(n73), .Y(\selectp1[118] ) );
  NAND2XL U350 ( .A(n64), .B(n61), .Y(n103) );
  NOR2XL U351 ( .A(n103), .B(n73), .Y(\selectp1[117] ) );
  NAND2XL U352 ( .A(n66), .B(n61), .Y(n104) );
  NOR2XL U353 ( .A(n104), .B(n73), .Y(\selectp1[116] ) );
  NOR2XL U354 ( .A(\count[2] ), .B(\count[3] ), .Y(n65) );
  NAND2XL U355 ( .A(n65), .B(n62), .Y(n105) );
  NOR2XL U356 ( .A(n105), .B(n73), .Y(\selectp1[115] ) );
  NAND2XL U357 ( .A(n65), .B(n63), .Y(n106) );
  NOR2XL U358 ( .A(n106), .B(n73), .Y(\selectp1[114] ) );
  NAND2XL U359 ( .A(n65), .B(n64), .Y(n107) );
  NOR2XL U360 ( .A(n107), .B(n73), .Y(\selectp1[113] ) );
  NAND2XL U361 ( .A(n66), .B(n65), .Y(n109) );
  NOR2XL U362 ( .A(n109), .B(n73), .Y(\selectp1[112] ) );
  NOR2XL U363 ( .A(\count[4] ), .B(n67), .Y(n87) );
  NAND2XL U364 ( .A(n87), .B(n71), .Y(n68) );
  NOR2XL U365 ( .A(n93), .B(n68), .Y(\selectp1[111] ) );
  NOR2XL U366 ( .A(n94), .B(n68), .Y(\selectp1[110] ) );
  NOR2XL U367 ( .A(n95), .B(n68), .Y(\selectp1[109] ) );
  NOR2XL U368 ( .A(n96), .B(n68), .Y(\selectp1[108] ) );
  NOR2XL U369 ( .A(n97), .B(n68), .Y(\selectp1[107] ) );
  NOR2XL U370 ( .A(n98), .B(n68), .Y(\selectp1[106] ) );
  NOR2XL U371 ( .A(n99), .B(n68), .Y(\selectp1[105] ) );
  NOR2XL U372 ( .A(n100), .B(n68), .Y(\selectp1[104] ) );
  NOR2XL U373 ( .A(n101), .B(n68), .Y(\selectp1[103] ) );
  NOR2XL U374 ( .A(n102), .B(n68), .Y(\selectp1[102] ) );
  NOR2XL U375 ( .A(n103), .B(n68), .Y(\selectp1[101] ) );
  NOR2XL U376 ( .A(n104), .B(n68), .Y(\selectp1[100] ) );
  NOR2XL U377 ( .A(n105), .B(n68), .Y(\selectp1[99] ) );
  NOR2XL U378 ( .A(n106), .B(n68), .Y(\selectp1[98] ) );
  NOR2XL U379 ( .A(n107), .B(n68), .Y(\selectp1[97] ) );
  NOR2XL U380 ( .A(n109), .B(n68), .Y(\selectp1[96] ) );
  NOR2XL U381 ( .A(\count[5] ), .B(n69), .Y(n89) );
  NAND2XL U382 ( .A(n89), .B(n71), .Y(n70) );
  NOR2XL U383 ( .A(n93), .B(n70), .Y(\selectp1[95] ) );
  NOR2XL U384 ( .A(n94), .B(n70), .Y(\selectp1[94] ) );
  NOR2XL U385 ( .A(n95), .B(n70), .Y(\selectp1[93] ) );
  NOR2XL U386 ( .A(n96), .B(n70), .Y(\selectp1[92] ) );
  NOR2XL U387 ( .A(n97), .B(n70), .Y(\selectp1[91] ) );
  NOR2XL U388 ( .A(n98), .B(n70), .Y(\selectp1[90] ) );
  NOR2XL U389 ( .A(n99), .B(n70), .Y(\selectp1[89] ) );
  NOR2XL U390 ( .A(n100), .B(n70), .Y(\selectp1[88] ) );
  NOR2XL U391 ( .A(n101), .B(n70), .Y(\selectp1[87] ) );
  NOR2XL U392 ( .A(n102), .B(n70), .Y(\selectp1[86] ) );
  NOR2XL U393 ( .A(n103), .B(n70), .Y(\selectp1[85] ) );
  NOR2XL U394 ( .A(n104), .B(n70), .Y(\selectp1[84] ) );
  NOR2XL U395 ( .A(n105), .B(n70), .Y(\selectp1[83] ) );
  NOR2XL U396 ( .A(n106), .B(n70), .Y(\selectp1[82] ) );
  NOR2XL U397 ( .A(n107), .B(n70), .Y(\selectp1[81] ) );
  NOR2XL U398 ( .A(n109), .B(n70), .Y(\selectp1[80] ) );
  NOR2XL U399 ( .A(\count[4] ), .B(\count[5] ), .Y(n92) );
  NAND2XL U400 ( .A(n92), .B(n71), .Y(n72) );
  NOR2XL U401 ( .A(n93), .B(n72), .Y(\selectp1[79] ) );
  NOR2XL U402 ( .A(n94), .B(n72), .Y(\selectp1[78] ) );
  NOR2XL U403 ( .A(n95), .B(n72), .Y(\selectp1[77] ) );
  NOR2XL U404 ( .A(n96), .B(n72), .Y(\selectp1[76] ) );
  NOR2XL U405 ( .A(n97), .B(n72), .Y(\selectp1[75] ) );
  NOR2XL U406 ( .A(n98), .B(n72), .Y(\selectp1[74] ) );
  NOR2XL U407 ( .A(n99), .B(n72), .Y(\selectp1[73] ) );
  NOR2XL U408 ( .A(n100), .B(n72), .Y(\selectp1[72] ) );
  NOR2XL U409 ( .A(n101), .B(n72), .Y(\selectp1[71] ) );
  NOR2XL U410 ( .A(n102), .B(n72), .Y(\selectp1[70] ) );
  NOR2XL U411 ( .A(n103), .B(n72), .Y(\selectp1[69] ) );
  NOR2XL U412 ( .A(n104), .B(n72), .Y(\selectp1[68] ) );
  NOR2XL U413 ( .A(n105), .B(n72), .Y(\selectp1[67] ) );
  NOR2XL U414 ( .A(n106), .B(n72), .Y(\selectp1[66] ) );
  NOR2XL U415 ( .A(n107), .B(n72), .Y(\selectp1[65] ) );
  NOR2XL U416 ( .A(n109), .B(n72), .Y(\selectp1[64] ) );
  NOR2XL U417 ( .A(n93), .B(n73), .Y(\selectp1[127] ) );
  NOR2XL U418 ( .A(\count[6] ), .B(n74), .Y(n78) );
  NAND2XL U419 ( .A(n78), .B(n84), .Y(n75) );
  NOR2XL U420 ( .A(n93), .B(n75), .Y(\selectp1[63] ) );
  NOR2XL U421 ( .A(n94), .B(n75), .Y(\selectp1[62] ) );
  NOR2XL U422 ( .A(n95), .B(n75), .Y(\selectp1[61] ) );
  NOR2XL U423 ( .A(n96), .B(n75), .Y(\selectp1[60] ) );
  NOR2XL U424 ( .A(n97), .B(n75), .Y(\selectp1[59] ) );
  NOR2XL U425 ( .A(n98), .B(n75), .Y(\selectp1[58] ) );
  NOR2XL U426 ( .A(n99), .B(n75), .Y(\selectp1[57] ) );
  NOR2XL U427 ( .A(n100), .B(n75), .Y(\selectp1[56] ) );
  NOR2XL U428 ( .A(n101), .B(n75), .Y(\selectp1[55] ) );
  NOR2XL U429 ( .A(n102), .B(n75), .Y(\selectp1[54] ) );
  NOR2XL U430 ( .A(n103), .B(n75), .Y(\selectp1[53] ) );
  NOR2XL U431 ( .A(n104), .B(n75), .Y(\selectp1[52] ) );
  NOR2XL U432 ( .A(n105), .B(n75), .Y(\selectp1[51] ) );
  NOR2XL U433 ( .A(n106), .B(n75), .Y(\selectp1[50] ) );
  NOR2XL U434 ( .A(n107), .B(n75), .Y(\selectp1[49] ) );
  NOR2XL U435 ( .A(n109), .B(n75), .Y(\selectp1[48] ) );
  NAND2XL U436 ( .A(n78), .B(n87), .Y(n76) );
  NOR2XL U437 ( .A(n93), .B(n76), .Y(\selectp1[47] ) );
  NOR2XL U438 ( .A(n94), .B(n76), .Y(\selectp1[46] ) );
  NOR2XL U439 ( .A(n95), .B(n76), .Y(\selectp1[45] ) );
  NOR2XL U440 ( .A(n96), .B(n76), .Y(\selectp1[44] ) );
  NOR2XL U441 ( .A(n97), .B(n76), .Y(\selectp1[43] ) );
  NOR2XL U442 ( .A(n98), .B(n76), .Y(\selectp1[42] ) );
  NOR2XL U443 ( .A(n99), .B(n76), .Y(\selectp1[41] ) );
  NOR2XL U444 ( .A(n100), .B(n76), .Y(\selectp1[40] ) );
  NOR2XL U445 ( .A(n101), .B(n76), .Y(\selectp1[39] ) );
  NOR2XL U446 ( .A(n102), .B(n76), .Y(\selectp1[38] ) );
  NOR2XL U447 ( .A(n103), .B(n76), .Y(\selectp1[37] ) );
  NOR2XL U448 ( .A(n104), .B(n76), .Y(\selectp1[36] ) );
  NOR2XL U449 ( .A(n105), .B(n76), .Y(\selectp1[35] ) );
  NOR2XL U450 ( .A(n106), .B(n76), .Y(\selectp1[34] ) );
  NOR2XL U451 ( .A(n107), .B(n76), .Y(\selectp1[33] ) );
  NOR2XL U452 ( .A(n109), .B(n76), .Y(\selectp1[32] ) );
  NAND2XL U453 ( .A(n78), .B(n89), .Y(n77) );
  NOR2XL U454 ( .A(n93), .B(n77), .Y(\selectp1[31] ) );
  NOR2XL U455 ( .A(n94), .B(n77), .Y(\selectp1[30] ) );
  NOR2XL U456 ( .A(n95), .B(n77), .Y(\selectp1[29] ) );
  NOR2XL U457 ( .A(n96), .B(n77), .Y(\selectp1[28] ) );
  NOR2XL U458 ( .A(n97), .B(n77), .Y(\selectp1[27] ) );
  NOR2XL U459 ( .A(n98), .B(n77), .Y(\selectp1[26] ) );
  NOR2XL U460 ( .A(n99), .B(n77), .Y(\selectp1[25] ) );
  NOR2XL U461 ( .A(n100), .B(n77), .Y(\selectp1[24] ) );
  NOR2XL U462 ( .A(n101), .B(n77), .Y(\selectp1[23] ) );
  NOR2XL U463 ( .A(n102), .B(n77), .Y(\selectp1[22] ) );
  NOR2XL U464 ( .A(n103), .B(n77), .Y(\selectp1[21] ) );
  NOR2XL U465 ( .A(n104), .B(n77), .Y(\selectp1[20] ) );
  NOR2XL U466 ( .A(n105), .B(n77), .Y(\selectp1[19] ) );
  NOR2XL U467 ( .A(n106), .B(n77), .Y(\selectp1[18] ) );
  NOR2XL U468 ( .A(n107), .B(n77), .Y(\selectp1[17] ) );
  NOR2XL U469 ( .A(n109), .B(n77), .Y(\selectp1[16] ) );
  NAND2XL U470 ( .A(n92), .B(n78), .Y(n79) );
  NOR2XL U471 ( .A(n79), .B(n93), .Y(\selectp1[15] ) );
  NOR2XL U472 ( .A(n79), .B(n94), .Y(\selectp1[14] ) );
  NOR2XL U473 ( .A(n79), .B(n95), .Y(\selectp1[13] ) );
  NOR2XL U474 ( .A(n79), .B(n96), .Y(\selectp1[12] ) );
  NOR2XL U475 ( .A(n79), .B(n97), .Y(\selectp1[11] ) );
  NOR2XL U476 ( .A(n79), .B(n98), .Y(\selectp1[10] ) );
  NOR2XL U477 ( .A(n79), .B(n99), .Y(\selectp1[9] ) );
  NOR2XL U478 ( .A(n79), .B(n100), .Y(\selectp1[8] ) );
  NOR2XL U479 ( .A(n79), .B(n101), .Y(\selectp1[7] ) );
  NOR2XL U480 ( .A(n79), .B(n102), .Y(\selectp1[6] ) );
  NOR2XL U481 ( .A(n79), .B(n103), .Y(\selectp1[5] ) );
  NOR2XL U482 ( .A(n79), .B(n104), .Y(\selectp1[4] ) );
  NOR2XL U483 ( .A(n79), .B(n105), .Y(\selectp1[3] ) );
  NOR2XL U484 ( .A(n79), .B(n106), .Y(\selectp1[2] ) );
  NOR2XL U485 ( .A(n79), .B(n107), .Y(\selectp1[1] ) );
  NOR2XL U486 ( .A(n109), .B(n79), .Y(\selectp1[0] ) );
  NOR2XL U487 ( .A(n95), .B(n85), .Y(\selectp2[125] ) );
  NOR2XL U488 ( .A(n96), .B(n85), .Y(\selectp2[124] ) );
  NOR2XL U489 ( .A(n97), .B(n85), .Y(\selectp2[123] ) );
  NOR2XL U490 ( .A(n98), .B(n85), .Y(\selectp2[122] ) );
  NOR2XL U491 ( .A(n99), .B(n85), .Y(\selectp2[121] ) );
  NOR2XL U492 ( .A(n100), .B(n85), .Y(\selectp2[120] ) );
  NOR2XL U493 ( .A(n101), .B(n85), .Y(\selectp2[119] ) );
  NOR2XL U494 ( .A(n102), .B(n85), .Y(\selectp2[118] ) );
  NOR2XL U495 ( .A(n103), .B(n85), .Y(\selectp2[117] ) );
  NOR2XL U496 ( .A(n104), .B(n85), .Y(\selectp2[116] ) );
  NOR2XL U497 ( .A(n105), .B(n85), .Y(\selectp2[115] ) );
  NOR2XL U498 ( .A(n106), .B(n85), .Y(\selectp2[114] ) );
  NOR2XL U499 ( .A(n107), .B(n85), .Y(\selectp2[113] ) );
  NOR2XL U500 ( .A(n109), .B(n85), .Y(\selectp2[112] ) );
  NAND2XL U501 ( .A(n87), .B(n82), .Y(n80) );
  NOR2XL U502 ( .A(n93), .B(n80), .Y(\selectp2[111] ) );
  NOR2XL U503 ( .A(n94), .B(n80), .Y(\selectp2[110] ) );
  NOR2XL U504 ( .A(n95), .B(n80), .Y(\selectp2[109] ) );
  NOR2XL U505 ( .A(n96), .B(n80), .Y(\selectp2[108] ) );
  NOR2XL U506 ( .A(n97), .B(n80), .Y(\selectp2[107] ) );
  NOR2XL U507 ( .A(n98), .B(n80), .Y(\selectp2[106] ) );
  NOR2XL U508 ( .A(n99), .B(n80), .Y(\selectp2[105] ) );
  NOR2XL U509 ( .A(n100), .B(n80), .Y(\selectp2[104] ) );
  NOR2XL U510 ( .A(n101), .B(n80), .Y(\selectp2[103] ) );
  NOR2XL U511 ( .A(n102), .B(n80), .Y(\selectp2[102] ) );
  NOR2XL U512 ( .A(n103), .B(n80), .Y(\selectp2[101] ) );
  NOR2XL U513 ( .A(n104), .B(n80), .Y(\selectp2[100] ) );
  NOR2XL U514 ( .A(n105), .B(n80), .Y(\selectp2[99] ) );
  NOR2XL U515 ( .A(n106), .B(n80), .Y(\selectp2[98] ) );
  NOR2XL U516 ( .A(n107), .B(n80), .Y(\selectp2[97] ) );
  NOR2XL U517 ( .A(n109), .B(n80), .Y(\selectp2[96] ) );
  NAND2XL U518 ( .A(n89), .B(n82), .Y(n81) );
  NOR2XL U519 ( .A(n93), .B(n81), .Y(\selectp2[95] ) );
  NOR2XL U520 ( .A(n94), .B(n81), .Y(\selectp2[94] ) );
  NOR2XL U521 ( .A(n95), .B(n81), .Y(\selectp2[93] ) );
  NOR2XL U522 ( .A(n96), .B(n81), .Y(\selectp2[92] ) );
  NOR2XL U523 ( .A(n97), .B(n81), .Y(\selectp2[91] ) );
  NOR2XL U524 ( .A(n98), .B(n81), .Y(\selectp2[90] ) );
  NOR2XL U525 ( .A(n99), .B(n81), .Y(\selectp2[89] ) );
  NOR2XL U526 ( .A(n100), .B(n81), .Y(\selectp2[88] ) );
  NOR2XL U527 ( .A(n101), .B(n81), .Y(\selectp2[87] ) );
  NOR2XL U528 ( .A(n102), .B(n81), .Y(\selectp2[86] ) );
  NOR2XL U529 ( .A(n103), .B(n81), .Y(\selectp2[85] ) );
  NOR2XL U530 ( .A(n104), .B(n81), .Y(\selectp2[84] ) );
  NOR2XL U531 ( .A(n105), .B(n81), .Y(\selectp2[83] ) );
  NOR2XL U532 ( .A(n106), .B(n81), .Y(\selectp2[82] ) );
  NOR2XL U533 ( .A(n107), .B(n81), .Y(\selectp2[81] ) );
  NOR2XL U534 ( .A(n109), .B(n81), .Y(\selectp2[80] ) );
  NAND2XL U535 ( .A(n92), .B(n82), .Y(n83) );
  NOR2XL U536 ( .A(n93), .B(n83), .Y(\selectp2[79] ) );
  NOR2XL U537 ( .A(n94), .B(n83), .Y(\selectp2[78] ) );
  NOR2XL U538 ( .A(n95), .B(n83), .Y(\selectp2[77] ) );
  NOR2XL U539 ( .A(n96), .B(n83), .Y(\selectp2[76] ) );
  NOR2XL U540 ( .A(n97), .B(n83), .Y(\selectp2[75] ) );
  NOR2XL U541 ( .A(n98), .B(n83), .Y(\selectp2[74] ) );
  NOR2XL U542 ( .A(n99), .B(n83), .Y(\selectp2[73] ) );
  NOR2XL U543 ( .A(n100), .B(n83), .Y(\selectp2[72] ) );
  NOR2XL U544 ( .A(n101), .B(n83), .Y(\selectp2[71] ) );
  NOR2XL U545 ( .A(n102), .B(n83), .Y(\selectp2[70] ) );
  NOR2XL U546 ( .A(n103), .B(n83), .Y(\selectp2[69] ) );
  NOR2XL U547 ( .A(n104), .B(n83), .Y(\selectp2[68] ) );
  NOR2XL U548 ( .A(n105), .B(n83), .Y(\selectp2[67] ) );
  NOR2XL U549 ( .A(n106), .B(n83), .Y(\selectp2[66] ) );
  NOR2XL U550 ( .A(n107), .B(n83), .Y(\selectp2[65] ) );
  NOR2XL U551 ( .A(n109), .B(n83), .Y(\selectp2[64] ) );
  NOR2XL U552 ( .A(\count[7] ), .B(\count[6] ), .Y(n91) );
  NAND2XL U553 ( .A(n84), .B(n91), .Y(n86) );
  NOR2XL U554 ( .A(n93), .B(n86), .Y(\selectp2[63] ) );
  NOR2XL U555 ( .A(n94), .B(n85), .Y(\selectp2[126] ) );
  NOR2XL U556 ( .A(n94), .B(n86), .Y(\selectp2[62] ) );
  NOR2XL U557 ( .A(n95), .B(n86), .Y(\selectp2[61] ) );
  NOR2XL U558 ( .A(n96), .B(n86), .Y(\selectp2[60] ) );
  NOR2XL U559 ( .A(n97), .B(n86), .Y(\selectp2[59] ) );
  NOR2XL U560 ( .A(n98), .B(n86), .Y(\selectp2[58] ) );
  NOR2XL U561 ( .A(n99), .B(n86), .Y(\selectp2[57] ) );
  NOR2XL U562 ( .A(n100), .B(n86), .Y(\selectp2[56] ) );
  NOR2XL U563 ( .A(n101), .B(n86), .Y(\selectp2[55] ) );
  NOR2XL U564 ( .A(n102), .B(n86), .Y(\selectp2[54] ) );
  NOR2XL U565 ( .A(n103), .B(n86), .Y(\selectp2[53] ) );
  NOR2XL U566 ( .A(n104), .B(n86), .Y(\selectp2[52] ) );
  NOR2XL U567 ( .A(n105), .B(n86), .Y(\selectp2[51] ) );
  NOR2XL U568 ( .A(n106), .B(n86), .Y(\selectp2[50] ) );
  NOR2XL U569 ( .A(n107), .B(n86), .Y(\selectp2[49] ) );
  NOR2XL U570 ( .A(n109), .B(n86), .Y(\selectp2[48] ) );
  NAND2XL U571 ( .A(n87), .B(n91), .Y(n88) );
  NOR2XL U572 ( .A(n93), .B(n88), .Y(\selectp2[47] ) );
  NOR2XL U573 ( .A(n94), .B(n88), .Y(\selectp2[46] ) );
  NOR2XL U574 ( .A(n95), .B(n88), .Y(\selectp2[45] ) );
  NOR2XL U575 ( .A(n96), .B(n88), .Y(\selectp2[44] ) );
  NOR2XL U576 ( .A(n97), .B(n88), .Y(\selectp2[43] ) );
  NOR2XL U577 ( .A(n98), .B(n88), .Y(\selectp2[42] ) );
  NOR2XL U578 ( .A(n99), .B(n88), .Y(\selectp2[41] ) );
  NOR2XL U579 ( .A(n100), .B(n88), .Y(\selectp2[40] ) );
  NOR2XL U580 ( .A(n101), .B(n88), .Y(\selectp2[39] ) );
  NOR2XL U581 ( .A(n102), .B(n88), .Y(\selectp2[38] ) );
  NOR2XL U582 ( .A(n103), .B(n88), .Y(\selectp2[37] ) );
  NOR2XL U583 ( .A(n104), .B(n88), .Y(\selectp2[36] ) );
  NOR2XL U584 ( .A(n105), .B(n88), .Y(\selectp2[35] ) );
  NOR2XL U585 ( .A(n106), .B(n88), .Y(\selectp2[34] ) );
  NOR2XL U586 ( .A(n107), .B(n88), .Y(\selectp2[33] ) );
  NOR2XL U587 ( .A(n109), .B(n88), .Y(\selectp2[32] ) );
  NAND2XL U588 ( .A(n89), .B(n91), .Y(n90) );
  NOR2XL U589 ( .A(n93), .B(n90), .Y(\selectp2[31] ) );
  NOR2XL U590 ( .A(n94), .B(n90), .Y(\selectp2[30] ) );
  NOR2XL U591 ( .A(n95), .B(n90), .Y(\selectp2[29] ) );
  NOR2XL U592 ( .A(n96), .B(n90), .Y(\selectp2[28] ) );
  NOR2XL U593 ( .A(n97), .B(n90), .Y(\selectp2[27] ) );
  NOR2XL U594 ( .A(n98), .B(n90), .Y(\selectp2[26] ) );
  NOR2XL U595 ( .A(n99), .B(n90), .Y(\selectp2[25] ) );
  NOR2XL U596 ( .A(n100), .B(n90), .Y(\selectp2[24] ) );
  NOR2XL U597 ( .A(n101), .B(n90), .Y(\selectp2[23] ) );
  NOR2XL U598 ( .A(n102), .B(n90), .Y(\selectp2[22] ) );
  NOR2XL U599 ( .A(n103), .B(n90), .Y(\selectp2[21] ) );
  NOR2XL U600 ( .A(n104), .B(n90), .Y(\selectp2[20] ) );
  NOR2XL U601 ( .A(n105), .B(n90), .Y(\selectp2[19] ) );
  NOR2XL U602 ( .A(n106), .B(n90), .Y(\selectp2[18] ) );
  NOR2XL U603 ( .A(n107), .B(n90), .Y(\selectp2[17] ) );
  NOR2XL U604 ( .A(n109), .B(n90), .Y(\selectp2[16] ) );
  NAND2XL U605 ( .A(n92), .B(n91), .Y(n108) );
  NOR2XL U606 ( .A(n93), .B(n108), .Y(\selectp2[15] ) );
  NOR2XL U607 ( .A(n94), .B(n108), .Y(\selectp2[14] ) );
  NOR2XL U608 ( .A(n95), .B(n108), .Y(\selectp2[13] ) );
  NOR2XL U609 ( .A(n96), .B(n108), .Y(\selectp2[12] ) );
  NOR2XL U610 ( .A(n97), .B(n108), .Y(\selectp2[11] ) );
  NOR2XL U611 ( .A(n98), .B(n108), .Y(\selectp2[10] ) );
  NOR2XL U612 ( .A(n99), .B(n108), .Y(\selectp2[9] ) );
  NOR2XL U613 ( .A(n100), .B(n108), .Y(\selectp2[8] ) );
  NOR2XL U614 ( .A(n101), .B(n108), .Y(\selectp2[7] ) );
  NOR2XL U615 ( .A(n102), .B(n108), .Y(\selectp2[6] ) );
  NOR2XL U616 ( .A(n103), .B(n108), .Y(\selectp2[5] ) );
  NOR2XL U617 ( .A(n104), .B(n108), .Y(\selectp2[4] ) );
  NOR2XL U618 ( .A(n105), .B(n108), .Y(\selectp2[3] ) );
  NOR2XL U619 ( .A(n106), .B(n108), .Y(\selectp2[2] ) );
  NOR2XL U620 ( .A(n107), .B(n108), .Y(\selectp2[1] ) );
  NOR2XL U621 ( .A(n109), .B(n108), .Y(\selectp2[0] ) );
endmodule

