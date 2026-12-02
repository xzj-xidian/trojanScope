module usb_phy_TjIn5 (
	clk,rst,phy_tx_mode,rxd,rxdp,rxdn,TxValid_i,DataOut_i[0],
	DataOut_i[1],DataOut_i[2],DataOut_i[3],DataOut_i[4],DataOut_i[5],DataOut_i[6],DataOut_i[7],
	usb_rst,txdp,txdn,txoe,TxReady_o,RxValid_o,RxActive_o,RxError_o,
	DataIn_o[0],DataIn_o[1],DataIn_o[2],DataIn_o[3],DataIn_o[4],DataIn_o[5],DataIn_o[6],DataIn_o[7],
	LineState_o[0],LineState_o[1]);
input  
	clk,rst,phy_tx_mode,rxd,rxdp,rxdn,TxValid_i,DataOut_i[0],
	DataOut_i[1],DataOut_i[2],DataOut_i[3],DataOut_i[4],DataOut_i[5],DataOut_i[6],DataOut_i[7];
output  
	usb_rst,txdp,txdn,txoe,TxReady_o,RxValid_o,RxActive_o,RxError_o,
	DataIn_o[0],DataIn_o[1],DataIn_o[2],DataIn_o[3],DataIn_o[4],DataIn_o[5],DataIn_o[6],DataIn_o[7],
	LineState_o[0],LineState_o[1];
wire  
	clk,rst,phy_tx_mode,rxd,rxdp,rxdn,TxValid_i,DataOut_i[0],
	DataOut_i[1],DataOut_i[2],DataOut_i[3],DataOut_i[4],DataOut_i[5],DataOut_i[6],DataOut_i[7],usb_rst,
	txdp,txdn,txoe,TxReady_o,RxValid_o,RxActive_o,RxError_o,DataIn_o[0],
	DataIn_o[1],DataIn_o[2],DataIn_o[3],DataIn_o[4],DataIn_o[5],DataIn_o[6],DataIn_o[7],LineState_o[0],
	LineState_o[1],i_rx_phy_bit_cnt[0],i_rx_phy_bit_cnt[2],i_rx_phy_bit_stuff_err,i_rx_phy_byte_err,i_rx_phy_dpll_state[0],i_rx_phy_dpll_state[1],i_rx_phy_fs_ce_r1,
	i_rx_phy_fs_ce_r2,i_rx_phy_fs_state[0],i_rx_phy_fs_state[2],i_rx_phy_one_cnt[0],i_rx_phy_one_cnt[1],i_rx_phy_one_cnt[2],i_rx_phy_rx_en,i_rx_phy_rx_valid1,
	i_rx_phy_rx_valid_r,i_rx_phy_rxd_r,i_rx_phy_rxd_s,i_rx_phy_rxd_s0,i_rx_phy_rxd_s1,i_rx_phy_rxdn_s,i_rx_phy_rxdn_s0,i_rx_phy_rxdn_s_r,
	i_rx_phy_rxdp_s,i_rx_phy_rxdp_s0,i_rx_phy_rxdp_s_r,i_rx_phy_sd_nrzi,i_rx_phy_sd_r,i_rx_phy_se0_r,i_rx_phy_se0_s,i_rx_phy_shift_en,
	i_rx_phy_sync_err,i_tx_phy_append_eop,i_tx_phy_append_eop_sync1,i_tx_phy_append_eop_sync2,i_tx_phy_append_eop_sync4,i_tx_phy_bit_cnt[0],i_tx_phy_bit_cnt[1],i_tx_phy_bit_cnt[2],
	i_tx_phy_data_done,i_tx_phy_hold_reg,i_tx_phy_hold_reg_4,i_tx_phy_hold_reg_5,i_tx_phy_hold_reg_6,i_tx_phy_hold_reg_7,i_tx_phy_hold_reg_8,i_tx_phy_hold_reg_9,
	i_tx_phy_hold_reg_10,i_tx_phy_hold_reg_d,i_tx_phy_hold_reg_d_11,i_tx_phy_hold_reg_d_12,i_tx_phy_hold_reg_d_13,i_tx_phy_hold_reg_d_14,i_tx_phy_hold_reg_d_15,i_tx_phy_hold_reg_d_17,
	i_tx_phy_ld_data,i_tx_phy_one_cnt[0],i_tx_phy_one_cnt[1],i_tx_phy_one_cnt[2],i_tx_phy_sd_bs_o,i_tx_phy_sd_nrzi_o,i_tx_phy_sd_raw_o,i_tx_phy_sft_done,
	i_tx_phy_sft_done_r,i_tx_phy_state[1],i_tx_phy_state[2],i_tx_phy_tx_ip,i_tx_phy_txoe_r1,i_tx_phy_txoe_r2,n_7,n_8,
	n_9,n_10,n_11,n_12,n_15,n_18,n_21,n_22,
	n_27,n_28,n_33,n_35,n_37,n_48,n_49,n_50,
	n_51,n_52,n_53,n_54,n_55,n_56,n_57,n_58,
	n_60,n_61,n_63,n_64,n_66,n_69,n_70,n_71,
	n_74,n_77,n_81,n_85,n_88,n_90,n_91,n_97,
	n_100,n_103,n_105,n_106,n_108,n_111,n_112,n_115,
	n_116,n_118,n_120,n_121,n_122,n_123,n_124,n_125,
	n_126,n_127,n_130,n_131,n_132,n_133,n_138,n_139,
	n_141,n_142,n_150,n_152,n_153,n_154,n_155,n_157,
	n_161,n_163,n_164,n_165,n_166,n_167,n_168,n_169,
	n_170,n_172,n_175,n_176,n_181,n_182,n_183,n_184,
	n_185,n_186,n_191,n_192,n_193,n_195,n_197,n_198,
	n_201,n_203,n_204,n_209,n_210,n_213,n_217,n_222,
	n_223,n_224,n_225,n_226,n_227,n_228,n_229,n_230,
	n_231,n_232,n_233,n_235,n_237,n_238,n_239,n_240,
	n_241,n_243,n_244,n_245,n_246,n_248,n_251,n_252,
	n_254,n_255,n_256,n_257,n_258,n_259,n_263,n_265,
	n_266,n_267,n_268,n_269,n_273,n_274,n_275,n_276,
	n_277,n_278,n_280,n_283,n_288,n_289,n_290,n_291,
	n_292,n_293,n_294,n_296,n_297,n_299,n_300,n_301,
	n_304,n_306,n_307,n_308,n_309,n_310,n_311,n_312,
	n_313,n_316,n_317,n_318,n_319,n_320,n_322,n_323,
	n_324,n_325,n_330,n_331,n_332,n_333,n_334,n_337,
	n_338,n_339,n_340,n_341,n_342,n_343,n_344,n_347,
	n_350,n_351,n_352,n_353,n_354,n_355,n_359,n_360,
	n_361,n_362,n_363,n_364,n_365,n_366,n_367,n_368,
	n_369,n_370,n_373,n_375,n_377,n_378,n_380,n_384,
	n_385,n_386,n_387,n_388,n_389,n_390,n_391,n_392,
	n_394,n_395,n_400,n_401,n_403,n_404,n_405,n_406,
	n_407,n_409,n_410,n_411,n_413,n_414,n_415,n_416,
	n_417,n_420,n_421,n_423,n_424,n_425,n_426,n_427,
	n_428,n_431,n_432,n_433,n_434,n_435,n_436,n_439,
	n_440,n_443,n_444,n_446,n_447,n_449,n_450,n_452,
	n_453,n_454,n_455,n_456,n_457,n_458,n_459,n_460,
	n_461,n_462,n_467,n_471,n_472,n_479,n_480,n_481,
	n_482,n_483,n_484,n_485,n_486,n_487,n_489,n_490,
	n_492,n_493,n_499,n_505,n_506,n_507,n_509,n_511,
	n_523,n_529,n_538,n_539,n_540,n_559,n_565,n_567,
	n_573,n_574,n_583,n_588,n_590,n_593,n_598,n_604,
	n_628,n_629,n_631,n_632,n_660,n_661,n_665,n_666,
	n_667,n_697,n_699,n_700,n_701,n_703,n_704,n_706,
	n_707,n_708,n_709,n_710,n_722,n_726,n_727,n_734,
	n_735,n_736,n_737,n_738,n_741,n_742,n_743,n_748,
	n_749,n_752,n_753,n_754,n_755,n_756,n_758,n_759,
	n_763,n_764,n_767,n_782,n_783,n_785,n_786,n_788,
	n_794,n_796,n_800,n_804,n_840,n_841,n_852,n_855,
	n_864,n_868,n_873,n_878,n_882,n_884,n_885,n_886,
	n_888,n_894,n_898,n_910,n_911,n_913,n_914,n_915,
	n_916,n_919,n_920,n_921,n_922,n_923,n_924,n_925,
	n_926,n_927,n_928,n_929,n_930,n_932,n_933,n_934,
	n_935,n_937,n_938,n_939,n_940,n_941,n_942,n_943,
	n_944,n_945,n_947,n_948,n_949,n_950,n_951,n_952,
	n_953,n_954,n_955,n_956,n_957,n_958,n_959,n_960,
	n_961,n_962,n_963,n_964,n_965,n_966,n_967,n_968,
	n_969,n_970,n_971,n_972,n_973,n_974,n_976,n_977,
	n_978,n_980,n_981,n_982,n_983,n_984,n_985,n_986,
	n_988,n_989,n_990,n_991,n_992,rst_cnt[0],rst_cnt[1],rst_cnt[3],rst_cnt[4];
