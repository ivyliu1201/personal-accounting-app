# AI 分類服務

## 1. 職責

分類服務位於 `classifier/`，是以 FastAPI 提供的 Python 服務。它將自然語句拆成多筆帳目，並為每筆給出收支類型、類別與信心分數。服務不存取資料庫，也不處理使用者自訂類別；類別對應、權限與寫入由 Worker 負責，Worker 端的介面見[AI 分類服務介面](02-architecture.md#ai-分類服務介面)。

| 檔案 | 職責 |
| --- | --- |
| [main.py](../classifier/main.py) | 載入模型檔、提供 API、拆句與解析金額、套用使用者偏好。 |
| [predictor.py](../classifier/predictor.py) | 從 checkpoint 建立線性分類器，執行單句預測與 embedding 覆寫規則。 |
| [train.py](../classifier/train.py) | 讀取訓練資料、建立特徵、訓練模型並輸出模型檔。 |
| [evaluate.py](../classifier/evaluate.py) | 以評估資料計算正確率、錯誤與低信心案例。 |
| [benchmark.py](../classifier/benchmark.py) | 重新訓練候選模型，執行獨立評估與分層交叉驗證。 |
| [requirements-dev.txt](../classifier/requirements-dev.txt) | 載入正式依賴，另固定模型比較與測試使用的 scikit-learn 1.6.1。 |
| [test_train.py](../classifier/test_train.py) | 訓練、預測與 API 的單元測試。 |
| [test_data.py](../classifier/test_data.py) | 檢查評估集與訓練集的文字重疊及標籤涵蓋範圍。 |
| [test_benchmark.py](../classifier/test_benchmark.py) | 驗證指標、資料隔離、重疊拒絕、可重現性與輸出。 |
| `training_data.csv` | 訓練資料。 |
| `evaluation_data.csv` | 評估資料。 |
| `transaction_classifier.pth` | 訓練後的模型檔，部署時一併打包。 |

## 2. 模型

`main.py` 啟動時載入模型檔，建立一個 `predictor.py` 的 `TransactionPredictor`。預測器執行下列分類規則，API 再依使用者與正規化文字套用本機偏好。

- 主要分類器為 PyTorch 線性分類器，特徵包含完整文字、詞、關鍵字與 2–4 字元 n-gram。
- 訓練時另以訓練資料建立稀疏 embedding 索引，與模型一起存入模型檔。
- embedding 忽略金額與相對日期詞，按標籤加總最相似的 5 筆訓練樣本的相似度。最高分至少為 `0.55`，且領先次高分至少 `0.08` 時才採用，信心分數上限為 `1`。
- 兩者標籤相同時，取較高的信心分數。標籤不同且線性模型信心低於 `0.65` 時，由 embedding 覆寫，並將 `needs_review` 設為 `false`。其餘情形沿用線性模型結果。
- 線性模型與同標籤合併結果依 `0.65` 門檻判斷是否需要確認。命中本機偏好時，API 將信心設為 `1` 且免確認。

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
pip install -r requirements-dev.txt
python -m unittest
python train.py
python evaluate.py
```

- `train.py` 讀取 `training_data.csv`，輸出 `transaction_classifier.pth`。
- `evaluation_data.csv` 的欄位為 `text,expected_type,expected_category`。`test_data.py` 以 `train.normalize_text` 去除首尾空白並合併連續空白，檢查兩份資料沒有相同文字，且評估集涵蓋訓練集所有標籤，每個標籤至少 5 筆。
- `evaluate.py` 以現有模型檔預測評估集，輸出整體正確率、各類別命中率、錯誤案例與依 `needs_review` 判定的低信心案例。
- 部署條件為 `errors=0` 且 `low_confidence=0`，且模型檔必須由最新的 `training_data.csv` 訓練產生。

### 模型比較

在 `classifier/` 執行下列指令。預設只印出 Markdown 表格，指定 `--output` 時另寫入 JSON。比較程式在記憶體中重新訓練，不讀寫正式模型檔，也不套用使用者偏好。

```powershell
python benchmark.py
python benchmark.py --folds 5 --seed 42 --epochs 300 --output benchmark.json
```

| 候選模型 | 預測方式 |
| --- | --- |
| `pytorch_ensemble` | 使用 `TransactionPredictor.predict`，套用與正式服務相同的線性分類與 embedding 規則。 |
| `pytorch_linear` | 與前者共用當次訓練的 checkpoint，使用 `predict_model_only` 取得線性模型結果。 |
| `sklearn_logreg` | 以 1–4 字元 n-gram、次線性詞頻的 TF-IDF 搭配邏輯迴歸，取最高類別機率為信心分數。 |

- **獨立評估集**使用 1,049 筆訓練資料建立模型，再以 149 筆獨立資料評估 25 個組合標籤。若兩份資料經正規化後有相同文字，程式列出重疊文字並以非零狀態結束，不計算指標。
- **分層交叉驗證**依 `type::category` 將訓練資料打散並分成 5 折，輪流保留一折驗證，其餘各折重新訓練。表中列出各折的平均值 ± 母體標準差。訓練資料有 5 組相同文字對應不同標籤，按列分折時可能分到不同折。
- 每次訓練只用當次的訓練列建立詞彙、關鍵字與 embedding 索引。邏輯迴歸以內層分層三折交叉驗證比較 `C` 為 1、10、100 的 macro F1，每次內層訓練均重新建立 TF-IDF 詞彙，再用選出的參數重訓。

| 指標 | 計算方式 |
| --- | --- |
| `accuracy` | 預測的組合標籤正確的筆數占全部樣本的比例。 |
| `macro_f1` | 各組合標籤 F1 分數的算術平均值，每個標籤權重相同。 |
| `review_rate` | 需要使用者確認的筆數占全部樣本的比例。PyTorch 候選依預測結果的 `needs_review`（含 embedding 覆寫後免確認的情形），邏輯迴歸依信心是否低於 `0.65`。 |
| `confident_error_rate` | 免確認但分類錯誤的筆數占全部樣本的比例。這類錯誤會直接寫入，使用者不會被提醒。 |
| `fit_seconds` | 訓練耗時（秒）。兩個 PyTorch 候選列出同一次訓練的耗時，邏輯迴歸包含內層選參與重訓。 |
| `predict_ms_per_item` | 逐筆預測的平均耗時（毫秒）。 |

以下結果使用預設參數（隨機種子 42、300 個訓練週期、外層 5 折）。耗時依執行環境而異。

| 獨立評估集 | accuracy | macro_f1 | review_rate | confident_error_rate | fit_seconds | predict_ms_per_item |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pytorch_ensemble | 0.8188 | 0.8266 | 0.1745 | 0.0470 | 7.3737 | 4.5287 |
| pytorch_linear | 0.7987 | 0.8223 | 0.3490 | 0.0067 | 7.3737 | 1.5928 |
| sklearn_logreg | 0.8792 | 0.8756 | 0.2953 | 0.0067 | 6.2630 | 1.6269 |

| 5 折交叉驗證 | accuracy | macro_f1 | review_rate | confident_error_rate | fit_seconds | predict_ms_per_item |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pytorch_ensemble | 0.6492 ± 0.0368 | 0.6637 ± 0.0415 | 0.2173 ± 0.0287 | 0.1868 ± 0.0249 | 4.1934 ± 0.3574 | 3.3059 ± 0.1452 |
| pytorch_linear | 0.4919 ± 0.0181 | 0.5203 ± 0.0283 | 0.7712 ± 0.0192 | 0.0324 ± 0.0158 | 4.1934 ± 0.3574 | 1.4324 ± 0.2173 |
| sklearn_logreg | 0.7312 ± 0.0228 | 0.7326 ± 0.0250 | 0.4193 ± 0.1140 | 0.0658 ± 0.0281 | 4.7919 ± 0.4530 | 1.2282 ± 0.1695 |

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
