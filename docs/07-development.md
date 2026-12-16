# 開發方式

## 1. 本機執行路徑

```text
前端 dev server
  -> 本機 Worker dev server
  -> Supabase Postgres
```

## 2. 前置需求

- Node.js 與 npm。
- 透過 Worker 專案依賴使用 Cloudflare Wrangler。
- Firebase project 設定。
- Supabase project 設定。
- 依根目錄 [`.env.example`](../.env.example) 建立 `.env`，設定方式見[環境變數](06-env.md)。
- 快速新增另需 AI Category Service。

以下各段指令皆從專案根目錄執行。Worker 與前端各使用一個終端機。

## 3. 安裝依賴

前端：

```powershell
cd frontend
npm ci
```

Worker：

```powershell
cd worker
npm ci
```

## 4. 本機啟動 Worker

```powershell
cd worker
npm run dev:local
```

`dev:local` 會載入專案根目錄 `.env`，供 Worker 取得 Firebase project id 與 Supabase 設定。

預期本機 Worker URL：

```text
http://localhost:8787
```

## 5. 本機啟動前端

使用 Vite dev server，並將 API 請求 proxy 到本機 Worker：

```powershell
cd frontend
$env:VITE_API_PROXY_TARGET='http://localhost:8787'
npm run dev -- --host localhost
```

Dev 模式會忽略 `.env` 中的 `VITE_API_BASE_URL`，確保本機操作打到 `VITE_API_PROXY_TARGET` 指定的 Worker。

預期前端 URL：

```text
http://localhost:5173
```

Firebase 本機登入應使用 `localhost`。