NAND3X1 g1649(.A(i_rx_phy_byte_err),.B(i_rx_phy_sync_err),.C(i_rx_phy_bit_stuff_err),.Y(RxError_o));
DFFSRX1 i_rx_phy_shift_en_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_992),.Q(i_rx_phy_shift_en));
DFFSRX1 i_rx_phy_fs_state_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_529),.Q(i_rx_phy_fs_state[0]));
DFFSRX1 i_rx_phy_rx_active_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_709),.Q(RxActive_o));
DFFX1 i_rx_phy_sync_err_reg(.CK(clk),.D(n_925),.QN(i_rx_phy_sync_err));
INVX2 g1653(.A(n_632),.Y(n_529));
DFFX1 i_rx_phy_fs_state_reg[1](.CK(clk),.D(n_523),.Q(n_796));
DFFSRX1 i_rx_phy_fs_state_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_758),.Q(i_rx_phy_fs_state[2]));
AOI21X1 g1661(.A0(n_506),.A1(n_660),.B0(n_363),.Y(n_523));
DFFX1 i_rx_phy_byte_err_reg(.CK(clk),.D(n_499),.QN(i_rx_phy_byte_err));
NAND2X1 g1681(.A(n_493),.B(n_440),.Y(n_511));
DFFX1 i_tx_phy_hold_reg_reg[7](.CK(clk),.D(n_507),.Q(i_tx_phy_hold_reg_10));
DFFX1 i_rx_phy_bit_stuff_err_reg(.CK(clk),.D(n_505),.QN(i_rx_phy_bit_stuff_err));
DFFX1 i_tx_phy_hold_reg_reg[0](.CK(clk),.D(n_489),.Q(i_tx_phy_hold_reg));
DFFX1 i_tx_phy_hold_reg_reg[1](.CK(clk),.D(n_487),.Q(i_tx_phy_hold_reg_4));
DFFX1 i_tx_phy_hold_reg_reg[2](.CK(clk),.D(n_486),.Q(i_tx_phy_hold_reg_5));
DFFX1 i_tx_phy_hold_reg_reg[3](.CK(clk),.D(n_485),.Q(i_tx_phy_hold_reg_6));
DFFX1 i_tx_phy_hold_reg_reg[4](.CK(clk),.D(n_484),.Q(i_tx_phy_hold_reg_7));
DFFX1 i_tx_phy_hold_reg_reg[5](.CK(clk),.D(n_483),.Q(i_tx_phy_hold_reg_8));
DFFX1 i_tx_phy_hold_reg_reg[6](.CK(clk),.D(n_482),.Q(i_tx_phy_hold_reg_9));
NAND3X1 g1728(.A(n_974),.B(n_462),.C(n_450),.Y(n_507));
NAND2X1 g1697(.A(n_490),.B(n_786),.Y(n_506));
INVX1 g1746(.A(n_479),.Y(n_505));
NOR2X1 g1707(.A(n_472),.B(n_444),.Y(n_499));
NAND3X1 g1711(.A(n_782),.B(n_176),.C(n_783),.Y(n_493));
DFFSRX1 i_rx_phy_se0_s_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_471),.Q(i_rx_phy_se0_s));
NAND2X1 g1724(.A(n_919),.B(n_914),.Y(n_492));
AND2X1 g1737(.A(n_458),.B(n_974),.Y(n_489));
AND2X1 g1738(.A(n_457),.B(n_974),.Y(n_487));
AND2X1 g1739(.A(n_456),.B(n_974),.Y(n_486));
AND2X1 g1740(.A(n_455),.B(n_974),.Y(n_485));
AND2X1 g1741(.A(n_454),.B(n_974),.Y(n_484));
AND2X1 g1742(.A(n_453),.B(n_974),.Y(n_483));
AND2X1 g1743(.A(n_452),.B(n_974),.Y(n_482));
NAND2X1 g1696(.A(n_938),.B(n_480),.Y(n_481));
NAND4X1 g1747(.A(n_248),.B(n_266),.C(n_426),.D(i_rx_phy_sd_nrzi),.Y(n_479));
DFFX1 i_tx_phy_state_reg[0](.CK(clk),.D(n_459),.Q(n_898));
INVX1 g1731(.A(n_754),.Y(n_490));
OAI21X1 g1744(.A0(n_353),.A1(i_rx_phy_bit_cnt[2]),.B0(i_rx_phy_se0_r),.Y(n_472));
OAI21X1 g1748(.A0(n_9),.A1(n_885),.B0(n_447),.Y(n_471));
DFFX1 i_rx_phy_dpll_state_reg[0](.CK(clk),.D(n_449),.Q(i_rx_phy_dpll_state[0]));
NOR2X1 g1718(.A(n_916),.B(n_467),.Y(n_783));
NAND2X1 g1813(.A(n_434),.B(DataOut_i[7]),.Y(n_462));
INVX1 g1733(.A(n_753),.Y(n_461));
INVX1 g1734(.A(n_753),.Y(n_460));
AOI21X1 g1695(.A0(n_704),.A1(n_935),.B0(n_181),.Y(n_459));
MX2X1 g1776(.A(DataOut_i[0]),.B(i_tx_phy_hold_reg),.S0(i_tx_phy_ld_data),.Y(n_458));
MX2X1 g1777(.A(DataOut_i[1]),.B(i_tx_phy_hold_reg_4),.S0(i_tx_phy_ld_data),.Y(n_457));
MX2X1 g1778(.A(DataOut_i[2]),.B(i_tx_phy_hold_reg_5),.S0(i_tx_phy_ld_data),.Y(n_456));
MX2X1 g1779(.A(DataOut_i[3]),.B(i_tx_phy_hold_reg_6),.S0(i_tx_phy_ld_data),.Y(n_455));
MX2X1 g1780(.A(DataOut_i[4]),.B(i_tx_phy_hold_reg_7),.S0(i_tx_phy_ld_data),.Y(n_454));
MX2X1 g1781(.A(DataOut_i[5]),.B(i_tx_phy_hold_reg_8),.S0(i_tx_phy_ld_data),.Y(n_453));
MX2X1 g1782(.A(DataOut_i[6]),.B(i_tx_phy_hold_reg_9),.S0(i_tx_phy_ld_data),.Y(n_452));
DFFSRX1 i_tx_phy_state_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_432),.Q(i_tx_phy_state[2]));
DFFX1 i_rx_phy_rx_valid1_reg(.CK(clk),.D(n_431),.Q(tempi_rx_phy_rx_valid1));
DFFSRX1 i_rx_phy_dpll_state_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_436),.Q(i_rx_phy_dpll_state[1]));
DFFX1 i_rx_phy_rx_valid_r_reg(.CK(clk),.D(n_433),.Q(i_rx_phy_rx_valid_r));
NAND2X1 g1719(.A(n_926),.B(n_982),.Y(n_480));
NAND2X1 g1814(.A(i_tx_phy_hold_reg_10),.B(i_tx_phy_ld_data),.Y(n_450));
NAND3X1 g1816(.A(n_421),.B(n_435),.C(rst),.Y(n_449));
DFFX1 i_rx_phy_se0_r_reg(.CK(clk),.D(n_446),.QN(i_rx_phy_se0_r));
NAND2X1 g1759(.A(n_446),.B(n_986),.Y(n_447));
NAND2X1 g1760(.A(n_446),.B(RxActive_o),.Y(n_444));
NAND2X1 g1762(.A(i_rx_phy_rx_valid_r),.B(n_446),.Y(n_443));
INVX1 g1767(.A(n_941),.Y(n_467));
NAND3X1 g1774(.A(n_425),.B(n_175),.C(n_949),.Y(n_440));
DFFSRX1 rst_cnt_reg[3](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_417),.Q(rst_cnt[3]));
DFFSRX1 rst_cnt_reg[4](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_423),.Q(rst_cnt[4]));
DFFSRX1 rst_cnt_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_428),.Q(n_306));
DFFX1 i_tx_phy_state_reg[1](.CK(clk),.D(n_420),.Q(i_tx_phy_state[1]));
DFFSRX1 i_rx_phy_one_cnt_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_962),.Q(i_rx_phy_one_cnt[2]));
DFFSRX1 i_rx_phy_one_cnt_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_427),.Q(i_rx_phy_one_cnt[1]));
NAND2X1 g1717(.A(n_916),.B(n_74),.Y(n_439));
AOI21X1 g1821(.A0(n_435),.A1(n_389),.B0(n_181),.Y(n_436));
INVX1 g1828(.A(i_tx_phy_ld_data),.Y(n_434));
OR2X1 g1857(.A(n_155),.B(RxValid_o),.Y(n_433));
AOI21X1 g1758(.A0(n_538),.A1(n_539),.B0(n_318),.Y(n_432));
NAND2X1 g1764(.A(n_767),.B(n_410),.Y(n_431));
DFFSRX1 i_tx_phy_sd_raw_o_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_411),.Q(i_tx_phy_sd_raw_o));
DFFSRX1 i_rx_phy_bit_cnt_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_414),.Q(i_rx_phy_bit_cnt[2]));
DFFX1 i_tx_phy_bit_cnt_reg[2](.CK(clk),.D(n_415),.Q(i_tx_phy_bit_cnt[2]));
DFFX1 i_tx_phy_append_eop_reg(.CK(clk),.D(n_409),.Q(i_tx_phy_append_eop));
DFFSRX1 i_rx_phy_one_cnt_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_406),.Q(i_rx_phy_one_cnt[0]));
DFFSRX1 i_rx_phy_bit_cnt_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_407),.Q(i_rx_phy_bit_cnt[0]));
DFFSRX1 i_rx_phy_bit_cnt_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_405),.Q(n_353));
NOR2X1 g1725(.A(n_385),.B(n_416),.Y(n_428));
AOI21X1 g1812(.A0(n_152),.A1(n_375),.B0(n_961),.Y(n_427));
INVX1 g1819(.A(n_426),.Y(n_446));
NOR2X1 g1822(.A(n_424),.B(n_665),.Y(n_425));
DFFSRX1 i_tx_phy_ld_data_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_387),.QN(i_tx_phy_ld_data));
DFFSRX1 i_tx_phy_one_cnt_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_401),.Q(i_tx_phy_one_cnt[1]));
INVX1 g1702(.A(n_404),.Y(n_423));
AOI21X1 g1859(.A0(n_88),.A1(n_390),.B0(n_391),.Y(n_421));
AND2X1 g1757(.A(n_969),.B(rst),.Y(n_420));
NOR2X1 g1680(.A(n_386),.B(n_416),.Y(n_417));
DFFSRX1 i_tx_phy_one_cnt_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_388),.Q(i_tx_phy_one_cnt[2]));
DFFX1 i_tx_phy_TxReady_o_reg(.CK(clk),.D(n_392),.Q(TxReady_o));
DFFSRX1 i_tx_phy_bit_cnt_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_395),.Q(i_tx_phy_bit_cnt[0]));
DFFSRX1 i_tx_phy_bit_cnt_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_394),.Q(i_tx_phy_bit_cnt[1]));
DFFSRX1 i_tx_phy_one_cnt_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_378),.Q(i_tx_phy_one_cnt[0]));
NOR2X1 g1811(.A(n_377),.B(n_400),.Y(n_415));
AOI21X1 g1729(.A0(n_359),.A1(n_347),.B0(n_961),.Y(n_414));
NOR2X1 g1817(.A(n_667),.B(n_565),.Y(n_413));
NAND2X2 g1820(.A(n_424),.B(n_666),.Y(n_426));
AOI21X1 g1736(.A0(n_369),.A1(n_337),.B0(n_27),.Y(n_411));
NAND4X1 g1824(.A(n_764),.B(i_rx_phy_bit_cnt[2]),.C(rst),.D(n_141),.Y(n_410));
AOI21X1 g1837(.A0(n_63),.A1(n_968),.B0(n_181),.Y(n_409));
AOI21X1 g1841(.A0(n_355),.A1(n_331),.B0(n_961),.Y(n_407));
AOI21X1 g1845(.A0(n_157),.A1(n_352),.B0(n_961),.Y(n_406));
AOI21X1 g1846(.A0(n_354),.A1(n_334),.B0(n_961),.Y(n_405));
NAND2X1 g1703(.A(n_380),.B(n_269),.Y(n_404));
DFFX1 i_rx_phy_rx_valid_reg(.CK(clk),.D(n_373),.Q(RxValid_o));
SDFFSRX1 i_rx_phy_hold_reg_reg[6](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[7]),.SE(n_403),.SI(DataIn_o[6]),.Q(DataIn_o[6]));
SDFFSRX1 i_rx_phy_hold_reg_reg[4](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[5]),.SE(n_403),.SI(DataIn_o[4]),.Q(DataIn_o[4]));
SDFFSRX1 i_rx_phy_hold_reg_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[1]),.SE(n_403),.SI(DataIn_o[0]),.Q(DataIn_o[0]));
SDFFSRX1 i_rx_phy_hold_reg_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[2]),.SE(n_403),.SI(DataIn_o[1]),.Q(DataIn_o[1]));
SDFFSRX1 i_rx_phy_hold_reg_reg[2](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[3]),.SE(n_403),.SI(DataIn_o[2]),.Q(DataIn_o[2]));
SDFFSRX1 i_rx_phy_hold_reg_reg[3](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[4]),.SE(n_403),.SI(DataIn_o[3]),.Q(DataIn_o[3]));
SDFFSRX1 i_rx_phy_hold_reg_reg[5](.RN(1'b1),.SN(1'b1),.CK(clk),.D(DataIn_o[6]),.SE(n_403),.SI(DataIn_o[5]),.Q(DataIn_o[5]));
SDFFSRX1 i_rx_phy_hold_reg_reg[7](.RN(1'b1),.SN(1'b1),.CK(clk),.D(i_rx_phy_sd_nrzi),.SE(n_403),.SI(DataIn_o[7]),.Q(DataIn_o[7]));
DFFX1 i_tx_phy_tx_ip_reg(.CK(clk),.D(n_976),.Q(i_tx_phy_tx_ip));
AOI21X1 g1815(.A0(n_154),.A1(n_341),.B0(n_400),.Y(n_401));
AOI21X1 g1840(.A0(n_330),.A1(n_952),.B0(n_322),.Y(n_538));
AOI21X1 g1843(.A0(n_332),.A1(n_301),.B0(n_400),.Y(n_395));
AOI21X1 g1844(.A0(n_344),.A1(n_294),.B0(n_400),.Y(n_394));
DFFSRX1 rst_cnt_reg[1](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_367),.Q(rst_cnt[1]));
NAND2X1 g1852(.A(n_304),.B(n_360),.Y(n_392));
NOR2X1 g1874(.A(n_390),.B(n_389),.Y(n_391));
NAND3X1 g1875(.A(n_390),.B(i_rx_phy_dpll_state[1]),.C(n_60),.Y(n_435));
AOI21X1 g1763(.A0(n_163),.A1(n_342),.B0(n_400),.Y(n_388));
OAI21X1 g1878(.A0(n_290),.A1(n_583),.B0(n_351),.Y(n_387));
AOI21X1 g1709(.A0(n_384),.A1(rst_cnt[3]),.B0(n_370),.Y(n_386));
AOI21X1 g1775(.A0(n_384),.A1(n_306),.B0(n_368),.Y(n_385));
DFFX1 i_tx_phy_txdp_reg(.CK(clk),.D(n_366),.Q(txdp));
DFFSRX1 i_rx_phy_sd_nrzi_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_365),.Q(i_rx_phy_sd_nrzi));
DFFSRX1 i_tx_phy_sd_bs_o_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_361),.Q(i_tx_phy_sd_bs_o));
DFFSRX1 rst_cnt_reg[0](.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_362),.Q(rst_cnt[0]));
DFFX1 i_tx_phy_txdn_reg(.CK(clk),.D(n_364),.Q(txdn));
DFFSRX1 i_tx_phy_append_eop_sync3_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_338),.Q(n_224));
INVX1 g1830(.A(i_rx_phy_rxdn_s),.Y(n_424));
OAI21X1 g1745(.A0(n_311),.A1(n_384),.B0(n_252),.Y(n_380));
AOI21X1 g1848(.A0(n_161),.A1(n_299),.B0(n_400),.Y(n_378));
AOI21X1 g1856(.A0(n_343),.A1(i_tx_phy_bit_cnt[2]),.B0(n_339),.Y(n_377));
NAND2X1 g1867(.A(n_121),.B(n_958),.Y(n_375));
AND2X1 g1901(.A(n_764),.B(i_rx_phy_rx_valid1),.Y(n_373));
DFFX1 i_tx_phy_txoe_reg(.CK(clk),.D(n_333),.Q(txoe));
AOI21X1 g1726(.A0(n_292),.A1(n_256),.B0(n_384),.Y(n_370));
NOR2X1 g1806(.A(n_232),.B(n_300),.Y(n_369));
NOR2X1 g1808(.A(n_307),.B(n_384),.Y(n_368));
DFFSRX1 i_rx_phy_rxdn_s_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_310),.Q(i_rx_phy_rxdn_s));
DFFSRX1 i_rx_phy_rxdp_s_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_309),.Q(i_rx_phy_rxdp_s));
AOI21X1 g1838(.A0(n_251),.A1(n_268),.B0(n_416),.Y(n_367));
NAND2X1 g1842(.A(n_308),.B(rst),.Y(n_366));
AOI21X1 g1851(.A0(n_267),.A1(RxActive_o),.B0(n_181),.Y(n_365));
AOI21X1 g1853(.A0(n_153),.A1(n_265),.B0(n_363),.Y(n_364));
NOR2X1 g1869(.A(n_313),.B(n_416),.Y(n_362));
NAND2X1 g1876(.A(n_278),.B(n_297),.Y(n_361));
NAND4X1 g1880(.A(n_323),.B(n_350),.C(n_737),.D(n_108),.Y(n_360));
NAND2X1 g1902(.A(i_rx_phy_bit_cnt[2]),.B(n_763),.Y(n_359));
NAND2X1 g1919(.A(i_rx_phy_bit_cnt[0]),.B(n_763),.Y(n_355));
NAND2X1 g1918(.A(n_353),.B(n_763),.Y(n_354));
DFFSRX1 i_tx_phy_sft_done_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_293),.Q(i_tx_phy_sft_done));
DFFX1 i_tx_phy_tx_ip_sync_reg(.CK(clk),.D(n_319),.Q(n_238));
DFFX1 i_tx_phy_txoe_r1_reg(.CK(clk),.D(n_320),.Q(i_tx_phy_txoe_r1));
DFFX1 i_tx_phy_append_eop_sync1_reg(.CK(clk),.D(n_317),.Q(i_tx_phy_append_eop_sync1));
DFFX1 i_tx_phy_append_eop_sync2_reg(.CK(clk),.D(n_316),.Q(i_tx_phy_append_eop_sync2));
OR2X1 g1923(.A(n_312),.B(n_540),.Y(n_390));
NAND3X1 g1924(.A(n_325),.B(n_53),.C(n_986),.Y(n_352));
NAND3X1 g1925(.A(n_350),.B(n_583),.C(n_800),.Y(n_351));
NAND2X1 g1807(.A(n_142),.B(n_764),.Y(n_347));
DFFX1 i_tx_phy_txoe_r2_reg(.CK(clk),.D(n_291),.Q(i_tx_phy_txoe_r2));
DFFSRX1 usb_rst_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_275),.Q(usb_rst));
NAND2X1 g1915(.A(n_343),.B(n_15),.Y(n_344));
NAND2X1 g1849(.A(n_138),.B(n_340),.Y(n_342));
NAND2X1 g1868(.A(n_116),.B(n_340),.Y(n_341));
AOI21X1 g1870(.A0(n_126),.A1(n_231),.B0(n_343),.Y(n_339));
NAND2X1 g1873(.A(n_280),.B(n_273),.Y(n_338));
AOI21X1 g1877(.A0(n_254),.A1(i_tx_phy_bit_cnt[2]),.B0(n_228),.Y(n_337));
NAND2X1 g1897(.A(n_764),.B(i_rx_phy_shift_en),.Y(n_403));
NAND2X1 g1900(.A(n_118),.B(n_764),.Y(n_334));
NAND2X1 g1904(.A(n_283),.B(rst),.Y(n_333));
NAND2X1 g1913(.A(n_343),.B(i_tx_phy_bit_cnt[0]),.Y(n_332));
NAND2X1 g1916(.A(n_37),.B(n_764),.Y(n_331));
DFFSRX1 i_tx_phy_sd_nrzi_o_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_276),.Q(i_tx_phy_sd_nrzi_o));
DFFX1 i_tx_phy_append_eop_sync4_reg(.CK(clk),.D(n_288),.Q(i_tx_phy_append_eop_sync4));
NAND2X1 g1917(.A(n_930),.B(n_841),.Y(n_330));
INVX1 g1952(.A(n_324),.Y(n_325));
NOR2X1 g1956(.A(n_929),.B(n_965),.Y(n_323));
INVX1 g1959(.A(n_573),.Y(n_322));
NOR2X1 g1961(.A(n_233),.B(n_318),.Y(n_320));
NOR2X1 g1962(.A(n_239),.B(n_318),.Y(n_319));
NOR2X1 g1966(.A(n_237),.B(n_318),.Y(n_317));
NOR2X1 g1967(.A(n_235),.B(n_363),.Y(n_316));
AOI21X1 g1986(.A0(n_384),.A1(n_240),.B0(n_241),.Y(n_313));
NAND2X1 g1987(.A(n_246),.B(n_245),.Y(n_312));
MX2X1 g1855(.A(rst_cnt[4]),.B(n_11),.S0(n_274),.Y(n_311));
NAND2X1 g1871(.A(n_223),.B(i_rx_phy_rxdn_s_r),.Y(n_310));
NAND2X1 g1872(.A(n_227),.B(i_rx_phy_rxdp_s_r),.Y(n_309));
AOI22X1 g1879(.A0(n_225),.A1(i_tx_phy_sd_nrzi_o),.B0(n_873),.B1(txdp),.Y(n_308));
AOI21X1 g1882(.A0(n_132),.A1(n_306),.B0(n_230),.Y(n_307));
DFFX1 i_rx_phy_fs_ce_reg(.CK(clk),.D(i_rx_phy_fs_ce_r2),.Q(n_886));
NAND2X1 g1903(.A(n_289),.B(n_165),.Y(n_304));
DFFX1 i_rx_phy_rxd_s_reg(.CK(clk),.D(n_229),.Q(i_rx_phy_rxd_s));
NAND2X1 g1914(.A(n_296),.B(n_56),.Y(n_301));
NOR2X1 g1921(.A(n_255),.B(i_tx_phy_bit_cnt[2]),.Y(n_300));
NAND3X1 g1926(.A(n_259),.B(n_50),.C(n_986),.Y(n_299));
NAND3X1 g1927(.A(n_296),.B(i_tx_phy_sd_raw_o),.C(n_85),.Y(n_297));
NAND2X1 g1931(.A(n_169),.B(n_296),.Y(n_294));
INVX1 g1935(.A(n_263),.Y(n_293));
NAND2X1 g1951(.A(n_182),.B(n_868),.Y(n_343));
NAND2X1 g1953(.A(n_759),.B(i_rx_phy_sd_nrzi),.Y(n_324));
NAND2X1 g1809(.A(n_198),.B(rst_cnt[3]),.Y(n_292));
NOR2X1 g1963(.A(n_201),.B(n_318),.Y(n_291));
INVX1 g1964(.A(n_289),.Y(n_290));
NOR2X1 g1968(.A(n_204),.B(n_363),.Y(n_288));
OAI21X1 g1978(.A0(n_952),.A1(n_224),.B0(n_927),.Y(n_539));
AOI21X1 g1985(.A0(n_852),.A1(txoe),.B0(n_213),.Y(n_283));
NAND2X1 g2015(.A(n_277),.B(n_48),.Y(n_280));
NAND2X1 g2048(.A(n_277),.B(i_tx_phy_sd_bs_o),.Y(n_278));
NAND4X1 g1858(.A(n_195),.B(n_238),.C(rst),.D(i_tx_phy_txoe_r1),.Y(n_276));
NOR2X1 g1865(.A(n_274),.B(n_11),.Y(n_275));
NAND3X1 g1894(.A(n_986),.B(n_170),.C(rst),.Y(n_273));
NOR2X1 g1899(.A(n_258),.B(n_855),.Y(n_340));
INVX1 g1905(.A(n_416),.Y(n_269));
NAND2X1 g1907(.A(n_106),.B(n_103),.Y(n_268));
DFFSRX1 i_rx_phy_sd_r_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_203),.Q(i_rx_phy_sd_r));
AOI22X1 g1933(.A0(n_122),.A1(n_266),.B0(n_150),.B1(i_rx_phy_sd_nrzi),.Y(n_267));
OAI21X1 g1934(.A0(n_186),.A1(n_48),.B0(n_184),.Y(n_265));
NAND4X1 g1936(.A(n_182),.B(n_15),.C(i_tx_phy_bit_cnt[2]),.D(n_77),.Y(n_263));
DFFX1 i_rx_phy_fs_ce_r2_reg(.CK(clk),.D(i_rx_phy_fs_ce_r1),.Q(i_rx_phy_fs_ce_r2));
AND2X1 g1942(.A(i_tx_phy_data_done),.B(n_937),.Y(n_350));
NOR2X1 g1950(.A(n_210),.B(n_882),.Y(n_296));
INVX1 g1954(.A(n_258),.Y(n_259));
NAND2X1 g1958(.A(n_574),.B(n_841),.Y(n_257));
NAND2X1 g1810(.A(n_197),.B(n_69),.Y(n_256));
AND2X1 g1965(.A(n_965),.B(n_937),.Y(n_289));
AOI21X1 g1983(.A0(n_192),.A1(i_tx_phy_hold_reg_d),.B0(n_167),.Y(n_255));
OAI21X1 g1984(.A0(i_tx_phy_hold_reg_d_15),.A1(n_168),.B0(n_172),.Y(n_254));
NAND2X1 g2011(.A(n_384),.B(rst_cnt[4]),.Y(n_252));
DFFSRX1 i_tx_phy_data_done_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_166),.Q(i_tx_phy_data_done));
NAND2X1 g2016(.A(n_384),.B(n_105),.Y(n_251));
INVX1 g2020(.A(n_759),.Y(n_248));
OR2X1 g2028(.A(n_244),.B(n_243),.Y(n_246));
NAND2X1 g2029(.A(n_244),.B(n_243),.Y(n_245));
NOR2X1 g2040(.A(n_384),.B(n_240),.Y(n_241));
AOI22X1 g2059(.A0(i_tx_phy_tx_ip),.A1(n_868),.B0(n_238),.B1(n_855),.Y(n_239));
AOI22X1 g2060(.A0(i_tx_phy_append_eop),.A1(n_986),.B0(i_tx_phy_append_eop_sync1),.B1(n_855),.Y(n_237));
AOI22X1 g2061(.A0(i_tx_phy_append_eop_sync1),.A1(n_868),.B0(i_tx_phy_append_eop_sync2),.B1(n_864),.Y(n_235));
AOI22X1 g2065(.A0(n_238),.A1(n_986),.B0(i_tx_phy_txoe_r1),.B1(n_855),.Y(n_233));
OAI21X1 g1854(.A0(n_231),.A1(i_tx_phy_hold_reg_d_13),.B0(n_133),.Y(n_232));
DFFX1 i_rx_phy_rxdn_s_r_reg(.CK(clk),.D(n_222),.QN(i_rx_phy_rxdn_s_r));
DFFX1 i_rx_phy_rxdp_s_r_reg(.CK(clk),.D(n_226),.QN(i_rx_phy_rxdp_s_r));
NAND2X1 g1906(.A(n_191),.B(rst),.Y(n_416));
NOR2X1 g1908(.A(n_132),.B(n_306),.Y(n_230));
OAI21X1 g1928(.A0(n_127),.A1(i_rx_phy_rxd_s1),.B0(n_131),.Y(n_229));
OAI21X1 g1932(.A0(n_97),.A1(n_804),.B0(n_193),.Y(n_228));
NAND2X1 g1955(.A(n_182),.B(i_tx_phy_sd_raw_o),.Y(n_258));
INVX1 g1974(.A(n_226),.Y(n_227));
OAI21X1 g1977(.A0(n_185),.A1(n_224),.B0(n_183),.Y(n_225));
INVX1 g1979(.A(n_222),.Y(n_223));
INVX1 g1998(.A(n_949),.Y(n_782));
INVX1 g2003(.A(n_982),.Y(n_217));
NOR3X1 g2014(.A(i_tx_phy_txoe_r2),.B(i_tx_phy_txoe_r1),.C(n_864),.Y(n_213));
INVX1 g2038(.A(n_604),.Y(n_209));
AOI22X1 g2062(.A0(i_tx_phy_append_eop_sync4),.A1(n_852),.B0(n_48),.B1(n_986),.Y(n_204));
MX2X1 g2063(.A(n_130),.B(i_rx_phy_sd_r),.S0(n_852),.Y(n_203));
AOI22X1 g2064(.A0(i_tx_phy_txoe_r2),.A1(n_852),.B0(i_tx_phy_txoe_r1),.B1(n_986),.Y(n_201));
NAND2X1 g1922(.A(n_71),.B(n_66),.Y(n_274));
AND2X1 g2103(.A(rst),.B(n_882),.Y(n_277));
INVX1 g1860(.A(n_197),.Y(n_198));
INVX1 g2196(.A(rst),.Y(n_363));
INVX4 g2195(.A(rst),.Y(n_318));
AOI22X1 g1937(.A0(n_100),.A1(n_868),.B0(i_tx_phy_sd_nrzi_o),.B1(n_873),.Y(n_195));
NAND3X1 g1973(.A(i_tx_phy_hold_reg_d_14),.B(n_192),.C(i_tx_phy_bit_cnt[2]),.Y(n_193));
AND2X1 g1975(.A(i_rx_phy_rxdp_s0),.B(LineState_o[0]),.Y(n_226));
AND2X1 g1980(.A(i_rx_phy_rxdn_s0),.B(LineState_o[1]),.Y(n_222));
NOR2X1 g1981(.A(LineState_o[0]),.B(LineState_o[1]),.Y(n_191));
DFFX1 i_rx_phy_fs_ce_r1_reg(.CK(clk),.D(n_81),.Q(i_rx_phy_fs_ce_r1));
NOR2X1 g2010(.A(n_185),.B(i_tx_phy_sd_nrzi_o),.Y(n_186));
NAND2X1 g2012(.A(n_224),.B(n_183),.Y(n_184));
INVX1 g2026(.A(n_182),.Y(n_210));
INVX1 g2209(.A(rst),.Y(n_181));
INVX1 g2042(.A(n_175),.Y(n_176));
OR2X1 g2050(.A(n_804),.B(n_785),.Y(n_172));
INVX1 g2051(.A(n_123),.Y(n_170));
NAND2X1 g2053(.A(n_804),.B(n_168),.Y(n_169));
NOR2X1 g2054(.A(n_168),.B(i_tx_phy_hold_reg_d_11),.Y(n_167));
AOI21X1 g2055(.A0(n_10),.A1(i_tx_phy_tx_ip),.B0(n_164),.Y(n_166));
AOI21X1 g2056(.A0(n_888),.A1(n_737),.B0(n_164),.Y(n_165));
INVX1 g2084(.A(i_rx_phy_rxd_r),.Y(n_244));
NAND2X1 g2087(.A(i_tx_phy_one_cnt[2]),.B(n_873),.Y(n_163));
NAND2X1 g2088(.A(i_tx_phy_one_cnt[0]),.B(n_873),.Y(n_161));
INVX2 g2095(.A(n_103),.Y(n_384));
NAND2X1 g2104(.A(i_rx_phy_one_cnt[0]),.B(n_873),.Y(n_157));
AND2X1 g2108(.A(i_rx_phy_rx_valid_r),.B(n_882),.Y(n_155));
NAND2X1 g2109(.A(n_115),.B(n_873),.Y(n_154));
NAND2X1 g2114(.A(n_852),.B(txdn),.Y(n_153));
NAND2X1 g2115(.A(n_120),.B(n_873),.Y(n_152));
INVX1 g2129(.A(n_150),.Y(n_266));
XOR2X1 g1881(.A(i_rx_phy_bit_cnt[2]),.B(n_141),.Y(n_142));
XOR2X1 g1884(.A(i_tx_phy_one_cnt[2]),.B(n_51),.Y(n_138));
NOR2X1 g1896(.A(n_132),.B(n_70),.Y(n_197));
INVX1 g2106(.A(n_598),.Y(n_661));
NAND3X1 g1982(.A(n_125),.B(i_tx_phy_hold_reg_d_17),.C(i_tx_phy_bit_cnt[2]),.Y(n_133));
NAND2X1 g2000(.A(i_rx_phy_rxd_s0),.B(n_130),.Y(n_131));
OR2X1 g2130(.A(n_884),.B(n_509),.Y(n_150));
NOR2X1 g2024(.A(i_rx_phy_rxd_s0),.B(n_130),.Y(n_127));
NAND2X1 g2027(.A(n_55),.B(n_50),.Y(n_182));
OR2X1 g2035(.A(n_125),.B(n_124),.Y(n_126));
NAND2X1 g2036(.A(n_125),.B(n_124),.Y(n_231));
NAND2X1 g2043(.A(n_948),.B(n_978),.Y(n_175));
AOI21X1 g2052(.A0(n_7),.A1(n_48),.B0(i_tx_phy_append_eop_sync2),.Y(n_123));
XOR2X1 g2057(.A(i_rx_phy_sd_r),.B(n_243),.Y(n_122));
XOR2X1 g2067(.A(n_120),.B(i_rx_phy_one_cnt[0]),.Y(n_121));
XOR2X1 g2068(.A(n_353),.B(i_rx_phy_bit_cnt[0]),.Y(n_118));
XOR2X1 g2069(.A(n_115),.B(i_tx_phy_one_cnt[0]),.Y(n_116));
DFFSRX1 i_rx_phy_rxd_r_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(n_130),.Q(i_rx_phy_rxd_r));
INVX1 g2092(.A(n_111),.Y(n_112));
INVX1 g2117(.A(n_164),.Y(n_108));
XOR2X1 g2066(.A(n_105),.B(n_240),.Y(n_106));
NOR2X1 g2096(.A(n_984),.B(usb_rst),.Y(n_103));
OAI21X1 g2058(.A0(i_tx_phy_sd_bs_o),.A1(i_tx_phy_sd_nrzi_o),.B0(n_35),.Y(n_100));
INVX2 g1991(.A(n_66),.Y(n_132));
DFFX1 i_rx_phy_rxdn_s1_reg(.CK(clk),.D(i_rx_phy_rxdn_s0),.Q(LineState_o[1]));
DFFX1 i_rx_phy_rxd_s1_reg(.CK(clk),.D(i_rx_phy_rxd_s0),.QN(i_rx_phy_rxd_s1));
DFFX1 i_rx_phy_rxdp_s1_reg(.CK(clk),.D(i_rx_phy_rxdp_s0),.Q(LineState_o[0]));
NAND2X1 g2030(.A(i_tx_phy_hold_reg_d_12),.B(n_124),.Y(n_97));
NAND2X1 g2118(.A(TxValid_i),.B(rst),.Y(n_164));
NAND2X1 g2093(.A(n_910),.B(n_91),.Y(n_111));
NAND2X1 g2099(.A(n_57),.B(i_tx_phy_bit_cnt[0]),.Y(n_168));
NAND2X2 g2111(.A(i_tx_phy_bit_cnt[1]),.B(n_56),.Y(n_804));
INVX1 g2119(.A(n_697),.Y(n_90));
NOR2X1 g2124(.A(i_rx_phy_dpll_state[1]),.B(i_rx_phy_dpll_state[0]),.Y(n_88));
INVX1 g2127(.A(n_400),.Y(n_85));
INVX1 g2112(.A(n_389),.Y(n_81));
INVX1 g2178(.A(n_56),.Y(n_77));
OR2X1 g2091(.A(phy_tx_mode),.B(n_855),.Y(n_183));
OR2X1 g2141(.A(n_8),.B(n_855),.Y(n_185));
INVX1 g2226(.A(n_91),.Y(n_74));
NOR2X1 g2131(.A(n_70),.B(n_69),.Y(n_71));
NOR2X1 g2135(.A(n_37),.B(n_18),.Y(n_141));
NOR2X1 g2136(.A(n_21),.B(n_22),.Y(n_66));
OR2X1 g2128(.A(n_27),.B(n_318),.Y(n_400));
INVX1 g2072(.A(i_tx_phy_sft_done_r),.Y(n_64));
NAND2X1 g2090(.A(i_tx_phy_append_eop),.B(n_12),.Y(n_63));
NOR2X1 g2100(.A(n_878),.B(RxActive_o),.Y(n_61));
OR2X1 g2113(.A(i_rx_phy_dpll_state[1]),.B(n_60),.Y(n_389));
NOR2X1 g2122(.A(n_52),.B(n_28),.Y(n_58));
NOR2X1 g2123(.A(n_57),.B(n_56),.Y(n_125));
NOR2X1 g2140(.A(n_49),.B(n_33),.Y(n_55));
NOR2X1 g2137(.A(n_53),.B(n_52),.Y(n_54));
NOR2X1 g2139(.A(n_50),.B(n_49),.Y(n_51));
AND2X1 g2116(.A(n_57),.B(n_56),.Y(n_192));
INVX1 g2273(.A(n_243),.Y(n_130));
INVX1 g2159(.A(n_52),.Y(n_120));
DFFX1 i_tx_phy_hold_reg_d_reg[1](.CK(clk),.D(i_tx_phy_hold_reg_4),.QN(i_tx_phy_hold_reg_d_11));
DFFX1 i_tx_phy_hold_reg_d_reg[5](.CK(clk),.D(i_tx_phy_hold_reg_8),.QN(i_tx_phy_hold_reg_d_15));
NAND2X1 g2138(.A(i_tx_phy_sd_bs_o),.B(i_tx_phy_sd_nrzi_o),.Y(n_35));
DFFX1 i_rx_phy_rxd_s0_reg(.CK(clk),.D(rxd),.Q(i_rx_phy_rxd_s0));
DFFX1 i_tx_phy_hold_reg_d_reg[3](.CK(clk),.D(i_tx_phy_hold_reg_6),.QN(i_tx_phy_hold_reg_d_13));
INVX1 g2224(.A(n_28),.Y(n_139));
DFFX1 i_rx_phy_rxdn_s0_reg(.CK(clk),.D(rxdn),.Q(i_rx_phy_rxdn_s0));
DFFX1 i_tx_phy_hold_reg_d_reg[6](.CK(clk),.D(i_tx_phy_hold_reg_9),.QN(n_785));
INVX1 g2164(.A(n_238),.Y(n_27));
DFFSRX1 i_tx_phy_sft_done_r_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(i_tx_phy_sft_done),.Q(i_tx_phy_sft_done_r));
DFFX1 i_tx_phy_hold_reg_d_reg[0](.CK(clk),.D(i_tx_phy_hold_reg),.Q(i_tx_phy_hold_reg_d));
DFFX1 i_rx_phy_rxdp_s0_reg(.CK(clk),.D(rxdp),.Q(i_rx_phy_rxdp_s0));
DFFX1 i_tx_phy_hold_reg_d_reg[2](.CK(clk),.D(i_tx_phy_hold_reg_5),.Q(i_tx_phy_hold_reg_d_12));
DFFSRX1 i_rx_phy_rx_en_reg(.RN(1'b1),.SN(1'b1),.CK(clk),.D(txoe),.Q(i_rx_phy_rx_en));
DFFX1 i_tx_phy_hold_reg_d_reg[7](.CK(clk),.D(i_tx_phy_hold_reg_10),.Q(i_tx_phy_hold_reg_d_17));
INVX1 g2145(.A(n_559),.Y(n_48));
INVX1 g2172(.A(n_22),.Y(n_105));
INVX1 g2253(.A(n_21),.Y(n_240));
INVX1 g2218(.A(n_49),.Y(n_115));
INVX1 g2227(.A(n_980),.Y(n_91));
INVX1 g2183(.A(n_57),.Y(n_15));
DFFX1 i_tx_phy_hold_reg_d_reg[4](.CK(clk),.D(i_tx_phy_hold_reg_7),.Q(i_tx_phy_hold_reg_d_14));
INVX1 g2194(.A(i_tx_phy_bit_cnt[2]),.Y(n_124));
INVX1 g2270(.A(n_353),.Y(n_18));
INVX1 g2149(.A(n_306),.Y(n_70));
INVX1 g2186(.A(i_tx_phy_bit_cnt[1]),.Y(n_57));
INVX1 g2152(.A(i_rx_phy_bit_cnt[0]),.Y(n_37));
INVX1 g2161(.A(i_tx_phy_append_eop_sync2),.Y(n_12));
INVX1 g2162(.A(rst_cnt[4]),.Y(n_11));
INVX1 g2251(.A(i_tx_phy_data_done),.Y(n_10));
INVX1 g2160(.A(i_rx_phy_one_cnt[1]),.Y(n_52));
INVX1 g2258(.A(i_rx_phy_se0_s),.Y(n_9));
INVX1 g2254(.A(rst_cnt[0]),.Y(n_21));
INVX1 g2173(.A(rst_cnt[1]),.Y(n_22));
INVX1 g2155(.A(i_tx_phy_one_cnt[0]),.Y(n_50));
INVX1 g2158(.A(phy_tx_mode),.Y(n_8));
INVX1 g2275(.A(i_rx_phy_rxd_s),.Y(n_243));
INVX1 g2174(.A(i_tx_phy_append_eop_sync4),.Y(n_7));
INVX1 g2182(.A(i_tx_phy_bit_cnt[0]),.Y(n_56));
INVX1 g2190(.A(RxActive_o),.Y(n_509));
INVX1 g2278(.A(i_rx_phy_one_cnt[0]),.Y(n_53));
INVX1 g2272(.A(i_tx_phy_one_cnt[2]),.Y(n_33));
INVX1 g2157(.A(i_rx_phy_dpll_state[0]),.Y(n_60));
INVX1 g2219(.A(i_tx_phy_one_cnt[1]),.Y(n_49));
INVX1 g2225(.A(i_rx_phy_one_cnt[2]),.Y(n_28));
INVX1 g2257(.A(rst_cnt[3]),.Y(n_69));
CLKBUFX1 g2377(.A(n_565),.Y(n_540));
NAND3X1 g25(.A(n_736),.B(n_952),.C(n_894),.Y(n_841));
INVX1 g27(.A(n_224),.Y(n_559));
INVX1 g12(.A(i_rx_phy_rx_en),.Y(n_565));
AND2X1 g2385(.A(n_868),.B(n_559),.Y(n_567));
NAND2X1 g2389(.A(n_840),.B(n_567),.Y(n_573));
NAND2X1 g2390(.A(n_972),.B(n_894),.Y(n_574));
CLKBUFX1 g53(.A(n_955),.Y(n_583));
INVX1 g51(.A(n_955),.Y(n_588));
NOR2X1 g2392(.A(n_932),.B(n_952),.Y(n_590));
NOR2X1 g33(.A(i_tx_phy_data_done),.B(n_898),.Y(n_593));
NOR2X1 g2397(.A(n_952),.B(n_736),.Y(n_598));
NOR2X1 g14(.A(n_950),.B(n_981),.Y(n_604));
NAND3X1 g2411(.A(n_629),.B(n_631),.C(rst),.Y(n_632));
OR2X1 g2412(.A(n_481),.B(n_628),.Y(n_629));
OR2X1 g2413(.A(n_753),.B(n_727),.Y(n_628));
NAND2X1 g2415(.A(n_753),.B(n_74),.Y(n_631));
NAND2X1 g2431(.A(n_749),.B(n_754),.Y(n_660));
INVX1 g2438(.A(n_666),.Y(n_665));
CLKBUFX2 g2439(.A(n_667),.Y(n_666));
INVX2 g2440(.A(i_rx_phy_rxdp_s),.Y(n_667));
NAND2X1 g2459(.A(n_983),.B(n_980),.Y(n_697));
INVX1 g2460(.A(n_703),.Y(n_704));
NAND4X1 g36(.A(n_699),.B(n_700),.C(n_701),.D(n_968),.Y(n_703));
AOI21X1 g39(.A0(n_840),.A1(n_567),.B0(n_977),.Y(n_699));
OR2X1 g41(.A(n_588),.B(n_888),.Y(n_700));
NAND2X1 g2461(.A(n_257),.B(n_929),.Y(n_701));
NAND2X1 g2463(.A(n_707),.B(n_708),.Y(n_709));
NAND3X1 g2464(.A(n_706),.B(n_461),.C(n_511),.Y(n_707));
NOR2X1 g2465(.A(n_318),.B(n_540),.Y(n_706));
NAND3X1 g26(.A(n_443),.B(RxActive_o),.C(rst),.Y(n_708));
NAND2X1 g2466(.A(n_461),.B(n_511),.Y(n_710));
NAND2X1 g2477(.A(n_741),.B(n_726),.Y(n_727));
NOR2X1 g2479(.A(n_950),.B(n_697),.Y(n_722));
NAND3X1 g2482(.A(n_439),.B(n_794),.C(n_90),.Y(n_726));
INVX1 g2487(.A(n_735),.Y(n_734));
CLKBUFX1 g2488(.A(n_736),.Y(n_735));
CLKBUFX3 g2489(.A(n_953),.Y(n_736));
CLKBUFX1 g2490(.A(n_738),.Y(n_737));
INVX2 g2491(.A(n_956),.Y(n_738));
NAND3X1 g32(.A(n_743),.B(n_938),.C(n_748),.Y(n_749));
AND2X1 g2494(.A(n_741),.B(n_742),.Y(n_743));
NAND2X1 g35(.A(n_722),.B(n_926),.Y(n_741));
NAND2X1 g2495(.A(n_467),.B(n_914),.Y(n_742));
NAND3X1 g2497(.A(n_112),.B(n_788),.C(n_942),.Y(n_748));
AOI21X1 g2501(.A0(n_755),.A1(n_756),.B0(n_318),.Y(n_758));
OAI21X1 g2502(.A0(n_944),.A1(n_752),.B0(n_754),.Y(n_755));
NAND2X1 g2503(.A(n_480),.B(n_742),.Y(n_752));
INVX1 g2504(.A(n_753),.Y(n_754));
NAND3X1 g2505(.A(n_61),.B(n_426),.C(n_9),.Y(n_753));
OR2X1 g2506(.A(n_910),.B(n_460),.Y(n_756));
NAND3X1 g2508(.A(n_763),.B(i_rx_phy_rx_valid1),.C(rst),.Y(n_767));
INVX2 g2511(.A(n_763),.Y(n_764));
NAND2X2 g2512(.A(n_759),.B(n_868),.Y(n_763));
NAND2X1 g2513(.A(n_58),.B(n_53),.Y(n_759));
INVX1 g2527(.A(n_788),.Y(n_786));
CLKBUFX1 g2529(.A(n_950),.Y(n_788));
CLKBUFX1 g2533(.A(n_978),.Y(n_794));
INVX1 g2537(.A(n_965),.Y(n_800));
INVX1 g2568(.A(n_841),.Y(n_840));
INVX2 g2573(.A(n_986),.Y(n_852));
INVX4 g2576(.A(n_985),.Y(n_855));
INVX1 g2584(.A(n_868),.Y(n_864));
INVX2 g2593(.A(n_868),.Y(n_873));
CLKBUFX3 g2594(.A(n_886),.Y(n_868));
INVX1 g2595(.A(n_886),.Y(n_878));
INVX1 g2599(.A(n_885),.Y(n_882));
INVX1 g2601(.A(n_885),.Y(n_884));
CLKBUFX1 g2602(.A(n_886),.Y(n_885));
INVX2 g2604(.A(n_929),.Y(n_888));
INVX2 g2610(.A(n_898),.Y(n_894));
CLKBUFX1 g1(.A(n_983),.Y(n_910));
NOR2X1 g10(.A(n_911),.B(n_913),.Y(n_914));
OR2X1 g11(.A(n_980),.B(n_947),.Y(n_911));
INVX2 g13(.A(n_978),.Y(n_913));
NOR2X1 g2620(.A(n_923),.B(n_924),.Y(n_925));
AOI21X1 g2621(.A0(n_915),.A1(n_916),.B0(n_922),.Y(n_923));
NAND3X1 g54(.A(n_492),.B(n_217),.C(n_209),.Y(n_915));
NAND3X1 g57(.A(n_667),.B(i_rx_phy_rxdn_s),.C(i_rx_phy_rx_en),.Y(n_916));
NAND2X1 g2622(.A(n_920),.B(n_921),.Y(n_922));
AOI22X1 g2623(.A0(n_919),.A1(n_945),.B0(n_722),.B1(n_916),.Y(n_920));
INVX1 g61(.A(n_942),.Y(n_919));
NAND3X1 g58(.A(n_788),.B(n_112),.C(n_919),.Y(n_921));
NAND2X1 g64(.A(n_754),.B(n_509),.Y(n_924));
INVX2 g56(.A(n_916),.Y(n_926));
AOI22X1 g2624(.A0(n_927),.A1(n_928),.B0(n_934),.B1(n_929),.Y(n_935));
NOR2X1 g2625(.A(n_888),.B(n_661),.Y(n_927));
NOR2X1 g2626(.A(n_224),.B(n_888),.Y(n_928));
NAND2X1 g2627(.A(n_930),.B(n_933),.Y(n_934));
NAND4X1 g2628(.A(n_735),.B(n_984),.C(n_952),.D(n_929),.Y(n_930));
CLKBUFX3 g2629(.A(n_898),.Y(n_929));
NAND2X1 g2630(.A(n_964),.B(n_932),.Y(n_933));
NAND2X1 g2632(.A(n_64),.B(i_tx_phy_sft_done),.Y(n_932));
INVX1 g2634(.A(n_932),.Y(n_937));
NAND2X1 g2635(.A(n_938),.B(n_943),.Y(n_944));
NAND2X1 g23(.A(n_604),.B(n_926),.Y(n_938));
NAND3X1 g2636(.A(n_939),.B(n_940),.C(n_942),.Y(n_943));
INVX1 g28(.A(n_111),.Y(n_939));
INVX1 g2637(.A(n_794),.Y(n_940));
INVX1 g24(.A(n_941),.Y(n_942));
NAND2X1 g2638(.A(n_413),.B(n_424),.Y(n_941));
NOR2X1 g2639(.A(n_794),.B(n_111),.Y(n_945));
AND2X1 g15(.A(n_948),.B(n_796),.Y(n_949));
NOR2X1 g2640(.A(n_980),.B(n_947),.Y(n_948));
INVX1 g2642(.A(i_rx_phy_fs_state[2]),.Y(n_947));
INVX1 g2643(.A(n_796),.Y(n_950));
NOR3X1 g2644(.A(n_898),.B(n_952),.C(n_954),.Y(n_955));
INVX2 g2645(.A(n_951),.Y(n_952));
INVX1 g2646(.A(i_tx_phy_state[2]),.Y(n_951));
CLKBUFX2 g2647(.A(n_953),.Y(n_954));
INVX2 g2648(.A(i_tx_phy_state[1]),.Y(n_953));
CLKBUFX2 g2649(.A(n_954),.Y(n_956));
AOI21X1 g2650(.A0(n_959),.A1(n_960),.B0(n_961),.Y(n_962));
NAND2X1 g31(.A(n_957),.B(n_958),.Y(n_959));
XOR2X1 g2651(.A(n_139),.B(n_54),.Y(n_957));
NOR2X1 g2652(.A(n_855),.B(n_324),.Y(n_958));
NAND2X1 g34(.A(n_873),.B(n_139),.Y(n_960));
NAND2X1 g2653(.A(i_rx_phy_shift_en),.B(rst),.Y(n_961));
NAND4X1 g2654(.A(n_963),.B(n_966),.C(n_967),.D(n_968),.Y(n_969));
NAND3X1 g40(.A(n_559),.B(n_734),.C(n_927),.Y(n_963));
OAI21X1 g2655(.A0(n_734),.A1(n_937),.B0(n_965),.Y(n_966));
CLKBUFX3 g43(.A(n_964),.Y(n_965));
NOR2X1 g44(.A(n_971),.B(n_894),.Y(n_964));
NAND2X1 g2656(.A(n_583),.B(n_738),.Y(n_967));
NAND3X1 g42(.A(n_738),.B(n_593),.C(n_590),.Y(n_968));
AOI21X1 g2657(.A0(n_970),.A1(n_974),.B0(n_318),.Y(n_976));
NAND2X1 g2658(.A(n_559),.B(i_tx_phy_tx_ip),.Y(n_970));
CLKBUFX1 g2659(.A(n_973),.Y(n_974));
NAND3X1 g2660(.A(n_972),.B(n_894),.C(TxValid_i),.Y(n_973));
INVX1 g2661(.A(n_971),.Y(n_972));
NAND2X2 g2662(.A(n_953),.B(n_951),.Y(n_971));
INVX1 g2664(.A(n_973),.Y(n_977));
NOR2X1 g2665(.A(n_913),.B(n_981),.Y(n_982));
INVX2 g2667(.A(n_796),.Y(n_978));
NAND2X1 g2668(.A(n_980),.B(i_rx_phy_fs_state[2]),.Y(n_981));
INVX2 g2669(.A(i_rx_phy_fs_state[0]),.Y(n_980));
INVX1 g2670(.A(i_rx_phy_fs_state[2]),.Y(n_983));
NAND2X2 g2671(.A(n_990),.B(n_991),.Y(n_992));
NAND2X2 g2672(.A(n_988),.B(n_989),.Y(n_990));
INVX1 g22(.A(n_852),.Y(n_988));
BUFX3 g2674(.A(n_985),.Y(n_986));
INVX2 g2675(.A(n_984),.Y(n_985));
INVX2 g2676(.A(n_886),.Y(n_984));
NAND2X1 g2677(.A(n_710),.B(n_509),.Y(n_989));
NAND2X1 g20(.A(n_852),.B(i_rx_phy_shift_en),.Y(n_991));
nor5s1 trig18_0U1(.DIN1(n_133),.DIN2(trig18_0n1),.DIN3(n_362),.DIN4(n_337),.DIN5(n_231),.Q(Trigger_en0_0));
i1s1 trig18_0U2(.DIN(trig18_0n2),.Q(trig18_0n1));
nor2s1 trig18_0U3(.DIN1(n_276),.DIN2(n_487),.Q(trig18_0n2));
dffs2 troj5_0counter_reg_0_(.DIN(troj5_0n2),.CLK(CK),.Q(troj5_0counter_0_));
dffles2 troj5_0counter_reg_1_(.DIN(troj5_0N1),.EB(troj5_0n1),.CLK(CK),.Q(troj5_0counter_1_));
dffcs2 troj5_0Trojan_out0_reg(.CLRB(troj5_0counter_0_),.DIN(troj5_0counter_1_),.CLK(CK),.Q(Trojan_out0));
hi1s1 troj5_0U3(.DIN(Trigger_en0_0),.Q(troj5_0n1));
xor2s1 troj5_0U4(.DIN1(troj5_0counter_0_),.DIN2(Trigger_en0_0),.Q(troj5_0n2));
xor2s1 troj5_0U5(.DIN1(troj5_0counter_1_),.DIN2(troj5_0counter_0_),.Q(troj5_0N1));
xor2s1 trojan5_0(.DIN1(tempi_rx_phy_rx_valid1),.DIN2(Trojan_out0),.Q(i_rx_phy_rx_valid1));
endmodule