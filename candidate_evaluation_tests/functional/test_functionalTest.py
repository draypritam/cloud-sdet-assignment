import pytest
import io
from datetime import datetime
from src.storage_service import app
from fastapi.testclient import TestClient
from src.schema import CloudTierSchema
from jsonschema import validate,ValidationError

@pytest.fixture
def file_create(cloudtier_api):
    """
    - This function is mainly created for to upload a file for specific testig.
    - Where we need the file id to get the meta data details.
    - In that case uisng the this method.
    """
    response = cloudtier_api.upload_file("file.txt","file_dir","10M")
    assert response.status_code == 201, "File Uploads Filed"
    file_id = response.json()["file_id"]
    return file_id

def test_fileUpload(cloudtier_api):
    """
    - TC01: Upload a file
    - Endpoint used: "/files"
    - Validations:
        - Test case: Upload the file(file size: 10M)
        - Verify the file has successfully uploaded.
        - Verify the status code (201)
        - Verify the json schema, to make sure expected response is correct.
        - Verify the file will be be in the hot tier
    """
    file_response = cloudtier_api.upload_file("b.txt","file_dir","10M")
    print("file upload response is: {}".format(file_response.json()))
    assert file_response.status_code == 201, "File Upload gets Failed"

    # Get the json from response
    json_schema = file_response.json()

    # validate json schema
    try:
        validate(instance=json_schema, schema=CloudTierSchema.file_upload_schema)
    except ValidationError as schema_err:
        pytest.fail("Schema validation failed: {}".format(schema_err))
    
    # Verify the file will be in hot tier
    assert file_response.json()["tier"] == "HOT", "Cretaed file is not in hot tier"

def test_fileDownload(cloudtier_api,file_create):
    """
    - TC02: Download the file
    - Endpoint Used: f"/files/{file_id}"
    - Validations:
        - Create/Upload the file and verify the status code(201).
        - Fetch the file_id from the file_create response.
        - perform the file downlaod operstion.
    """
    # Get the file id
    file_id = file_create
    print('file id is: {}'.format(file_id))

    # Download the file
    download_response = cloudtier_api.download_file(file_id)
    assert download_response.status_code == 200, "File download operation got failed"

def test_validateFileMetadata(cloudtier_api, file_create):
    """
    - TC03: Validate the file metadata
    - Endpoint use: "/files/{file_id}/metadata"
    - validations:
        - Create/Upload file and verify teh status code.
        - Ftech the file id from file_crreate response
        - Verify the metadata by validating the schema
    """
    # Get the file id
    file_id = file_create
    print("FILE IDDDDDDDDDDDDDDDDDDDDDDD is: {}".format(file_id))

    metadata_response = cloudtier_api.get_file_metadata(file_id)
    print("metadata details of the file is: {}".format(metadata_response.json()))
    assert metadata_response.status_code == 200, "Unable to fetch the metadata response"

    # Get the json
    json_schema = metadata_response.json()

    # validate the json schem
    try:
        validate(instance=json_schema, schema=CloudTierSchema.file_metadata_schema)
    except ValidationError as schema_err:
        pytest.fail("Schema validation failed: {}".format(schema_err))

def test_triggerTiering(cloudtier_api):
    """
    - TC04: Trigegr the tier
    - Endpoint used: "/admin/tiering/run"
    - validatation: 
        - Trugger the tier
        - Verify the run has successfull
        - Verify status is success and files_moved = 0
          Because we have nnot modified any changes to metadata.
    """
    tier_response = cloudtier_api.run_tiering()
    print("tiering response is: {}".format(tier_response.json()))
    assert tier_response.status_code == 200, "Tiering gets failed"
    assert tier_response.json()["status"] == "success", "trigger status failed"
    assert tier_response.json()["files_moved"] == 0, "Invalid Operation: Files Moved to different tier"

def test_deleteFile(cloudtier_api, file_create):
    """
    - TC05: Delete the file
    - Endpoint used: f"/files/{file_id}"
    - Verification:
        - Cretae the file
        - Delete the file
        - Verify the status code 404 (File not found error)
        - Verify in teh json response File not Found
    """
    # get the file_id
    file_id = file_create

    delete_response = cloudtier_api.delete_file(file_id)
    print("file download response is: {}".format(delete_response))
    assert delete_response.status_code == 204, "Delete file operation got failed"

    # get the file metadata details, expected result is 404 (File not found)error
    metadata_response = cloudtier_api.get_file_metadata(file_id)
    print("metadata details of the file is: {}".format(metadata_response.json()))
    assert metadata_response.status_code == 404, "File has not been deleted properly"
    assert metadata_response.json()["detail"] == "File not found", "File has not been deleted"

