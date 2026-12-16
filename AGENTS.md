# 個人記帳系統

個人記帳 Web App，使用者以 Google 帳號登入，記錄收支並查看類別分布與現金流。

## 目錄

- `frontend/` 提供 Vue 3 頁面、表單、圖表與 Firebase 登入。
- `worker/` 提供 Cloudflare Worker API，`worker/migrations/` 存放資料表、索引與權限的 SQL。
- `scripts/` 提供本機啟動與服務檢查腳本。
- `docs/` 收錄產品規格、技術契約與操作說明。

## 核心資料流

- 瀏覽器 → Vue 3（Cloudflare Pages）→ `/api/...` → Cloudflare Worker → Supabase Postgres。
- 快速新增 → Worker 呼叫外部 AI Category Service → 使用者確認預覽 → Worker 寫入帳目後記錄回饋。
- Google 登入 → 前端以 `Authorization: Bearer <Firebase ID token>` 標頭傳送憑證 → Worker 驗證後以 Firebase uid 作為 `user_id` 隔離資料。

## 指令

在各自的目錄執行下列指令。

| 目錄 | 安裝 | 本機啟動 | 檢查 | 部署 |
| --- | --- | --- | --- | --- |
| `frontend/` | `npm ci` | `npm run dev -- --host localhost` | `npm run build`、`npm run test:date-format` | Cloudflare Pages 自動部署 |
| `worker/` | `npm ci` | `npm run dev:local` | `npm run typecheck`、`npm test` | `npm run deploy` |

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

專案文件位於 `docs/`，依主題分為十份。

- [00-current-status.md](docs/00-current-status.md) 系統與功能概覽。
- [01-product-spec.md](docs/01-product-spec.md) 產品範圍、操作流程與驗證規則。
- [02-wireframe.md](docs/02-wireframe.md) 頁面、彈窗與響應式版面。
- [03-architecture.md](docs/03-architecture.md) 元件職責、資料流與驗證邊界。
- [04-api.md](docs/04-api.md) API 路徑、參數與回應。
- [05-database.md](docs/05-database.md) 資料表、關聯與隔離規則。
- [06-env.md](docs/06-env.md) 前端環境變數與 Worker 密鑰。
- [07-development.md](docs/07-development.md) 本機安裝、啟動與代理設定。
- [08-testing.md](docs/08-testing.md) 自動化測試與人工驗證。
- [09-deployment.md](docs/09-deployment.md) 部署設定與上線檢查。
