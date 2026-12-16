# Cloudflare Worker API

Worker 提供 `/api/...` 端點，資料存放在 Supabase Postgres。受保護的請求使用 Firebase ID token 驗證身分。

## 環境設定

本機使用根目錄 `.env`，正式環境使用 Cloudflare Worker 設定。完整說明見[環境變數](../docs/06-env.md)。

- 資料庫連線需要 `SUPABASE_URL` 與 `SUPABASE_SERVICE_ROLE_KEY`。
- 登入驗證使用 `FIREBASE_PROJECT_ID`，未指定時讀取 `VITE_FIREBASE_PROJECT_ID`。
- 跨來源請求需將前端來源加入 `APP_CORS_ALLOWED_ORIGINS`。
- 快速新增需要 `AI_CATEGORY_SERVICE_URL`。服務要求驗證時，另設 `AI_CATEGORY_SERVICE_TOKEN`。

## 本機啟動

```powershell
cd worker
npm ci
npm run dev:local
```

`dev:local` 會執行 `wrangler dev --local --port 8787 --env-file ../.env`，避免把 Supabase service role key 複製到 `worker/.dev.vars`。

## 部署

以下範例使用專案安裝的 Wrangler。若 AI 服務不要求驗證，可略過設定 `AI_CATEGORY_SERVICE_TOKEN` 的指令。

```powershell
cd worker
npx wrangler secret put FIREBASE_PROJECT_ID
npx wrangler secret put SUPABASE_URL
npx wrangler secret put SUPABASE_SERVICE_ROLE_KEY
npx wrangler secret put APP_CORS_ALLOWED_ORIGINS
npx wrangler secret put AI_CATEGORY_SERVICE_URL
npx wrangler secret put AI_CATEGORY_SERVICE_TOKEN
npm run deploy
```

部署前先確認 `AI_CATEGORY_SERVICE_URL` 指向已部署且通過評估的 AI API，正式環境不可使用 `localhost` 或 `127.0.0.1`。部署後把前端 `VITE_API_BASE_URL` 指到 Worker URL。

## 快速新增回饋

快速新增解析流程由 Worker 呼叫 AI Category Service。前端送出批次新增時，若資料來自快速新增，Worker 會在帳目成功新增後寫入 `ai_quick_add_feedback`：

- `accepted`：AI 建議與使用者最後送出的資料一致。
- `corrected`：使用者在送出前修改了 AI 建議。
- `missed_by_ai`：批次請求包含 `quickAddSessionId`，該列未附 `aiSuggestion`。

若帳目新增失敗，不會寫入 feedback。若 feedback 寫入失敗，已成功建立的帳目不會被回滾，避免記帳主流程被訓練資料流程阻塞。

## 資料庫設定

空白 Supabase 專案請依[資料庫文件第 7 節](../docs/05-database.md#7-資料表與權限設定)的順序執行 SQL，並依[部署說明](../docs/09-deployment.md#3-supabase-資料庫)檢查設定。