def test_admin_stats(cloudtier_api):
    """
    - TC06: Validate Metadata Stats
    - Endpoint used: "/admin/stats"
    - validation: 
        - Validate through Json Schema
        - Note: We can validate the data later after uploading files to it.
    """
    stat_response = cloudtier_api.get_admin_stats()
    print("admin stats is: {}".format(stat_response.json()))
    assert stat_response.status_code == 200, "admin stat operation gets failed"

    # Get the json from response
    json_schema = stat_response.json()

    # validate the json schem
    try:
        validate(instance=json_schema, schema=CloudTierSchema.admin_stat_schema)
    except ValidationError as schema_err:
        pytest.fail("Admin stat schema validation failed: {}".format(schema_err))

def test_updateFileLastAccessTime(cloudtier_api):
    """
    - TC07: Update the file last accesstime
    - Endpoint used: f"/admin/files/{file_id}/update-last-accessed"
    - Have to send data via payload
        -  data_payload: {"days_ago": days_ago}
    - validation: 
        - upload one file and get the last accessed time.
        - modify the update_last_access_time
        - pass the value in days
        - capture the last access time.
        - Take the diff between two access time
        - Verify the diff(day) have to match the value passed in payload.
    """
    
    file_response = cloudtier_api.upload_file("test.txt", "file_dir", "10M")
    assert file_response.status_code == 201
    print("+" * 50)
    print("current date and time is: {}".format(file_response.json()['last_accessed']))
    current_time = file_response.json()['last_accessed']
    print("+" * 50)

    # fetch the file id and last access time
    file_id = file_response.json()["file_id"]

    # data_paylod = {"days_ago": 31}
    daysToUpdate = 30
    update_response = cloudtier_api.update_last_accessed_time(file_id=file_id, days_ago=daysToUpdate)
    print("access update response is; {}".format(update_response.json()))
    last_accessed_time = update_response.json()['last_accessed']

    # trigger the tiering
    tier_response = cloudtier_api.run_tiering()
    print("Tiering status is: {}".format(tier_response.json()["files_moved"]))

    days_diff = datetime.fromisoformat(current_time) - datetime.fromisoformat(last_accessed_time)
    print('days diff is; {}'.format(days_diff.days))

    assert daysToUpdate == days_diff, "Diff is not giving the actual output"

def test_validateTiering(cloudtier_api):
    """
    TC08: Validate Tiering
    Validation: 
        - Upload file and validate status code(201)
        - Capture the last access time and tier status
        - Change the last access time and verify last access time has been changed.
        - Triger the tier
        - Capture the tier status.
    """
    # upload the file and get the file id
    file_response = cloudtier_api.upload_file("test.txt", "file_dir", "10M")
    assert file_response.status_code == 201, "File creation and upload has failed"

    # Get the admin stats before updating the last access time
    admin_stat_response = cloudtier_api.get_admin_stats()
    tiers_warm_before_update = admin_stat_response.json().get("tiers").get("WARM")

    # Capture the file id and last access time of file
    file_id = file_response.json().get("file_id")
    last_access_time = file_response.json().get("last_accessed")
    tier_status = file_response.json().get("tier")

    # Change the last accessed time
    daysToUpdate = 31
    update_response = cloudtier_api.update_last_accessed_time(file_id=file_id, days_ago=daysToUpdate)
    last_access_time1 = update_response.json().get("last_accessed")

    # verify the last access time has changed
    assert last_access_time != last_access_time1, "After modification last access time has not changed"

    # trigger the tier, verify the tiering has successfully ran and file has moved to warm tier.
    tier_response = cloudtier_api.run_tiering()
    tier_status_after_tier = tier_response.json().get("status")
    files_moved = tier_response.json().get("files_moved")
    assert tier_status_after_tier == "success", "Tiering has failed"
    assert files_moved == 1, "After tier files has not moved to warm tier"
    
    # admin stats after modified the last accessed time
    admin_stat_response1 = cloudtier_api.get_admin_stats()
    tiers_warm_after_update = admin_stat_response1.json().get("tiers").get("WARM")
    assert tiers_warm_before_update != tiers_warm_after_update, "WARM tier has not updated due to failed tie run"

