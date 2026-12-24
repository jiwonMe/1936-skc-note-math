import { MathfieldElement, convertLatexToMathMl } from './vendor/mathlive/mathlive.min.mjs';
import katex from './vendor/katex/katex.mjs';

MathfieldElement.fontsDirectory = new URL('./vendor/mathlive/fonts/', import.meta.url).href;
MathfieldElement.soundsDirectory = null;
const field = document.querySelector('#field');
// MathLive's stock mathinner macros produce empty MathML in 0.111.4.
// Use scalable delimiters, leaving the original LaTeX intact for copying.
field.macros = {
  ...field.macros,
  bra: { def: String.raw`\left\langle #1\right|`, args: 1, captureSelection: false },
  ket: { def: String.raw`\left|#1\right\rangle`, args: 1, captureSelection: false },
  braket: { def: String.raw`\left\langle #1\right\rangle`, args: 1, captureSelection: false },
};
const result = document.querySelector('#result');
const examples = document.querySelectorAll('[data-latex]');
const copy = document.querySelector('#copy-latex');
const ns = 'http://www.w3.org/1998/Math/MathML';
const tags = new Set('math mrow mi mn mo mtext mspace ms mfrac msqrt mroot mstyle merror mpadded mphantom mfenced menclose msub msup msubsup munder mover munderover mmultiscripts mprescripts none mtable mtr mtd'.split(' '));
const attributes = new Set('mathvariant stretchy movablelimits largeop accent accentunder columnalign rowalign displaystyle linethickness fence separator symmetric'.split(' '));

// Rebuild only presentation MathML; never insert user-provided markup into HTML.
function presentation(node) {
  if (node.nodeType === Node.TEXT_NODE) return document.createTextNode(node.data);
  if (node.namespaceURI !== ns || !tags.has(node.localName)) return document.createTextNode('');
  const separator = node.localName === 'mi' && node.textContent === '∣';
  const el = document.createElementNS(ns, separator ? 'mo' : node.localName);
  if (separator) {
    el.setAttribute('stretchy', 'true');
    el.setAttribute('lspace', '0.08em');
    el.setAttribute('rspace', '0.08em');
  }
  for (const attr of node.attributes) {
    if (attributes.has(attr.name)) el.setAttribute(attr.name, attr.value);
  }
  for (const child of node.childNodes) el.append(presentation(child));
  return el;
}
const chemInput = document.querySelector('#chem-input');
const chemMode = document.querySelector('#chem-mode');
const reactions = document.querySelectorAll('[data-chem]');
const chemicalLatex = () => {
  const value = chemInput.value.trim();
  return value.startsWith('\\ce{') ? value : `\\ce{${value}}`;
};

