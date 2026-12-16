# 資料庫

## 1. 資料庫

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

自訂類別的 `user_id`、`type`、`name` 組合必須唯一。同一使用者的收入與支出類別可同名。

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

- 首頁今日明細以 `transaction_date` 篩選今天資料，並依類別名稱排序；同類別內依 `created_at desc` 排序。
- 歷史查看列表依 `transaction_date desc`，再依 `created_at desc` 排序。

## 4. `ai_quick_add_feedback`

用途：儲存 AI 快速新增建議與使用者最後送出的帳目差異，供後續模型訓練資料篩選使用。

欄位：

- `id`：主鍵。
- `user_id`：擁有者的 Firebase uid。
- `transaction_id` 為 `uuid` 外鍵，參照 `accounting_transactions.id`。
- `quick_add_session_id`：同一次快速新增流程的 session ID。
- `quick_add_input_text`：使用者原始快速新增輸入文字。
- `feedback_type`：`accepted`、`corrected` 或 `missed_by_ai`。
- `suggestion_id`：AI 建議 ID；AI 漏掉、使用者手動補列時可為 `null`。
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

規則：

- 每筆回饋都屬於一位使用者，必須用 `user_id` 隔離。
- `accepted` 表示 AI 建議與使用者最後送出的類型、日期、金額、類別與備註一致。
- `corrected` 表示該列來自 AI 建議，但使用者送出前有修改。
- `missed_by_ai` 表示該列有快速新增 session ID，但沒有對應的 AI 建議。
- 一般手動批次新增不寫入本表。
- `corrected` 回饋可作為同一使用者後續快速新增的即時個人修正規則；只有成功建立帳目後寫入的回饋可被使用，避免新增失敗資料污染規則與訓練資料。
- 本表的資料只能視為訓練候選資料；進入全域模型前必須通過人工或批次規則篩選，再寫入 AI API 專案的訓練資料並重新評估。

必要權限：

```sql
grant usage on schema public to service_role;

grant select, insert, update, delete
    on table ai_quick_add_feedback
    to service_role;
```

## 5. 預設類別

[產品規格第 10 節](01-product-spec.md)列出 8 個支出類別與 2 個收入類別。初始資料由 `0001` 建立。

## 6. 資料隔離

`categories` 與 `accounting_transactions` 均啟用並強制執行資料列層級安全性（RLS）。兩張表均未設定 policy，因此 `anon` 與 `authenticated` 無法讀寫資料。

Worker 使用 Supabase 的 `service_role` 存取資料。這個角色具備 `BYPASSRLS` 屬性，可略過 RLS，因此 Worker 必須透過 `user_id` 隔離使用者資料。

- 從已驗證 token 取得 Firebase uid。
- 使用 `user_id = current user id` 查詢帳目。
- 建立帳目時寫入 `user_id = current user id`。
- 更新或刪除時同時比對 `id` 與 `user_id`。

## 7. 資料表與權限設定

| SQL 檔案 | 用途 |
| --- | --- |
| [0001](../worker/migrations/0001_create_accounting_schema.sql) | 建立類別與帳目資料表、索引、預設類別、RLS 與 `service_role` 權限。 |
| [0002](../worker/migrations/0002_create_ai_feedback_schema.sql) | 建立快速新增回饋表及索引。 |
| [0003](../worker/migrations/0003_grant_ai_feedback_privileges.sql) | 授予 `service_role` 回饋表存取權限。 |
| [0004](../worker/migrations/0004_cascade_ai_feedback_transaction_delete.sql) | 設定刪除帳目時連帶刪除對應回饋的外鍵。 |

在空白 Supabase 專案依序於 SQL Editor 執行 `0001`–`0004` 即可建立完整 schema。
