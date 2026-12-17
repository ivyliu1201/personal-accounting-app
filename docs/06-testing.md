# 測試

以下各段指令皆從專案根目錄執行，先依[本機開發](05-development.md#4-安裝依賴)安裝依賴。

## 1. 前端檢查

```powershell
cd frontend
npm run build
npm test
```

### 前端測試涵蓋範圍

`npm test` 使用 Vitest 執行 [frontend/tests/](../frontend/tests/) 下的 TypeScript 測試，只有元件測試使用 happy-dom。

- [dateFormat.test.ts](../frontend/tests/dateFormat.test.ts) 檢查跨日的建立時間格式與時、分補零，預期值使用臺北時區。
- [format.test.ts](../frontend/tests/format.test.ts) 檢查負數金額、小數百分比、備註截斷與同月、跨月、跨年的日期區間。
- [categorySummary.test.ts](../frontend/tests/categorySummary.test.ts) 檢查收支總額為零時的結果、現金流占比四捨五入、圓餅圖分段偏移與配色循環。
- [trendChart.test.ts](../frontend/tests/trendChart.test.ts) 檢查縱軸範圍、座標換算、負值長條的方向與最小高度，以及累積折線與刻度的對齊。
- [apiConfig.test.ts](../frontend/tests/apiConfig.test.ts) 檢查開發模式忽略正式 API 網址，正式模式移除網址末尾的斜線。
- [client.test.ts](../frontend/tests/client.test.ts) 模擬 Firebase 與 `fetch`，檢查 API 網址前綴、請求內容、取得 token 成功與失敗的處理，以及 JSON 解析失敗和快速新增收到 HTTP 503 時的訊息。
- [warmup.test.ts](../frontend/tests/warmup.test.ts) 模擬預熱失敗，檢查五分鐘內不重送、滿五分鐘後可再次預熱。
- [CategorySelect.test.ts](../frontend/tests/CategorySelect.test.ts) 檢查選擇自訂類別時送出的值與變更事件，以及停用自訂時的選單內容。
- [TransactionsTable.test.ts](../frontend/tests/TransactionsTable.test.ts) 檢查編輯與刪除事件是否帶出所選帳目，以及載入中與無資料時的提示文字。
- [QuickAddDialog.test.ts](../frontend/tests/QuickAddDialog.test.ts) 檢查解析中按取消不會關閉對話框，收到未附訊息的 HTTP 503 後會顯示重試提示並恢復取消功能。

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
| [transactions.test.ts](../worker/test/transactions.test.ts) | 整批驗證、未來日期、欄位正規化、自訂類別建立與沿用、今日排序、歷史區間與分頁、摘要占比、日月累計及年度現金流、更新與刪除歸屬、刪除關聯回饋。 |
| [transactionsCashFlow.test.ts](../worker/test/transactionsCashFlow.test.ts) | 本年度現金流排除未來日期。 |
| [aiQuickAdd.test.ts](../worker/test/aiQuickAdd.test.ts) | 預熱驗證與背景執行、文字與日期解析、服務請求與重試、預覽與備註、類別對應、關鍵字、個人修正與既有帳目推斷。 |
| [aiFeedback.test.ts](../worker/test/aiFeedback.test.ts) | [回饋類型](04-database.md#4-ai_quick_add_feedback)判定與一般手動新增的排除條件。 |
| [transactionsAiFeedback.test.ts](../worker/test/transactionsAiFeedback.test.ts) | 成功批次的回饋內容、批次失敗時略過回饋、回饋寫入失敗時保留帳目。 |

快速新增的冷啟動測試涵蓋以下情境。

- 預熱端點拒絕缺少或無效憑證的請求，且不呼叫分類服務。驗證成功後不讀取請求本文，即使未設定服務網址或預熱尚未完成，也會立即回傳 `204`。測試同時檢查空回應本文與 CORS 標頭。
- 預熱以 `GET /` 呼叫分類服務，不附帶 `Authorization`。HTTP 500、網路錯誤與逾時均不會使預熱函式拋出例外。
- 模擬計時器驗證兩次解析請求各自在第 14,999 毫秒仍未中止，第 15,000 毫秒才中止。兩次均逾時後拋出 `AiCategoryServiceLoadingError`。

### 本機冒煙測試

本機 Worker 啟動後，smoke test 檢查 `/api/health` 回傳 `200`，以及缺少 token 時 `/api/auth/me` 與類別查詢回傳 `401`。

```powershell
cd worker
npm run smoke:local
```

## 3. 分類服務檢查

```powershell
cd classifier
pip install -r requirements-dev.txt
python -m unittest
python evaluate.py
```

- [test_api.py](../classifier/test_api.py) 驗證公開健康檢查、先於請求內容檢查的 Bearer 驗證、文字長度、預測失敗與正式模型回應契約。子行程測試確認缺少 token 時啟動失敗，正常啟動時不載入 torch。測試自行提供 token，無須設定正式密鑰。
- [test_parsing.py](../classifier/test_parsing.py) 驗證中文拆句、金額、分隔符號與未解析片段。
- [test_train.py](../classifier/test_train.py) 驗證資料格式、訓練與模型載入、版本檢查及信心門檻。
- [test_data.py](../classifier/test_data.py) 檢查訓練資料無衝突標籤、訓練集與評估集無重疊、標籤一致且每個標籤至少有 5 筆評估資料。
- [test_evaluate.py](../classifier/test_evaluate.py) 驗證評估指標、空輸入、筆數不符、部署門檻的邊界與未達標時的結束碼。

評估指標及部署條件見[訓練與評估](08-classifier.md#5-訓練與評估)。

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
