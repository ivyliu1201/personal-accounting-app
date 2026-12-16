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

## 快速開始

依 [`.env.example`](./.env.example) 在根目錄建立 `.env`。準備 Firebase 與 Supabase 專案後，依[本機開發與環境變數](./docs/05-development.md)安裝依賴並啟動 Worker 與前端。

## 系統架構

瀏覽器透過 Vue 前端呼叫 Worker API。Worker 驗證登入身分、讀寫 Supabase，並在快速新增時呼叫獨立的 AI 分類服務。詳見[系統架構](./docs/02-architecture.md)。

## 技術棧

| 層級 | 技術 |
| --- | --- |
| 前端 | Vue 3、Vite、TypeScript、Cloudflare Pages |
| 驗證 | Firebase Authentication（Google 登入） |
| API | Cloudflare Workers |
| 資料庫 | Supabase Postgres |
| AI 服務 | FastAPI、PyTorch 類別分類器 |

## 專案結構

```text
frontend/   Vue 3 前端應用
worker/     Cloudflare Worker API
scripts/    本機啟動與檢查腳本
docs/       產品、架構、API、測試與部署文件
```

## 測試

[測試文件](./docs/06-testing.md)列出前端建置、Worker 型別檢查、自動化測試與本機驗證指令。

## 專案文件

- [產品規格](./docs/01-product-spec.md)　操作流程、驗證規則與響應式版面。
- [系統架構](./docs/02-architecture.md)　元件職責、快速新增流程與 AI 分類服務介面。
- [API](./docs/03-api.md)　路徑、參數與回應。
- [資料庫](./docs/04-database.md)　資料表、關聯、隔離規則與 migration。
- [本機開發與環境變數](./docs/05-development.md)　安裝、環境變數與本機代理。
- [測試](./docs/06-testing.md)　自動化測試涵蓋範圍與人工驗證。
- [部署](./docs/07-deployment.md)　部署設定與上線檢查。

協作規則見 [`AGENTS.md`](./AGENTS.md)。

## MVP 範圍

目前提供個人收支記錄與統計，詳見[功能範圍](./docs/01-product-spec.md#2-功能範圍)與[範圍外功能](./docs/01-product-spec.md#13-範圍外功能)。
