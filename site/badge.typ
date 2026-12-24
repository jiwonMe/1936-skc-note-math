// The badge a site can show to say it uses the font. Outlines only, on its own white paper.
// typst compile --root . --font-path . --ignore-system-fonts site/badge.typ docs/assets/badge.svg
#set page(width: auto, height: auto, margin: 0pt, fill: none)
#set text(font: "1936 SKC Note Math", size: 18pt, fill: rgb("#111111"), top-edge: "cap-height", bottom-edge: "baseline")
#box(inset: (x: 13pt, y: 11pt), radius: 4pt, fill: white, stroke: (paint: rgb("#d9d9d9"), thickness: 1pt))[
  #box(baseline: -2.5pt, circle(radius: 3.4pt, fill: rgb("#ff3600")))#h(8pt)1936 SKC Note Math
]
