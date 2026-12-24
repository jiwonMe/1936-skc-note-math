// typst compile --font-path dist science.typ dist/science.pdf
#let face = "1936 SKC Note Math"
#let red = rgb("ff3600")
#let refs = (
  ("1706.03762v7", "Vaswani et al. · Attention Is All You Need"),
  ("gr-qc/9712019v1", "S. M. Carroll · Lecture Notes on General Relativity"),
  ("astro-ph/9905116v4", "D. W. Hogg · Distance measures in cosmology"),
)
#set document(title: "과학 수식 노트 | 컴퓨터과학 · 물리 · 천문", author: "박지원")
#set text(font: face, lang: "ko", size: 16pt, fill: luma(17))
#show math.equation: set text(font: face)
#set page(width: 490pt, height: 674pt, margin: (x: 38pt, top: 36pt, bottom: 56pt),
  fill: white, footer: context {
    let number = counter(page).get().first()
    let (id, title) = refs.at(number - 1, default: ("", ""))
    text(size: 12pt)[#link("https://arxiv.org/abs/" + id)[#title \ arXiv:#id] #h(1fr) #counter(page).display("01") / 03]
  })
#set block(spacing: 10pt)
#set par(leading: .65em)
#let title(topic, t) = {
  text(fill: luma(74), size: 14pt)[과학 수식 노트 #h(1fr) #topic]
  line(length: 100%, stroke: 1.4pt + red)
  text(size: 26pt, t)
  v(4pt)
}
// The red is too light for small letters, so there it only marks them.
#let label(t) = text(size: 18pt)[#box(baseline: -3pt, circle(radius: 3pt, fill: red)) #h(3pt) #t]
#let eq(body) = align(center, text(size: 19pt, body))
#let mark(body) = box(fill: red, inset: (x: 4pt, y: 2pt), body)
#let soft = math.op("softmax")
#let att = math.op("Attention")
#title[컴퓨터과학 / 트랜스포머][어텐션은 두 값에 어떤 가중치를 줄까?]

질의 $Q$와 키 $K$로 단어 사이의 관련도를 구하고 그 점수로 값 $V$를 섞는다.

#label[스케일 내적 어텐션 · 식 (1)]
#eq[$ att(Q,K,V) = soft((Q K^"T")/sqrt(d_k)) V $]

키 벡터의 차원 $d_k$가 커지면 내적의 크기도 커지기 쉽다. 이를 조절하기 위해 $sqrt(d_k)$로 나눈 뒤 각 행에 소프트맥스를 적용한다.

#mark[계산 예제] #h(3pt) 키와 질의의 차원이 $2$이고, 값은 하나의 수라고 하자.

#eq[$ Q=mat(1,0) quad K=mat(1,0;0,1) quad V=mat(2;6) $]

#eq[$ (Q K^"T")/sqrt(2) = mat(1/sqrt(2), 0) $]

첫 키의 가중치를 $w$라 하면 두 가중치의 합은 $1$이다.

#eq[$ w = e^(1/sqrt(2))/(e^(1/sqrt(2))+1) approx 0.670 $]
#eq[$ 2 w + 6 (1-w) approx 3.32 $]

첫 키의 가중치가 더 커서 결과는 단순 평균 $4$보다 작다.

#pagebreak()
#title[물리학 / 특수상대론][관찰자가 바뀌어도 같은 양은 무엇일까?]

빛의 속도를 $c=1$로 두고 시간 성분의 부호가 음수인 계량을 쓴다. 질량이 $m$인 입자와 함께 움직이는 시계가 재는 시간이 고유 시간 $tau$다.

#label[4원 속도와 4원 운동량 · 식 (1.98)–(1.100)]
#eq[$ U^mu = (dif x^mu)/(dif tau) quad eta_(mu nu) U^mu U^nu = -1 $]
#eq[$ p^mu = m U^mu $]

같은 지표가 위아래에 한 번씩 나오면 그 지표의 모든 성분을 더한다. 위의 두 식을 합치면 운동량의 시공간 내적은 $-m^2$이다.

#label[한 방향으로 움직이는 입자 · 식 (1.101)]
#eq[$ p^mu = (gamma m, v gamma m, 0, 0) quad gamma=1/sqrt(1-v^2) $]

#mark[계산 예제] #h(3pt) $v=0.6$일 때 $gamma=1.25$이다. 시간 성분과 공간 성분을 각각 제곱해 빼 보자.

#eq[$ -(p^0)^2 + (p^1)^2 &= -(1.25 m)^2 + (0.75 m)^2 \
                         &= -m^2 $]

입자가 정지한 좌표계에서는 $p^mu=(m,0,0,0)$이다. 성분은 달라져도 같은 내적이 나온다.

#pagebreak()
#title[천문학 / 관측 우주론][별빛이 네 배 어두우면 거리는 몇 배일까?]

광도 $L$은 천체가 단위 시간에 방출하는 에너지다. 복사 플럭스 $S$는 관측자가 단위 면적과 단위 시간당 받는 에너지다.

#label[광도 거리 · 식 (20), (21)]
#eq[$ D_L ≡ sqrt(L/(4 pi S)) $]
#eq[$ D_L = (1+z) D_M = (1+z)^2 D_A $]

$z$는 적색 편이, $D_M$은 횡방향 공변 거리, $D_A$는 각지름 거리다. 같은 천체라도 거리를 어떻게 정의하느냐에 따라 값이 달라진다.

#mark[계산 예제] #h(3pt) 광도가 같은 두 별에서 $S_2=S_1/4$라면
#eq[$ D_(L,2)/D_(L,1) = sqrt(S_1/S_2) = 2 $]

#label[거리 지수 · 식 (25)]
#eq[$ "DM" ≡ 5 log_10 (D_L/(10 "pc")) $]

거리 지수는 광도 거리가 $10 "pc"$일 때 $0$, $100 "pc"$일 때 $5$다. 두 별처럼 거리가 두 배가 되면 얼마나 커질까?
#eq[$ Delta "DM" = 5 log_10 2 approx 1.505 $]

#text(fill: luma(74), size: 14pt)[거리 지수 $"DM"$과 아래첨자가 있는 공변 거리 $D_M$은 서로 다른 양이다.]
