# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown==3.10"]
# ///
"""Turn article/article.md and its Typst figures into docs/about.html."""
import html
import re
import subprocess
import tempfile
from pathlib import Path

from markdown import markdown

SITE = 'https://jiwonme.github.io/1936-skc-note-math/'
COLOURS = {'#111111': 'currentColor', '#6b6b6b': 'var(--dim)', '#ff3600': 'var(--red)'}
glyphs = {}


def figures(narrow):
    """Every page as SVG in the colours of the theme, its glyphs moved to one shared sheet."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(['typst', 'compile', '--root', '.', '--font-path', '.', '--ignore-system-fonts', '--input', 'web=1',
                        *(['--input', 'narrow=1'] if narrow else []), 'article/figures.typ', f'{folder}/{{0p}}.svg'], check=True)
        pages = {}
        for path in sorted(Path(folder).glob('*.svg')):
            svg = path.read_text()
            glyphs.update(re.findall(r'<symbol id="(\w+)"[^>]*>(.*?)</symbol>', svg, re.S))
            body = re.sub(r'<defs[^>]*>.*?</defs>', '', svg[svg.index('>')+1:svg.rindex('</svg>')], flags=re.S)
            for colour, name in COLOURS.items():
                body = body.replace(f'"{colour}"', f'"{name}"')
            assert not re.search(r'"#[0-9a-f]{6}"|url\(', body), path
            body = body.replace('xlink:href', 'href').replace(' fill-rule="nonzero"', '').replace(' x="0" y="0"', '').replace(' y="0"', '')
            width, height = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()
            pages[path.stem] = f'viewBox="0 0 {width} {height}">{body}</svg>'
        return pages


wide, narrow = figures(False), figures(True)
source = Path('article/article.md').read_text()
# The page opens with its own title and links; everything from the first section on is the article.
lead = re.search(r'^# .*?\n\n(.*?)\n', source).group(1)
body = markdown(source[source.index('\n## '):], extensions=['tables', 'fenced_code'])


def figure(match):
    alt, name, caption = match['alt'], match['name'], match['caption']
    drawings = ''.join(f'<svg class="{kind}" role="img" aria-label="{alt}" {pages[name]}'
                       for kind, pages in (('broad', wide), ('slim', narrow)))
    return f'<figure>{drawings}{f"<figcaption>{caption}</figcaption>" if caption else ""}</figure>'


body = re.sub(r'<p><img alt="(?P<alt>[^"]*)" src="images/(?P<name>\d+)\.png" />(?:</p>\s*<p><em>(?P<caption>[^<]*)</em>)?</p>', figure, body)
assert '<img' not in body
body = re.sub(r'<code class="language-(\w+)">', lambda m: f'<code data-lang="{"tex" if m[1] == "latex" else m[1]}">', body)
body = body.replace('<pre>', '<pre tabindex="0">').replace(f'href="{SITE}"', 'href="./#use"')
body = re.sub(r'<thead>.*?</thead>\s*', '', body, flags=re.S)
body = re.sub(r'<td>([^<]*)</td>(?=\s*<td>)', r'<th scope="row">\1</th>', body)
body = body.replace('</strong>: ', '</strong>')
# The serif has one weight, so the bold vector and its scalar are set in the typeface itself.
body = body.replace('<strong>F</strong>와 스칼라 F가', '<span class="bold">𝐅</span>와 스칼라 <span class="bold">𝐹</span>가')
assert body.count('class="bold"') == 2
# It has no Fraktur either. The figures hold outlines, so only the text has such characters.
body = re.sub('[ℌℑℨℭℜ𝔄-𝔷𝕬-𝖟]+', r'<span class="hand">\g<0></span>', body)
used = {name for pages in (wide, narrow) for svg in pages.values() for name in re.findall(r'href="#(\w+)"', svg)}
sheet = ''.join(f'<symbol id="{name}" overflow="visible">{glyphs[name]}</symbol>' for name in sorted(used))
title, about = '1936 SKC Note Math 소개글', html.escape(lead)

Path('docs/about.html').write_text(f'''<!doctype html>
<!-- Made by site/article.py from article/article.md. Edit those instead. -->
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="author" content="박지원">
  <meta name="description" content="{about}. 한글과 수식을 한 사람이 쓴 것처럼 잇기 위해 괄호와 근호, 첨자를 고친 과정을 적었습니다.">
  <link rel="canonical" href="{SITE}about.html">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{about}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{SITE}about.html">
  <meta property="og:image" content="{SITE}assets/og.png">
  <meta property="og:image:width" content="2400">
  <meta property="og:image:height" content="1260">
  <meta property="og:image:alt" content="모눈종이에 1936 SKC Note Math로 쓴 문장 ‘모든 획은 원의 합이다’와 푸리에 급수">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="assets/mark.svg">
  <link rel="preload" href="assets/serif.woff2" as="font" type="font/woff2" crossorigin>
  <script>try{{const t=localStorage.getItem('note-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}}catch{{}}</script>
  <link rel="stylesheet" href="assets/note-math.css">
  <link rel="stylesheet" href="style.css">
  <script defer src="code.js"></script>
  <style>
    main {{ padding: clamp(120px, 20vh, 208px) var(--gutter) 0; background: none; }}
    main > * {{ max-width: 720px; margin-inline: auto; }}
    h1 {{ font-size: clamp(38px, 6vw, 72px); }}
    .lead {{ text-wrap: balance; margin-top: 8px; color: var(--sub); }}
    h2 {{ margin-top: clamp(80px, 13vh, 136px); }}
    h3 {{ margin-top: 64px; margin-bottom: 0; font: 400 21px/1.5 var(--serif); }}
    main > p, li {{ line-height: 1.95; }}
    main > :is(p, ul) {{ margin-top: 24px; }}
    h1 + p, h3 + p {{ margin-top: 12px; }}
    main > ul {{ padding: 0; list-style: none; }}
    li + li {{ margin-top: 16px; }}
    strong {{ font-weight: 400; color: var(--sub); }}
    li strong {{ display: block; }}
    .bold, .hand {{ font-family: var(--hand); font-size: 1.15em; line-height: 1; }}
    figure {{ margin-block: 44px; }}
    figure svg {{ display: block; overflow: visible; width: 100%; height: auto; }}
    .slim {{ display: none; }}
    figure + figure {{ margin-top: 80px; }}
    pre {{ margin-top: 12px; padding: 24px 28px; background: var(--sunk); border: 1px solid var(--line); border-radius: 4px; }}
    table {{ width: 100%; margin-top: 24px; border-collapse: collapse; border-top: 1px solid var(--line); }}
    th, td {{ padding: 12px 0; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }}
    th {{ width: 9em; font-weight: 400; color: var(--sub); }}
    @media (max-width: 760px) {{ nav a + a {{ display: inline; }} .broad {{ display: none; }} .slim {{ display: block; }} pre {{ padding: 20px; }} th {{ width: 7em; }} }}
  </style>
</head>
<body>
<svg class="symbols" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{sheet}</svg>
<header><a class="brand" href="./">1936 SKC Note Math</a><nav><a href="./#formula">수식 입력</a><a href="./#use">사용법</a></nav></header>
<main>
<h1>1936 SKC Note Math</h1>
<p class="lead">{about}</p>
<div class="actions"><a class="button" href="https://github.com/jiwonMe/1936-skc-note-math/releases/latest/download/1936SKCNoteMath-Regular.ttf">글꼴 내려받기</a><a class="link" href="https://github.com/jiwonMe/1936-skc-note-math/releases/latest/download/1936SKCNoteMath.zip">예제 포함 ZIP</a><a class="link" href="./#formula">직접 써보기</a></div>
{body}
</main>
<footer><p class="sign"><a href="./">1936 SKC Note Math</a> <a href="https://github.com/jiwonMe/1936-skc-note-math">GitHub에서 보기</a></p></footer>
</body>
</html>
''')
print('docs/about.html', Path('docs/about.html').stat().st_size, 'bytes,', len(used), 'glyphs')
