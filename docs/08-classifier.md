# AI 分類服務

## 1. 職責

分類服務位於 `classifier/`，是以 FastAPI 提供的 Python 服務。它將自然語句拆成多筆帳目，並為每筆給出收支類型、類別與信心分數。服務不存取資料庫，也不處理使用者自訂類別；類別對應、權限與寫入由 Worker 負責，Worker 端的介面見[AI 分類服務介面](02-architecture.md#ai-分類服務介面)。

| 檔案 | 職責 |
| --- | --- |
| [main.py](../classifier/main.py) | API 入口、拆句與金額解析、預測流程。 |
| [train.py](../classifier/train.py) | 讀取訓練資料、建立特徵、訓練模型並輸出模型檔。 |
| [evaluate.py](../classifier/evaluate.py) | 以評估資料計算正確率、錯誤與低信心案例。 |
| [test_train.py](../classifier/test_train.py) | 訓練、預測與 API 的單元測試。 |
| `training_data.csv` | 訓練資料。 |
| `evaluation_data.csv` | 評估資料。 |
| `transaction_classifier.pth` | 訓練後的模型檔，部署時一併打包。 |

## 2. 模型

- 主要分類器為 PyTorch 線性分類器，特徵包含完整文字、詞、關鍵字與 2–4 字元 n-gram。
- 訓練時另以訓練資料建立稀疏 embedding 索引，與模型一起存入模型檔。
- 預測時同時以 embedding 找最相似的 5 筆訓練樣本。embedding 結果與模型一致時，取兩者較高的信心分數；不一致、模型信心低於 `0.65`，且相似樣本明顯偏向單一類別時，改用 embedding 結果。embedding 會忽略金額與相對日期詞。
- 最終信心低於 `0.65` 時，回應的 `needsReview` 為 `true`，前端要求使用者確認。

## 3. API

| 端點 | 用途 |
| --- | --- |
| `GET /` | 健康檢查，回傳模型的類別清單。 |
| `POST /parse` | 以金額為邊界拆成多筆帳目並逐筆分類。Worker 只呼叫此端點。 |
| `POST /predict` | 分類單句，回傳類別、信心分數與各類別分數。 |
| `POST /feedback` | 將修正寫入容器內的 `feedback_data.csv` 與 `user_preferences.csv`，僅供本機測試。正式環境的回饋由 Worker 寫入[回饋表](04-database.md#4-ai_quick_add_feedback)。 |

請求格式為 `{ "text": "...", "user_id": "..." }`，`user_id` 可省略。`/parse` 回應範例：

```json
{
  "text": "早餐吃100 搭高鐵1200",
  "items": [
    {
      "sourceText": "早餐吃100",
      "itemText": "早餐吃",
      "amount": 100,
      "modelType": "EXPENSE",
      "modelCategory": "飲食",
      "modelLabel": "expense::飲食",
      "confidence": 0.99,
      "needsReview": false,
      "source": "model"
    }
  ],
  "unparsedItems": []
}
```

- 沒有金額的文字片段列入 `unparsedItems`，Worker 不會自動帶入。
- `source` 為 `model`、`model_embedding`、`embedding` 或 `user_preference`，表示結果來自模型、模型加 embedding、embedding 或本機偏好規則。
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
python -m unittest test_train.py
python train.py
python evaluate.py
```

- `train.py` 讀取 `training_data.csv`，輸出 `transaction_classifier.pth`。
- `evaluate.py` 讀取 `evaluation_data.csv`（欄位 `text,expected_type,expected_category`），輸出整體正確率、各類別命中率、錯誤案例與低信心案例。
- 部署條件為 `errors=0` 且 `low_confidence=0`，且模型檔必須由最新的 `training_data.csv` 訓練產生。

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
