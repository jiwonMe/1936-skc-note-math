// 1936 SKC Note Math: prepare MathML from KaTeX or MathJax for browsers.
// Call noteMath(element) on the container after rendering a formula.
const noteMath = (() => {
  // Chrome ignores mathvariant="bold" and its kin, so write the real letters.
  const starts = {
    bold: [0x1d400, 0x1d6a8, 0x1d7ce], italic: [0x1d434, 0x1d6e2], 'bold-italic': [0x1d468, 0x1d71c, 0x1d7ce],
    script: [0x1d49c], 'bold-script': [0x1d4d0], fraktur: [0x1d504], 'bold-fraktur': [0x1d56c],
    'double-struck': [0x1d538, 0, 0x1d7d8], 'sans-serif': [0x1d5a0, 0, 0x1d7e2],
    'bold-sans-serif': [0x1d5d4, 0x1d756, 0x1d7ec], monospace: [0x1d670, 0, 0x1d7f6],
  };
  const greek = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡϴΣΤΥΦΧΨΩ∇αβγδεζηθικλμνξοπρςστυφχψω∂ϵϑϰϕϱϖ';
  // Letters that Unicode had already encoded elsewhere.
  const taken = {
    italic: 'hℎ', script: 'BℬEℰFℱHℋIℐLℒMℳRℛeℯgℊoℴ',
    fraktur: 'CℭHℌIℑRℜZℨ', 'double-struck': 'CℂHℍNℕPℙQℚRℝZℤ',
  };
  function letter(char, variant) {
    const [latin, greeks, digits] = starts[variant];
    const known = (taken[variant] ?? '').indexOf(char);
    if (known >= 0 && known % 2 === 0) return taken[variant][known + 1];
    if (/[A-Z]/.test(char)) return String.fromCodePoint(latin + char.charCodeAt() - 65);
    if (/[a-z]/.test(char)) return String.fromCodePoint(latin + char.charCodeAt() - 71);
    if (/[0-9]/.test(char) && digits) return String.fromCodePoint(digits + +char);
    const i = greek.indexOf(char);
    return greeks && i >= 0 ? String.fromCodePoint(greeks + i) : char;
  }
  return root => {
    // KaTeX writes \mathrm{km} letter by letter, but only whole words are joined.
    for (const mi of root.querySelectorAll('mi[mathvariant="normal"]')) {
      const before = mi.previousElementSibling;
      if (!before?.matches('mi[mathvariant="normal"]') || !/^[A-Za-zµ]+$/.test(before.textContent) || !/^[A-Za-z]$/.test(mi.textContent)) continue;
      before.textContent += mi.textContent;
      mi.remove();
    }
    // The thin space between a function name and its argument, as in TeX. In
    // x_{\max} KaTeX makes the invisible sign a third part of the subscript,
    // and browsers then show no subscript at all.
    const scripts = 'msub, msup, msubsup, munder, mover, munderover';
    for (const mo of root.querySelectorAll('mo:not([rspace])')) {
      if (mo.textContent !== '\u2061') continue;
      const row = mo.parentElement, whole = row.parentElement;
      if (row.matches(`${scripts}, mfrac, mroot`)) { mo.remove(); continue; }
      // In \lim_{x} the argument comes after the limit, not after the name.
      const limits = !mo.nextElementSibling && whole.matches(scripts) && whole.firstElementChild === row;
      const next = (limits ? whole : mo).nextElementSibling;
      if (!next || next.localName === 'mspace' || /^[(\[{⟨|∣‖]/.test(next.textContent)) continue;
      if (!limits) { mo.setAttribute('rspace', '0.1667em'); continue; }
      const space = document.createElementNS(mo.namespaceURI, 'mspace');
      space.setAttribute('width', '0.1667em');
      whole.after(space);
    }
    for (const el of root.querySelectorAll('[mathvariant]')) {
      const variant = el.getAttribute('mathvariant');
      if (!starts[variant] || el.children.length) continue;
      el.textContent = Array.from(el.textContent, char => letter(char, variant)).join('');
      el.removeAttribute('mathvariant');
    }
    // An accent over one letter keeps its size; \widehat and friends say so.
    for (const mark of root.querySelectorAll('mover[accent="true"] > mo:last-child:not([stretchy])')) {
      mark.setAttribute('stretchy', 'false');
    }
    // A sign right after another operator is a sign, not a subtraction.
    for (const sign of root.querySelectorAll('mo:not([form])')) {
      const before = sign.previousElementSibling;
      if (/^[−+±∓-]$/.test(sign.textContent) && before?.localName === 'mo'
          && !/^[)\]}⟩⌉⌋|∣‖∥!′…⋯⋮⋱.∞]$/.test(before.textContent)) sign.setAttribute('form', 'prefix');
    }
    // A bar used as a fence is not a relation, so it needs no space around it.
    for (const bar of root.querySelectorAll('mo[fence="true"]:not([lspace])')) {
      if (!/^[|∣‖∥]$/.test(bar.textContent)) continue;
      bar.setAttribute('lspace', '0');
      bar.setAttribute('rspace', '0');
    }
    // "+0.6em" means extra width to TeX but the whole width to MathML Core,
    // which cuts off the labels of long arrows.
    for (const pad of root.querySelectorAll('mpadded[width^="+"]')) {
      const row = document.createElementNS(pad.namespaceURI, 'mrow');
      const space = document.createElementNS(pad.namespaceURI, 'mspace');
      space.setAttribute('width', '0.3em');
      row.append(space, ...pad.childNodes, space.cloneNode());
      pad.replaceWith(row);
    }
    return root;
  };
})();
