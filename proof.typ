// Same rows at fixed baselines for all rounds, including the source font.
#let face = sys.inputs.at("face", default: "Songijeong Note Math")
#set page(width: 600pt, height: auto, margin: 14pt)
#set text(font: face, size: 20pt, fill: rgb("1c293d"), lang: "ko")
#show math.equation: set text(font: face)
#set block(spacing: 0pt)
#let row(height, body) = block(width: 100%, height: height, clip: false, align(center + horizon, body))
#row(36pt)[이차함수 $f(x)=x^2-4x+3$ 의 꼭짓점은 $(2,-1)$ 이다.]
#row(40pt)[$ 0123456789 quad x y z a b c d e f g h i j k l m n o p q r s t u v w $]
#row(40pt)[$ A B C D E F G H I J K L M N O P Q R S T U V W X Y Z $]
#row(42pt)[$ -1+2=1 quad a-b != b-a quad x times y div 2 plus.minus 3 dot 4 <= 5 >= 0 approx pi $]
#row(64pt)[$ x = (-b plus.minus sqrt(b^2-4a c))/(2a) quad (a+b)^2=a^2+2a b+b^2 $]
#row(82pt)[$ sqrt(2) quad root(3,x+1) quad sqrt(1+x^2) quad sqrt((a+b)/(c+d)) quad sqrt(1+sqrt(1+x)) $]
#row(85pt)[$ sum_(k=1)^n k = (n(n+1))/2 quad product_(i=1)^n x_i quad integral_0^pi sin x dif x = 2 $]
#row(82pt)[$ (a/b)^2 quad [(x+1)/(x-1)] quad abs((a+b)/2) quad mat(1, 2;3, 4) quad cases(x^2 & quad x>=0,0 & quad x<0) $]
#row(50pt)[$ a_1^2 + x_(i+1)^n + y_j^2 + f'(x) + e^(-x^2) quad arrow(a) dot arrow(b) = norm(a) norm(b) cos theta $]
#row(48pt)[$ alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega $]
#row(67pt)[$ lim_(x->0) (sin x)/x = 1 quad (partial f)/(partial x) quad nabla f quad RR subset CC quad x in A union B => x in B union A $]
#row(100pt)[$ mat(1,0,0;0,1,0;0,0,1) quad sqrt(1+(x^2)/(1+1/x)) quad integral_(-infinity)^infinity e^(-x^2) dif x = sqrt(pi) $]