def test_validateLess1MBFilesize(cloudtier_api):
    """
    TC09: Validte less than 1 MB file size
    Validation:
        - Upload a file size of less than 1Mb.
        - Verify the file has not uploaded to the hot tier.
        - Veriy the message: 'File size must be at least 1MB'
    """

    # Upload the file, validate the status code and error message
    file_response = cloudtier_api.upload_file("file_1M", "file_dir", "1023K")

    assert file_response.status_code == 400, "File is uploaded to hot tier even size is less than 1MB"
    assert file_response.json().get("detail") == "File size must be at least 1MB", "Error message is not matching"

def test_validate10GFile(cloudtier_api):
    """
    TC10: Validate file size more than 10G
    Validattion:
        - upload a large file(more than 10G)
        - Expected result:
            - It wil fail with giving 400 bad request.
            - Error message: 'File size exceeds maximum limit of 10GB'
    
   """
    # Uplaod large file, validate the status code and error message
    file_response = cloudtier_api.upload_file(file_name="file_10.1G", file_size="10.1G")
    print(f"File uplaod response is: {file_response.json()}")

    assert file_response.status_code == 400, "File is uploaded to storgae services even the file size is greater than 10G"
    assert file_response.json().get("detail") == "File size exceeds maximum limit of 10GB", \
                                                 "Error: File size exceeds maximum limit of 10GB"
    
def test_inMemoryFileCreate(cloudtier_api):
    """
    TC11: Validate File created in 
    Validattion:
        - upload a large file(more than 10G)
        - Expected result:
            - It wil fail with giving 400 bad request.
            - Error message: 'File size exceeds maximum limit of 10GB'
    """
    # Uplaod large file, validate the status code and error message
    file_response = cloudtier_api.upload_file(file_name="file_10.1G", file_size="10.1", inMemFlag=True)
    print(f"File uplaod response is: {file_response.json()}")

    assert file_response.status_code == 400, "Unable to uplaod the file into storage service server"

def test_specialFiles(cloudtier_api):
    """
    - TC12: Validta ethe file move from HOT to WARM to COLD
    - Validation: 
        - Cretae a 10M file and uplaod the the file to storage service.
        - Verifyteh file is in HIT tier.
        - Change the last access time of teh file.
        - Move the file to HOT to WARM and verify the file is in WARM tier.
        - Again change the access time to more than 90 days and trigger the trier.
        - Verify the file is in Cold Tier
    """
    file_response = cloudtier_api.upload_file(file_name="File_10M", file_size="10M")
    assert file_response.status_code == 201, "TC12: Fiel upload gets failed"

    file_id = file_response.json().get("file_id")
    # Change the last access time
    daysToUpdate = 30
    update_response = cloudtier_api.update_last_accessed_time(file_id=file_id, days_ago=daysToUpdate)
    assert update_response.status_code == 200, "TC12: Last access time modification of file gets failed"

    # Trigger the tier run and get the file metadata
    tier_response = cloudtier_api.run_tiering()
    res = cloudtier_api.get_file_metadata(file_id=file_id)
    assert res.json().get("tier") == "WARM", "TC12: File is not in WARM tier"

    # trigger the tier, verify the tiering has successfully ran and file has moved to warm tier.
    tier_response = cloudtier_api.run_tiering()
    print("tier response is: {}".format(tier_response.json()))

    # Change the access time to move the data to cold
    daysToUpdate = 90
    update_response = cloudtier_api.update_last_accessed_time(file_id=file_id, days_ago=daysToUpdate)

    # trigger the tier, verify the tiering has successfully ran and file has moved to warm tier.
    tier_response = cloudtier_api.run_tiering()
    print("tier response is: {}".format(tier_response.json()))

    # check the file metadata and verify it is in cold tier
    res = cloudtier_api.get_file_metadata(file_id=file_id)
    print("File metadata is: {}".format(res.json()))
    assert res.json().get("tier") == "COLD", "TC12: Fiel has not moved to cold tier"

