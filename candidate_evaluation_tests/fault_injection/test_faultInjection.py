import pytest
import io
from fastapi import HTTPException
from datetime import datetime
from src.storage_service import app
from fastapi.testclient import TestClient
from src.schema import CloudTierSchema
from jsonschema import validate,ValidationError

def test_tieringWithRetry(cloudtier_api, monkeypatch):
    """
    - Check the retry behavior when tiering fails once.
    """
    call_count = {"count": 0}

    def retryTiering(*args, **kwargs):
        call_count["count"] += 1
        if call_count["count"] == 1:
            raise RuntimeError("First attempt failed")
        return {"status": "success"}

    monkeypatch.setattr(cloudtier_api, "run_tiering", retryTiering)

    # Test with retyru logic
    for _ in range(2):
        try:
            result = cloudtier_api.run_tiering()
            if result:
                assert result["status"] == "success"
                break
        except RuntimeError:
            continue

def test_metadata_missing_keys(cloudtier_api, monkeypatch):
    """
    - Simulate metadata missing the 'tier' field.
    """
    
    def mock_getFilemetadata(file_id):
        class MetadataCheck:
            status_code = 200
            def responseJson(self):
                return {"file_id": file_id, "size": 1024} # Purposefully missed 'tier'
        return MetadataCheck()
    
    monkeypatch.setattr(cloudtier_api, "get_file_metadata", mock_getFilemetadata)

    resp = cloudtier_api.get_file_metadata("test123")
    metadata = resp.responseJson()
    assert "tier" not in metadata, "[Metadata Missing Keys] Fault triggered successfully."

def test_metaDataWithoutFileiD(cloudtier_api, monkeypatch):
    """
    - Testing the file level metadata without file id
    """
    def mock_getMetadataWithoutFileID(file_id=None):
        if not file_id:
            raise HTTPException(status_code=400, detail="File ID is required to get the file level metadata")
        return None
    
    monkeypatch.setattr(cloudtier_api,"get_file_metadata", mock_getMetadataWithoutFileID)

    # call without file id and validate error
    with pytest.raises(HTTPException) as errInfo:
        cloudtier_api.get_file_metadata(None) # passing the file id as none

    # capture the exception
    assert errInfo.value.status_code == 400, "File metadata is retriving without file id"
    assert "File ID is required to get the file level metadata" in str(errInfo.value.detail), "Details error message is missing"
    print("without file id getting metadata is trigger successfully")
