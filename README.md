<div align="center">

# 個人記帳系統

**快速記錄每一筆收入與支出，隨時掌握自己的收支、類別占比與現金流趨勢。**

[線上體驗](#線上體驗) · [功能概覽](#功能概覽) · [快速開始](#快速開始) · [系統架構](#系統架構) · [專案文件](#專案文件)

[![Live Demo](https://img.shields.io/badge/Live_Demo-Open-2ea44f?logo=cloudflare&logoColor=white)](https://personal-accounting-frontend.pages.dev/)
![Vue.js 3](https://img.shields.io/badge/Vue.js-3-4FC08D?logo=vuedotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Frontend_%2B_Worker-3178C6?logo=typescript&logoColor=white)
![Cloudflare](https://img.shields.io/badge/Cloudflare-Pages_%2B_Workers-F38020?logo=cloudflare&logoColor=white)
![Firebase Authentication](https://img.shields.io/badge/Firebase-Authentication-FFCA28?logo=firebase&logoColor=black)
![Supabase Postgres](https://img.shields.io/badge/Supabase-Postgres-3FCF8E?logo=supabase&logoColor=white)

</div>

## 線上體驗

[正式網站](https://personal-accounting-frontend.pages.dev/) 使用 Google 登入；每位使用者的帳目與自訂類別都會依登入帳號隔離。本專案不提供測試帳號。

<p align="center">
  <img src="./個人記帳的瀏覽圖.png" alt="個人記帳系統的歷史明細、類別圓餅圖與現金流趨勢畫面">
</p>

歷史查看頁可檢視明細、類別圓餅圖與年度現金流趨勢。

## 功能概覽

### 快速記帳

- 批次新增收入與支出。
- AI 快速新增：以自然語句建立帳目，送出前可修改類型、日期、金額、類別與備註。

### 首頁摘要

- 本月收支與類別占比。
- 今日明細。

### 歷史分析

- 依日期區間查詢帳目。
- 類別分布圖表。
- 年度現金流趨勢。

### 帳目管理

- 編輯與刪除單筆帳目。
- 使用預設類別或建立自訂類別。
- 以登入使用者身分隔離個人資料。

## 快速開始

前置需求：Node.js、npm、Firebase 專案與 Supabase 專案。請依 [`.env.example`](./.env.example) 建立本機 `.env`；詳細環境變數與本機開發說明請參考 [`docs/05-development.md`](./docs/05-development.md)。

啟用 AI 快速新增時，請另用 Python 3.13 [啟動分類服務](./docs/08-classifier.md#6-本機啟動)，並在 Worker 與分類服務設定相同的 `AI_CATEGORY_SERVICE_TOKEN`。

安裝依賴：

```powershell
cd frontend
npm install
cd ../worker
npm install
```

啟動 Worker：

```powershell
cd worker
npm run dev:local
```

啟動前端：

```powershell
cd frontend
$env:VITE_API_PROXY_TARGET='http://localhost:8787'
npm run dev -- --host localhost
```

前端預設開啟於 `http://localhost:5173`；Firebase 本機登入應使用 `localhost`。

## 系統架構

```text
Browser
  -> Vue 3 / Cloudflare Pages
  -> Cloudflare Worker API
       -> Supabase Postgres
       -> AI 分類服務（classifier/，Cloud Run）

Firebase Authentication
  -> Google 登入後產生 Firebase ID token
  -> Worker 驗證 token，並以 Firebase uid 隔離資料
```

AI 快速新增由 Worker 呼叫 AI 分類服務解析文字；帳目新增成功後，Worker 才會儲存使用者最後確認的結果作為 feedback，避免失敗操作影響後續個人規則。

## 技術棧

| 層級 | 技術 |
| --- | --- |
| 前端 | Vue 3、Vite、TypeScript、Cloudflare Pages |
| 驗證 | Firebase Authentication（Google 登入） |
| API | Cloudflare Workers |
| 資料庫 | Supabase Postgres |
| AI 服務 | FastAPI、scikit-learn 邏輯迴歸分類器 |

## 專案結構

```text
frontend/   Vue 3 前端應用
worker/     Cloudflare Worker API
classifier/ AI 分類服務（FastAPI、scikit-learn）
scripts/    本機啟動與檢查腳本
docs/       產品、架構、API、測試與部署文件
```

## 測試

```powershell
cd frontend
npm run build
npm run test:date-format

cd ../worker
npm run typecheck
npm test

cd ../classifier
pip install -r requirements-dev.txt
python -m unittest
python evaluate.py
```

完整測試策略與 smoke test 說明請參考 [`docs/06-testing.md`](./docs/06-testing.md)。

## 專案文件

- [`docs/01-product-spec.md`](./docs/01-product-spec.md)：產品規格與版面。
- [`docs/02-architecture.md`](./docs/02-architecture.md)：系統架構與 AI 分類服務介面。
- [`docs/03-api.md`](./docs/03-api.md)：API 契約。
- [`docs/04-database.md`](./docs/04-database.md)：資料表、資料隔離與 migration。
- [`docs/05-development.md`](./docs/05-development.md)：本機開發與環境變數。
- [`docs/06-testing.md`](./docs/06-testing.md)：測試。
- [`docs/07-deployment.md`](./docs/07-deployment.md)：部署。
- [`docs/08-classifier.md`](./docs/08-classifier.md)：AI 分類服務的模型、訓練、評估與部署。
- [`AGENTS.md`](./AGENTS.md)：AI 協作規則。

## MVP 範圍

目前聚焦個人記帳 MVP。預算管理、週期性帳目、匯入匯出、多幣別、共享帳本、OCR、AI 分析、通知與手機 App 均不在目前範圍內；AI 快速新增僅用於協助建立帳目，並非 AI 分析建議。
