/////////////////////////////////////////////////////////////
// Created by: Synopsys DC Ultra(TM) in wire load mode
// Version   : R-2020.09-SP4
// Date      : Sun Sep 15 22:30:04 2024
/////////////////////////////////////////////////////////////


module c17 ( N1, N2, N3, N6, N7, N22, N23 );
  input N1, N2, N3, N6, N7;
  output N22, N23;
  wire   n6, n7, n8;

  NAND2XL U6 ( .A(N3), .B(N6), .Y(n7) );
  OAI21XL U7 ( .A0(N2), .A1(N7), .B0(n7), .Y(n6) );
  INVXL U8 ( .A(n6), .Y(N23) );
  AOI22XL U9 ( .A0(N3), .A1(N1), .B0(N2), .B1(n7), .Y(n8) );
  INVXL U10 ( .A(n8), .Y(N22) );
endmodule

