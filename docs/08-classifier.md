# AI 分類服務

## 1. 職責

分類服務位於 `classifier/`，是以 FastAPI 提供的 Python 服務。它將自然語句拆成多筆帳目，並為每筆給出收支類型、類別與信心分數。服務不存取資料庫，也不處理使用者自訂類別；類別對應、權限與寫入由 Worker 負責，Worker 端的介面見[AI 分類服務介面](02-architecture.md#ai-分類服務介面)。

| 檔案 | 職責 |
| --- | --- |
| [main.py](../classifier/main.py) | 載入預測器與服務 token，建立供 Uvicorn 啟動的應用程式。 |
| [api.py](../classifier/api.py) | 定義 FastAPI 路由與請求模型，驗證請求、逐筆呼叫預測器並組成回應。 |
| [auth.py](../classifier/auth.py) | 讀取必要的環境變數，以 `secrets.compare_digest` 比對 Bearer token。 |
| [parsing.py](../classifier/parsing.py) | 拆分帳目、解析金額，保留明確日期給 Worker，並列出未解析的文字片段。 |
| [model.py](../classifier/model.py) | 定義文字正規化、標籤格式、信心門檻與分類模型。 |
| [predictor.py](../classifier/predictor.py) | 載入模型、檢查版本，回傳單筆預測與各標籤機率。 |
| [train.py](../classifier/train.py) | 驗證訓練資料、以交叉驗證選參、重訓並儲存模型。 |
| [evaluate.py](../classifier/evaluate.py) | 計算獨立評估集指標並判定是否符合部署門檻。 |
| [requirements.txt](../classifier/requirements.txt) | 列出服務、訓練與評估的依賴，固定使用 scikit-learn 1.6.1。 |
| [requirements-dev.txt](../classifier/requirements-dev.txt) | 引用正式依賴並列出測試用戶端套件 `httpx`。 |
| `training_data.csv` | 訓練與選參資料。 |
| `evaluation_data.csv` | 獨立評估資料。 |
| `transaction_classifier.joblib` | 部署時一併打包的模型，包含分類管線、標籤清單與 scikit-learn 版本。 |

## 2. 模型

分類器以 `type::category` 作為預測標籤。選型時以同一批獨立評估資料比較，邏輯迴歸的正確率與免確認錯誤率都優於原 PyTorch embedding 方案。現行模型的指標見[第 5 節](#5-訓練與評估)。

- `model.normalize_text` 去除首尾空白並合併連續空白。TF-IDF 向量化器擷取連續 1 至 4 個字元的 n-gram，並以次線性詞頻計算特徵權重。
- `GridSearchCV` 以分層三折交叉驗證比較邏輯迴歸的 `C` 值 1、10、100。分折前打散資料，隨機種子固定為 42。每折只用該折的訓練資料建立 TF-IDF 詞彙，選出平均 macro-F1 最高的參數後，再以全部訓練資料重訓。
- 以機率最高的標籤為預測結果，該機率為信心分數。原始機率低於 `0.65` 時，`needs_review` 為 `true`。API 將 `confidence` 與 `scores` 中的各標籤機率四捨五入至小數點後四位。

## 3. API

| 端點 | 用途 |
| --- | --- |
| `GET /` | 公開健康檢查，供 Worker 預熱服務，無須 token。回傳 `message` 與 `categories`，標籤依訓練資料中首次出現的順序排列。 |
| `POST /parse` | 以金額為邊界拆句並逐筆分類。`M/D`、`M-D`、`YYYY/M/D`、`YYYY-M-D` 格式的日期不視為金額，歸入下一個金額所屬的帳目。 |
| `POST /predict` | 分類單句，回傳類別、信心分數與各類別分數。 |

`/parse` 與 `/predict` 均要求 `Authorization: Bearer <AI_CATEGORY_SERVICE_TOKEN>`。服務先驗證標頭再檢查請求內容，未通過驗證的請求一律回傳 `401`，`Bearer` 不區分大小寫。

- `401` 表示缺少標頭、驗證方式不是 Bearer、缺少 token 或 token 不符。回應內容為 `{"detail": "Unauthorized"}`，並附上 `WWW-Authenticate: Bearer`。
- 請求須為 JSON `{ "text": "..." }`，額外欄位會被忽略。缺少 `text`、值非字串，或去除首尾空白後長度不在 1 至 1000 字之間時，回傳 `422`。請求本文不是有效的 JSON 時，FastAPI 在驗證標頭之前就回傳 `400`。

以下節錄 `/parse` 的回應欄位。

```json
{
  "text": "12/1早餐吃100",
  "items": [
    {
      "sourceText": "12/1早餐吃100",
      "itemText": "早餐吃",
      "amount": 100,
      "modelType": "EXPENSE",
      "modelCategory": "飲食",
      "modelLabel": "expense::飲食",
      "confidence": 0.8454,
      "needsReview": false,
      "source": "model"
    }
  ],
  "unparsedItems": []
}
```

- `sourceText` 由清理後的描述與金額組成，保留明確日期的原始位置與寫法，供 Worker 解析。描述以數字結尾時，金額前加一個空白，例如 `午餐 12/1 100`。
- `itemText` 是移除明確日期並清理後的描述，作為模型輸入。相對日期詞仍保留。只有明確日期和金額時（例如 `12/1 100`），仍回傳該筆帳目，`itemText` 為空字串。
- 結尾沒有金額的片段列入 `unparsedItems`，其中的日期保留原文，Worker 不會自動帶入。
- 每筆帳目均保留 `/predict` 的欄位（`text`、`type`、`category`、`label`、`confidence`、`needs_review`、`scores`、`source`）。`source` 固定為 `model`。

## 4. 訓練資料與分類邊界

`training_data.csv` 欄位固定為 `text,type,category`。`type` 只能是 `expense` 或 `income`，`category` 可直接新增，不需修改程式。每個類別應準備多筆資料，並包含使用者會輸入的口語，例如 `今天早餐吃麥當勞,expense,飲食`。

目前的類別如下。

- 支出：飲食、交通、日用品、娛樂、繳費、醫療、治裝費、投資、工具、住宿、學習、旅遊、保險、美容、寵物、家居、育兒、運動。
- 收入：薪資、獎金、投資收入、副業收入、退款、補助、其他收入。

| 內容 | 類別 |
| --- | --- |
| 保險商品、保費、續保、扣款 | `expense,保險` |
| 停車、租車、交通票證、加油、過路費 | `expense,交通` |
| 房租、水電瓦斯、手機、網路、信用卡、貸款 | `expense,繳費` |
| 住宿場所與住宿帳單附加費 | `expense,住宿` |
| 景點、導覽、伴手禮、旅遊用品 | `expense,旅遊` |
| 訂閱服務 | 依用途歸娛樂、學習、工具或投資 |
| AI、雲端、辦公、設計與自動化工具 | `expense,工具` |
| 寵物醫療、美容、飼料與用品 | `expense,寵物` |
| 人用藥品、看診、醫材 | `expense,醫療` |
| 嬰幼兒用品、托育與兒童課程 | `expense,育兒` |
| 股利、利息與投資獲利 | `income,投資收入` |
| 接案、兼職與平台收入 | `income,副業收入` |
| 退款與報帳 | `income,退款` |

[回饋表](04-database.md#4-ai_quick_add_feedback)的資料不會自動進入訓練資料。轉入前只取有 `transaction_id` 的資料，排除測試與重複送出，並以最終類別確實符合使用者意圖的 `corrected` 資料為主。

## 5. 訓練與評估

以下指令都在 `classifier/` 執行。

```powershell
pip install -r requirements-dev.txt
python train.py
python -m unittest
python evaluate.py
```

- `train.py` 預設讀取 `training_data.csv`，輸出 `transaction_classifier.joblib`，並列印選出的 `C` 與交叉驗證 macro-F1。可用 `--data` 與 `--output` 指定路徑。
- `evaluate.py` 預設讀取 `evaluation_data.csv`（欄位為 `text,expected_type,expected_category`）與上述模型檔，可用 `--data` 與 `--model` 指定路徑。評估直接呼叫預測器。
- 服務啟動與評估載入模型時，若模型記錄的 scikit-learn 版本與執行環境不同，立即停止並列出兩個版本號。

### 單元測試涵蓋範圍

| 測試檔 | 驗證內容 |
| --- | --- |
| [test_api.py](../classifier/test_api.py) | 公開健康檢查、先於請求內容的 Bearer 驗證、文字長度、含日期的片段原文與模型輸入、預測失敗及正式模型回應契約。子行程驗證缺少 token 時啟動失敗。測試自行提供範例 token。 |
| [test_parsing.py](../classifier/test_parsing.py) | 中文拆句、金額與小數、分隔符號、明確日期的歸屬與保留、日期與金額間的空白、空白描述及未解析片段。 |
| [test_train.py](../classifier/test_train.py) | 資料格式與重複列、模型訓練與載入、標籤順序、版本檢查及信心門檻。 |
| [test_data.py](../classifier/test_data.py) | 正規化後的同一訓練文字只有一個標籤，訓練集與評估集文字不重疊，兩者標籤一致且每個標籤至少有 5 筆評估資料。 |
| [test_evaluate.py](../classifier/test_evaluate.py) | 評估指標、空輸入、筆數不符、部署門檻邊界與未達標時的結束碼。 |

### 評估指標與部署門檻

評估輸出包含總筆數、正確筆數、下列指標、各標籤命中率，以及錯誤與低信心案例。

| 指標 | 計算方式 |
| --- | --- |
| `accuracy` | 組合標籤正確的筆數除以總筆數。 |
| `macro_f1` | 各組合標籤 F1 分數的算術平均值。 |
| `review_rate` | `needs_review` 為 `true` 的筆數除以總筆數。 |
| `confident_error_rate` | 免確認但分類錯誤的筆數除以總筆數。 |

部署前須以最新訓練資料產生模型。正確率至少為 85% 且免確認錯誤率不超過 1% 時，評估輸出 `gate=PASS`。任一條件未達標時，輸出 `gate=FAIL` 並以結束碼 1 結束。

目前的模型選出 `C=10`，交叉驗證 macro-F1 為 0.7179。在 149 筆評估資料上，正確率 88.59%、macro-F1 0.8820、需確認率 52.35%、免確認錯誤率 0%。17 筆錯誤全部標示為需確認。

## 6. 本機啟動

先依[第 5 節](#5-訓練與評估)安裝開發依賴，將下列範例值換成[本機 Worker](05-development.md#3-worker-變數) 的 `AI_CATEGORY_SERVICE_TOKEN`。分類服務啟動時會去除 token 首尾空白，若變數未設定或去除空白後為空，啟動會失敗並指出變數名稱。

```powershell
cd classifier
$env:AI_CATEGORY_SERVICE_TOKEN = "local-test-token"
uvicorn main:app --reload
```

服務在 `http://127.0.0.1:8000` 啟動，`/docs` 提供 Swagger UI。本機串接方式見[Worker 變數](05-development.md#3-worker-變數)。

## 7. 部署

### 建置與推送映像

先完成[訓練與評估](#5-訓練與評估)，並確認 `gcloud` 的 `bin` 目錄已加入 `PATH`，否則 Docker 找不到 `docker-credential-gcloud`。確認 `gcloud` 目前使用的專案為 `<project>`，將以下指令中的 `<project>` 與 `<commit>` 分別替換為專案 ID 與部署版本的 Git 提交雜湊值。

從專案根目錄執行以下指令，設定 Docker 驗證後，使用 [Dockerfile](../classifier/Dockerfile) 在本機建置映像並推送至 Artifact Registry。

```powershell
gcloud auth configure-docker asia-east1-docker.pkg.dev
$image = "asia-east1-docker.pkg.dev/<project>/classifier/accounting-category-ai-api:<commit>"
docker build -t $image ./classifier
docker push $image
```

Artifact Registry 的 `classifier` 存放區依清理規則只保留最新 2 個版本。

### Cloud Run 與服務憑證

服務 token 存放於 Secret Manager 的 `ai-category-service-token`。Cloud Run 執行身分 `classifier-runtime` 僅對該密鑰具有 `roles/secretmanager.secretAccessor` 角色。

沿用上一步的 `$image`，將 `<project>` 與 `<version>` 替換為專案 ID 與密鑰版本後執行部署。

```powershell
gcloud run deploy accounting-category-ai-api `
  --image $image `
  --region asia-east1 `
  --service-account "classifier-runtime@<project>.iam.gserviceaccount.com" `
  --set-secrets "AI_CATEGORY_SERVICE_TOKEN=ai-category-service-token:<version>" `
  --min-instances 0 --max-instances 1 `
  --cpu 1 --memory 512Mi --cpu-boost --timeout 30 `
  --allow-unauthenticated
```

部署後依[Worker 部署步驟](07-deployment.md#3-worker-部署)設定服務網址與憑證。

### 冷啟動與費用控管

Cloud Run 的最小執行個體數為 0，閒置後可縮減至零。2026-12-17 實測，閒置後首次請求約需 11 秒，暖機後約需 0.2 秒。前端在登入後與開啟快速新增時觸發[背景預熱](02-architecture.md#3-批次寫入與快速新增)，解析時的逾時與重試規則見[AI 分類服務介面](02-architecture.md#ai-分類服務介面)。

- Cloud Run 的[支出上限預算](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps)為每月 NT$300。上限生效時，Google Cloud [暫停專案內的 Cloud Run 工作負載](https://docs.cloud.google.com/run/docs/configuring/billing-settings)，服務回傳 HTTP 5xx，資源保留，次月初自動恢復。上限生效前仍可能產生超額費用。
- 全專案另設通知預算，用於追蹤整體支出。
