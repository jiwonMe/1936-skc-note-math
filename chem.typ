// One chemical species per call. Digits are atom counts, except leading coefficients.
// Use charge: "2-" to align a charge above the final count.
#let chem(formula, charge: none, phase: none) = {
  let tokens = formula.matches(regex("[0-9]+|[^0-9]+"))
  assert(tokens.len() > 0, message: "Empty formula")
  let sup = if charge != none { text(charge.replace("-", "−")) }
  let body = []
  for (i, token) in tokens.enumerate() {
    let last = i == tokens.len() - 1
    let digits = token.text.match(regex("^[0-9]+$")) != none
    if digits and i > 0 {
      body = math.attach(body, br: text(token.text), tr: if last { sup })
    } else {
      body += text(token.text)
      if last and sup != none { body = math.attach(body, tr: sup) }
    }
  }
  if phase != none { body += text("(" + phase + ")") }
  body
}
