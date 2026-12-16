import os

from api import create_app
from auth import load_service_token
from model import DEFAULT_MODEL_PATH
from predictor import load_predictor


app = create_app(load_predictor(DEFAULT_MODEL_PATH), load_service_token(os.environ))
