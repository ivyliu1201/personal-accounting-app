# 部署

## 1. 部署目標

- 前端：Cloudflare Pages，透過 GitHub integration 從 `master` push 自動部署。
- 後端 API：Cloudflare Worker。
- 資料庫：Supabase Postgres。
- 登入驗證：Firebase Authentication。

## 2. Worker 部署

Worker 設定與各功能的必填條件見[環境變數](06-env.md)。正式部署使用以下設定。

```text
FIREBASE_PROJECT_ID
SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY
APP_CORS_ALLOWED_ORIGINS
AI_CATEGORY_SERVICE_URL
AI_CATEGORY_SERVICE_TOKEN
```

部署前先確認資料庫與 AI 服務設定，再於專案根目錄執行下列指令。型別檢查與測試都通過後才執行部署。

```powershell
cd worker
npm run typecheck
npm test
npm run deploy
```

部署後將 Worker URL 設為前端的 `VITE_API_BASE_URL`。AI 服務的 `AI_CATEGORY_SERVICE_TOKEN` 存放於 Worker secrets。

## 3. Supabase 資料庫

部署前依[資料庫文件第 7 節](05-database.md)核對三張資料表、欄位型別、索引、回饋表權限與連帶刪除設定。空白資料庫須先確認帳目與回饋表的外鍵型別相容。

若使用 Supabase Dashboard，可在 SQL Editor 執行 `0003` 的 grant SQL。未套用時，快速新增的 feedback 寫入會因權限不足失敗；帳目主資料仍會新增，但個人規則和訓練候選資料不會更新。

## 4. AI 分類服務部署

AI Category Service 是獨立專案，部署於 Cloud Run。此服務只提供自然語句解析與模型標籤，記帳系統的使用者驗證、類別對應、資料庫寫入與 feedback 儲存由 Worker 負責。

部署前在 AI API 專案依[訓練與評估步驟](08-testing.md)檢查分類與中文回應。`ai_quick_add_feedback` 需經篩選後才可加入 `training_data.csv`。

部署的 `transaction_classifier.pth` 包含主要分類器與 sparse embedding index，須以最新 `training_data.csv` 訓練。`evaluation_data.csv` 涵蓋主要類別與口語案例，評估結果須為 `errors=0` 且 `low_confidence=0`。

AI API 專案提供 `Dockerfile`。在該專案根目錄執行 Cloud Run 部署。

```powershell
gcloud run deploy accounting-category-ai-api --source . --region asia-east1 --allow-unauthenticated --min-instances 0 --max-instances 2 --memory 1Gi --cpu 1
```

部署完成後，將 Cloud Run URL 設為 Worker 的 `AI_CATEGORY_SERVICE_URL`。正式 Worker 不可指向 `localhost` 或 `127.0.0.1`。

成本保護規則：

- Cloud Run `min-instances` 必須為 `0`，避免無流量時保溫計費。
- Cloud Run `max-instances` 建議維持 `2`，避免異常流量造成成本暴衝。
- AI 訓練由本機手動執行，不在 Cloud Run 內排程訓練。
- 每週訓練與部署後，檢查 Cloud Run 流量分配並清理閒置的 revision。
- Artifact Registry 需設定 cleanup policy，只保留必要的 PyTorch 映像檔以控制儲存費用。
- Google Cloud Billing 應設定 budget alert，建議 `US$3`，通知門檻 `50%`、`90%`、`100%`。

## 5. 前端部署

前端使用 Cloudflare Pages GitHub integration。

GitHub repository：

```text
https://github.com/ivyliu1201/personal-accounting-app
```

Cloudflare Pages 設定：

| 項目 | 值 |
|---|---|
| Production branch | `master` |
| Root directory | `frontend` |
| Build command | `npm run build` |
| Build output directory | `dist` |

Cloudflare Pages 環境變數需依 [環境變數](06-env.md) 設定，至少包含：

```text
VITE_API_BASE_URL=https://<worker-domain>
VITE_FIREBASE_API_KEY=<firebase-web-api-key>
VITE_FIREBASE_AUTH_DOMAIN=<firebase-auth-domain>
VITE_FIREBASE_PROJECT_ID=<firebase-project-id>
VITE_FIREBASE_STORAGE_BUCKET=<firebase-storage-bucket>
VITE_FIREBASE_MESSAGING_SENDER_ID=<firebase-sender-id>
VITE_FIREBASE_APP_ID=<firebase-app-id>
```

設定完成後，push 到 GitHub `master` branch 會由 Cloudflare Pages 自動執行 build 與部署。

本機部署前驗證

```powershell
cd frontend
npm run build
```

## 6. Firebase 設定

正式前端網域必須加入 Firebase Authentication 允許網域。

部署後需在正式前端網域測試 Google 登入。

## 7. CORS

Worker 的 `APP_CORS_ALLOWED_ORIGINS` 必須包含 Cloudflare Pages 前端 origin。

範例：

```text
https://personal-accounting-frontend.pages.dev
```

## 8. 部署驗證

部署後：

- 開啟前端 URL。
- 確認未登入首頁可載入。
- 使用 Google 登入。
- 確認 `/api/auth/me` 成功。
- 確認今日明細可載入。
- 若使用測試帳號，建立一筆小額測試帳目。
- 測試快速新增解析、修改 AI 分類後送出、再次輸入相似文字確認個人規則生效。
- 確認首頁與歷史查看可更新。
