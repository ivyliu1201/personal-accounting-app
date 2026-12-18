# 資料庫

## 1. 資料表概覽

Supabase Postgres 包含三張主要資料表。

- `categories`
- `accounting_transactions`
- `ai_quick_add_feedback`

## 2. `categories`

此表儲存預設與自訂類別。只有 `user_id` 可為 `null`。

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `id` | `uuid` | 主鍵。 |
| `user_id` | `varchar(128)` | 共用預設類別為 `null`，自訂類別為擁有者的 Firebase uid。 |
| `type` | `varchar(16)` | 限 `INCOME` 或 `EXPENSE`。 |
| `name` | `varchar(64)` | 類別顯示名稱。 |
| `default_category` | `boolean` | 預設類別為 `true`，自訂類別為 `false`。 |
| `created_at` | `timestamp with time zone` | 建立時間。 |

自訂類別的 `user_id`、`type`、`name` 組合必須唯一。

## 3. `accounting_transactions`

此表儲存使用者帳目。只有 `note` 可為 `null`。

| 欄位 | 型別 | 說明 |
| --- | --- | --- |
| `id` | `uuid` | 主鍵。 |
| `user_id` | `varchar(128)` | 擁有者的 Firebase uid。 |
| `type` | `varchar(16)` | 限 `INCOME` 或 `EXPENSE`。 |
| `transaction_date` | `date` | 使用者輸入的帳目日期。 |
| `amount` | `numeric(19, 2)` | 金額必須大於 0。 |
| `category_id` | `uuid` | 外鍵，參照 `categories.id`。 |
| `note` | `varchar(255)` | 選填備註。 |
| `created_at` | `timestamp with time zone` | 系統產生的建立時間。 |

## 4. `ai_quick_add_feedback`

此表將快速新增建議與最終帳目關聯，供個人類別修正與訓練資料篩選使用。

所有欄位均未宣告 `DEFAULT`。可為 `null` 的欄位省略時預設為 `null`，其餘欄位須提供值。

| 欄位 | 型別 | 可為 `null` | 說明與約束 |
| --- | --- | --- | --- |
| `id` | `uuid` | 否 | 主鍵。 |
| `user_id` | `text` | 否 | 擁有者的 Firebase uid。 |
| `transaction_id` | `uuid` | 否 | 外鍵參照 `accounting_transactions.id`，`ON DELETE CASCADE` 連帶刪除回饋。 |
| `quick_add_session_id` | `text` | 是 | 同一次快速新增的識別碼。 |
| `quick_add_input_text` | `text` | 是 | 使用者輸入的原始文字。 |
| `feedback_type` | `text` | 否 | `CHECK` 限下表所列的三種比對結果。 |
| `suggestion_id` | `text` | 是 | AI 建議識別碼。 |
| `source_text` | `text` | 是 | 建議來源片段。 |
| `item_text` | `text` | 是 | 建議的項目文字。 |
| `model_label` | `text` | 是 | 模型輸出的組合標籤。 |
| `model_type` | `text` | 是 | 模型判斷的類型。`CHECK` 限 `null`、`INCOME` 或 `EXPENSE`。 |
| `model_category` | `text` | 是 | 模型判斷的類別。 |
| `mapped_type` | `text` | 是 | Worker 對應後的類型。`CHECK` 限 `null`、`INCOME` 或 `EXPENSE`。 |
| `mapped_category_name` | `text` | 是 | Worker 對應後的類別名稱。 |
| `final_type` | `text` | 否 | 最終類型。`CHECK` 限 `INCOME` 或 `EXPENSE`。 |
| `final_category` | `text` | 否 | 最終類別名稱。 |
| `final_amount` | `numeric` | 否 | 最終金額。`CHECK` 要求大於 0。 |
| `final_transaction_date` | `date` | 否 | 最終帳目日期。 |
| `final_note` | `text` | 是 | 最終備註。 |
| `confidence` | `numeric` | 是 | 模型信心分數。`CHECK` 限 `null` 或 0 至 1（含兩端）。 |
| `needs_review` | `boolean` | 是 | 建議是否需要使用者確認。 |
| `date_source` | `text` | 是 | 日期來源，對應 `dateSource`。 |
| `mapping_source` | `text` | 是 | 類別來源，對應 `mappingSource`。 |
| `created_at` | `timestamp with time zone` | 否 | 回饋建立時間。 |

