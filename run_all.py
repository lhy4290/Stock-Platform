"""
一鍵執行全部步驟：
  python run_all.py          用真實資料
  python run_all.py --demo   用模擬資料（會覆寫 data/ 和 output/ 的真實資料，請在另一份副本執行）
只想用內附資料重現簡報數字：python analysis.py
"""
import sys

import analysis
import fetch_data
import plots

if __name__ == "__main__":
    print("=== 1. 抓資料 ===")
    fetch_data.main()
    print("\n=== 2. 整理資料與模型 ===")
    sys.argv = sys.argv[:1]
    analysis.main()
    print("\n=== 3. 畫圖 ===")
    plots.main()
