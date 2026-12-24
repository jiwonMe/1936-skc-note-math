# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown==3.10"]
# ///
"""Set article/article.md and its Typst figures into docs/index.html.

The page says where each section goes: whatever stands between
<!-- article: section | section --> and <!-- /article --> is written again."""
import re
import subprocess
import tempfile
from pathlib import Path

from markdown import markdown

SITE = 'https://jiwonme.github.io/1936-skc-note-math/'
FIGURES = Path('docs/assets/figures')
# The page tells these in its own way: the race in the film, the code in tabs.
ELSEWHERE = {'1936이라는 이름', '사용 방법'}


def short(path):
    """The same outline in fewer characters: hundredths of a point, no spare spaces."""
    path = re.sub(r'-?[\d.]+', lambda m: f'{round(float(m[0]), 2) + 0:g}', path)
    path = re.sub(r'(?<!\d)0\.', '.', path)
    return re.sub(r' ?([A-Za-z-]) ?', r'\1', path).replace('M0 0m', 'm')


def draw(suffix=''):
    """Every figure as a file of its own, wide or for phones. Returns their sizes."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(['typst', 'compile', '--root', '.', '--font-path', '.', '--ignore-system-fonts', '--input', 'web=1',
                        *(['--input', 'narrow=1'] if suffix else []), 'article/figures.typ', f'{folder}/{{0p}}.svg'], check=True)
        sizes = {}
        for path in sorted(Path(folder).glob('*.svg')):
            svg = path.read_text()
            assert set(re.findall(r'#[0-9a-f]{6}\b', svg)) <= {'#111111', '#6b6b6b', '#ff3600'}, path
            width, height = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()
            glyphs = {name: f'g{i}' for i, name in enumerate(re.findall(r'<symbol id="(\w+)"', svg))}
            svg = re.sub(r'(id="|href="#)(\w+)"', lambda m: f'{m[1]}{glyphs.get(m[2], m[2])}"', svg)
            svg = re.sub(r' d="([^"]*)"', lambda m: f' d="{short(m[1])}"', svg)
            svg = svg.replace(' fill-rule="nonzero"', '').replace(' x="0" y="0"', '').replace(' y="0"', '')
            (FIGURES / f'{path.stem}{suffix}.svg').write_text(re.sub(r'>\s+<', '><', svg))
            sizes[path.stem] = f'width="{float(width):.0f}" height="{float(height):.0f}"'
        return sizes


FIGURES.mkdir(exist_ok=True)
wide, narrow = draw(), draw('-narrow')


def figure(match):
    alt, name, caption = match['alt'], match['name'], match['caption']
    return (f'<figure><picture><source media="(max-width:560px)" srcset="assets/figures/{name}-narrow.svg" {narrow[name]}>'
            f'<img src="assets/figures/{name}.svg" alt="{alt}" {wide[name]} loading="lazy"></picture>'
            f'{f"<figcaption>{caption}</figcaption>" if caption else ""}</figure>')


def write(source):
    body = markdown(source, extensions=['tables'])
    body = re.sub(r'<p><img alt="(?P<alt>[^"]*)" src="images/(?P<name>\d+)\.png" />(?:</p>\s*<p><em>(?P<caption>[^<]*)</em>)?</p>', figure, body)
    body = re.sub(r'<thead>.*?</thead>\s*', '', body, flags=re.S)
    body = re.sub(r'<td>([^<]*)</td>(?=\s*<td>)', r'<th scope="row">\1</th>', body)
    body = body.replace('</strong>: ', '</strong>')
    # The serif has one weight, so the bold vector and its scalar are set in the typeface itself.
    body = body.replace('<strong>F</strong>와 스칼라 F가', '<span class="hand">𝐅</span>와 스칼라 <span class="hand">𝐹</span>가')
    # It has no Greek or Fraktur either. Not inside tags, where they are part of a description.
    body = re.sub('[α-ωℌℑℨℭℜ𝔄-𝔷𝕬-𝖟]+(?![^<]*>)', r'<span class="hand">\g<0></span>', body)
    assert 'src="images' not in body and '<pre' not in body and SITE not in body
    return body


parts = re.split(r'^## (.+)\n', Path('article/article.md').read_text(), flags=re.M)
sections = dict(zip(parts[1::2], parts[2::2]))
placed = []


def fill(match):
    """Rows of a heading and its text. Under a heading of the page's own they are h3, or bare."""
    out = []
    for name in match['names'].split(' | '):
        placed.append(name)
        if match['how'] == 'bare':
            out.append(write(sections[name]))
            continue
        level = '3' if match['how'] == 'h3' else '2'
        heads = re.split(r'^### (.+)\n', sections[name], flags=re.M)
        rows = [(level, name, heads[0]), *(('3', *pair) for pair in zip(heads[1::2], heads[2::2]))]
        out += [f'<div class="row"><h{n}>{title}</h{n}><div>\n{write(text)}\n</div></div>' for n, title, text in rows]
    return match['open'] + '\n' + '\n'.join(out) + '\n' + match['close']


page = Path('docs/index.html')
text = re.sub(r'(?P<open><!-- article(?: (?P<how>h3|bare))?: (?P<names>.+?) -->).*?(?P<close><!-- /article -->)', fill, page.read_text(), flags=re.S)
assert set(placed) | ELSEWHERE == set(sections) and len(placed) == len(set(placed)), (placed, list(sections))
page.write_text(text)
for path in FIGURES.glob('*.svg'):
    if f'figures/{path.name}"' not in text:
        path.unlink()
print(page, page.stat().st_size, 'bytes,', len(list(FIGURES.glob('*.svg'))), 'figures of', sum(f.stat().st_size for f in FIGURES.glob('*.svg')), 'bytes')
