// Keep all delimiters of a single Dirac expression in one stretch group.
#let ket(x) = math.lr($|#x⟩$)
#let bra(x) = math.lr($⟨#x|$)
#let inner(x, y) = math.lr($⟨#x mid(|) #y⟩$)
#let element(x, a, y) = math.lr($⟨#x mid(|) #a mid(|) #y⟩$)
#let outer(x, y) = $ket(#x)bra(#y)$
