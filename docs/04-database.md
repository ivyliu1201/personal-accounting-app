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

- `id`：主鍵。
- `user_id`：擁有者的 Firebase uid。
- `transaction_id` 為 `uuid` 外鍵，參照 `accounting_transactions.id`。
- `quick_add_session_id`：同一次快速新增流程的 session ID。
- `quick_add_input_text`：使用者原始快速新增輸入文字。
- `feedback_type` 記錄下表所列的比對結果。
- `suggestion_id` 是 AI 建議 ID，沒有建議時為 `null`。
- `source_text`：AI 建議來源文字片段。
- `item_text`：AI 建議的項目文字。
- `model_label`：AI 模型輸出的原始標籤。
- `model_type`：AI 模型判斷的類型。
- `model_category`：AI 模型判斷的類別。
- `mapped_type`：Worker 對應到記帳系統後的類型。
- `mapped_category_name`：Worker 對應到記帳系統後的類別。
- `final_type`：使用者最後送出的類型。
- `final_category`：使用者最後送出的類別。
- `final_amount`：使用者最後送出的金額。
- `final_transaction_date`：使用者最後送出的帳目日期。
- `final_note`：使用者最後送出的備註。
- `confidence`：AI 建議信心分數。
- `needs_review`：AI 建議是否需要使用者確認。
- `date_source`：日期來源，例如相對日期、明確日期或預設今天。
- `mapping_source`：類別映射來源，例如使用者映射、全域映射、完全相符或建議自訂類別。
- `created_at`：回饋建立時間。

[回饋比對邏輯](../worker/src/aiFeedback.ts)依每列的 `aiSuggestion` 與整批的 `quickAddSessionId` 決定是否記錄。

| `feedback_type` | 條件 |
| --- | --- |
| `accepted` | 有建議，且對應後的類型、類別及建議的日期、金額、備註均與最終帳目相同。 |
| `corrected` | 有建議，但上述欄位至少有一項不同。 |
| `missed_by_ai` | 有 `quickAddSessionId`，該列沒有 `aiSuggestion`。 |

未附 `aiSuggestion` 與 `quickAddSessionId` 的手動新增列不產生回饋。後續解析會讀取同一使用者最近 50 筆修正回饋，作為個人類別規則的來源。

## 5. 預設類別

[產品規格第 10 節](01-product-spec.md#10-類別)列出 8 個支出類別與 2 個收入類別。初始資料由 `0001` 建立。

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
