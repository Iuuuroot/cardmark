# CardMark — Google Play 上架素材包 / Play Store Listing Kit

Everything needed to publish CardMark on Google Play, except the
developer account itself (one-time US$25, identity + payment
verification at <https://play.google.com/console>).

## 內容 / Contents

| 檔案 File | 用途 Purpose |
| --- | --- |
| `listing.md` | 雙語商店文案（短描述 ≤80 字、完整描述）/ bilingual store copy |
| `privacy.html` | 隱私政策頁（中英）/ privacy policy page |
| `icon-512.png` | 商店圖示 512×512 / store icon |
| `content-rating.md` | 內容分級問卷建議答案 / content-rating answers |
| `closed-testing.md` | 封閉測試（12 人 × 14 天）步驟 / closed-testing steps |
| `screenshots.md` | 截圖規格與拍攝清單 / screenshot specs & shot list |
| `signing.md` | AAB 簽章金鑰產生與 GitHub Secrets 設定 / signing setup |

## 上架流程總覽 / Publishing checklist

1. 註冊 Play 開發者帳號（US$25 一次性，需成年身分與付款驗證）。
2. 依 `signing.md` 產生 upload keystore，存入 GitHub Secrets
   （**金鑰自己保管，絕不 commit 進 repo**）。
3. 跑 `.github/workflows/build-aab.yml`（手動 dispatch）取得簽章
   `cardmark-v<version>.aab`。
4. Play Console 建立應用程式：名稱 **CardMark**、預設語言繁體中文、
   應用程式類型「應用程式」、免費。
5. 填商店資訊：貼 `listing.md` 文案、上傳 `icon-512.png`、
   依 `screenshots.md` 上傳截圖、填隱私政策網址（見下）。
6. 填內容分級（`content-rating.md`）、目標對象、資料安全表單
   （Gemini 拍照做卡會把照片傳到 Google — 與 `privacy.html` 一致）。
7. 新個人帳號先做封閉測試：`closed-testing.md`（至少 12 位
   測試人員、連續 14 天），通過後申請正式發布。
8. 上傳 AAB 到封閉測試軌道 → 審核 → 正式版發布。

## 隱私政策託管 / Hosting the privacy policy

Play 要求一個公開可開的隱私政策網址。最簡單用 GitHub Pages：

1. Repo → Settings → Pages → Source 選 `main` 分支、根目錄 `/`。
2. 政策網址即
   `https://iuuuroot.github.io/cardmark/store/privacy.html`
3. 把此網址填入 Play Console 的「隱私政策」欄位。

（若 Pages 用 `mobile/` 當根目錄，請改把 `privacy.html` 複製到
Pages 根目錄下再填對應網址。）
