# 1936 SKC Note Math

[![모눈종이에 1936 SKC Note Math로 쓴 문장 ‘모든 획은 원의 합이다’와 푸리에 급수](docs/assets/cover.png)](https://jiwonme.github.io/1936-skc-note-math/)

**[소개 페이지에서 직접 써보기](https://jiwonme.github.io/1936-skc-note-math/)** · **[만든 과정](https://jiwonme.github.io/1936-skc-note-math/#about)** · **[최신 TTF 다운로드](https://github.com/jiwonMe/1936-skc-note-math/releases/latest/download/1936SKCNoteMath-Regular.ttf)** · **[폰트와 예제 ZIP](https://github.com/jiwonMe/1936-skc-note-math/releases/latest/download/1936SKCNoteMath.zip)** · [릴리스 기록](https://github.com/jiwonMe/1936-skc-note-math/releases)

한글 설명과 분수, 근호, 적분 기호가 한 사람이 쓴 풀이처럼 어울리도록 만든 손글씨 폰트입니다. 데스크톱에서는 TTF를 설치하고, Typst 웹에서는 프로젝트에 TTF를 올려 사용하세요.

**제작자: 박지원([park@jiwon.me](mailto:park@jiwon.me))**

## v1.028 · 프락투어

리 대수 𝔤나 소 아이디얼 𝔭에 쓰는 프락투어(독일 옛 활자체) 대문자와 소문자 52자를 보통 굵기와 굵은 글씨로 넣었습니다. 활자와 달리 굵은 획과 가는 획을 나누지 않고, 꺾이는 자리와 끝의 삐침을 살려 공책에 펜으로 쓰는 모양으로 그렸습니다. 전부터 있던 ℜ와 ℑ도 여기에 맞춰 다시 그렸습니다. [검수지](dist/fraktur-proof.pdf)

| 환경 | 보통 굵기 | 굵은 글씨 |
|---|---|---|
| Typst | `frak(g)` | `bold(frak(g))` |
| LaTeX | `\mathfrak{g}` | `\symbffrak{g}` |
| MathJax | `\mathfrak{g}` | `\boldsymbol{\mathfrak{g}}` |
| KaTeX | `\mathfrak{g}` | 명령이 없어 문자 `𝖌`를 직접 입력 |

산세리프와 고정폭 수학 알파벳, 필기체 소문자와 굵은 필기체는 아직 없습니다. 겹선체 소문자는 `𝕜`, 겹선체 숫자는 `𝟘`과 `𝟙`만 있습니다.

## v1.027 · 획의 강약, 이어 쓰는 함수 이름과 단위

**획의 강약.** 새로 그린 기호는 획의 굵기가 자로 그은 듯 고르기만 해서 원작 글자와 나란히 놓으면 어색했습니다. 괄호, 연산자, 화살표, 적분 기호를 다시 그려, 펜을 누르고 뗄 때처럼 획의 굵기가 달라지게 했습니다. 한 획 안에서 굵기가 달라지는 정도(변동계수의 중앙값)가 2.3%에서 9.3%가 되어 원작 라틴 문자의 9.8%와 비슷해졌습니다. 평균 굵기는 거의 그대로입니다. [검수지](dist/pressure-proof.pdf)

**이어 쓰는 단어.** lim, cos, arcsin 같은 함수 이름과 km, ml, kg 같은 단위 179개를 한 단어씩 붙여 쓴 글리프로 넣었습니다. 입력은 그대로 `cos`, `km`입니다. 따로 떨어진 단어만 바뀌므로 limit, cosmos, html 같은 낱말은 달라지지 않습니다. [전체 목록과 검수지](dist/words-proof.pdf)

- Typst와 웹에서는 바로 적용됩니다. LaTeX 본문과 `\text{km}`도 같습니다. LaTeX 수식의 `\sin`, `\lim`에는 [설정](#latex)이 필요합니다.
- 마이크로 단위는 기호 `µ`(U+00B5)로 입력하세요. 그리스 문자 `μ`(U+03BC)로 입력하면 Typst와 브라우저가 다음 글자와 따로 조판해 이어지지 않습니다. `kΩ`과 `MΩ`도 같은 이유로 LaTeX에서만 이어집니다.
- 끄려면 Typst는 `#set text(ligatures: false)`, CSS는 `font-variant-ligatures: none`을 쓰세요.

분수선과 근호의 윗줄은 조판 프로그램이 긋는 직선이라 굵기가 일정합니다.

## v1.025 · OFL 라이선스

원작 KCC 손기정체의 이용 조건을 CC BY로 잘못 적었던 것을 [SIL Open Font License 1.1](OFL.txt)로 바로잡았습니다. 폰트 파일 정보를 고치고 라이선스 문서를 함께 배포합니다. 글자 모양과 조판은 v1.024와 같습니다.

## v1.024 · 정확성, 늘어나는 기호, 문자 범위, 질감

v1.020을 점검해 찾은 문제를 네 단계로 고쳤습니다. 한글 11,172자와 라틴 문자 52자의 윤곽과 글자 폭은 원작 그대로입니다. 굵은 글씨와 첨자용 글자도 원작 윤곽의 펜 굵기만 조절해 만들었습니다.

| 단계 | 달라진 점 | 검수지 |
|---|---|---|
| v1.021 정확성 | 보통체와 똑같던 굵은 글씨를 실제로 굵게, 프라임의 크기와 위치, 악센트 아래의 점 없는 i·j, ⊙와 ◉ 구별, 가늘어진 위·아래첨자 | [굵은 글씨와 프라임](dist/bold-proof.pdf) |
| v1.022 늘어나는 기호 | 괄호·근호·화살표·윗줄을 필요한 길이만큼 연장, 묶음 괄호 ⏞ ⏟, 수식 안의 역슬래시(본문에서는 ₩ 모양) | [괄호와 화살표](dist/stretch-proof.pdf) |
| v1.023 문자 범위 | 부정·순서·집합 관계, 큰 연산자, 겹선체와 필기체 대문자 전체, Schrödinger와 Poincaré 같은 악센트 문자 | [추가한 기호와 문자](dist/coverage-proof.pdf) |
| v1.024 질감 | 첨자 전용 글리프로 굵기 보정, 고정폭 숫자, 세운 함수 이름, 글자마다 달랐던 힌팅 제거 | [첨자와 숫자](dist/texture-proof.pdf) |

Typst의 기본 수학 기호 290개 중 이 폰트로 쓸 수 있는 것이 164개에서 232개로 늘었습니다. 고정폭 숫자와 세운 함수 이름은 필요할 때 켭니다.

```typst
#show math.equation: set text(font: "1936 SKC Note Math", stylistic-set: 2) // sin, log, max를 세워 쓰기
#text(number-width: "tabular")[1,111.5] // 표에서 숫자 폭 맞추기
```

Word와 Windows 화면에서는 확인하지 못했습니다.

## v1.020 · 화학과 과학 수식

[화학 노트 2쪽](dist/chemistry.pdf) · [CS·물리·천문 노트 3쪽](dist/science.pdf) · [반응식·이온 검수지](dist/chemistry-proof.pdf) · [과학 기호 검수지](dist/science-proof.pdf)

[화학 원고](chemistry.typ)와 [과학 원고](science.typ)는 아래 논문의 식을 다시 조판하고, 직접 계산한 예제와 한국어 설명을 덧붙였습니다.

| 분야 | 노트의 주제 | arXiv 원문의 식 번호 |
|---|---|---|
| 화학 | 외계행성 대기의 가역 반응 6개와 정규화한 평형 상수 | [Heng & Tsai](https://arxiv.org/abs/1603.05418v2) (1), (2)의 첫 두 상수 |
| 컴퓨터과학 | 트랜스포머의 스케일 내적 어텐션 | [Vaswani et al.](https://arxiv.org/abs/1706.03762v7) (1) |
| 물리학 | 특수상대론의 4원 속도와 4원 운동량 | [Carroll](https://arxiv.org/abs/gr-qc/9712019v1) (1.98)–(1.101) |
| 천문학 | 광도 거리, 적색 편이, 거리 지수 | [Hogg](https://arxiv.org/abs/astro-ph/9905116v4) (20), (21), (25) |

[웹 입력창](https://jiwonme.github.io/1936-skc-note-math/#formula)에서 **화학식**을 선택하고 `CH4 + H2O <=> CO + 3H2` 또는 `SO4^2-`를 입력하세요. LaTeX 복사 결과는 mhchem의 `\ce{…}` 형식입니다. 이 모드는 KaTeX 0.19.1과 mhchem을 사용합니다. [MIT](docs/vendor/katex/LICENSE) · [Apache 2.0](docs/vendor/katex/contrib/LICENSE-2.0.txt)

Typst에서는 [chem.typ](chem.typ)를 같은 폴더에 두고 분자나 이온 하나씩 입력합니다. 원자 수는 숫자, 전하는 `charge`, 상태는 `phase`로 구분합니다. 아래 함수는 조판용이며 반응식의 계수를 자동으로 맞추지는 않습니다.

```typst
#import "chem.typ": chem
#set text(font: "1936 SKC Note Math", lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
$ chem("CH4") + chem("H2O") ⇌ chem("CO") + 3 chem("H2") $
$ chem("NH4", charge: "+") quad chem("SO4", charge: "2-") quad chem("NaCl", phase: "aq") $
```

## v1.019 · 1936 SKC Note Math

1936은 손기정 선수가 베를린 올림픽 마라톤에서 금메달을 딴 해입니다. 이를 기념해 서체 이름을 **1936 SKC Note Math**로 바꿨습니다. 글리프와 수식 조판은 v1.018과 같습니다.

기존 문서에서는 새 폰트를 설치한 뒤 Typst와 CSS의 폰트 이름을 `Songijeong Note Math`에서 `1936 SKC Note Math`로 바꾸세요. 이전 폰트는 [v1.018](https://github.com/jiwonMe/1936-skc-note-math/releases/tag/v1.018)에서 받을 수 있습니다.

## 양자역학

[양자역학 노트 3쪽](dist/quantum.pdf) · [Typst 원고](quantum.typ) · [브라·켓 함수](dirac.typ) · [조판 검수지](dist/quantum-proof.pdf)

Andrew Steane의 [Quantum computing, arXiv:quant-ph/9708022v2](https://arxiv.org/abs/quant-ph/9708022v2)에서 슈뢰딩거 방정식 (21), 항등·비트 반전·아다마르 게이트 (23), (24), (27), 양자 순간이동 (29), (30)을 골라 한국어로 풀이했습니다. (29), (30)은 원문에서 생략한 정규화 계수를 복원했습니다.

ZIP을 풀고 같은 폴더의 `dirac.typ`를 불러오세요. 함수 한 개 안에서 꺾쇠와 가운데 막대가 함께 늘어납니다.

```typst
#import "dirac.typ": *
#set text(font: "1936 SKC Note Math", lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
$ bra(psi) quad ket(phi) quad inner(phi,psi) $
$ element(psi,H,psi) quad outer(0,1) quad ket(↑) ⊗ ket(↓) $
```

[웹 입력창](https://jiwonme.github.io/1936-skc-note-math/#formula)에서는 `\bra{a}`, `\ket{b}`, `\braket{a|H|b}`를 사용하세요.

## 서체와 검수지

`draft-composite-songijeong-math.ttf`에서 파생한 한국어 손글씨 수식 폰트. 원본의 한글 11,172자 윤곽과 가로 메트릭은 그대로 유지했다. 글리프 윤곽은 `glyf`, 문자 연결은 `cmap`, 크기별 변형·앵커·간격은 OpenType `MATH`에서 수정했다.

- [최종 폰트](dist/1936SKCNoteMath-Regular.ttf) · [두 근 사이의 넓이 — 2쪽 풀이](dist/example.pdf) · [Typst 소스](example.typ)
- [기본 검수지](dist/proof.pdf) · [악센트·그리스 문자·집합·행렬](dist/marks.pdf)
- [왼쪽 원본 / 오른쪽 수정본](dist/comparison.png) · [회차별 144 ppi 이미지](rounds/)

## Typst 사용

```typst
#set text(font: "1936 SKC Note Math", lang: "ko", size: 17pt)
#show math.equation: set text(font: "1936 SKC Note Math")

이차방정식 $a x^2+b x+c=0$의 해는 다음과 같다. $(a != 0)$
$ x = (-b plus.minus sqrt(b^2-4a c))/(2a) $
```

설치 없이 프로젝트 루트에서 `typst compile --font-path dist example.typ dist/example.pdf`를 실행할 수 있다. 벡터 위의 화살표는 `arrow(a)`를 쓴다. `vec(a)`는 열벡터다.

## LaTeX

폰트 파일을 `.tex` 파일과 같은 폴더에 두고 XeLaTeX이나 LuaLaTeX으로 컴파일하세요. pdfLaTeX에서는 쓸 수 없습니다. TeX Live 2026의 두 엔진에서 확인했습니다.

```latex
\documentclass{article}
\usepackage{unicode-math}
\setmainfont{1936SKCNoteMath-Regular.ttf}
\setmathfont{1936SKCNoteMath-Regular.ttf}

\begin{document}
이차방정식의 근의 공식
\[ x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a} \]
\end{document}
```

수식의 굵은 글씨는 `\mathbf{F}` 대신 `\symbf{F}`로 씁니다.

LaTeX 수식은 `\sin`을 한 글자씩 놓기 때문에 이어 쓴 글리프가 나오지 않습니다. 이어 쓰려면 폰트 설정 다음에 아래 코드를 넣으세요. 단위는 `\mathrm{km}` 대신 `\text{km}`로 씁니다.

```latex
\makeatletter
\DeclareRobustCommand{\qopname}[3]{\mathop{\text{\normalfont #3}}\csname n#2limits@\endcsname}
\@for\n:=sin,cos,tan,sec,csc,cot,arcsin,arccos,arctan,sinh,cosh,tanh,coth,log,ln,lg,exp,dim,deg,hom,ker,arg\do
  {\expandafter\edef\csname\n\endcsname{\noexpand\qopname{}{o}{\n}}}
\@for\n:=lim,max,min,sup,inf,det,gcd,Pr\do
  {\expandafter\edef\csname\n\endcsname{\noexpand\qopname{}{m}{\n}}}
\renewcommand{\limsup}{\qopname{}{m}{lim\,sup}}
\renewcommand{\liminf}{\qopname{}{m}{lim\,inf}}
\makeatother
```

## MathJax와 KaTeX

[두 엔진으로 조판한 수식과 복사 가능한 HTML 예제](https://jiwonme.github.io/1936-skc-note-math/web-math.html) · [웹폰트 다운로드](https://jiwonme.github.io/1936-skc-note-math/assets/note.woff2)

**LaTeX를 MathML로 변환하고 브라우저에서 손글씨로 조판합니다.** MathJax의 CHTML·SVG나 KaTeX의 기본 HTML에 `font-family`만 덮어쓰는 방식이 아닙니다. 브라우저의 MathML 지원에 따라 간격과 괄호 높이가 Typst와 다를 수 있습니다.

[note.woff2](https://jiwonme.github.io/1936-skc-note-math/assets/note.woff2), [note-math.css](https://jiwonme.github.io/1936-skc-note-math/assets/note-math.css), [note-math.js](https://jiwonme.github.io/1936-skc-note-math/assets/note-math.js)를 HTML 파일과 같은 폴더에 두세요. 파일을 받지 않으려면 CSS와 스크립트 주소를 `https://cdn.jsdelivr.net/gh/jiwonMe/1936-skc-note-math@v1.028/docs/assets/`로 시작하게 바꾸면 됩니다. 폰트를 어디에서 쓰는지 알려 주려면 [사용처 집계](#사용처-집계)의 코드도 넣어 주세요. 아래 공통 설정에 **둘 중 한 엔진**의 코드를 이어 붙이면 됩니다. CDN 스크립트에는 인터넷 연결이 필요합니다. 로컬에서는 해당 폴더에서 `python3 -m http.server 8000`을 실행하고 `http://localhost:8000/`으로 접속하세요.

```html
<!doctype html>
<meta charset="utf-8">
<link rel="stylesheet" href="note-math.css">
<script src="note-math.js"></script>
<div id="eq" class="note"></div>
<script>
  const tex = String.raw`\mathbf{F} = -\nabla V`;
  const box = document.querySelector('#eq');
</script>
```

CSS는 첨자용 글리프(`ssty`)와 역슬래시(`ss01`)를 고릅니다. `noteMath()`는 `\mathbf`처럼 브라우저가 처리하지 않는 굵은 글씨를 실제 글자로 바꾸고, 화살표 위의 긴 설명이 잘리지 않게 합니다. KaTeX가 한 글자씩 나누는 `\mathrm{km}`을 한 단어로 묶고, 함수 이름과 변수 사이를 띄웁니다.

### MathJax 4

자동 조판을 끄고 `tex2mmlPromise()`가 반환한 MathML을 삽입합니다. 아래 예제는 직접 작성한 수식용입니다. 외부 입력을 받을 때는 허용할 매크로와 MathML 요소·속성을 제한하세요.

```html
<script>window.MathJax = { startup: { typeset: false } };</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@4.1.3/tex-chtml.js"></script>
<script>
  MathJax.startup.promise.then(async () => {
    const xml = await MathJax.tex2mmlPromise(tex, { display: true });
    const doc = new DOMParser().parseFromString(xml, 'application/xml');
    box.replaceChildren(doc.documentElement);
    noteMath(box);
  });
</script>
```

### KaTeX

`output: 'mathml'`을 선택하면 KaTeX의 HTML용 CSS나 전용 폰트를 별도로 불러올 필요가 없습니다.

```html
<script src="https://cdn.jsdelivr.net/npm/katex@0.19.1/dist/katex.min.js"></script>
<script>
  katex.render(tex, box, { displayMode: true, output: 'mathml' });
  noteMath(box);
</script>
```

본문 안에 넣을 때는 `<div>`를 `<span>`으로 바꾸고 MathJax는 `display: false`, KaTeX는 `displayMode: false`로 설정하세요. 웹폰트를 재배포할 때는 [라이선스 문서](OFL.txt)를 함께 넣어 주세요.

## 재현 및 검증

Typst 0.15.1, Python 3.12, uv로 확인했다. `build.py`에 의존성 버전이 고정되어 있다. 획의 강약은 `pen.py`, 이어 쓰는 단어는 `words.py`, 프락투어는 `fraktur.py`에서 만든다.

```sh
uv run build.py           # 최종 TTF와 웹폰트, 배포용 ZIP, 예문 PDF 및 이미지, 검수지와 비교 이미지
uv run build.py --all     # 00~27회차 검수지 렌더링
for f in dist/*.pdf; do pdffonts "$f"; done   # Poppler로 대체 폰트 확인
```

`uv run build.py 7`처럼 특정 단계만 실행하면 7회차 TTF가 **같은 출력 경로**를 덮어쓴다. 최종본으로 돌아가려면 인수 없이 실행한다. 원본은 읽기 전용 입력이다. 원본 읽기 중 fontTools의 `Coverage is not sorted by glyph ids` 경고가 발생한다. 출력에서는 MATH의 커버리지와 대응 레코드를 함께 정렬하며, 다시 열어 정렬·변형 크기의 증가 순서·한글 보존을 검사한다. 별도의 시스템 폰트를 사용하지 않고 컴파일한 PDF 16개에서 이 폰트 하나만 확인했다.

## 렌더링 기록

기준은 [00](rounds/00.png). 각 단계는 직전 단계까지의 수정을 포함한다. 검수 중 바꾼 벡터 문법과 구간별 함수의 열 간격은 비교를 위해 이전 회차에도 동일하게 반영했다.

| 회차 | 렌더링에서 확인한 문제와 수정 |
|---|---|
| [01](rounds/01.png) | 빼기·곱셈점이 다른 폰트로 나와 `− ⋅ ∓` 추가 |
| [02](rounds/02.png) | 등호가 좁고 근삿값이 높아 연산자 폭과 기울기를 수학축에 맞춤 |
| [03](rounds/03.png) | 사선처럼 보이는 숫자 1에 시작 획을 넣고 숫자 좌우 여백 정리 |
| [04](rounds/04.png) | 중첩 분수에서 짧은 근호를 17단계로 다시 그림 |
| [05](rounds/05.png) | 근지수가 너무 멀어진 것을 재조정하고 분수선과 첨자 간격 보정 |
| [06](rounds/06.png) | 세 줄 행렬을 감싸도록 괄호·절댓값·노름의 높이와 폭 확장 |
| [07](rounds/07.png) | 구간별 함수의 중괄호 끝과 가운데에서 뭉치던 획 수정 |
| [08](rounds/08.png) | 폭이 좁은 합과 곱 기호를 넓히고 상하한 간격 조정 |
| [09](rounds/09.png) | 적분의 양 끝을 굽혀 그리고 폐곡선·이중·삼중 적분에 적용 |
| [10](rounds/10.png) | 화살표·모자·윗줄·물결의 폭별 윤곽과 악센트 부착점 추가 |
| [11](rounds/11.png) | 그리스 대문자 매핑 오류 교정, 라틴 문자와 닮은 α ν ρ θ 수정 |
| [12](rounds/12.png) | 변수 𝑥와 ×를 구별하고 이탤릭 문자 여백 및 적분 하한 위치 재조정 |
| [13](rounds/13.png) | 집합 기호에 섞인 대체 폰트 제거, 다섯 수 체계의 이중 획 통일 |
| [14](rounds/14.png) | 행렬 줄임표·천장·바닥·꺾쇠 추가, 본문 크기에서 ≤ ≥ 간격 조정 |
| [15](rounds/15.png) | 꺾쇠·수직선·이중 수직선의 높이를 19단계로 통일하고 ∣ 추가 |
| [16](rounds/16.png) | ℏ, †, 𝕀, 𝟙, ℋ, 그리스 변형 문자와 스핀 화살표 조정 |
| [17](rounds/17.png) | ⊗, ⊕, ⊖와 대형 연산자 ⨂, ⨁ 추가 |
| [18](rounds/18.png) | 복소켤레 표기에 쓰이는 수학용 별표 ∗ 추가 |
| [19](rounds/19.png) | 화학 화살표 11종, 위·아래첨자와 과학 기호 추가 |
| [20](rounds/20.png) | 굵은 글씨·프라임·점 없는 i와 j·⊙, 위·아래첨자 굵기 교정 |
| [21](rounds/21.png) | 괄호·근호·화살표·악센트를 이어 붙여 연장, 묶음 괄호와 역슬래시 추가 |
| [22](rounds/22.png) | 관계 기호와 큰 연산자, 겹선체·필기체 대문자, 악센트 라틴 문자 추가 |
| [23](rounds/23.png) | 첨자 전용 글리프, 고정폭 숫자, 세운 함수 이름, 힌팅 제거 |
| [24](rounds/24.png) | 그림은 23회차와 같음. 폰트 정보의 라이선스를 OFL로 정정 |
| [25](rounds/25.png) | 굵기가 고르던 기호의 획에 원작 글자처럼 강약을 넣음 |
| [26](rounds/26.png) | 함수 이름과 단위 179개를 붙여 쓴 글리프 추가 |
| [27](rounds/27.png) | 프락투어 대·소문자를 두 굵기로 추가하고 ℜ와 ℑ를 같은 모양으로 다시 그림 |

최종 15,866 글리프, 신규 유니코드 670자. 수직 64종 693개, 수평 59종 243개의 변형 레코드와 이어 붙이는 규칙 89개가 있다(기본 크기와 첨자용 포함). `()[]{}|‖⌈⌉⌊⌋√`와 화살표, 윗줄, 묶음 괄호는 길이 제한 없이 늘어난다. 기울어지거나 굽은 획은 이어 붙이지 않아 꺾쇠는 7.9em, 모자와 물결은 6.4em, 사선은 4.8em이 최대다. ⟦⟧와 ⟪⟫도 7.3em까지만 있다. 여기에 없는 수학 기호는 대체 폰트가 필요하다.

원본 SHA-256: `5f878d0bd7a73984606f0bc88b1df9c043f368042cf4ab5d58f7b89e70516b12`. 원본의 저작권 및 상표 고지는 폰트에 남겨 두었다.

## 웹 페이지

GitHub Pages는 `main` 브랜치의 [docs](docs/)를 게시합니다. [jiwonme.github.io](https://jiwonme.github.io/)의 첫 화면도 같은 페이지입니다. 그 저장소에는 HTML 한 장만 있고 나머지 파일은 여기 것을 불러오므로, `docs/index.html`을 고치면 `site/home.py`로 다시 만들어 올려야 합니다. 소개 페이지는 스크롤에 맞춰 획을 하나씩 그리고 그 사이로 카메라를 움직입니다. 그리는 코드는 [stage.js](docs/stage.js) 하나이며 외부 라이브러리를 쓰지 않습니다. 배경의 모눈종이도 같은 3차원 공간에 있고, 초점에서 멀어질수록 점점 흐려집니다. 동작 줄이기를 켜면 장면마다 완성된 그림 한 장을 보여 주고, 스크립트를 쓸 수 없으면 글과 [Typst 견본](specimens.typ)만 남습니다.

‘조판한 수식’의 풀이 그림과 OpenType 기능, 아직 없는 것, [만든 과정](https://jiwonme.github.io/1936-skc-note-math/#about), 정보는 소개글 원고인 [article.md](article/article.md)와 [figures.typ](article/figures.typ)에서 가져옵니다. 원고의 ‘1936이라는 이름’과 ‘사용 방법’은 페이지에 따로 쓴 내용이 있어 가져오지 않습니다. 원고를 고치고 `site/article.py`를 실행하면 `docs/index.html`의 `<!-- article: … -->` 표시 사이가 새로 채워집니다. 예전 소개글 주소인 `about.html`은 그 자리로 넘어갑니다.

획은 [strokes.py](site/strokes.py)가 [Typst로 조판한 글자](site/stage.typ)와 [선화](site/)를 중심선으로 바꿔 만듭니다. 나무 선화는 이미지 생성 도구로 그렸습니다. 본문 명조는 [고운바탕](https://github.com/yangheeryu/Gowun-Batang)(SIL OFL)에서 페이지에 쓰인 글자만 추린 것이라 글을 고치면 다시 만들어야 합니다.

```sh
uv run site/strokes.py                        # docs/assets/strokes.json
uv run site/article.py                        # docs/index.html 속 소개글, docs/assets/figures
uv run site/serif.py GowunBatang-Regular.ttf  # docs/assets/serif.woff2
uv run site/cover.py                          # docs/assets/cover.png, og.png (설치된 Chrome 필요)
python3 site/home.py ../jiwonme.github.io/index.html  # jiwonme.github.io의 첫 화면
```

수식 입력에는 [MathLive](https://mathlive.io/)를 쓰고, 결과는 KaTeX로 MathML로 바꿔 이 폰트로 보여 줍니다. 브라우저의 조판은 Typst와 다를 수 있습니다. 테마는 시스템 설정을 따르며 직접 고른 모드는 브라우저에 저장합니다.

## 사용처 집계

CSS 다음에 아래 코드를 넣으면 폰트 요청이 `font.jiwon.me`를 거쳐 가고, 이 서버가 어느 사이트에서 쓰는지 기록합니다. 폰트 파일은 jsDelivr에서 받으며, 서버가 멈추면 곧바로 jsDelivr에 요청합니다. 기록을 원하지 않으면 이 코드를 빼세요.

```html
<style>
  @font-face {
    font-family: '1936 SKC Note Math';
    src: url('https://font.jiwon.me/v1.028/note.woff2'),
         url('https://cdn.jsdelivr.net/gh/jiwonMe/1936-skc-note-math@v1.028/docs/assets/note.woff2');
    font-display: swap;
  }
</style>
```

남기는 것은 사이트의 도메인, 폰트 버전, 날짜, 횟수입니다. 방문자의 IP 주소와 브라우저 정보는 이 기록에 넣지 않고 쿠키도 쓰지 않습니다. 다만 요청을 처리하는 Cloudflare는 IP 주소와 브라우저 정보를 받으며, 보안 통계용으로 일부 요청의 기록을 한 달가량 보관합니다.

파일을 내려받아 쓰는 사이트는 이 방법으로 알 수 없습니다. 알려 주고 싶다면 배지를 달아 주세요. Chrome 계열 브라우저로 방문하면 배지를 단 페이지의 주소를 기록하며, 주소에서 물음표부터 뒷부분은 뺍니다. Safari와 Firefox는 페이지 주소를 보내지 않으므로 도메인만 기록합니다. GitHub README에 단 배지는 GitHub가 그림을 대신 받아 오므로 기록되지 않습니다.

```html
<a href="https://jiwonme.github.io/1936-skc-note-math/"><img src="https://font.jiwon.me/badge.svg" alt="1936 SKC Note Math" height="32" referrerpolicy="no-referrer-when-downgrade"></a>
```

서버는 [worker.js](cdn/worker.js) 하나이며 Cloudflare Workers에서 실행하고 D1에 기록합니다. 기록을 마치면 jsDelivr에 있는 같은 버전의 파일로 넘겨주므로 새 버전을 내도 서버를 고칠 필요가 없습니다. 목록은 `https://font.jiwon.me/usage`에서 볼 수 있습니다. 암호는 `USAGE_KEY`의 값이고 사용자 이름은 비워 두어도 됩니다.

```sh
node --test cdn/worker.test.js
cd cdn
npx wrangler d1 execute DB --remote --file schema.sql  # 처음 한 번
npx wrangler secret put USAGE_KEY                      # 처음 한 번
npx wrangler deploy
```

## 라이선스와 저작자 표시

폰트는 [SIL Open Font License 1.1](OFL.txt)로 배포합니다. 원작: [KCC 손기정체](https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=13305046&menuNo=200023) © 2022 한국저작권위원회. 수식 글리프와 조판 정보를 수정한 비공식 파생 서체입니다. [출처와 이용 조건, 변경 사항](NOTICE.md)을 확인해 주세요.
