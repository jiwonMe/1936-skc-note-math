// Colours the example code and, on the main page, puts each language on a tab.
// Without this script every example is shown, one after another.
const rules = {
  tex: [
    ['comment', /%.*/],
    ['key', /\\(?:[a-zA-Z]+|.)/],
    ['text', /(?<=\\(?:documentclass|usepackage|begin|end|setmainfont|setmathfont)\{)[^}]+/],
    ['mark', /[{}[\]^_&$]/],
  ],
  typst: [
    ['comment', /\/\/.*/],
    ['text', /"[^"]*"/],
    ['key', /#(?:let|set|show|import)\b|\bset(?= text)|\$/],
    ['name', /\b(?:text|math\.equation|sqrt)\b/],
    ['mark', /[(){}:,=^_/]/],
  ],
  html: [
    ['comment', /<!--[^]*?-->|(?<![:"'])\/\/.*/],
    ['key', /<\/?[a-z][a-z0-9]*|<!doctype html>|(?<=["'a-z])>|\b(?:const|let|async|await|function|try|catch|new)\b/],
    ['text', /String\.raw`[^`]*`|"[^"]*"|'[^']*'/],
    ['mark', /[(){}[\];,=]|=>/],
  ],
};
function highlight(code, lang) {
  const names = rules[lang].map(([name]) => name);
  const all = new RegExp(rules[lang].map(([, rule]) => `(${rule.source})`).join('|'), 'g');
  const text = code.textContent, parts = [];
  let end = 0;
  for (const match of text.matchAll(all)) {
    const span = document.createElement('span');
    span.className = names[match.slice(1).findIndex(Boolean)];
    span.textContent = match[0];
    parts.push(text.slice(end, match.index), span);
    end = match.index + match[0].length;
  }
  code.replaceChildren(...parts, text.slice(end));
}
for (const code of document.querySelectorAll('code[data-lang]')) highlight(code, code.dataset.lang);

const box = document.querySelector('.code.tabbed');
if (box) {
  const tabs = [...box.querySelectorAll('[role=tab]')];
  const panels = tabs.map(tab => document.getElementById(tab.getAttribute('aria-controls')));
  const copy = box.querySelector('.copy'), label = copy.querySelector('span');
  let shown = 0, timer;
  const show = index => {
    shown = index;
    tabs.forEach((tab, i) => { tab.setAttribute('aria-selected', i === index); tab.tabIndex = i === index ? 0 : -1; });
    panels.forEach((panel, i) => panel.hidden = i !== index);
    label.textContent = '복사';
  };
  panels.forEach((panel, i) => { panel.setAttribute('role', 'tabpanel'); panel.setAttribute('aria-labelledby', tabs[i].id); });
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => show(i));
    tab.addEventListener('keydown', event => {
      const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: -1 }[event.key];
      if (to === undefined) return;
      event.preventDefault();
      show((to + tabs.length) % tabs.length);
      tabs[shown].focus();
    });
  });
  copy.addEventListener('click', async () => {
    const code = panels[shown].querySelector('pre code');
    try {
      await navigator.clipboard.writeText(code.textContent);
      label.textContent = '복사 완료';
    } catch {
      window.getSelection().selectAllChildren(code);
      label.textContent = '직접 복사하세요';
    }
    clearTimeout(timer);
    timer = setTimeout(() => label.textContent = '복사', 2200);
  });
  show(0);
  box.querySelector('.bar').hidden = false;
}
