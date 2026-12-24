// Text and formulas that the intro page writes stroke by stroke. One item per
// page, at 100pt so that one em is 100 SVG units. See strokes.py.
#set page(width: auto, height: auto, margin: 0pt, fill: none)
#set text(font: "1936 SKC Note Math", size: 100pt, lang: "ko", number-width: "tabular")
#show math.equation: set text(font: "1936 SKC Note Math")
// Olympedia, 1936 men's marathon, intermediate times of Son Gi-Jeong.
#let splits = (
  ("8", "27:36"), ("10", "34:10"), ("15", "51:55"), ("18", "1:02:19"), ("21.1", "1:12:19"), ("25", "1:24:49"),
  ("28", "1:35:29"), ("31", "1:46:20"), ("35", "2:01:11"), ("37", "2:08:33"), ("40", "2:19:40"),
)
#let items = (
  // The title: a pen stroke z(t) is a sum of circles, its Fourier series.
  every: [모든 획은], circle: [원], sum: [의 합이다],
  series: $ z(t) = sum_(n=-infinity)^infinity (integral_0^1 z(s) e^(-2 pi i n s) dif s) e^(2 pi i n t) $,
  // The same in two lines, for portrait screens.
  seriesA: $ z(t) = sum_(n=-infinity)^infinity c_n e^(2 pi i n t) $,
  seriesB: $ c_n = integral_0^1 z(s) e^(-2 pi i n s) dif s $,
  integral: $ integral_0^T v(t) dif t = 42.195 "km" $,
  total: $ T = #[2:29:19.2] $,
  sheet1: [이차방정식 $a x^2 + b x + c = 0$의],
  sheet2: [두 근은 다음과 같다.],
  roots: $ x = (-b plus.minus sqrt(b^2 - 4a c))/(2a) $,
  note: [판별식],
  gain: [+3:39],
  vector: $ vec(delim: #none, x_1, x_2, dots.v, x_n) $,
  squares: $ sum_(k=1)^n k^2 = (n(n+1)(2n+1))/6 $,
  gauss: $ integral_(-infinity)^infinity e^(-x^2) dif x = sqrt(pi) $,
  matrix: $ mat(a, b; c, d) mat(x; y) = mat(a x + b y; c x + d y) $,
)
#for (i, (km, time)) in splits.enumerate() {
  items.insert("km" + str(i), [#km km])
  items.insert("at" + str(i), [#time])
}
#for (i, (name, body)) in items.pairs().enumerate() {
  if i > 0 { pagebreak() }
  [#metadata(name) <name>]
  body
}
