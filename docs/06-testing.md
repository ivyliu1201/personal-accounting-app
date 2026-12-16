# 測試

以下各段指令皆從專案根目錄執行，先依[本機開發](05-development.md#4-安裝依賴)安裝依賴。

## 1. 前端檢查

```powershell
cd frontend
npm run build
npm run test:date-format
```

### 前端測試涵蓋範圍

[測試入口](../frontend/tests/runDateFormatTest.mjs)會編譯兩個模組，再執行下列測試。

- [dateFormat.test.mjs](../frontend/tests/dateFormat.test.mjs) 檢查不同日期的建立時間格式，包含時、分補零。
- [apiConfig.test.mjs](../frontend/tests/apiConfig.test.mjs) 檢查開發模式忽略正式 API 網址，正式模式移除網址末尾的斜線。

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
| [aiQuickAdd.test.ts](../worker/test/aiQuickAdd.test.ts) | 文字與日期解析、服務請求與重試、預覽與備註、類別對應、關鍵字、個人修正與既有帳目推斷。 |
| [aiFeedback.test.ts](../worker/test/aiFeedback.test.ts) | [回饋類型](04-database.md#4-ai_quick_add_feedback)判定與一般手動新增的排除條件。 |
| [transactionsAiFeedback.test.ts](../worker/test/transactionsAiFeedback.test.ts) | 成功批次的回饋內容、批次失敗時略過回饋、回饋寫入失敗時保留帳目。 |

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

- [test_train.py](../classifier/test_train.py) 驗證訓練資料欄位與類型、特徵與 embedding 建立、預測與信心門檻、回饋與本機偏好規則、評估統計，以及 `/parse` 的拆句、金額與中文欄位。
- [test_data.py](../classifier/test_data.py) 檢查訓練集與評估集無重疊、標籤一致且每個標籤至少有 5 筆評估資料。
- [test_benchmark.py](../classifier/test_benchmark.py) 驗證指標、訓練資料隔離、重疊拒絕、結果重現與輸出檔保護。

`evaluate.py` 的部署條件見[訓練與評估](08-classifier.md#5-訓練與評估)，候選模型與指標見[模型比較](08-classifier.md#模型比較)。

## 4. 人工驗證

- 未登入首頁版型與受保護操作提示。
- Google 登入。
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
