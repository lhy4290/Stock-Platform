"""
把 Demo 介面（demo_ui/）和分析結果合成一個靜態網頁，寫到 repo 根目錄的 index.html（GitHub Pages 首頁）。
先跑 python run_all.py，再跑 python build_site.py。改了 demo_ui/ 或 output/ 之後都要重跑。
"""
import json

import config
import demo_data

UI = config.BASE_DIR / "demo_ui"

data = demo_data.build(*demo_data.load())
parts = {
    "/*__CSS__*/": (UI / "ui.css").read_text(encoding="utf-8"),
    "<!--__HTML__-->": (UI / "ui.html").read_text(encoding="utf-8"),
    "/*__JS__*/": (UI / "ui.js").read_text(encoding="utf-8").replace("export default function mount", "function mount"),
    "/*__DATA__*/null": json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/"),
}
html = (config.BASE_DIR / "site_template.html").read_text(encoding="utf-8")
for mark, text in parts.items():
    assert html.count(mark) == 1, mark
    html = html.replace(mark, text)

out = config.BASE_DIR / "index.html"
out.write_text(html, encoding="utf-8", newline="\n")
print(f"已輸出 {out}（{len(data['cases'])} 個案例，{'模擬' if data['simulated'] else '真實'}資料）")
