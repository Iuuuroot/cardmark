# CardMark GitHub Pages 網站（本地準備，尚未上傳）

目的：讓 Google 查得到 CardMark。預定網址：https://iuuuroot.github.io/cardmark/

## 檔案
- `index.html` — 單檔網站：蘋果風、中英雙語切換（?lang=en）、下載區（Android APK／Windows Setup 推薦／Windows 免安裝／iOS 網頁版）、24 套主題預覽、iOS 加入主畫面說明、SEO meta／Open Graph／JSON-LD。
- `robots.txt`、`sitemap.xml` — 給搜尋引擎。
- `assets/` — App 圖示（icon-512.png、icon-180.png、icon.svg）。

下載連結目前指向已驗證發布的 v3.10.616（APK 5.76MB、EXE 23.8MB、Setup 25.4MB）。新版資產驗證後再更新版號與大小。

## 上傳方式（待使用者核准後由瀏覽器執行）
1. 把本目錄檔案上傳到 Iuuuroot/cardmark repo（建議放 `docs/`，或 repo 根目錄需注意不要蓋掉 App 的 index.html——App 本體在 mobile/，根目錄目前無 index.html，仍建議用 docs/ 最安全）。
2. GitHub repo Settings → Pages → Source 選 main 分支 /docs 資料夾。
3. 等幾分鐘後開 https://iuuuroot.github.io/cardmark/ 確認。
4. Google 收錄不是立刻的：可用 Google Search Console 提交 sitemap 加速，但不保證排名。

注意：canonical／sitemap 網址假設 Pages 路徑為 /cardmark/；若改用自訂網域需同步修改。