// MathLive doesn't serialize its chemistry atoms. Let mhchem generate native
// MathML only when needed, and ignore a stale load after switching modes.
async function renderChemistry() {
  const latex = chemicalLatex();
  result.replaceChildren();
  copy.disabled = !chemInput.value.trim();
  reactions.forEach(b => b.setAttribute('aria-pressed', b.dataset.chem === chemInput.value));
  if (copy.disabled) return;
  try {
    await import('./vendor/katex/contrib/mhchem.mjs');
    if (chemInput.hidden || latex !== chemicalLatex()) return;
    katex.render(latex, result, {output: 'mathml', displayMode: true, trust: false, maxSize: 8, maxExpand: 1000});
    noteMath(result).querySelector('math').classList.add('chemical');
  } catch {
    if (chemInput.hidden || latex !== chemicalLatex()) return;
    const message = document.createElement('span');
    message.className = 'chem-error';
    message.textContent = '화학식을 표시할 수 없습니다. 괄호와 전하 표기를 확인하세요.';
    result.replaceChildren(message);
    copy.disabled = true;
  }
}
function switchMode(chem) {
  field.hidden = chem;
  chemInput.hidden = !chem;
  document.querySelector('#math-hint').hidden = chem;
  document.querySelector('#chem-hint').hidden = !chem;
  chemMode.setAttribute('aria-pressed', chem);
  chemMode.textContent = chem ? '수식으로 돌아가기' : '화학식';
  document.querySelectorAll('[data-insert]').forEach(b => b.hidden = chem);
  (chem ? examples : reactions).forEach(b => b.setAttribute('aria-pressed', false));
}
chemMode.onclick = () => {
  const chem = chemInput.hidden;
  switchMode(chem);
  if (chem && !chemInput.value) chemInput.value = reactions[0].dataset.chem;
  refresh();
  (chem ? chemInput : field).focus();
};
chemInput.oninput = renderChemistry;
for (const button of reactions) button.onclick = () => {
  switchMode(true);
  chemInput.value = button.dataset.chem;
  renderChemistry();
};
function refresh() {
  if (!chemInput.hidden) return renderChemistry();
  result.replaceChildren();
  copy.disabled = !field.value;
  examples.forEach(button => button.setAttribute('aria-pressed', button.dataset.latex === field.value));
  if (!field.value) return;
  // MathLive's own serializer drops macros, braces, bars and arrow labels.
  // Expand the macros and let KaTeX convert, keeping MathLive as a fallback.
  const latex = field.getValue('latex-expanded');
  try {
    katex.render(latex, result, {output: 'mathml', displayMode: true, trust: false, strict: 'ignore', maxSize: 8, maxExpand: 1000, macros: {
      '\\placeholder': '\\square', '\\differentialD': '\\mathrm{d}', '\\exponentialE': 'e', '\\imaginaryI': 'i',
    }});
    noteMath(result);
    // The bars of a bra-ket grow with its brackets.
    for (const bar of result.querySelectorAll('mrow:has(> mo[fence]) > :is(mi, mo, mord)')) {
      if (!/^[|∣]$/.test(bar.textContent) || bar.hasAttribute('fence')) continue;
      if (!/[⟨⟩]/.test(bar.parentElement.firstElementChild.textContent + bar.parentElement.lastElementChild.textContent)) continue;
      const mo = document.createElementNS(ns, 'mo');
      mo.textContent = '|';
      for (const [k, v] of Object.entries({stretchy: 'true', symmetric: 'true', lspace: '0.08em', rspace: '0.08em'})) mo.setAttribute(k, v);
      bar.replaceWith(mo);
    }
    return;
  } catch {
    result.replaceChildren();
  }
  const markup = convertLatexToMathMl(latex);
  const xml = '<math xmlns="' + ns + '">' + markup + '</math>';
  const doc = new DOMParser().parseFromString(xml, 'application/xml');
  if (doc.documentElement.localName !== 'math') {
    result.textContent = '수식을 확인해 주세요.';
    return;
  }
  const math = presentation(doc.documentElement);
  math.setAttribute('display', 'block');
  result.append(math);
}
field.addEventListener('input', refresh);
field.addEventListener('mount', refresh);
// The preview is written in one ink, so the menu offers no colours.
field.addEventListener('mount', () => {
  field.menuItems = field.menuItems.filter(item => !/color/.test(item.id));
  // Unknown commands are marked inside the field, where the page's styles do not reach.
  const style = document.createElement('style');
  style.textContent = '.ML__container .ML__error{background:none;text-decoration:underline var(--red) 2px}';
  field.shadowRoot.append(style);
}, { once: true });
for (const button of examples) button.onclick = () => {
  switchMode(false);
  field.value = button.dataset.latex;
  refresh();
};
for (const button of document.querySelectorAll('[data-insert]')) button.onclick = () => {
  field.focus();
  field.insert(button.dataset.insert, {selectionMode:'placeholder'});
  refresh();
};
document.querySelector('#clear').onclick = () => {
  if (!chemInput.hidden) {
    chemInput.value = '';
    chemInput.focus();
    return renderChemistry();
  }
  field.focus();
  field.executeCommand('selectAll');
  field.executeCommand('deleteBackward');
  refresh();
};
let timer;
copy.onclick = async () => {
  const label = copy.querySelector('span');
  try {
    await navigator.clipboard.writeText(chemInput.hidden ? field.value : chemicalLatex());
    label.textContent = '복사 완료';
  } catch {
    const input = chemInput.hidden ? field : chemInput;
    input.focus();
    input.select();
    label.textContent = '직접 복사하세요';
  }
  clearTimeout(timer);
  timer = setTimeout(() => label.textContent = 'LaTeX 복사', 2000);
};
refresh();
