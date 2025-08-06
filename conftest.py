import pytest
import requests
from utils.file_io import  FileIO
from fastapi.testclient import TestClient
from src.storage_service import app
from cloud_tier_module.tier_endpoints import CloudTierEndpoints
from requests.exceptions import HTTPError, RequestException

@pytest.fixture(scope="session")
def client():
    return TestClient(app)

@pytest.fixture
def cloudtier_api(client):
    return CloudTierEndpoints(client)
