# API

## 1. 通用規則

Base path：

```text
/api
```

受保護 route 需要：

```text
Authorization: Bearer <Firebase ID token>
```

JSON response 使用：

```text
Content-Type: application/json; charset=utf-8
Cache-Control: no-store
```

錯誤 response：

```json
{
  "message": "錯誤訊息"
}
```

## 2. 健康檢查

### `GET /api/health`

無須登入。Worker 建立 Supabase 用戶端後回傳服務狀態，未設定連線參數時回傳 `500`。此端點不查詢資料表。

回應內容：

```json
{
  "status": "ok",
  "service": "personal-accounting-worker"
}
```

## 3. 登入使用者

### `GET /api/auth/me`

用途：回傳目前已驗證使用者。

需要登入：是。

回應內容：

```json
{
  "userId": "firebase-uid",
  "email": "user@example.com"
}
```

## 4. 類別

### `GET /api/transactions/categories?type=EXPENSE`

用途：列出目前使用者在指定類型下可使用的類別名稱。預設與自訂類別合併去重後，依使用次數由多到少排列，同次數時依繁體中文名稱排序。

需要登入：是。

查詢參數：

- `type`：`EXPENSE` 或 `INCOME`，預設為 `EXPENSE`。

回應內容：

```json
[
  {
    "name": "飲食"
  }
]
```

## 5. AI 快速新增解析

### `POST /api/ai/quick-add/parse`

用途：將自然語句解析為可編輯的帳目預覽。`text` 去除首尾空白後長度須為 1 至 1000 字元。

需要登入：是。

請求內容：

```json
{
  "text": "昨天早餐100"
}
```

回應內容：

```json
{
  "suggestions": [
    {
      "suggestionId": "uuid",
      "sourceText": "昨天早餐100",
      "itemText": "早餐",
      "type": "EXPENSE",
      "transactionDate": "2026-06-16",
      "amount": 100,
      "categoryName": "飲食",
      "customCategoryName": null,
      "needsReview": false,
      "confidence": 0.91,
      "modelLabel": "expense::飲食",
      "modelType": "EXPENSE",
      "modelCategory": "飲食",
      "mappedType": "EXPENSE",
      "mappedCategoryName": "飲食",
      "suggestedTransactionDate": "2026-06-16",
      "suggestedAmount": 100,
      "suggestedNote": "早餐",
      "mappingSource": "exact_match",
      "dateSource": "relative_date"
    }
  ],
  "unparsedItems": []
}
```

規則：

- 前端不得直接呼叫 AI 服務，需透過本 route。
- Worker 需先驗證 Firebase token。
- 缺少日期時使用 `Asia/Taipei` 的當日日期。
- 類別需先轉成目前使用者可用類別；無法對應時以自訂類別建議回傳。
- `modelType`、`modelCategory`、`modelLabel` 保留 AI 模型原始判斷。
- `mappedType`、`mappedCategoryName` 保留 Worker 對應到記帳系統後的結果，供送出帳目時回寫學習回饋。
- `unparsedItems` 表示未納入建議的片段。服務載入中時回傳 `503`。

## 6. 批次新增帳目

### `POST /api/transactions/batch`

用途：從批次新增表單或快速新增預覽建立一筆或多筆帳目。以下範例將早餐建議修正為午餐，回饋類型為 `corrected`。

需要登入：是。

請求內容：

```json
{
  "quickAddSessionId": "uuid",
  "quickAddInputText": "昨天早餐100",
  "transactions": [
    {
      "type": "EXPENSE",
      "transactionDate": "2026-06-16",
      "amount": 300,
      "categoryName": "飲食",
      "note": "午餐",
      "aiSuggestion": {
        "suggestionId": "uuid",
        "sourceText": "昨天早餐100",
        "itemText": "早餐",
        "modelLabel": "expense::飲食",
        "modelType": "EXPENSE",
        "modelCategory": "飲食",
        "mappedType": "EXPENSE",
        "mappedCategoryName": "飲食",
        "suggestedTransactionDate": "2026-06-16",
        "suggestedAmount": 100,
        "suggestedNote": "早餐",
        "confidence": 0.91,
        "needsReview": false,
        "dateSource": "relative_date",
        "mappingSource": "exact_match"
      }
    }
  ]
}
```

回應內容：

```json
{
  "transactions": [
    {
      "id": "uuid",
      "type": "EXPENSE",
      "transactionDate": "2026-06-16",
      "amount": 300,
      "categoryName": "飲食",
      "note": "午餐",
      "createdAt": "2026-06-17T12:00:00.000Z"
    }
  ]
}
```

規則：

