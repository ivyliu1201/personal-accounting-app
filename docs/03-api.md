# API

## 1. 通用規則

除健康檢查與 `OPTIONS` 預檢外，各端點均需在請求中附上 `Authorization: Bearer <Firebase ID token>`。預檢與通過驗證的預熱請求回傳 `204`，其他成功請求回傳 `200`。JSON 回應包含以下標頭。

```text
Content-Type: application/json; charset=utf-8
Cache-Control: no-store
```

錯誤回應格式為 `{"message": "錯誤訊息"}`。常見狀態碼如下。

| 狀態碼 | 原因 |
| --- | --- |
| `400` | 請求參數或內容驗證失敗。 |
| `401` | 缺少登入憑證或驗證失敗。 |
| `404` | 未知路由，或更新、刪除時找不到屬於目前使用者的帳目。 |
| `500` | Supabase 未設定或伺服器處理失敗。 |
| `503` | [AI 分類服務](02-architecture.md#ai-分類服務介面)重試後仍無法使用。 |

## 2. 健康檢查

### `GET /api/health`

Worker 建立 Supabase 用戶端後回傳服務狀態，未設定連線參數時回傳 `500`。此端點不查詢資料表。

回應範例

```json
{
  "status": "ok",
  "service": "personal-accounting-worker"
}
```

## 3. 登入使用者

### `GET /api/auth/me`

回傳目前已驗證使用者。

回應範例

```json
{
  "userId": "firebase-uid",
  "email": "user@example.com"
}
```

## 4. 類別

### `GET /api/transactions/categories?type=EXPENSE`

列出目前使用者在指定類型下可使用的類別名稱。預設與自訂類別合併去重後，依使用次數由多到少排列，同次數時依繁體中文名稱排序。

`type` 可為 `EXPENSE` 或 `INCOME`，預設為 `EXPENSE`。

回應範例

```json
[
  {
    "name": "飲食"
  }
]
```

## 5. AI 快速新增

### `POST /api/ai/warmup`

在背景預熱分類服務，縮短首次解析的等待時間。請求須附上 `Authorization: Bearer <Firebase ID token>`，Worker 不讀取請求本文。

- 驗證成功後立即回傳 `204`，無回應本文，並沿用既有 CORS 規則。若未設定 `AI_CATEGORY_SERVICE_URL`，Worker 略過預熱，仍回傳 `204`。此狀態碼不代表分類服務已就緒。
- 缺少或無效的 Firebase ID token 會收到 `401`，回應採用[通用錯誤格式](#1-通用規則)。驗證失敗時，Worker 不會呼叫分類服務。

### `POST /api/ai/quick-add/parse`

將自然語句解析為可編輯的帳目預覽。Worker 驗證使用者並讀取 JSON 後，先檢查 `AI_CATEGORY_SERVICE_URL`，未設定或僅含空白時回傳 `500`。接著驗證 `text`，去除首尾空白後長度須為 1 至 1000 字元，否則回傳 `400`。

請求範例

```json
{
  "text": "昨天早餐100"
}
```

回應範例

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

#### 解析回應欄位

`unparsedItems` 列出未納入建議的文字片段。`suggestions` 中每筆建議的類別與日期欄位如下。

| 欄位 | 值與意義 |
| --- | --- |
| `modelType`、`modelCategory`、`modelLabel` | 模型判斷的收支類型、類別與組合標籤。 |
| `mappingSource` | `user_mapping` 套用個人規則，`global_mapping` 套用全域標籤對應，`exact_match` 表示模型類別或文字命中可用類別，`suggested_custom_category` 表示建議建立自訂類別。 |
| `type`、`mappedType` | Worker 對應後的收支類型。 |
| `categoryName`、`customCategoryName`、`mappedCategoryName` | 當 `mappingSource` 為 `suggested_custom_category` 時，`categoryName` 為 `"__CUSTOM__"`，`customCategoryName` 與 `mappedCategoryName` 均為建議名稱。其餘情況下，`categoryName` 與 `mappedCategoryName` 均為可用類別名稱，`customCategoryName` 為 `null`。 |
| `dateSource` | `relative_date` 表示相對日期，`explicit_date` 表示明確日期，`default_today` 表示使用臺北當日。 |
| `transactionDate`、`suggestedTransactionDate` | 解析所得的帳目日期，格式為 `YYYY-MM-DD`。 |

## 6. 批次新增帳目

### `POST /api/transactions/batch`

從批次新增表單或快速新增預覽建立一筆或多筆帳目。以下範例將早餐建議修正為午餐。

請求範例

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

回應範例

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

- 手動新增只需 `transactions` 陣列，至少一筆，欄位限制見[帳目欄位與日期](01-product-spec.md#5-帳目欄位與日期)。
- 前端快速新增時另傳 `quickAddSessionId` 和 `quickAddInputText`。來自解析建議的列以 `aiSuggestion` 保留修改前的建議。

回饋類型與記錄條件見[快速新增回饋表](04-database.md#4-ai_quick_add_feedback)。

## 7. 今日明細

### `GET /api/transactions/recent?limit=5`

只回傳帳目日期為 `Asia/Taipei` 當日的資料。依繁體中文語系排列類別名稱，同名時依建立時間由新到舊排列，再取指定筆數。

`limit` 為選填整數，省略或小於等於 0 時取 `5`，最大 `15`。

回應範例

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

## 8. 歷史明細

### `GET /api/transactions/history`

依類型與日期區間（含起訖日）列出帳目。先依帳目日期、再依建立時間由新到舊排列。

查詢參數

- `type`：`EXPENSE` 或 `INCOME`，預設為 `EXPENSE`。
- `startDate` 與 `endDate` 均為必填，格式為 `YYYY-MM-DD`。任一缺漏或空白時回傳 `400`。
- `page`：選填整數，省略或小於 0 時取 0。
- `size`：選填整數。省略或小於等於 0 時取 `10`，最大 `20`。

回應範例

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

## 9. 類別摘要

### `GET /api/transactions/category-summary`

列出類別金額與占比。按金額由高至低排列，占比以百分比表示，四捨五入到小數點後兩位。

- `type` 可為 `EXPENSE` 或 `INCOME`，預設為 `EXPENSE`。
- `startDate` 與 `endDate` 須成對提供，格式為 `YYYY-MM-DD`。兩者皆省略時取本月第一天到今天。

回應範例

```json
[
  {
    "categoryName": "飲食",
    "amount": 300,
    "percentage": 100
  }
]
```

## 10. 年度現金流趨勢

### `GET /api/transactions/cash-flow-trend?year=2026`

列出某一年每月淨現金流與累積現金流。

`year` 為選填整數。省略或留空時以 `Asia/Taipei` 的當年為準。月份範圍與補零方式見[年度現金流趨勢](01-product-spec.md#85-年度現金流趨勢)。

回應範例

```json
[
  {
    "label": "2026-01",
    "amount": 1000,
    "cumulativeAmount": 1000
  }
]
```

## 11. 更新帳目

### `PUT /api/transactions/{id}`

更新目前使用者擁有的一筆帳目。

請求範例

```json
{
  "type": "EXPENSE",
  "transactionDate": "2026-05-05",
  "amount": 300,
  "categoryName": "飲食",
  "note": "更新後備註"
}
```

回傳單筆帳目，欄位與[今日明細](#7-今日明細)的陣列元素相同。

## 12. 刪除帳目

### `DELETE /api/transactions/{id}`

刪除目前使用者擁有的一筆帳目。Worker 先刪除對應的 AI 回饋，再刪除帳目。

回應範例

```json
{}
```
