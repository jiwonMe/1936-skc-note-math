// Fences, radicals, arrows, braces and accents beyond their largest drawn size.
#set page(width: 700pt, height: auto, margin: 20pt)
#set text(font: "1936 SKC Note Math", size: 17pt, lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
#set block(spacing: 20pt)
#let tall(n) = math.vec(delim: none, ..range(1, n + 1).map(i => $x_#i$))
$ lr((#tall(4))) quad lr((#tall(9))) quad lr([#tall(9)]) quad lr({#tall(9)}) quad lr(|#tall(9)|) quad lr(‖#tall(9)‖) quad lr(⌈#tall(9)⌋) quad lr(⌊#tall(9)⌉) $
$ sqrt(#tall(3)) quad sqrt(#tall(9)) quad f(x) = cases(1 & quad x > 0, 0 & quad x = 0, -1 & quad x < 0) quad lr(#tall(4) mid(\/) #tall(4)) quad lr(#tall(4) mid(\\) #tall(4)) quad G \\ H quad A ∖ B $
$ A stretch(->)^"가열" B quad A stretch(->)^"아주 긴 조건을 화살표 위에 쓴다" B quad A stretch(<-)_"역반응" B quad X stretch(<->)^"일대일 대응" Y $
$ P stretch(=>)^"따라서" Q quad P stretch(<=>)^"필요충분조건" Q quad P stretch(⇐)_"역" Q quad x stretch(|->)^"함수를 적용" y $
$ => quad ⇐ quad <=> quad ⟹ quad ⟸ quad ⟺ quad ⟼ quad stretch(⇌, size: #160pt) quad stretch(↑, size: #48pt) quad stretch(↓, size: #48pt) quad stretch(⇕, size: #48pt) $
$ overbrace(a + a + dots.c + a, n"개") quad underbrace(1 + 2 + 3 + dots.c + n, n(n+1)\/2) quad underbrace(x, "변수") quad overbracket(a + b + c) quad underbracket(a + b, "합") $
$ overparen(A B) quad overparen(A B C D E F G) quad underparen(a + b + c) quad overshell(x + y + z) quad undershell(p + q + r + s) $
$ hat(x) quad hat(a + b + c) quad tilde(f compose g compose h) quad macron(a + b + c + d + e) quad arrow(A B) quad arrow(A B C D E F G) quad accent(A B C, arrow.l) quad accent(A B C, arrow.l.r) $
