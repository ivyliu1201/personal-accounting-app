# 本機開發與環境變數

## 1. 前置需求

- 安裝 Node.js 與 npm。Worker 專案已包含 Wrangler。
- 準備 Firebase 專案並啟用 Google 登入，依[資料表與權限設定](04-database.md#7-資料表與權限設定)初始化 Supabase 專案。
- 依根目錄 [`.env.example`](../.env.example) 建立 `.env`，填入下列設定。請勿提交真實密鑰。
- 快速新增另需在本機啟動 [AI 分類服務](08-classifier.md#6-本機啟動)，需要 Python 3.13。

## 2. 前端變數

[Vite](../frontend/vite.config.ts) 從專案根目錄載入環境變數。服務密鑰不得使用 `VITE_` 前綴。

```text
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
VITE_API_BASE_URL=
VITE_API_PROXY_TARGET=http://localhost:8787
```

- `VITE_FIREBASE_*` 六項皆有值時，[Firebase 模組](../frontend/src/firebase.ts)才會初始化 Firebase Authentication。
- `VITE_API_BASE_URL` 指定正式建置使用的 Worker URL。[API 用戶端](../frontend/src/api/client.ts)依[網址設定](../frontend/src/api/config.ts)為 `/api/` 開頭的路徑加上此前綴，開發模式會忽略此值。
- `VITE_API_PROXY_TARGET` 指定開發模式下 `/api/...` 的代理目標，留空或未設定時預設 `http://localhost:8787`。

## 3. Worker 變數

- `FIREBASE_PROJECT_ID` 用於驗證 Firebase ID token 的簽發者與受眾。若未設定，Worker 會改用 `VITE_FIREBASE_PROJECT_ID`。
- `SUPABASE_URL` 與 `SUPABASE_SERVICE_ROLE_KEY` 是建立 Supabase 用戶端的必要設定，後者為密鑰。
- `APP_CORS_ALLOWED_ORIGINS` 是以逗號分隔的前端來源清單。未設定或來源未列入時，Worker 不回傳允許跨來源存取的標頭。
- `AI_CATEGORY_SERVICE_URL` 指定 AI 分類服務網址，啟用快速新增時必填。本機服務預設為 `http://127.0.0.1:8000`。
- `AI_CATEGORY_SERVICE_TOKEN` 在啟用快速新增時必填，值須與分類服務的同名環境變數相同。傳送方式見[分類服務 API](08-classifier.md#3-api)。

## 4. 安裝依賴

以下每段指令都從專案根目錄開始。安裝完成後，在兩個終端機分別啟動 Worker 與前端。

前端

```powershell
cd frontend
npm ci
```

Worker

```powershell
cd worker
npm ci
```

## 5. 本機啟動 Worker

```powershell
cd worker
npm run dev:local
```

`dev:local` 執行 `wrangler dev --local --port 8787 --env-file ../.env`，載入根目錄的 `.env`。Worker 位於 `http://localhost:8787`，無須另建 `worker/.dev.vars`。

## 6. 本機啟動前端

啟動 Vite 並將 API 請求轉送到本機 Worker。

```powershell
cd frontend
npm run dev -- --host localhost
```

使用 `http://localhost:5173` 開啟前端，Firebase 本機登入使用 `localhost`。
