// Fraktur in both weights: alone, in formulas, in scripts and at text sizes.
#set page(width: 760pt, height: auto, margin: 20pt)
#set text(font: "1936 SKC Note Math", size: 24pt, lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
#set block(spacing: 20pt)
#let sheet(letters, style) = grid(columns: (1fr,)*13, row-gutter: 16pt, align: center,
  ..letters.clusters().map(c => text(size: 34pt, $style(#c)$)))
#let bfrak(body) = math.bold(math.frak(body))
#let upper = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
#sheet(upper, math.frak)
#sheet(lower(upper), math.frak)
#line(length: 100%, stroke: .6pt)
#sheet(upper, bfrak)
#sheet(lower(upper), bfrak)
#line(length: 100%, stroke: .6pt)
$ frak(g) = frak(h) ⊕ limits(⨁)_(alpha in Phi) frak(g)_alpha quad [frak(g), frak(g)] subset.eq frak(g) quad frak(s l)_2 (CC) quad frak(s o)(3) ≅ frak(s u)(2) $
$ frak(p) subset.eq frak(m) quad R_frak(p) quad R\/frak(a) frak(b) quad frak(a) inter frak(b) quad V(frak(a)) quad kappa(frak(p)) = R_frak(p)\/frak(p) R_frak(p) quad A_(frak(p)_1) $
$ ℜ(z) = (z + overline(z))/2 quad ℑ(z) quad frak(S)_n quad 2^(ℵ_0) = frak(c) quad cal(L)_X omega quad frak(X)(M) quad frak(F)[f] quad frak(M) ⊨ phi $
$ hat(frak(g)) quad tilde(frak(a)) quad overline(frak(q)) quad hat(frak(i)) quad arrow(frak(j)) quad hat(frak(M)) quad frak(g)^* quad frak(g)^(frak(h)^frak(k)) quad frak(f)^2 quad frak(P)_1^2 quad frak(F)_1 quad frak(Y)_1^2 $
$ A frak(A) cal(A) AA quad C frak(C) cal(C) CC quad R frak(R) cal(R) RR quad a frak(a) quad g frak(g) quad p frak(p) quad m frak(m) quad s frak(s) quad x frak(x) quad 3 frak(z) $
#for size in (9pt, 11pt, 14pt) { align(center, text(size: size)[환 $R$의 소 아이디얼 $frak(p)$를 포함하는 극대 아이디얼 $frak(m)$이 있다. 리 대수 $frak(g)$의 부분대수 $frak(h)$와 대칭군 $frak(S)_n$, 실수부 $frak(R)(z)$와 허수부 $frak(I)(z)$를 쓴다.]) }