日期與類別來源代碼見[解析回應欄位](03-api.md#解析回應欄位)。

[回饋比對邏輯](../worker/src/aiFeedback.ts)依每列的 `aiSuggestion` 與整批的 `quickAddSessionId` 決定是否記錄。

| `feedback_type` | 條件 |
| --- | --- |
| `accepted` | 有建議，且對應後的類型、類別及建議的日期、金額、備註均與最終帳目相同。 |
| `corrected` | 有建議，但上述欄位至少有一項不同。 |
| `missed_by_ai` | 有 `quickAddSessionId`，該列沒有 `aiSuggestion`。 |

未附 `aiSuggestion` 與 `quickAddSessionId` 的手動新增列不產生回饋。

## 5. 預設類別

[產品規格第 9 節](01-product-spec.md#9-類別)列出 8 個支出類別與 2 個收入類別。初始資料由 `0001` 建立。

## 6. 資料隔離

`categories`、`accounting_transactions` 與 `ai_quick_add_feedback` 三張表均啟用並強制執行資料列層級安全性（RLS）。三張表均未設定 policy，因此 `anon` 與 `authenticated` 無法讀寫資料。

Worker 使用 Supabase 的 `service_role` 存取資料。這個角色具備 `BYPASSRLS` 屬性，可略過 RLS，因此 Worker 必須透過 `user_id` 隔離使用者資料。

- 從已驗證 token 取得 Firebase uid。
- 查詢帳目、回饋與自訂類別時比對 `user_id`，共用類別則查詢 `user_id IS NULL`。
- 建立帳目、回饋與自訂類別時，將 uid 寫入 `user_id`。
- 更新或刪除帳目時同時比對 `id` 與 `user_id`。

## 7. 資料表與權限設定

| SQL 檔案 | 用途 |
| --- | --- |
| [0001](../worker/migrations/0001_create_accounting_schema.sql) | 建立類別與帳目資料表、索引、預設類別、RLS 與 `service_role` 權限。 |
| [0002](../worker/migrations/0002_create_ai_feedback_schema.sql) | 建立快速新增回饋表及索引。 |
| [0003](../worker/migrations/0003_grant_ai_feedback_privileges.sql) | 授予 `service_role` 回饋表存取權限。 |
| [0004](../worker/migrations/0004_cascade_ai_feedback_transaction_delete.sql) | 設定刪除帳目時連帶刪除對應回饋的外鍵。 |
| [0005](../worker/migrations/0005_enable_ai_feedback_rls.sql) | 對快速新增回饋表啟用並強制執行 RLS。 |

在空白 Supabase 專案依序於 SQL Editor 執行 `0001`–`0005` 即可建立完整 schema。

## 8. 索引

下表列出 migration 明確建立的五個索引，主鍵與唯一約束產生的索引另計。

| 來源 | 索引 | 欄位與順序 | 用途 |
| --- | --- | --- | --- |
| `0001` | `idx_transactions_user_created_at` | `user_id, created_at DESC` | 依使用者查詢最近建立的帳目。 |
| `0001` | `idx_transactions_user_date` | `user_id, transaction_date DESC` | 依使用者與帳目日期篩選明細及統計區間。 |
| `0002` | `idx_ai_feedback_user_created_at` | `user_id, created_at DESC` | 依使用者查詢最近建立的回饋。 |
| `0002` | `idx_ai_feedback_transaction` | `transaction_id` | 查找或刪除帳目關聯的回饋。 |
| `0002` | `idx_ai_feedback_session` | `quick_add_session_id` | 查詢同一次快速新增的回饋。 |
