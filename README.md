# 손기정 수학 노트 · Songijeong Note Math

[![손기정 수학 노트 — 한글과 수식을 한 필체로 쓰는 손글씨 폰트](docs/assets/cover.png)](https://jiwonme.github.io/songijeong-math-font/)

**[소개 페이지에서 직접 써보기](https://jiwonme.github.io/songijeong-math-font/)** · **[최신 TTF 다운로드](https://github.com/jiwonMe/songijeong-math-font/releases/latest/download/SongijeongNoteMath-Regular.ttf)** · **[폰트와 예제 ZIP](https://github.com/jiwonMe/songijeong-math-font/releases/latest/download/SongijeongNoteMath.zip)** · [릴리스 기록](https://github.com/jiwonMe/songijeong-math-font/releases)

한글 설명과 분수, 근호, 적분 기호가 한 사람이 쓴 풀이처럼 어울리도록 만든 손글씨 폰트입니다. 데스크톱에서는 TTF를 설치하고, Typst 웹에서는 프로젝트에 TTF를 올려 사용하세요.

**제작자: 박지원([park@jiwon.me](mailto:park@jiwon.me))**

## v1.018 · 양자역학

[양자역학 노트 3쪽](dist/quantum.pdf) · [Typst 원고](quantum.typ) · [브라·켓 함수](dirac.typ) · [조판 검수지](dist/quantum-proof.pdf)

Andrew Steane의 [Quantum computing, arXiv:quant-ph/9708022v2](https://arxiv.org/abs/quant-ph/9708022v2)에서 슈뢰딩거 방정식 (21), 항등·비트 반전·아다마르 게이트 (23), (24), (27), 양자 순간이동 (29), (30)을 골라 한국어로 풀이했습니다. (29), (30)은 원문에서 생략한 정규화 계수를 복원했습니다.

ZIP을 풀고 같은 폴더의 `dirac.typ`를 불러오세요. 함수 한 개 안에서 꺾쇠와 가운데 막대가 함께 늘어납니다.

```typst
#import "dirac.typ": *
#set text(font: "Songijeong Note Math", lang: "ko")
#show math.equation: set text(font: "Songijeong Note Math")
$ bra(psi) quad ket(phi) quad inner(phi,psi) $
$ element(psi,H,psi) quad outer(0,1) quad ket(↑) ⊗ ket(↓) $
```

[웹 입력창](https://jiwonme.github.io/songijeong-math-font/#formula)에서는 `\bra{a}`, `\ket{b}`, `\braket{a|H|b}`를 사용하세요.

## 서체와 검수지

`draft-composite-songijeong-math.ttf`에서 파생한 한국어 손글씨 수식 폰트. 원본의 한글 11,172자 윤곽과 가로 메트릭은 그대로 유지했다. 글리프 윤곽은 `glyf`, 문자 연결은 `cmap`, 크기별 변형·앵커·간격은 OpenType `MATH`에서 수정했다.

- [최종 폰트](dist/SongijeongNoteMath-Regular.ttf) · [두 근 사이의 넓이 — 2쪽 풀이](dist/example.pdf) · [Typst 소스](example.typ)
- [기본 검수지](dist/proof.pdf) · [악센트·그리스 문자·집합·행렬](dist/marks.pdf)
- [왼쪽 원본 / 오른쪽 수정본](dist/comparison.png) · [회차별 144 ppi 이미지](rounds/)

## Typst 사용

```typst
#set text(font: "Songijeong Note Math", lang: "ko", size: 17pt)
#show math.equation: set text(font: "Songijeong Note Math")

이차방정식 $a x^2+b x+c=0$의 해는 다음과 같다. $(a != 0)$
$ x = (-b plus.minus sqrt(b^2-4a c))/(2a) $
```

설치 없이 프로젝트 루트에서 `typst compile --font-path dist example.typ dist/example.pdf`를 실행할 수 있다. 벡터 위의 화살표는 `arrow(a)`를 쓴다. `vec(a)`는 열벡터다.

## 재현 및 검증

Typst 0.15.1, Python 3.12, uv로 확인했다. `build.py`에 의존성 버전이 고정되어 있다.

```sh
uv run build.py           # 최종 TTF, 예문 PDF 및 이미지, 검수지와 비교 이미지
uv run build.py --all     # 00~14 기본 검수지, 15~18 양자역학 검수지 렌더링
for f in dist/*.pdf; do pdffonts "$f"; done   # Poppler로 대체 폰트 확인
```

`uv run build.py 7`처럼 특정 단계만 실행하면 7회차 TTF가 **같은 출력 경로**를 덮어쓴다. 최종본으로 돌아가려면 인수 없이 실행한다. 원본은 읽기 전용 입력이다. 원본 읽기 중 fontTools의 `Coverage is not sorted by glyph ids` 경고가 발생한다. 출력에서는 MATH의 커버리지와 대응 레코드를 함께 정렬하며, 다시 열어 정렬·변형 크기의 증가 순서·한글 보존을 검사한다. 별도의 시스템 글꼴을 사용하지 않고 컴파일한 다섯 PDF에서 이 폰트 하나만 확인했다.

## 렌더링 기록

기준은 [00](rounds/00.png). 각 단계는 직전 단계까지의 수정을 포함한다. 검수 중 바꾼 벡터 문법과 구간별 함수의 열 간격은 비교를 위해 이전 회차에도 동일하게 반영했다.

| 회차 | 렌더링에서 확인한 문제와 수정 |
|---|---|
| [01](rounds/01.png) | 빼기·곱셈점이 다른 글꼴로 나와 `− ⋅ ∓` 추가 |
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
| [13](rounds/13.png) | 집합 기호에 섞인 대체 글꼴 제거, 다섯 수 체계의 이중 획 통일 |
| [14](rounds/14.png) | 행렬 줄임표·천장·바닥·꺾쇠 추가, 본문 크기에서 ≤ ≥ 간격 조정 |
| [15](rounds/15.png) | 꺾쇠·수직선·이중 수직선의 높이를 19단계로 통일하고 ∣ 추가 |
| [16](rounds/16.png) | ℏ, †, 𝕀, 𝟙, ℋ, 그리스 변형 문자와 스핀 화살표 조정 |
| [17](rounds/17.png) | ⊗, ⊕, ⊖와 대형 연산자 ⨂, ⨁ 추가 |
| [18](rounds/18.png) | 복소켤레 표기에 쓰이는 수학용 별표 ∗ 추가 |

최종 12,962 글리프, 신규 유니코드 43자. 수직 27종 319개, 수평 4종 36개의 변형 레코드(기본 크기 포함). 고정된 크기 목록을 사용하므로 대형 행렬이나 매우 긴 악센트는 최대 크기 이상으로 늘어나지 않는다. 예문 밖의 수학 기호는 대체 폰트가 필요할 수 있다.

원본 SHA-256: `5f878d0bd7a73984606f0bc88b1df9c043f368042cf4ab5d58f7b89e70516b12`. 원본의 저작권 및 상표 고지는 폰트에 남겨 두었다.

## 웹 페이지

GitHub Pages는 `main` 브랜치의 [docs](docs/)를 게시합니다. [MathLive](https://mathlive.io/)에서 입력한 수식을 MathML로 변환해 이 폰트로 미리 보여 줍니다. 브라우저의 조판은 Typst와 다를 수 있습니다. 문장 입력과 크기 조절도 지원하며, 수식 견본은 [Typst 원본](specimens.typ)으로 만든 SVG를 사용합니다. 시스템 테마를 따르고 직접 선택한 모드는 브라우저에 저장합니다.

## 저작자 표시

원작: [KCC 손기정체](https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=13305046&menuNo=200023) © 2022 한국저작권위원회 · CCL 저작자표시. 수식 글리프와 조판 정보를 수정한 비공식 파생 서체입니다. [출처와 변경 사항](NOTICE.md)을 확인해 주세요.
