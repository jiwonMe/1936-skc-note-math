// Figures for the introduction article. One page per figure.
// site/article.py compiles them for the web page, once wide and once narrow for phones.
// For a blog: typst compile --root . --font-path . --ignore-system-fonts --ppi 144 article/figures.typ 'article/images/{0p}.png'
#let narrow = sys.inputs.at("narrow", default: "") != ""
#let web = sys.inputs.at("web", default: "") != ""
#import "../chem.typ": chem
#import "../dirac.typ": *
#let new = "1936 SKC Note Math"
#let old = "KCC-Sonkeechung Fill2 Math"
#let red = rgb("#ff3600")
#set page(width: if narrow { 345pt } else { 720pt }, height: auto, margin: if web { (x: 1pt, top: 6pt, bottom: 14pt) } else { (x: 40pt, y: 44pt) }, fill: if web { none } else { white })
#set text(font: new, size: if narrow { 21pt } else { 24pt }, fill: luma(17), lang: "ko")
#set par(leading: 0.75em)
#show math.equation: set text(font: new)
#let was(body) = { show math.equation: set text(font: old); text(font: old, body) }
#let tag(body) = text(size: 15pt, fill: luma(107), body)
#let pair(a, b) = if narrow {
  grid(columns: 1fr, row-gutter: (18pt, 38pt, 18pt), align: center, tag[초안], was(a), tag[1936 SKC Note Math], b)
} else {
  grid(columns: (1fr, 1fr), column-gutter: 40pt, row-gutter: 22pt, align: center + horizon,
    tag[초안], tag[1936 SKC Note Math], was(a), b)
}

// 1 Sample: one worked answer
#align(left)[
  #text(size: 30pt)[두 근 사이의 넓이]
  #v(4pt)
  $y = x^2 - 4x + 3$은 $x = 1$과 $x = 3$에서 $x$축과 만난다. 그 사이에서는 그래프가 축보다 아래에 있으므로 부호를 바꾸어 적분한다.
  #if narrow [
    $ S &= -integral_1^3 (x^2 - 4x + 3) dif x \ &= -[x^3/3 - 2x^2 + 3x]_1^3 = 4/3 $
  ] else [
    $ S = -integral_1^3 (x^2 - 4x + 3) dif x = -[x^3/3 - 2x^2 + 3x]_1^3 = 4/3 $
  ]
  따라서 넓이는 #text(fill: red)[$4\/3$]이다.
]
#pagebreak()
// 2 Fences around the same contents in both fonts
#let fences = {
  set text(size: 20pt)
  $ (a) quad (a/b) quad mat(1, 0, 0; 0, 1, 0; 0, 0, 1) quad mat(delim: "{", 1, 0, 0; 0, 1, 0; 0, 0, 1) $
}
#pair(fences, fences)
#pagebreak()
// 3 Radicals
#let roots = $ sqrt(2) quad sqrt((a+b)/(c+d)) quad sqrt(1 + x^2/(1 + 1/x)) $
// The contents of the first radicals hang below it, which its box does not count.
#pair(pad(bottom: 16pt, roots), roots)
#pagebreak()
// 4 Characters that looked like something else in the draft
#let alike = { set text(size: 40pt); $ 1 \/ l quad x times y quad a alpha $ }
#pair(alike, alike)
#pagebreak()
// 5 Scripts
#let scripts = { set text(size: 34pt); $ e^(-x^2/2) quad a^(b^(c^d)) $ }
#pair(scripts, scripts)
#pagebreak()
// 6 Operators
#let ops = $ sum_(k=1)^n k quad product_(i=1)^n x_i quad integral_0^pi sin x dif x $
#pair(ops, ops)
#pagebreak()
// 7 A bracket keeps growing
#[
  #set text(size: if narrow { 11pt } else { 15pt })
  #let col(n) = math.vec(delim: "{", ..range(1, n + 1).map(i => $x_#i$))
  #align(center, $ #col(1) quad #col(2) quad #col(3) quad #col(5) quad #col(8) quad #col(12) $)
]
#pagebreak()
// 8 Alphabets
#align(center)[
  #if narrow [
    $ a b c d e f g quad bold(a b c d e f g) $
    $ alpha beta gamma delta epsilon theta quad ell planck partial nabla $
    $ NN ZZ QQ RR CC quad cal(A B F H L P) $
  ] else [
    $ a b c d e f g quad bold(a b c d e f g) quad alpha beta gamma delta epsilon theta $
    $ NN ZZ QQ RR CC quad cal(A B F H L P) quad ell planck partial nabla $
  ]
]
#pagebreak()
// 9 Fields
#align(center)[
  #set text(size: 18pt) if narrow
  $ chem("CH4") + chem("H2O") ⇌ chem("CO") + 3 chem("H2") $
  $ ket(Phi^+) = 1/sqrt(2) (ket(00) + ket(11)) $
  $ "Attention"(Q, K, V) = "softmax"((Q K^T)/sqrt(d_k)) V $
]
#pagebreak()
// 10 ss02 and tnum
#set text(size: 19pt) if narrow
#let standing(body) = { show math.equation: set text(stylistic-set: 2); body }
#grid(columns: (1fr, 1fr), column-gutter: if narrow { 8pt } else { 40pt }, row-gutter: 26pt, align: center + horizon,
  tag[기본], tag[ss02 · 세운 이름],
  $ sin theta + log_2 n $, standing($ sin theta + log_2 n $),
  tag[기본], tag[tnum · 고정폭 숫자],
  align(center, box(align(right)[1,111.5 \ 24,680.9 \ 35,775.0])),
  align(center, box(align(right, text(number-width: "tabular")[1,111.5 \ 24,680.9 \ 35,775.0]))))
