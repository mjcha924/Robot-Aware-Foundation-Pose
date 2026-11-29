#!/usr/bin/env python3
"""Wrap docs/pilot_summary/page.html (artifact body) into a standalone docs/pilot_summary/index.html."""
from pathlib import Path
root = Path(__file__).resolve().parents[1]/'docs/pilot_summary'
body = (root/'page.html').read_text()
head = ('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
        'body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n')
split = body.index('</style>') + len('</style>')
(root/'index.html').write_text(head + body[:split] + '\n</head>\n<body>\n' + body[split:] + '\n</body>\n</html>\n')
print(root/'index.html')
