# 測試

以下各段 npm 指令皆從專案根目錄執行，先依[本機開發](07-development.md)安裝依賴。

## 1. 前端檢查

Build：

```powershell
cd frontend
npm run build
```

日期時間格式與 API 基底網址測試

```powershell
cd frontend
npm run test:date-format
```

建議覆蓋範圍：

- Firebase config 處理。
- 未登入時受保護操作。
- 批次表單驗證。
- 今日明細顯示。
- 歷史明細分頁。
- 編輯與刪除彈窗行為。
- 桌機與手機寬度的響應式版面。

## 2. Worker 檢查

Type check：

```powershell
cd worker
npm run typecheck
```

單元測試：

```powershell
cd worker
npm test
```

本機 Worker 啟動後，smoke test 檢查 `/api/health` 回傳 `200`，以及缺少 token 時 `/api/auth/me` 與類別查詢回傳 `401`。

```powershell
cd worker
npm run smoke:local
```

建議覆蓋範圍：

- Firebase token 解析與登入失敗。
- 帳目驗證。
- 接受未來日期。
- 類別列表與自訂類別建立。
- 今日明細依類別排序。
- 歷史日期區間與分頁。
- 類別摘要。
- 年度現金流趨勢。
- 更新與刪除的資料歸屬檢查。
- AI 快速新增解析、個人修正規則、前次成功紀錄推斷。
- 批次新增成功才寫入 AI feedback；新增失敗不得寫入 feedback。

## 3. AI API 檢查

在獨立的 AI Category Service 專案根目錄執行訓練與評估。

```powershell
python -m unittest test_train.py
python train.py
python evaluate.py
```

`evaluate.py` 涵蓋常見案例，例如吃飯、搭車、運動、打球、中獎收入。

AI API 使用 sparse embedding 輔助分類。部署前評估需覆蓋飲食、交通、日用品、娛樂、學習、工具、投資、住宿、旅遊、繳費、保險、醫療、美容、育兒、寵物、家居、治裝費、運動與收入類別；目標為 `errors=0` 且 `low_confidence=0`。評估集至少需包含水果、買菜、薯條大小份、運動場地/月費、寵物、工具與收入泛化案例。

中文編碼需由 API 測試覆蓋，至少確認 `/parse` 對 `今天吃飯100 搭公車20` 回傳中文欄位不變成亂碼。

## 4. 人工驗證

人工驗證應包含：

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
- 快速新增解析後可修改每個欄位，送出後再次輸入相似文字會優先套用個人修正規則。