#pagebreak()
// 11 Sample: running text
#align(left)[
  #text(size: 30pt)[모든 획은 원의 합이다]
  #v(4pt)
  펜이 한 바퀴 돌아 제자리로 오는 길을 $z(t)$라 하자. 시작과 끝이 같으니 #box[$z(0) = z(1)$]이다. 이 길은 빠르기가 서로 다른 원운동을 더해 다시 그릴 수 있다.
  #if narrow [
    $ z(t) = sum_(n=-infinity)^infinity c_n e^(2 pi i n t) $
    $ c_n = integral_0^1 z(t) e^(-2 pi i n t) dif t $
  ] else [
    $ z(t) = sum_(n=-infinity)^infinity c_n e^(2 pi i n t), quad c_n = integral_0^1 z(t) e^(-2 pi i n t) dif t $
  ]
  $|c_n|$은 $n$번째 원의 반지름이고, $n$의 부호는 도는 방향이다. 원을 많이 더할수록 원래 획에 가까워진다.
]
#pagebreak()
// 12 The same rows in both fonts
#let rows = {
  set text(size: if narrow { 16pt } else { 14.5pt })
  set block(spacing: 1.7em)
  $ x = (-b plus.minus sqrt(b^2 - 4a c))/(2a) quad (a+b)^2 = a^2 + 2a b + b^2 $
  $ sqrt(2) quad root(3, x+1) quad sqrt((a+b)/(c+d)) quad sqrt(1 + sqrt(1+x)) $
  $ sum_(k=1)^n k = (n(n+1))/2 quad product_(i=1)^n x_i quad integral_0^pi sin x dif x = 2 $
  $ mat(1,0,0;0,1,0;0,0,1) quad integral_(-infinity)^infinity e^(-x^2) dif x = sqrt(pi) $
}
#pair(rows, rows)
#pagebreak()
// 13 Original letters among redrawn signs, large enough to see the pressure
#align(center)[
  #set text(size: if narrow { 36pt } else { 58pt })
  #if narrow [
    $ integral_a^b f(t) dif t $
    $ <= M (b - a) $
  ] else [
    $ integral_a^b f(t) dif t <= M (b - a) $
  ]
]
#pagebreak()
// 14 Words set letter by letter and joined
#let names = {
  set text(size: if narrow { 26pt } else { 30pt })
  [lim cos arcsin #linebreak() max log det #linebreak() km ml kg Hz]
}
#if narrow {
  grid(columns: 1fr, row-gutter: (18pt, 38pt, 18pt), align: center, tag[따로 놓은 글자], text(ligatures: false, names), tag[이어 쓴 글자], names)
} else {
  grid(columns: (1fr, 1fr), column-gutter: 30pt, row-gutter: 22pt, align: center + horizon,
    tag[따로 놓은 글자], tag[이어 쓴 글자], text(ligatures: false, names), names)
}
#pagebreak()
// 15 Fraktur
#align(center)[
  #if narrow [
    $ frak(A B C D E F G H) $
    $ frak(M P R S X Z) quad frak(a b c d g) $
    $ frak(g) = frak(h) ⊕ limits(⨁)_(alpha in Delta) frak(g)_alpha $
    $ frak(p) subset.eq frak(m) quad R_frak(p)\/frak(p) R_frak(p) $
  ] else [
    $ frak(A B C D E F G H) quad frak(M P R S X Z) quad frak(a b c d g m p x) $
    $ frak(g) = frak(h) ⊕ limits(⨁)_(alpha in Delta) frak(g)_alpha quad frak(p) subset.eq frak(m) quad R_frak(p)\/frak(p) R_frak(p) $
  ]
]
