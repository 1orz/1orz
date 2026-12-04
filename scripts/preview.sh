#!/bin/bash
# 本地预览：用 GitHub 的 Markdown 接口按仓库文件的方式（mode=markdown）渲染 README，生成浅色 / 深色两个预览页到 .preview/（已在 .git/info/exclude 里忽略）
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .preview
gh api markdown -f mode=markdown -f context=1orz/1orz -F text=@README.md > .preview/body.html
python3 -I - <<'PY'
import re
body = open('.preview/body.html', encoding='utf-8').read()
css = "https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.5.1/github-markdown-{}.min.css"
for theme, bg, border in (("light", "#ffffff", "#d1d9e0"), ("dark", "#0d1117", "#3d444d")):
    def pick(m):
        src = m.group(1) if theme == "dark" else None
        img = m.group(2)
        return re.sub(r'src="[^"]*"', f'src="{src}"', img, count=1) if src else img
    html = re.sub(r'<picture>\s*<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)">\s*(<img[^>]*>)\s*</picture>', pick, body)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><base href="../">
<title>1orz 主页预览（{theme}）</title>
<link rel="stylesheet" href="{css.format(theme)}">
<style>
body{{margin:0;background:{bg};}}
.frame{{max-width:896px;margin:32px auto;padding:24px;border:1px solid {border};border-radius:6px;box-sizing:border-box}}
.markdown-body{{background:transparent}}
.label{{font:12px -apple-system,sans-serif;color:#8b949e;margin-bottom:8px}}
</style></head><body><div class="frame"><div class="label">1orz / README.md</div><article class="markdown-body">{html}</article></div></body></html>"""
    open(f'.preview/{theme}.html', 'w', encoding='utf-8').write(page)
print("written .preview/light.html .preview/dark.html")
PY
