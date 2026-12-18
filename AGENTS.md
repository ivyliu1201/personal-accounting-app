# 個人記帳系統

個人記帳 Web App，使用者以 Google 帳號登入，記錄收支並查看類別分布與現金流。

## 目錄

- `frontend/` 提供 Vue 3 頁面、表單、圖表與 Firebase 登入。
- `frontend/src/` 管理 Firebase 初始化、共用型別、頁面與對話框切換及跨頁資料更新。
- `frontend/src/components/` 提供導覽、表單、對話框、明細表與圖表，管理各區塊的互動與送出流程。
- `frontend/src/views/` 組合首頁與歷史頁，管理各頁查詢條件、分頁與資料載入。
- `frontend/src/composables/` 管理跨元件共用的提示訊息與收支類別選項。
- `frontend/src/api/` 處理 API 網址設定、請求授權標頭、錯誤訊息、類別統計查詢與預熱節流。
- `frontend/src/utils/` 提供表單欄位處理、日期時間與金額格式化、類別統計與圖表計算函式。
- `frontend/tests/` 以 Vitest 驗證前端模組，不連線至 Firebase 或 Worker。
- `worker/` 提供 Cloudflare Worker API，`worker/migrations/` 存放資料表、索引與權限的 SQL。
- `classifier/` 提供 AI 分類服務（FastAPI、scikit-learn），負責拆句與類別預測。
- `docs/` 收錄產品規格、技術契約與操作說明。
- `docs/images/` 存放文件引用的介面截圖。

## 核心資料流

- 瀏覽器 → Vue 3（Cloudflare Pages）→ `/api/...` → Cloudflare Worker → Supabase Postgres。
- 登入或開啟快速新增 → 前端呼叫 `POST /api/ai/warmup` → Worker 驗證 Firebase 身分後在背景呼叫分類服務的公開端點 `GET /`，縮短首次解析的等待時間。
- 快速新增 → Worker 以 Bearer token 呼叫 AI 分類服務（Cloud Run）→ 使用者確認預覽 → Worker 寫入帳目後記錄回饋。
- Google 登入 → 前端以 `Authorization: Bearer <Firebase ID token>` 標頭傳送憑證 → Worker 驗證後以 Firebase uid 作為 `user_id` 隔離資料。

## 指令

在各自的目錄執行下列指令。

| 目錄 | 安裝 | 本機啟動 | 檢查 | 部署 |
| --- | --- | --- | --- | --- |
| `frontend/` | `npm ci` | `npm run dev -- --host localhost` | `npm run build`、`npm test` | Cloudflare Pages 自動部署 |
| `worker/` | `npm ci` | `npm run dev:local` | `npm run typecheck`、`npm test` | `npm run deploy` |
| `classifier/` | `pip install -r requirements-dev.txt` | 設定與 Worker 相同的 `AI_CATEGORY_SERVICE_TOKEN` 後執行 `uvicorn main:app --reload` | `python -m unittest`、`python evaluate.py` | `gcloud run deploy` |

## 規則

- 文字檔一律以 UTF-8 讀寫，遇到亂碼立即停止並回報。
- 產品範圍以 [產品規格](docs/01-product-spec.md) 為準，不自行新增頁面、功能或流程。
- 服務密鑰不得進入前端程式碼或前端環境變數。
- Worker 查詢使用者資料時一律以驗證後的 Firebase uid 限制範圍。
- API 路徑維持在 `/api/...`。
- 行為、API、資料庫、環境變數、測試或部署方式變更時，同步更新 `docs/` 對應文件。
- 未執行的測試不得回報為通過。
- 僅在使用者或 task 明確指示時建立 commit。

## 文件索引

專案文件位於 `docs/`，依主題分為八份。

- [01-product-spec.md](docs/01-product-spec.md) 操作流程、驗證規則與響應式版面。
- [02-architecture.md](docs/02-architecture.md) 元件職責、快速新增流程與 AI 分類服務介面。
- [03-api.md](docs/03-api.md) 路徑、參數與回應。
- [04-database.md](docs/04-database.md) 資料表、關聯、隔離規則與 migration。
- [05-development.md](docs/05-development.md) 環境設定、安裝、啟動與代理設定。
- [06-testing.md](docs/06-testing.md) 自動化測試涵蓋範圍與人工驗證。
- [07-deployment.md](docs/07-deployment.md) 部署設定與上線檢查。
- [08-classifier.md](docs/08-classifier.md) AI 分類服務的模型、API、訓練資料、評估與部署。
