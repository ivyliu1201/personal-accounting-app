# 部署

## 1. Supabase 資料庫

依[資料表與權限設定](04-database.md#7-資料表與權限設定)執行尚未套用的 migration。核對三張表的欄位、索引、存取權限與 [RLS 設定](04-database.md#6-資料隔離)，並確認刪除帳目會連帶刪除回饋。

## 2. AI 分類服務部署

依[分類服務部署步驟](08-classifier.md#7-部署)建置映像並部署至 Cloud Run。記下部署後的服務網址，供 Worker 使用。

## 3. Worker 部署

從專案根目錄開始，型別檢查與測試通過後，依 Wrangler 提示輸入[Worker 變數](05-development.md#3-worker-變數)。正式環境須設定下列兩項分類服務參數。

- `AI_CATEGORY_SERVICE_URL` 使用 Cloud Run 服務網址，不可指向 `localhost` 或 `127.0.0.1`。
- `AI_CATEGORY_SERVICE_TOKEN` 須與 Cloud Run 使用的密鑰版本值相同。

```powershell
cd worker
npm run typecheck
npm test
npx wrangler secret put FIREBASE_PROJECT_ID
npx wrangler secret put SUPABASE_URL
npx wrangler secret put SUPABASE_SERVICE_ROLE_KEY
npx wrangler secret put APP_CORS_ALLOWED_ORIGINS
npx wrangler secret put AI_CATEGORY_SERVICE_URL
npx wrangler secret put AI_CATEGORY_SERVICE_TOKEN
npm run deploy
```

## 4. 前端部署（Cloudflare Pages）

Cloudflare Pages 連接 [GitHub 儲存庫](https://github.com/ivyliu1201/personal-accounting-app)，使用下列建置設定。

| 項目 | 值 |
|---|---|
| Production branch | `master` |
| Root directory | `frontend` |
| Build command | `npm run build` |
| Build output directory | `dist` |

依[前端變數](05-development.md#2-前端變數)設定 Firebase Web 參數，並在建置前將 `VITE_API_BASE_URL` 設為部署後的 Worker URL。推送至正式分支後，Cloudflare Pages 會自動建置與部署。

## 5. Firebase 授權網域與 CORS

正式前端網域必須加入 Firebase Authentication 允許網域。

Worker 的 `APP_CORS_ALLOWED_ORIGINS` 必須包含 Cloudflare Pages 前端來源，例如 `https://personal-accounting-frontend.pages.dev`。

## 6. 部署驗證

- 開啟前端 URL。
- 確認未登入首頁可載入。
- 在正式前端網域使用 Google 登入。
- 確認 `/api/auth/me` 成功。
- 確認今日明細可載入。
- 若使用測試帳號，建立一筆小額測試帳目。
- 測試快速新增解析，修改 AI 分類後送出，再依[人工驗證清單](06-testing.md#4-人工驗證)確認個人修正生效。
- 確認首頁與歷史查看可更新。
