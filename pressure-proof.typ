// Original letters beside added signs, large enough to compare their strokes.
#set page(width: 720pt, height: auto, margin: 20pt)
#set text(font: "1936 SKC Note Math", size: 46pt, lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
#set block(spacing: 26pt)
#let pt(size, body) = text(size: size, body)
$ a + b = c - d $
$ x <= y != z in A union B $
$ integral_a^b f(x) dif x -> infinity $
#pt(36pt)[$ sum_(k=1)^n k^2 quad sqrt(a + b/c) quad mat(a, b; c, d) $]
#pt(36pt)[$ {x | x in RR} quad abs(v) quad chevron.l u, w chevron.r quad nabla f $]
#pt(36pt)[$ alpha nu rho theta quad cal(A) cal(F) cal(L) quad NN ZZ QQ quad P => Q $]
#for size in (9pt, 11pt, 14pt) { align(center, pt(size)[함수 $f(x) = a x^2 + b x + c$의 근은 $x = (-b plus.minus sqrt(b^2 - 4 a c))/(2 a)$이고, $integral_0^1 f(x) dif x <= max_(x in [0, 1]) f(x)$이다.]) }
