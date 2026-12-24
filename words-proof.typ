// Function names and units written as one word, alone and in formulas.
// The µ is the micro sign U+00B5: Typst sets a Greek μ and a Latin m apart.
#set page(width: 720pt, height: auto, margin: 20pt)
#set text(font: "1936 SKC Note Math", size: 27pt, lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
#set block(spacing: 22pt)
#let sheet(words) = grid(columns: 7, column-gutter: 1fr, row-gutter: 20pt, ..words.split().map(w => [#w]))
#sheet("
  lim limsup liminf sup inf max min argmax argmin sin cos tan sec csc cot ctg tg sinc arcsin
  arccos arctan arccot arcsec arccsc sinh cosh tanh coth sech csch arsinh arcosh artanh log ln lg
  exp det dim deg gcd lcm hom ker arg mod tr rank sgn sign div curl grad rot diag span supp adj Pr
  Re Im im Tr Ker Hom Var Cov erf erfc id const
")
#line(length: 100%, stroke: .6pt)
#sheet("
  nm mm cm dm km pm fm µm mg kg µg ng ml mL dL cL kL µL cc ha ms µs ns ps fs hr Hz kHz MHz GHz THz
  kN Pa hPa kPa MPa GPa mmHg atm bar mN mJ kJ MJ GJ cal kcal eV keV MeV GeV TeV kW MW GW Wh kWh mW
  µW mV µV kV mA µA nA mAh mC µC nC mF µF nF pF kΩ MΩ mT µT nT Wb mH µH mol mmol µmol rad mrad sr
  dB cd lm lx Bq Sv mSv µSv Gy ppm ppb rpm bps kbps Mbps Gbps kB MB GB TB KB
")
#line(length: 100%, stroke: .6pt)
$ lim_(x -> 0) (sin x)/x = 1 quad max_(x in RR) cos x quad limsup_(n -> oo) a_n $
$ arcsin x + arccos x = pi/2 quad log_2 n quad x_max quad e^(sin x) $
$ v = 340 "m"\/"s" = 1224 "km"\/"h" quad 1 "atm" = 760 "mmHg" $
길이 5km, 부피 20ml, 질량 3.5kg, 주파수 60Hz

이어 쓰기 lim cos arcsin km ml

따로 쓰기 #text(ligatures: false)[lim cos arcsin km ml]

다른 낱말 limit cosmos html maximum kmh
#for size in (9pt, 11pt, 14pt) { align(center, text(size: size)[$x -> 0$일 때 $sin x$와 $tan x$는 $x$에 가깝다. 물 250 mL의 질량은 약 250 g, 즉 0.25 kg이고 1 kWh는 3.6 MJ이다.]) }
