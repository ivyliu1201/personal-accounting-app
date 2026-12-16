# 環境變數

## 1. 前端變數

這些變數供 Vue 前端在 build 或 dev server 執行時使用。

```text
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
VITE_API_BASE_URL=
VITE_API_PROXY_TARGET=
```

規則：

- `VITE_FIREBASE_*` 六項皆有值時，前端才會初始化 Firebase Authentication。
- `VITE_API_BASE_URL` 讓 production build 的前端 API 請求指向已部署的 Worker URL；dev 模式會忽略此值。
- `VITE_API_PROXY_TARGET` 用於本機開發時的 Vite proxy，dev 模式的 `/api/...` 會走此目標。
- 不得把 Supabase service role key 放進前端變數。

## 2. Worker 變數與 secrets

Worker 依功能讀取以下設定。

```text
FIREBASE_PROJECT_ID=
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
APP_CORS_ALLOWED_ORIGINS=
AI_CATEGORY_SERVICE_URL=
AI_CATEGORY_SERVICE_TOKEN=
```

規則：

- `FIREBASE_PROJECT_ID` 用於驗證 Firebase ID token 的 issuer 與 audience；本機若未設定，Worker 會 fallback 使用 `VITE_FIREBASE_PROJECT_ID`。
- `SUPABASE_URL` 與 `SUPABASE_SERVICE_ROLE_KEY` 是建立 Supabase 用戶端的必要設定，後者為密鑰。
- `APP_CORS_ALLOWED_ORIGINS` 是以逗號分隔的前端來源清單。未設定或來源未列入時，Worker 不回傳允許跨來源存取的標頭。
- `AI_CATEGORY_SERVICE_URL` 是 AI 分類服務 URL，用於快速新增解析；啟用快速新增時必填。
- `AI_CATEGORY_SERVICE_TOKEN` 依 AI 服務的驗證需求設定。設定後，Worker 呼叫 `/parse` 時以 Bearer token 傳送，前端不得持有此密鑰。

## 3. 本機開發

本機開發預設從專案根目錄 `.env` 讀取 Worker 設定：

```powershell
cd worker
npm run dev:local
```

`dev:local` 會透過 `wrangler dev --env-file ../.env` 載入設定，避免把 Supabase service role key 複製到 `worker/.dev.vars`。

[`.env.example`](../.env.example) 僅供填寫範例值，真實密鑰不得提交。

## 4. 正式環境

正式前端：

- 設定 Firebase Web config。
- build 前將 `VITE_API_BASE_URL` 設為已部署的 Worker URL。

正式 Worker：

- 敏感值應存放為 Worker secrets。
- 設定允許的前端 origins。
- `AI_CATEGORY_SERVICE_URL` 必須指向已部署且通過評估的 AI API。
- `SUPABASE_SERVICE_ROLE_KEY` 對應的角色需已取得 `ai_quick_add_feedback` 的存取權限。
