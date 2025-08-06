import os
import io
import pytest
import requests
from requests import Response
from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from src.storage_service import app
from utils.file_io import FileIO
from requests.exceptions import HTTPError, RequestException

class CloudTierEndpoints:
    def __init__(self,client):
        self.client = client
        self.file_obj = FileIO()

    # This is for uplaod file. This works on the post request.
    def upload_file(self,file_name,dir_name=None, file_size=None, force=True, inMemFlag=False) -> Response:

        url_endpoint = "/files"
        maxFileSizeSupport = 10 * 1024 * 1024 * 1024
        large_file_size = 2 * 1024 * 1024 * 1024
        """
        - File name is noting but the complete path of the file
        - if file not present it will use file_io module to create the file.
        - Once the file has creteated successfully then it will upload the file.
        - force=true option is bein used to overwrite the file.
        - If force-true option is not passing in the file create time, then it will read from the cache.
        """
        #check the flag, if the flag is true then it will create the fiel in memory
        fileSizeTocreate = self.file_obj.convert_to_bytes(file_size)

        if inMemFlag and fileSizeTocreate > large_file_size:

            # Importing here becuase do not want to load it to memory.
            # It the conditions matched then will load it to memory
            from utils.file_io import LargeFile 
            self.large_file_obj = LargeFile
            print(f"creating {file_name} file in memory")
            largeFileName = LargeFile(fileSizeTocreate)
            largeFileName.name = file_name
            
            # Create the payload
            files = {"file": (file_name,largeFileName, "application/octet-stream")}
            try:
                response = self.client.post(url_endpoint,files=files)
            except requests.exceptions.HTTPError as largeFileErr:
                pytest.fail(f"LargeFile upload gets failed: {largeFileErr}")

            return response
        
        elif fileSizeTocreate > maxFileSizeSupport:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, 
                                detail="File Size Exceeds maximum limit of 10G")

        # creating files in disk
        # if directory name is not given then create the default dir
        if not dir_name:
            dir_name = "file_dir"
        
        file_path = self.file_obj.file_create(file_name, dir_name, file_size)

        if force or not os.path.isfile(file_path):
            file_path = self.file_obj.file_create(file_name, dir_name, file_size)

        # Open and upload the files
        with open(file_path,"rb") as fh:
            file = {"file": (file_name,fh, "application/octet-stream")}
            try:
                response = self.client.post(url_endpoint,files=file)
            except requests.exceptions.HTTPError as err:
                pytest.fail("Upload file request gets failed: {}".format(err))
        return response
        
    def download_file(self,file_id) -> Response:
        """
        - This function perform the down load file operation.
        - donwload_file function takes file_id as an argument to download the file.
        """
        url = f"/files/{file_id}"
        try:
            get_reponse = self.client.get(url)
        except HTTPError as err:
            pytest.fail("Gt request error occired: {}".format(err))
        except Exception as err1:
            pytest.fail("Get request error is: {}".format(err1))
        else:
            assert get_reponse.status_code == 200, "Get request failed"
        return get_reponse
    
    def get_file_metadata(self,file_id) -> Response:
        """
        - This function returns the metadata about the file
        """
        url = f"/files/{file_id}/metadata"
        try:
            metadata_response = self.client.get(url=url)
        except HTTPError as err:
            pytest.fail("Gt request error occired: {}".format(err))
        except Exception as err1:
            pytest.fail("Get request error is: {}".format(err1))
        return metadata_response
    
    def run_tiering(self) -> Response:
        """
        - This function will trigger the tiering 
        - Once tiering run strts then file moves to different differnet tiers
        - We can trigger the tier using post request
        """
        url = "/admin/tiering/run"
        try:
            tier_response = self.client.post(url=url)
        except HTTPError as err:
            pytest.fail("Gt request error occired: {}".format(err))
        except Exception as err1:
            pytest.fail("Get request error is: {}".format(err1))
        else:
            assert tier_response.status_code == 200, "Get request failed"
            print("metadata response is: {}".format(tier_response.json()))
        return tier_response
    
    def delete_file(self,file_id) -> Response:
        """
        - This function perform the down load file operation.
        - donwload_file function takes file_id as an argument to download the file.
        """
        url = f"/files/{file_id}"
        try:
            delete_reponse = self.client.delete(url)
        except HTTPError as err:
            pytest.fail("Delete file failed: {}".format(err))
        except Exception as err1:
            pytest.fail("Delete file error is: {}".format(err1))
        return delete_reponse
    
    def get_admin_stats(self) -> Response:
        """
        - It gives the information about metadata stats.
        - Success status code 200
        """
        url = "/admin/stats"
        try:
            adminStat_response = self.client.get(url)
        except HTTPError as err:
            pytest.fail("stas failed: {}".format(err))
        except Exception as err1:
            pytest.fail("admin stats error is: {}".format(err1))
        return adminStat_response
    
    def update_last_accessed_time(self, file_id,days_ago) -> Response:
        """
        - It updates the last access time of the file for testing purpose
        - Uisng update last access we can trigger the tiering
        - Once tiering completes then we can verify the file status, tiering is happening or not.
        - days_ago: it updates time stamp of the file and we have to pass in json
        """
        url = f"/admin/files/{file_id}/update-last-accessed"
        data_payload = {"days_ago": days_ago}

        try:
            update_response = self.client.post(url, json=data_payload)
        except HTTPError as err:
            pytest.fail("update last accessed error is: {}".format(err))
        except Exception as err1:
            pytest.fail("last update accessed failed due to: {}".format(err1))
        else:
            assert update_response.status_code == 200, "Update last accessed failed"
        return update_response