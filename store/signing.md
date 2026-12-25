# AAB / APK 簽章設定 / Release Signing Setup

Google Play 上架需要用 **upload key** 簽章的 AAB，側載 APK 也用
同一把固定金鑰簽章，新版才能直接覆蓋更新並保留進度。

簽章方式（v3.4.4 起）：

- 密碼保護的 keystore 檔本身放在 repo：
  `signing/cardmark-release.keystore`（alias 固定 `cardmark`，
  key password 與 store password 相同）。
- **只有密碼**存進 GitHub Secrets，名稱
  `ANDROID_KEYSTORE_PASSWORD`。不需要 base64 / alias / key
  password 等其他 secret。
- 密碼絕對不要 commit 進 repo、不要寫進任何檔案；keystore
  沒有密碼無法使用，但密碼一旦外洩，任何人都能用這把金鑰
  簽章，請妥善保管並備份。

## 1. 產生 keystore（本機一次）

需要 JDK 的 `keytool`（Android Studio 或 Temurin JDK 17 都有）：

```bash
keytool -genkeypair -v \
  -keystore signing/cardmark-release.keystore \
  -alias cardmark \
  -keyalg RSA -keysize 2048 -validity 10000
```

- 密碼自己設、自己記（建議存進密碼管理器）；key password
  設成與 keystore 密碼相同（workflow 以同一密碼簽章）。
- 姓名/組織欄位可填你的名字或 Iuuuroot，國家代碼 TW。
- keystore 另外備份到安全的地方（遺失可向 Google 申請重設
  upload key，但很麻煩；側載 APK 換金鑰則無法覆蓋更新）。

## 2. 存入 GitHub Secret

Repo → Settings → Secrets and variables → Actions → New secret，
只建立一個：

| Secret | 值 |
| --- | --- |
| `ANDROID_KEYSTORE_PASSWORD` | keystore 密碼（= key 密碼） |

## 3. 建置

- **APK**：push 到 main 後 **Build Android APK** 自動以
  `signing/cardmark-release.keystore` + 上述密碼
  `assembleRelease` 簽章發布。沒有設定密碼 secret 時會
  fallback 成 debug APK 並在 log 警告（debug 金鑰每次 CI
  都不同，無法覆蓋更新）。
- **AAB**：GitHub → Actions → **Build Play Store AAB** →
  Run workflow。成功後在該 run 的 Artifacts 下載
  `cardmark-v<version>.aab`，上傳到 Play Console（封閉測試
  軌道）。沒有密碼 secret 或 repo 內缺 keystore 檔時
  workflow 會**直接報錯停止**，不會產出未簽章的檔案。

## 注意 Notes

- Play App Signing：第一次上傳時 Play 會保管正式簽章金鑰，
  你這把是 upload key，專門用來證明上傳者身分。
- `versionCode` 必須每次遞增；兩個 workflow 都用 GitHub
  run number 當 versionCode，避免重複。
- 第一次從舊 debug 簽章版（≤ v3.4.3）換到固定簽章版時，
  Android 會拒絕覆蓋安裝：先在 App 內匯出進度備份、
  解除安裝舊版一次、安裝新版再還原備份，之後即可直接
  覆蓋更新。
