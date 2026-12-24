// typst compile --font-path dist example.typ dist/example.pdf
#let face = sys.inputs.at("face", default: "1936 SKC Note Math")
#let ink = luma(17)
#let sub = luma(74)
#let red = rgb("ff3600")
#let paper = white
#set document(title: "손으로 푸는 수학 — 두 근 사이의 넓이")
#set text(font: face, lang: "ko", size: 17pt, fill: ink)
#show math.equation: set text(font: face)
#set page(width: 500pt, height: 688pt, fill: paper, margin: (x: 42pt, y: 39pt),
  background: rect(width: 100%, height: 100%, stroke: none, fill:
    tiling(size: (12pt, 12pt), circle(radius: 0.44pt, fill: luma(200)))),
  footer: context text(size: 12pt, fill: sub)[1936 SKC Note Math #h(1fr) #counter(page).display("01") / 02],
  footer-descent: 44%)
#set par(leading: 0.68em)
#set block(spacing: 16pt)
#let heading(topic, title) = {
  text(fill: sub, size: 14pt)[수학 풀이 노트 #h(1fr) #topic]
  v(1pt)
  line(length: 100%, stroke: 1.4pt + red)
  v(6pt)
  text(size: 29pt)[#title]
  v(8pt)
}
// The red is too light for small letters, so there it only marks them.
#let step(n, body) = text(size: 19pt)[#underline(stroke: 1.4pt + red, offset: 4pt, evade: false, [#n.]) #h(3pt)#body]
#let answer(body) = box(inset: (x: 6pt, y: 3pt), fill: red, body)
#let note(body) = text(size: 15pt, underline(stroke: 1.4pt + red, offset: 4pt, evade: false, body))
#let eq(body) = align(center, text(size: 21pt, body))

#heading[이차함수 / 근의 공식][두 근 사이의 넓이는 얼마일까?]

포물선 $y=x^2-4x+3$과 $x$축이 둘러싼 부분을 찾아보자.

#step(1)[먼저 교점을 구한다.]

#eq[$ x = (-b plus.minus sqrt(b^2-4a c))/(2a) = (4 plus.minus sqrt(16-12))/2 $]

#eq[$ x = (4 plus.minus 2)/2 quad => quad #answer[$x=1, quad x=3$] $]

#note[검산] #h(5pt) $(x-1)(x-3)=x^2-4x+3$ 이므로 두 근이 맞다.

#v(8pt)
#step(2)[완전제곱식으로 바꾸어 본다.]

#eq[$ f(x) = (x-2)^2-1 $]

꼭짓점은 $(2,-1)$ 이고 대칭축은 $x=2$ 이다. 따라서 두 근 사이에서 포물선은 $x$축 아래에 있다.

#v(2pt)
#eq[$ 1 <= x <= 3 quad => quad f(x) <= 0 $]

#note[주의!] #h(5pt) 넓이를 구할 때는 함수값의 부호를 바꿔야 한다.

#pagebreak()
#heading[정적분 / 구분구적법][같은 넓이, 두 가지 풀이]

#step(1)[대칭을 이용해 절반만 적분한다.]

$t=x-2$ 로 놓으면 $-f(x)=1-t^2$ 이고, $-1 <= t <= 1$ 이다.

#eq[$ S = integral_1^3 abs(f(x)) dif x = 2 integral_0^1 (1-t^2) dif t $]

#eq[$ S = 2 [ t - t^3/3 ]_0^1 = 2 (1-1/3) = 4/3 $]

#v(8pt)
#step(2)[가느다란 직사각형의 넓이를 더한다.]

구간 $[0,1]$ 을 $n$등분하자. 각 직사각형의 폭은 $1/n$ 이고, 오른쪽 끝점 $t_k=k/n$ 에서 높이를 잰다.

#eq[$ S/2 = lim_(n -> infinity) sum_(k=1)^n (1-(k/n)^2) 1/n $]

#eq[$ = lim_(n -> infinity) (1- (n(n+1)(2n+1))/(6n^3)) = 2/3 $]

#note[여기까지가 절반!] #h(5pt) 두 배로 하면 역시 #answer[$S=4 slash 3$] 이다.
