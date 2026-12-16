# 目前狀態

本文件概述個人記帳系統的功能、執行架構與開發入口。

## 功能

- 使用 Google 登入，管理個人帳目與自訂類別。
- 首頁提供批次記帳、自然語句快速新增、本月收支摘要與今日紀錄。
- 歷史查看支援單日與區間查詢、編輯、刪除、類別占比與年度現金流分析。

操作細節見[產品規格](01-product-spec.md)與[線框圖](02-wireframe.md)。

## 系統組成

| 目錄 | 職責 |
| --- | --- |
| `frontend/` | Vue 3 前端，由 Cloudflare Pages 從 GitHub 的 `master` 分支自動部署。 |
| `worker/` | Cloudflare Worker 驗證 Firebase ID token，以 Firebase uid 隔離 Supabase Postgres 中的個人資料。 |
| `scripts/` | 啟動本機服務並檢查連線。 |
| `docs/` | 收錄產品與技術文件。 |

快速新增時，Worker 呼叫部署於 Cloud Run 的 AI Category Service，解析日期並對應使用者可用的類別。使用者確認後，Worker 先寫入帳目，再記錄建議與最終內容的差異。模型在本機手動訓練與評估。

## 開發入口

- [系統架構](03-architecture.md)、[API](04-api.md)、[資料庫](05-database.md)
- [環境變數](06-env.md)、[本機開發](07-development.md)、[測試](08-testing.md)、[部署](09-deployment.md)
