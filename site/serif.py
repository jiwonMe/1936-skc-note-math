# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools==4.69.1", "brotli"]
# ///
"""Subset Gowun Batang (SIL OFL 1.1) to the characters the pages use."""
import sys
from pathlib import Path
from fontTools import subset

source, target = sys.argv[1], 'docs/assets/serif.woff2'
text = ''.join(Path('docs', f).read_text() for f in ('index.html', 'web-math.html', 'about.html', 'main.js', 'formula.js', 'code.js'))
subset.main([source, f'--output-file={target}', '--flavor=woff2', '--layout-features=*', '--no-hinting',
             '--text=' + ''.join(sorted(set(text) | set(map(chr, range(32, 127))))), '--name-IDs=*'])
print(target, Path(target).stat().st_size, 'bytes')
