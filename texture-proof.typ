// Script weights, tabular figures, upright function names and small sizes.
#set page(width: 720pt, height: auto, margin: 20pt)
#set text(font: "1936 SKC Note Math", size: 22pt, lang: "ko")
#show math.equation: set text(font: "1936 SKC Note Math")
#set block(spacing: 18pt)
$ x^2 + y_1^2 = r_(i+1)^(n-1) quad e^(-x^2/2) quad a^(b^(c^d)) quad 2^(2^(2^n)) quad T_(mu nu)^(alpha beta) quad e^(i(k x - omega t)) quad sum_(k=0)^(n-1) a_k x^k $
$ binom(n, k) quad integral_(-infinity)^infinity e^(-(x-mu)^2/(2 sigma^2)) dif x quad lim_(x -> 0^+) f(x) quad e^(hat(i) dot bold(k)) quad x^((a+b)/(c+d)) quad root(3, x) quad x_"최대" $
#let standing(body) = { show math.equation: set text(stylistic-set: 2); body }
$ sin theta + cos theta quad log_2 n quad max_x f(x) quad e^(sin x) quad "Var"(X) $
#standing[$ sin theta + cos theta quad log_2 n quad max_x f(x) quad e^(sin x) quad "Var"(X) $]
#align(center, grid(columns: 2, column-gutter: 60pt,
  align(right)[1,111.5 \ 24,680.9 \ 35,775.0],
  align(right, text(number-width: "tabular")[1,111.5 \ 24,680.9 \ 35,775.0])))
$ NN ZZ QQ RR CC EE PP quad a < b <= c quad a > b >= c quad a ≰ b $
#for size in (9pt, 11pt, 14pt) { align(center, text(size: size)[이차함수 $f(x) = a x^2 + b x + c$의 최솟값은 $-(b^2 - 4 a c)/(4 a)$이고, $x_1 + x_2 = -b/a$이다. 1936년 8월 9일]) }
