// typst compile --font-path dist chemistry.typ dist/chemistry.pdf
#import "chem.typ": chem
#let face = "1936 SKC Note Math"
#let red = rgb("ff3600")
#let paper = white
#let source = "https://arxiv.org/abs/1603.05418v2"
#set document(title: "화학 노트 | 외계행성 대기의 화학 평형", author: "박지원")
#set text(font: face, lang: "ko", size: 16pt, fill: luma(17))
#show math.equation: set text(font: face)
#set page(width: 490pt, height: 674pt, margin: (x: 38pt, top: 36pt, bottom: 54pt),
  fill: paper, footer: context text(size: 12pt)[
    #link(source)[K. Heng & S.-M. Tsai · arXiv:1603.05418v2] #h(1fr) #counter(page).display("01") / 02
  ])
#set block(spacing: 13pt)
#set par(leading: .63em)
#let title(topic, t) = {
  text(fill: luma(74), size: 14pt)[화학 노트 #h(1fr) #topic]
  line(length: 100%, stroke: 1.4pt + red)
  text(size: 26pt, t)
  v(4pt)
}
// The red is too light for small letters, so there it only marks them.
#let label(t) = text(size: 18pt)[#box(baseline: -3pt, circle(radius: 3pt, fill: red)) #h(3pt) #t]
#let eq(body) = align(center, text(size: 20pt, body))
#let mark(body) = box(fill: red, inset: (x: 4pt, y: 2pt), body)
#let cite(t) = align(right, link(source, text(size: 13pt, fill: luma(74), t)))
#let nrel(x) = $tilde(n)_#chem(x)$

#title[반응식 읽기][외계행성의 대기에는 어떤 분자가 있을까?]

수소가 많은 대기에서 탄소, 수소, 산소, 질소가 이루는 분자를 살펴보자. 두 화살표는 반응이 양방향으로 일어날 수 있음을 뜻한다.

#label[탄소와 산소가 있는 반응]
#eq[$ chem("CH4") + chem("H2O") &⇆ chem("CO") + 3 chem("H2") \
      chem("CO2") + chem("H2") &⇆ chem("CO") + chem("H2O") $]

#label[탄화수소가 바뀌는 반응]
#eq[$ 2 chem("CH4") &⇆ chem("C2H2") + 3 chem("H2") \
      chem("C2H4") &⇆ chem("C2H2") + chem("H2") $]

#label[질소가 있는 반응]
#eq[$ 2 chem("NH3") &⇆ chem("N2") + 3 chem("H2") \
      chem("NH3") + chem("CH4") &⇆ chem("HCN") + 3 chem("H2") $]
#cite[Heng과 Tsai, 식 (1) · 원문 순서대로 재조판]

#mark[원자 수 검산] #h(3pt) 마지막 식에서 왼쪽 수소 원자는 $3+4=7$개다. 오른쪽도 $chem("HCN")$에 한 개, $3 chem("H2")$에 여섯 개로 총 일곱 개다.

#pagebreak()
#set block(spacing: 10pt)
#title[평형 상수][압력이 바뀌면 평형은 어디로 이동할까?]

수소 분자에 대한 수 밀도의 비를 $tilde(n)_X=n_X/nrel("H2")$로 쓴다.

#label[첫 번째 반응 · 메테인과 수증기]
#eq[$ K = nrel("CO")/(nrel("CH4") nrel("H2O")) = (P_0/P)^2 exp(- (Delta tilde(G)_(0,1))/(R_"univ" T)) $]

#label[두 번째 반응 · 이산화 탄소와 수소]
#eq[$ K_2 = (nrel("CO") nrel("H2O"))/nrel("CO2") = exp(- (Delta tilde(G)_(0,2))/(R_"univ" T)) $]
#cite[Heng과 Tsai, 식 (2) · 첫 두 식 발췌]

$P_0$는 기준 압력 $1 "bar"$, $T$는 절대 온도, $R_"univ"$는 기체 상수다. $Delta tilde(G)_(0,i)$는 반응 $i$의 표준 몰 깁스 에너지 변화다.

#mark[압력을 두 배로] #h(3pt) 온도를 고정하고 첫 번째 식에서 $P$ 대신 $2P$를 넣어 보자.
#eq[$ (P_0/(2P))^2 = 1/4 (P_0/P)^2 $]

첫 반응은 기체 분자 수가 둘에서 넷으로 늘어나므로 압축하면 왼쪽이 유리하다. 둘째 반응은 양쪽 모두 둘이라 압력 항이 없다.

#text(size: 14pt)[#underline(stroke: 1.4pt + red, offset: 4pt, evade: false, [주의!]) $K$는 수소 기준으로 정규화한 값이다. 표준 평형 상수는 온도가 같으면 일정하다.]
