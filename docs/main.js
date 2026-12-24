const root = document.documentElement;
const theme = document.querySelector('#theme');
const scheme = matchMedia('(prefers-color-scheme: dark)');
function updateTheme() {
  const dark = root.dataset.theme ? root.dataset.theme === 'dark' : scheme.matches;
  theme.title = dark ? '라이트 모드로 전환' : '다크 모드로 전환';
  theme.setAttribute('aria-label', theme.title);
  return dark;
}
theme.addEventListener('click', () => {
  root.dataset.theme = updateTheme() ? 'light' : 'dark';
  try { localStorage.setItem('note-theme', root.dataset.theme); } catch {}
  updateTheme();
});
scheme.addEventListener('change', updateTheme);
updateTheme();

const sample = document.querySelector('#sample');
const size = document.querySelector('#size');
if (matchMedia('(max-width: 740px)').matches) size.defaultValue = '27';
const buttons = document.querySelectorAll('[data-text]');
const texts = [sample.defaultValue, `단위원 위의 점 P와 각 θ 사이의 관계
P = (cos θ, sin θ)     sin² θ + cos² θ = 1`, `수학은 패턴을 발견하는 즐거움이다.
Mathematics is the joy of finding patterns.`, `α β γ δ ε θ λ μ π ρ σ φ ψ ω   ∂ ∇ ∑ ∏ ∫ ∬ ∞
ℕ ⊂ ℤ ⊂ ℚ ⊂ ℝ ⊂ ℂ    ∅ ∈ ∉ ∩ ∪ ≠ ≤ ≥ ± × ÷`, `대기 화학 : CH₄ + H₂O ⇌ CO + 3H₂
이온과 수화물 : NH₄⁺   SO₄²⁻   CuSO₄·5H₂O`];
function layout() {
  document.querySelector('#try output').value = size.value + 'px';
  sample.style.fontSize = size.value + 'px';
  sample.style.height = 'auto';
  sample.style.height = sample.scrollHeight + 'px';
}
function select(index) {
  if (index >= 0) sample.value = texts[index];
  buttons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
  layout();
}
buttons.forEach((button, i) => button.addEventListener('click', () => select(i)));
sample.addEventListener('input', () => select(-1));
size.addEventListener('input', layout);
document.querySelector('#reset-text').addEventListener('click', () => {
  size.value = size.defaultValue;
  select(0);
});
window.addEventListener('resize', layout);
document.fonts.ready.then(layout);
layout();

const copy = document.querySelector('#copy-code');
let timer;
copy.addEventListener('click', async () => {
  const code = document.querySelector('#usage');
  const label = copy.querySelector('span');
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
