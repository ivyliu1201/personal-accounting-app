from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, StringConstraints

from auth import token_matches
from parsing import parse_transaction_segments


class TransactionRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


# auto_error=False：缺少標頭或 scheme 不是 Bearer 時回傳 None，統一由下方回 401。
bearer_scheme = HTTPBearer(auto_error=False)


def create_app(predictor, service_token):
    app = FastAPI(title="Expense Category AI API")

    def require_service_token(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    ):
        if credentials is None or not token_matches(credentials.credentials, service_token):
            raise HTTPException(
                status_code=401,
                detail="Unauthorized",
                headers={"WWW-Authenticate": "Bearer"},
            )

    # 路由層依賴會在驗證 body 欄位之前執行，未授權的請求一律得到 401。
    protected = [Depends(require_service_token)]

    @app.get("/")
    def home():
        return {
            "message": "Expense Category AI API is running",
            "categories": predictor.label_names,
        }

    @app.post("/predict", dependencies=protected)
    def predict(req: TransactionRequest):
        return predictor.predict(req.text)

    @app.post("/parse", dependencies=protected)
    def parse(req: TransactionRequest):
        parsed_items, unparsed_items = parse_transaction_segments(req.text)
        classified_items = []
        for item in parsed_items:
            prediction = predictor.predict(item["text"])
            classified_items.append({
                **prediction,
                "sourceText": item["sourceText"],
                "itemText": item["text"],
                "amount": item["amount"],
                "modelType": prediction["type"].upper(),
                "modelCategory": prediction["category"],
                "modelLabel": prediction["label"],
                "needsReview": prediction["needs_review"],
            })

        return {
            "text": req.text,
            "items": classified_items,
            "unparsedItems": unparsed_items,
        }

    return app