- `quickAddSessionId` 與 `quickAddInputText` 僅在使用快速新增時提供。
- `aiSuggestion` 僅在該列由 AI 建議產生時提供。
- Worker 先驗證全部帳目，再逐筆寫入。中途寫入失敗時，已新增的帳目仍會保留，該批不寫入 AI 回饋。
- 整批帳目寫入成功後，Worker 才比對建議與最終帳目。結果一致時記為 `accepted`，有差異時記為 `corrected`。包含 `quickAddSessionId` 但未附 `aiSuggestion` 的列記為 `missed_by_ai`。
- 手動批次新增不附 AI 欄位，也不產生回饋。回饋寫入失敗不會撤銷已建立的帳目。

## 7. AI 回饋與訓練

`ai_quick_add_feedback` 儲存訓練候選資料。

- `corrected` 可作為同一使用者後續快速新增的即時個人修正規則。
- `accepted` 和 `corrected` 可供部署前人工篩選後加入全域訓練資料。
- `missed_by_ai` 可供檢查 parser 漏拆或模型未覆蓋的案例。
- 新增失敗、驗證失敗、沒有成功 transaction id 的資料不得進入訓練資料。
- 全域訓練需經 `training_data.csv`、`train.py`、`evaluate.py` 驗證後才部署模型。

## 8. 今日明細

### `GET /api/transactions/recent?limit=5`

用途：列出今天的帳目。

需要登入：是。

查詢參數：

- `limit`：選填。預設 `5`，最大 `15`。

規則：

- 只回傳帳目日期為 `Asia/Taipei` 當日的資料。
- 依類別排序，同類別內依建立時間由新到舊排序。

回應內容：

```json
[
  {
    "id": "uuid",
    "type": "EXPENSE",
    "transactionDate": "2026-05-05",
    "amount": 300,
    "categoryName": "飲食",
    "note": "午餐",
    "createdAt": "2026-05-05T12:00:00.000Z"
  }
]
```

## 9. 歷史明細與收支趨勢

### `GET /api/transactions/history`

用途：依類型與日期區間（含起訖日）列出帳目。先依帳目日期、再依建立時間由新到舊排列。

需要登入：是。

查詢參數：

- `type`：`EXPENSE` 或 `INCOME`，預設為 `EXPENSE`。
- `startDate`：`YYYY-MM-DD`。
- `endDate`：`YYYY-MM-DD`。
- `page`：選填，從 0 開始。
- `size`：選填。預設 `10`，最大 `20`。

回應內容：

```json
{
  "transactions": [
    {
      "id": "uuid",
      "type": "EXPENSE",
      "transactionDate": "2026-05-05",
      "amount": 300,
      "categoryName": "飲食",
      "note": "午餐",
      "createdAt": "2026-05-05T12:00:00.000Z"
    }
  ],
  "page": 0,
  "size": 10,
  "hasNext": false
}
```

### `GET /api/transactions/history-trend`

登入後以 `type`、`startDate`、`endDate` 查詢單一收支類型的趨勢，參數格式與歷史明細相同。起訖日在同月時按日彙總，跨月時按月彙總，只列有帳目的日期或月份。

回傳陣列按時間升序排列。每筆包含 `label`（`YYYY-MM-DD` 或 `YYYY-MM`）、`amount`（當期合計）與 `cumulativeAmount`（區間累計）。

## 10. 類別摘要

### `GET /api/transactions/category-summary`

用途：列出類別金額與占比。

需要登入：是。

查詢參數：

- `type`：`EXPENSE` 或 `INCOME`，預設為 `EXPENSE`。
- `startDate`：選填，`YYYY-MM-DD`。
- `endDate`：選填，`YYYY-MM-DD`。

規則：

- 若兩個日期都未提供，預設範圍為本月第一天到今天。
- 若只提供其中一個日期，另一個日期也必填。

回應內容：

```json
[
  {
    "categoryName": "飲食",
    "amount": 300,
    "percentage": 100
  }
]
```

## 11. 年度現金流趨勢

### `GET /api/transactions/cash-flow-trend?year=2026`

用途：列出某一年每月淨現金流與累積現金流。

需要登入：是。

查詢參數：

- `year`：選填整數。省略時取 UTC 當年。過去年度回傳 12 個月，本年度統計至臺北時間今天，無帳目的月份以零計算，未來年度回傳空陣列。

回應內容：

```json
[
  {
    "label": "2026-01",
    "amount": 1000,
    "cumulativeAmount": 1000
  }
]
```

## 12. 更新帳目

### `PUT /api/transactions/{id}`

用途：更新目前使用者擁有的一筆帳目。

需要登入：是。

請求內容：

```json
{
  "type": "EXPENSE",
  "transactionDate": "2026-05-05",
  "amount": 300,
  "categoryName": "飲食",
  "note": "更新後備註"
}
```

回傳單筆帳目，欄位與今日明細的陣列元素相同。

## 13. 刪除帳目

### `DELETE /api/transactions/{id}`

用途：刪除目前使用者擁有的一筆帳目。Worker 先刪除對應的 AI 回饋，再刪除帳目。

需要登入：是。

回應內容：

```json
{}
```
