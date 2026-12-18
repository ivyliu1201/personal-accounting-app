# 測試

前端與 Worker 的指令皆從專案根目錄執行，先依[本機開發](05-development.md#4-安裝依賴)安裝依賴。

## 1. 前端檢查

```powershell
cd frontend
npm run build
npm test
```

### 前端測試涵蓋範圍

Vitest 執行 [frontend/tests/](../frontend/tests/) 下的 9 個測試檔，共 39 項測試。只有元件測試使用 happy-dom。

| 測試檔 | 項數 | 驗證內容 |
| --- | ---: | --- |
| [format.test.ts](../frontend/tests/format.test.ts) | 8 | 負數金額、百分比、備註截斷、同月、跨月與跨年區間、本機時區的建立時間與時分補零。 |
| [categorySummary.test.ts](../frontend/tests/categorySummary.test.ts) | 4 | 收支總額為零、現金流占比四捨五入、圓餅圖分段偏移與配色循環。 |
| [trendChart.test.ts](../frontend/tests/trendChart.test.ts) | 6 | 縱軸範圍與刻度、座標換算、負值長條方向與最小高度、累積折線對齊。 |
| [config.test.ts](../frontend/tests/config.test.ts) | 5 | 開發模式忽略正式 API 網址、正式網址去除末尾斜線、代理目標留空或僅含空白時使用預設值、自訂網址去除首尾空白。 |
| [client.test.ts](../frontend/tests/client.test.ts) | 7 | API 網址前綴、請求內容與 token、取得 token 失敗時停止請求、4xx 與 500 提示、JSON 解析失敗、快速新增 503 訊息。 |
| [warmup.test.ts](../frontend/tests/warmup.test.ts) | 1 | 預熱失敗後仍須滿五分鐘才能再次預熱。 |
| [CategorySelect.test.ts](../frontend/tests/CategorySelect.test.ts) | 2 | 自訂類別的值與變更事件、停用自訂時的選單內容。 |
| [TransactionsTable.test.ts](../frontend/tests/TransactionsTable.test.ts) | 4 | 編輯與刪除事件帶出的帳目、載入中與無資料時的提示文字。 |
| [QuickAddDialog.test.ts](../frontend/tests/QuickAddDialog.test.ts) | 2 | 解析中無法取消、收到未附訊息的 503 後顯示重試提示並恢復取消功能。 |

## 2. Worker 檢查

```powershell
cd worker
npm run typecheck
npm test
```

### Worker 測試涵蓋範圍

| 測試檔 | 驗證內容 |
| --- | --- |
| [auth.test.ts](../worker/test/auth.test.ts) | Bearer 標頭缺漏、格式與空白處理，Firebase 專案 ID 缺漏、備援設定與驗證器參數。 |
| [categories.test.ts](../worker/test/categories.test.ts) | 收支類型預設值與錯誤輸入、類別可見範圍、依使用次數排序。 |
| [transactions.test.ts](../worker/test/transactions.test.ts) | 整批驗證、未來日期、欄位正規化、自訂類別建立與沿用、今日排序、歷史區間與分頁、摘要占比、臺北跨年時的預設年份、年度現金流與累積淨額、更新與刪除歸屬、刪除關聯回饋。 |
| [transactionsCashFlow.test.ts](../worker/test/transactionsCashFlow.test.ts) | 本年度現金流排除未來日期。 |
| [aiQuickAdd.test.ts](../worker/test/aiQuickAdd.test.ts) | 預熱驗證與背景執行、文字與日期解析、服務請求與重試、預覽與備註、類別對應、關鍵字、個人修正與既有帳目推斷。 |
| [aiFeedback.test.ts](../worker/test/aiFeedback.test.ts) | [回饋類型](04-database.md#4-ai_quick_add_feedback)判定與一般手動新增的排除條件。 |
| [transactionsAiFeedback.test.ts](../worker/test/transactionsAiFeedback.test.ts) | 成功批次的回饋內容、批次失敗時略過回饋、回饋寫入失敗時保留帳目。 |

快速新增的冷啟動測試涵蓋以下情境。

- 預熱端點拒絕缺少或無效憑證的請求，且不呼叫分類服務。驗證成功後不讀取請求本文，即使未設定服務網址或預熱尚未完成，也會立即回傳 `204`。測試同時檢查空回應本文與 CORS 標頭。
- 預熱以 `GET /` 呼叫分類服務，不附帶 `Authorization`。HTTP 500、網路錯誤與逾時均不會使預熱函式拋出例外。
- 模擬計時器驗證兩次解析請求各自在第 14,999 毫秒仍未中止，第 15,000 毫秒才中止。兩次均逾時後拋出 `AiCategoryServiceLoadingError`。

### 本機冒煙測試

預設連線至 `http://127.0.0.1:8787`，可用 `WORKER_BASE_URL` 覆寫。啟動本機 Worker 後，冒煙測試檢查 `/api/health` 回傳 `200`，以及缺少 token 時 `/api/auth/me` 與類別查詢回傳 `401`。

```powershell
cd worker
npm run smoke:local
```

## 3. 分類服務檢查

在 `classifier/` 執行 `python -m unittest`，開發依賴、測試範圍與評估步驟見[分類服務第 5 節](08-classifier.md#5-訓練與評估)。

## 4. 人工驗證

- 未登入首頁版型與受保護操作提示。
- Google 登入後，透過瀏覽器網路面板確認前端送出 `POST /api/ai/warmup`。5 分鐘內開啟快速新增不重送，滿 5 分鐘後再開啟會重新預熱。模擬預熱失敗時，登入與開啟視窗仍可正常完成，畫面不顯示預熱錯誤。
- 批次新增成功與失敗。
- 首頁本月摘要更新。
- 今日明細展開與收合。
- 今日明細展開後的筆數切換。
- 單日與區間查詢、跨年查詢及無帳目月份的補零。
- 歷史明細展開與收合。
- 歷史明細展開後的筆數切換。
- 明細類型與每頁筆數變動後，回到第一頁並檢查圖表是否保留總現金流模式。
- 歷史甜甜圈圖模式切換。
- 編輯帳目。
- 刪除帳目與分頁行為。
- 桌機與手機 viewport 檢查。
- 快速新增解析後可修改各帳目欄位。選用未命中內建規則的品項，修正類別並送出，再輸入同一品項確認個人修正生效。
