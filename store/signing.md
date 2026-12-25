# AAB 簽章設定 / Release Signing Setup

Google Play 上架需要用 **upload key** 簽章的 AAB。金鑰由你自己
產生與保管；**絕對不要把 keystore 或密碼 commit 進 repo**，
只存進 GitHub Secrets 與你自己的備份。

## 1. 產生 keystore（本機一次）

需要 JDK 的 `keytool`（Android Studio 或 Temurin JDK 17 都有）：

```bash
keytool -genkeypair -v \
  -keystore cardmark-upload.jks \
  -alias cardmark \
  -keyalg RSA -keysize 2048 -validity 10000
```

- 密碼自己設、自己記（建議存進密碼管理器）。
- 姓名/組織欄位可填你的名字或 Iuuuroot，國家代碼 TW。
- 產生的 `cardmark-upload.jks` 備份到安全的地方（遺失可向
  Google 申請重設 upload key，但很麻煩）。

## 2. 存入 GitHub Secrets

Repo → Settings → Secrets and variables → Actions → New secret，
建立四個：

| Secret | 值 |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | keystore 的 base64（見下） |
| `ANDROID_KEYSTORE_PASSWORD` | keystore 密碼 |
| `ANDROID_KEY_ALIAS` | `cardmark` |
| `ANDROID_KEY_PASSWORD` | key 密碼（通常同 keystore 密碼） |

base64 產生方式：

```bash
# Linux / macOS
base64 -w0 cardmark-upload.jks
# Windows PowerShell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("cardmark-upload.jks"))
```

把輸出整串貼進 `ANDROID_KEYSTORE_BASE64`。

## 3. 建置 AAB

GitHub → Actions → **Build Play Store AAB** → Run workflow。
成功後在該 run 的 Artifacts 下載 `cardmark-v<version>.aab`，
上傳到 Play Console（封閉測試軌道）。

沒有設定 Secrets 時 workflow 會**直接報錯停止**，不會產出
未簽章或假簽章的檔案。

## 注意 Notes

- Play App Signing：第一次上傳時 Play 會保管正式簽章金鑰，
  你這把是 upload key，專門用來證明上傳者身分。
- `versionCode` 必須每次上傳遞增；workflow 用 GitHub run
  number 當 versionCode，避免重複。
