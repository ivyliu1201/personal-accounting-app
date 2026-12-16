# AI 分類服務

## 1. 職責

分類服務位於 `classifier/`，是以 FastAPI 提供的 Python 服務。它將自然語句拆成多筆帳目，並為每筆給出收支類型、類別與信心分數。服務不存取資料庫，也不處理使用者自訂類別；類別對應、權限與寫入由 Worker 負責，Worker 端的介面見[AI 分類服務介面](02-architecture.md#ai-分類服務介面)。

| 檔案 | 職責 |
| --- | --- |
| [main.py](../classifier/main.py) | 載入模型檔、提供 API、拆句與解析金額、套用使用者偏好。 |
| [model.py](../classifier/model.py) | 定義文字正規化、標籤格式、信心門檻與分類模型。 |
| [predictor.py](../classifier/predictor.py) | 載入模型、檢查版本，回傳單筆預測與各標籤機率。 |
| [train.py](../classifier/train.py) | 驗證訓練資料、以交叉驗證選參、重訓並儲存模型。 |
| [evaluate.py](../classifier/evaluate.py) | 計算獨立評估集指標並判定是否符合部署門檻。 |
| [requirements.txt](../classifier/requirements.txt) | 列出服務、訓練與測試共用的依賴，固定使用 scikit-learn 1.6.1。 |
| [test_train.py](../classifier/test_train.py) | 驗證資料讀取、模型訓練、預測與 API 契約。 |
| [test_data.py](../classifier/test_data.py) | 檢查標籤衝突、資料集重疊與標籤涵蓋範圍。 |
| [test_evaluate.py](../classifier/test_evaluate.py) | 驗證評估指標、部署門檻與結束碼。 |
| `training_data.csv` | 訓練與選參資料。 |
| `evaluation_data.csv` | 獨立評估資料。 |
| `transaction_classifier.joblib` | 部署時一併打包的模型，包含分類管線、標籤清單與 scikit-learn 版本。 |

## 2. 模型

分類器以 `type::category` 作為預測標籤。在同一批 149 筆獨立評估資料的模型比較中，邏輯迴歸的正確率為 87.92%，高於原 PyTorch 搭配 embedding 的 81.88%。免確認錯誤率也由 4.70% 降至 0.67%，因此採用邏輯迴歸。

- `model.normalize_text` 去除首尾空白並合併連續空白。TF-IDF 向量化器擷取連續 1 至 4 個字元的 n-gram，並以次線性詞頻計算特徵權重。
- `GridSearchCV` 以分層三折交叉驗證比較邏輯迴歸的 `C` 值 1、10、100。分折前打散資料，隨機種子固定為 42。每折只用該折的訓練資料建立 TF-IDF 詞彙，選出平均 macro-F1 最高的參數後，再以全部訓練資料重訓。
- 以機率最高的標籤為預測結果，該機率為信心分數。原始機率低於 `0.65` 時，`needs_review` 為 `true`。API 將 `confidence` 與 `scores` 中的各標籤機率四捨五入至小數點後四位。
- API 依使用者與正規化文字查詢本機偏好，命中時以偏好覆寫分類，將信心設為 `1` 且免確認。

## 3. API

| 端點 | 用途 |
| --- | --- |
| `GET /` | 回傳 `message` 與 `categories`，標籤依訓練資料中首次出現的順序排列。 |
| `POST /parse` | 以金額為邊界拆成多筆帳目並逐筆分類。Worker 只呼叫此端點。 |
| `POST /predict` | 分類單句，回傳類別、信心分數與各類別分數。 |
| `POST /feedback` | 將修正寫入容器內的 `feedback_data.csv` 與 `user_preferences.csv`，僅供本機測試。正式環境的回饋由 Worker 寫入[回饋表](04-database.md#4-ai_quick_add_feedback)。 |

`/predict` 與 `/parse` 的請求格式為 `{ "text": "...", "user_id": "..." }`，`user_id` 可省略。以下節錄 `/parse` 的回應欄位。

```json
{
  "text": "早餐吃100",
  "items": [
    {
      "sourceText": "早餐吃100",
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

- 沒有金額的文字片段列入 `unparsedItems`，Worker 不會自動帶入。
- `source` 為 `model` 時表示模型預測，為 `user_preference` 時表示本機偏好已覆寫預測結果。
- 回應另保留 snake_case 欄位（`text`、`type`、`category`、`label`、`needs_review`）。
- 服務目前不驗證 `Authorization` 標頭。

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
pip install -r requirements.txt
python train.py
python -m unittest
python evaluate.py
```

- `train.py` 預設讀取 `training_data.csv`，輸出 `transaction_classifier.joblib`，並列印選出的 `C` 與交叉驗證 macro-F1。可用 `--data` 與 `--output` 指定路徑。
- `test_data.py` 檢查正規化後的同一訓練文字只有一個標籤，且訓練集與評估集的文字不重疊。評估集須涵蓋相同的標籤，每個標籤至少 5 筆。
- `evaluate.py` 預設讀取 `evaluation_data.csv`（欄位為 `text,expected_type,expected_category`）與上述模型檔，可用 `--data` 與 `--model` 指定路徑。評估直接呼叫預測器，不套用使用者偏好。
- 服務啟動與評估載入模型時，若模型記錄的 scikit-learn 版本與執行環境不同，立即停止並列出兩個版本號。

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

```powershell
cd classifier
uvicorn main:app --reload
```

服務在 `http://127.0.0.1:8000` 啟動，`/docs` 提供 Swagger UI。本機 Worker 的 `AI_CATEGORY_SERVICE_URL` 設為此網址即可使用快速新增，見[Worker 變數](05-development.md#3-worker-變數)。

## 7. 部署

服務以 [Dockerfile](../classifier/Dockerfile) 打包，部署到 Cloud Run。部署前先完成[訓練與評估](#5-訓練與評估)。

```powershell
cd classifier
docker build -t accounting-category-ai-api .
docker run --rm -p 8080:8080 accounting-category-ai-api
gcloud run deploy accounting-category-ai-api --source . --region <region> --allow-unauthenticated
```

部署後將服務 URL 設為 Worker 的 `AI_CATEGORY_SERVICE_URL`，見[Worker 部署](07-deployment.md#2-worker-部署)。
