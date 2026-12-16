# 系統架構

## 1. 執行架構

```text
使用者瀏覽器
  -> Vue 3 前端（Cloudflare Pages）
  -> /api/...（Cloudflare Worker）
       -> Supabase Postgres
       -> AI Category Service（Cloud Run）
```

登入驗證：

```text
使用者瀏覽器
  -> Firebase Authentication Google 登入
  -> Firebase ID token
  -> Worker 驗證 token
  -> Worker 使用 Firebase uid 作為 user_id
```

## 2. 系統元件

### 2.1 前端

- 位置：`frontend`。
- 框架：Vue 3、TypeScript。
- 建置工具：Vite。
- 登入用戶端：Firebase Web SDK。
- 主要 API 呼叫慣例：`/api/...`。
- 正式環境 API base URL 由 `VITE_API_BASE_URL` 設定；本機 dev 模式固定走 Vite `/api` proxy。

職責：

- 呈現首頁與歷史查看頁。
- 處理 Firebase Google 登入與登出。
- 在受保護 API 請求中附上 Firebase ID token。
- 在送出前執行基本表單完整性檢查。
- 顯示 loading、成功、失敗與空狀態。
- 呈現甜甜圈圖、摘要表、今日明細、歷史明細與年度現金流趨勢。

### 2.2 Worker API

- 位置：`worker`。
- 執行環境：Cloudflare Workers，使用 TypeScript。
- 主要入口：`worker/src/index.ts`。
- 登入驗證：`worker/src/auth.ts`。
- Supabase client：`worker/src/db.ts`。
- 帳目邏輯：`worker/src/transactions.ts`。
- 類別邏輯：`worker/src/categories.ts`。
- AI 快速新增邏輯：`worker/src/aiQuickAdd.ts`、`worker/src/aiFeedback.ts`。

職責：

- 驗證 Firebase ID token。
- 強制套用使用者資料範圍。
- 提供帳目與類別 API。
- 驗證帳目 payload。
- 需要時建立自訂類別。
- 查詢 Supabase Postgres。
- 回傳穩定的 JSON response。
- 透過 Worker secrets 呼叫獨立 AI 分類服務，前端不得直接呼叫 AI 服務。
- 整批帳目寫入成功後才記錄 AI 快速新增回饋，供個人修正與模型訓練資料篩選使用。

### 2.3 AI 分類服務

- AI Category Service 為獨立的 FastAPI 服務，使用 PyTorch 類別分類器，部署於 Cloud Run。
- 對 Worker 提供自然語句解析與模型標籤，不處理記帳系統使用者類別。
- 記帳系統類別對應、使用者自訂類別與 feedback 寫入由 Worker 負責。

### 2.4 資料庫

- 平台：Supabase Postgres。
- 主要資料表與資料隔離規則定義於 [資料庫文件](05-database.md)。

## 3. API 與資料存取

- 前端透過 `/api/...` 存取資料。受保護的請求附上 `Authorization: Bearer <Firebase ID token>`。
- Worker 驗證簽章、簽發者與受眾，檢查 uid 和電子郵件，再以 uid 限制使用者資料。預設類別由所有使用者共用。
- 前端只持有 Firebase Web 設定。Supabase 與 AI 服務憑證存放在 Worker secrets 或本機 `.env`。

## 4. 錯誤處理

- 驗證錯誤回傳 `400`。
- 登入驗證錯誤回傳 `401`。
- 找不到帳目回傳 `404`。
- 未預期的伺服器錯誤回傳 `500`，且訊息需對使用者安全。
- 快速新增解析服務載入中時回傳 `503`。
- 錯誤 response 使用 JSON，包含 `message` 欄位。
