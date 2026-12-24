"""Write docs/index.html once more, as the front page of jiwonme.github.io.

Both addresses show the same page. The copy takes everything else from this
project's folder on that site, so only the HTML is written again."""
import re
import sys
from pathlib import Path

ROOT = '/1936-skc-note-math/'
page = Path('docs/index.html').read_text()
note = '<!doctype html>\n<!-- Made by site/home.py in jiwonMe/1936-skc-note-math from docs/index.html. Edit that instead. -->'
page = page.replace('<!doctype html>', note, 1)
# Only inside tags: the code samples spell theirs with &lt;
page = re.sub(r'<[a-z][^<>]*>', lambda tag: re.sub(r' (href|src|srcset)="(?![#/]|\w+:)', rf' \1="{ROOT}', tag[0]), page)
Path(sys.argv[1]).write_text(page)
