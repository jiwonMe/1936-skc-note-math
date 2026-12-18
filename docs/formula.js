import { MathfieldElement, convertLatexToMathMl } from './vendor/mathlive/mathlive.min.mjs';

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
function refresh() {
  result.replaceChildren();
  copy.disabled = !field.value;
  examples.forEach(button => button.setAttribute('aria-pressed', button.dataset.latex === field.value));
  if (!field.value) return;
  // The MathML serializer omits macro nodes. Expand them before conversion.
  const markup = convertLatexToMathMl(field.getValue('latex-expanded'));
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
for (const button of examples) button.onclick = () => {
  field.value = button.dataset.latex;
  refresh();
};
for (const button of document.querySelectorAll('[data-insert]')) button.onclick = () => {
  field.focus();
  field.insert(button.dataset.insert, {selectionMode:'placeholder'});
  refresh();
};
document.querySelector('#clear').onclick = () => {
  field.focus();
  field.executeCommand('selectAll');
  field.executeCommand('deleteBackward');
  refresh();
};
let timer;
copy.onclick = async () => {
  const label = copy.querySelector('span');
  try {
    await navigator.clipboard.writeText(field.value);
    label.textContent = '복사 완료';
  } catch {
    field.focus();
    field.select();
    label.textContent = '직접 복사하세요';
  }
  clearTimeout(timer);
  timer = setTimeout(() => label.textContent = 'LaTeX 복사', 2000);
};
refresh();
