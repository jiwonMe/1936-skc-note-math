// typst compile --font-path dist quantum.typ dist/quantum.pdf
#import "dirac.typ": *
#let face = "1936 SKC Note Math"
#let red = rgb("ff3600")
#let source = "https://arxiv.org/abs/quant-ph/9708022v2"
#set document(title: "양자역학 노트 | 상태 벡터에서 양자 순간이동까지", author: "박지원")
#set text(font: face, lang: "ko", size: 16pt, fill: luma(17))
#show math.equation: set text(font: face)
#set page(width: 490pt, height: 674pt, margin: (x: 38pt, top: 36pt, bottom: 54pt),
  fill: white, footer: context text(size: 12pt)[
    #link(source)[A. Steane, Quantum computing · arXiv:quant-ph/9708022v2] #h(1fr) #counter(page).display("01") / 03
  ])
#set block(spacing: 14pt)
#set par(leading: .65em)
#let title(topic, t) = {
  text(fill: luma(74), size: 14pt)[양자역학 노트 #h(1fr) #topic]
  line(length: 100%, stroke: 1.4pt + red)
  text(size: 28pt, t)
  v(6pt)
}
// The red is too light for small letters, so there it only marks them.
#let label(t) = text(size: 18pt)[#box(baseline: -3pt, circle(radius: 3pt, fill: red)) #h(3pt) #t]
#let eq(body) = align(center, text(size: 20pt, body))
#let mark(body) = box(fill: red, inset: (x: 4pt, y: 2pt), body)
#let cite(t) = align(right, link(source, text(size: 13pt, fill: luma(74), t)))

#title[상태와 관측][브라와 켓을 어떻게 읽을까?]

상태 벡터 $ket(psi)$를 켓이라 부른다. 켓의 성분을 복소켤레로 바꾸고 행과 열을 뒤집으면 브라 $bra(psi)$가 된다.

#eq[$ ket(psi)=mat(a;b) quad bra(psi)=ket(psi)^†=mat(a^*, b^*) $]

#label[내적은 수, 외적은 연산자]

정규화한 상태를 자기 자신과 내적하면 $1$이다. 순서를 뒤집어 외적을 취하면 그 상태에 대한 사영 연산자를 얻는다.

#eq[$ inner(psi,psi) = abs(a)^2 + abs(b)^2 = 1 $]
#eq[$ P = outer(psi,psi) quad P^2 = P quad P^† = P $]

#label[시간에 따른 변화]

해밀토니안 $H$가 상태의 시간 변화를 결정한다. $ℏ$는 플랑크 상수를 $2 pi$로 나눈 값이다.

#eq[$ i ℏ dif/(dif t) ket(psi(t)) = H ket(psi(t)) $]
#cite[슈뢰딩거 방정식 · 식 (21)]

#mark[에너지 기댓값] #h(6pt) $element(psi(t), H, psi(t))$

#pagebreak()
#title[한 큐비트의 연산][기저를 바꾸는 게이트]

#label[기저 벡터로 연산자 만들기]

항등 연산자 $I$는 두 기저 상태를 그대로 둔다. 반면 $X$는 $ket(0)$과 $ket(1)$을 서로 맞바꾼다.

#eq[$ I &≡ outer(0,0) + outer(1,1) \
       X &≡ outer(0,1) + outer(1,0) $]
#cite[항등 게이트와 비트 반전 · 식 (23), (24)]

#label[아다마르 게이트]

여기서 $H$는 앞쪽의 해밀토니안이 아니라 아다마르 게이트다. 두 기저 상태에 작용할 때 상대 부호가 어떻게 달라지는지 보자.

#eq[$ H ≡ 1/sqrt(2) [(ket(0)+ket(1))bra(0)+(ket(0)-ket(1))bra(1)] $]
#cite[아다마르 게이트 · 식 (27)]

#eq[$ H ket(0) = (ket(0)+ket(1))/sqrt(2) quad H ket(1) = (ket(0)-ket(1))/sqrt(2) $]

#mark[검산] #h(4pt) $H^† H = I$ 이므로 내적이 보존된다.

#eq[$ element(0,H^† H,1)=inner(0,1)=0 $]

#pagebreak()
#set block(spacing: 10pt)
#title[세 큐비트의 연산][양자 순간이동의 네 갈래]

앨리스는 $ket(phi)=a ket(0)+ b ket(1)$을 전송하려 한다. 앨리스와 밥이 미리 나눠 가진 벨 쌍을 뒤에 붙여 세 큐비트를 만든다.

#eq[$ ket(Psi_0) = ket(phi) ⊗ (ket(00)+ket(11))/sqrt(2) $]
#eq[$ = (a ket(000)+b ket(100)+a ket(011)+b ket(111))/sqrt(2) $]
#cite[초기 상태 · 식 (29)에 정규화 계수 복원]

#label[첫 두 큐비트를 측정하기 직전]

첫 큐비트로 둘째를 제어하는 CNOT을 적용하고, 첫 큐비트에 아다마르 게이트를 적용한다.

#eq[$ 2 ket(Psi_1) &= ket(00)(a ket(0)+b ket(1)) \
              &+ ket(01)(a ket(1)+b ket(0)) \
              &+ ket(10)(a ket(0)-b ket(1)) \
              &+ ket(11)(a ket(1)-b ket(0)) $]
#cite[측정 전 상태 · 식 (30)에 정규화 계수 복원]

#mark[밥의 보정] #h(4pt) 각 결과의 확률은 $1 slash 4$이다. 결과에 따라 아래 연산으로 $ket(phi)$를 복원한다.

#eq[$ 00: I quad 01: X quad 10: Z quad 11: Z X $]
