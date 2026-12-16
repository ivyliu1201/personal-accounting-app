from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.security import HTTPBearer
from pydantic import BaseModel, StringConstraints, ValidationError

from auth import is_authorized
from parsing import parse_transaction_segments


class TransactionRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


REQUEST_SCHEMA = {
    "requestBody": {
        "required": True,
        "content": {"application/json": {"schema": TransactionRequest.model_json_schema()}},
    }
}


def create_app(predictor, service_token):
    app = FastAPI(title="Expense Category AI API")

    class ServiceBearer(HTTPBearer):
        async def __call__(self, request: Request):
            if not is_authorized(request.headers.get("Authorization"), service_token):
                raise HTTPException(
                    status_code=401,
                    detail="Unauthorized",
                    headers={"WWW-Authenticate": "Bearer"},
                )

    # FastAPI 會先讀取宣告為 Body 的參數，故在驗證依賴通過後才讀取 JSON。
    async def read_request(request: Request, _=Depends(ServiceBearer())):
        media_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
        if media_type != "application/json" and not (
            media_type.startswith("application/") and media_type.endswith("+json")
        ):
            raise HTTPException(status_code=422, detail="Expected JSON")
        try:
            return TransactionRequest.model_validate_json(await request.body())
        except ValidationError as exc:
            errors = exc.errors(include_url=False, include_input=False)
            for error in errors:
                error["loc"] = ("body", *error["loc"])
            raise RequestValidationError(errors) from exc

    @app.get("/")
    def home():
        return {
            "message": "Expense Category AI API is running",
            "categories": predictor.label_names,
        }

    @app.post("/predict", openapi_extra=REQUEST_SCHEMA)
    def predict(req: TransactionRequest = Depends(read_request)):
        return predictor.predict(req.text)

    @app.post("/parse", openapi_extra=REQUEST_SCHEMA)
    def parse(req: TransactionRequest = Depends(read_request)):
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
