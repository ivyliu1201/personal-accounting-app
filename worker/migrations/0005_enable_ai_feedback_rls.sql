-- Worker 使用 Supabase 的 service_role，可略過 RLS。
-- 本表未設定 policy，anon 與 authenticated 無法讀寫資料。
alter table ai_quick_add_feedback enable row level security;
alter table ai_quick_add_feedback force row level security;
