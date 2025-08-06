"""
- Below are the deatils we are going to cover in the scalability testing.
    > Bulk File Uploads
    > Bulk Metadata Fetch
    > Bulk Upload/Download
    > Bulk move files from different Tiers
    > Upload Large File
    > Bulk Delete
    > Create-Fetch-Move-Delete
    > How tiering happens in scale:
        - bulk tiering(using expiring time)
        - Across all the tiers(hot-warm-cold)
        - Total Num of files file system can take(Maximum Number of files)
    > Think about scalability during tiering and without tiering
    > What is the limit
    > QOS policiy:
        - Which IOs will be in the highest priority?
        - Active user IOS(Client) have to give the heighest priority(Upload) or tiering IO?
    > SLA: 
        - How the large file upload handles, if upload fails then how it is handled?
    > How the file system handels in the IO path(Write and Delete)
"""
import pytest
import io
import csv
import os
import psutil
import statistics
import time
from src.storage_service import app
from fastapi.testclient import TestClient
from concurrent.futures import ThreadPoolExecutor,as_completed

# @pytest.mark.parametrize("file_size",[str(i)+"M" for i in range(1,11)])
# def test_uploadFile(cloudtier_api,file_size):
#     """
#     - Here we will capture the time taken to uplaod the 1M file.
#     - This is only for upload test.
#     """
#     start_time = time.time()
#     # Create the file name according to the size, like file_1M
#     file_name = f"file_{file_size}"

#     # Upload the file
#     file_response = cloudtier_api.upload_file(file_name,file_size=file_size)
#     assert file_response.status_code == 201, print("file uplaod failed for {}".format(file_name))
#     print("file response json is: {}".format(file_response.json()))
#     end_time = time.time()
#     total_time = end_time - start_time

#     # Print the total time taken to complete the upload of 1M files.
#     print("{} file has taken {} time to complete the test".format(file_name,total_time))

# Create the csv file to store the result
csv_file = os.path.join("results.csv")
if not os.path.exists(csv_file):
    with open(csv_file,"w",newline="") as fh:
        fh_writer = csv.writer(fh)
        fh_writer.writerow(["Num Files", "File Size", "Threads", "Total Time(In Sec)",
                            "Avg Upload Time", "Avg Metadata Time(In sec)","Avg Total Time/File(In Sec)",
                            "Throughput (Files/Sec)"])

def upload_file_time_stamp(cloudtier_api, file_name,file_size):
    """
    - This is a dummy function which will create a file and upload the file.
    - This is only going to be use for a helper function.
    """
    fileUploadStart = time.time()
    file_upload_response = cloudtier_api.upload_file(file_name, file_size=file_size)
    fileUploadEnd = time.time()
    assert file_upload_response.status_code == 201, f"{file_name} upload failed"
    fileUploadTime = fileUploadEnd - fileUploadStart

    # File id is:
    fileID = file_upload_response.json().get("file_id")
    """
    - Here we will fetcch the file level matadata
    """

    fetchMetadataStart = time.time()
    metadata_res = cloudtier_api.get_file_metadata(fileID)
    fetchMetadataEnd = time.time()
    fetchMetadataTimeTaken = fetchMetadataEnd - fetchMetadataStart
    print("Total time taken to get the {}file metadata: {}".format(file_upload_response.json().get("filename"),fetchMetadataTimeTaken))
    return fileUploadTime,fetchMetadataTimeTaken, file_upload_response

# Perform the operation with different file sizes, different threads
@pytest.mark.parametrize("num_of_files,file_size,num_of_thread",[(10,"1M",5),(10,"5M",10),(15,"10M",15)])
def test_uploadFilesInParallel(cloudtier_api,num_of_files,file_size,num_of_thread):
    """
    - In this function majorly we are performing the scalable tesing.
    - We are testing with different data sets.
    - Dataset will be file_nums, file_size and total num of threads is being used.
    - Here the test is running on two operations, one is file upload and anoter is fetch file level metadata.
    """
    file_sizes = [file_size for i in range(1,num_of_files)]

    # create a dictionary where we can store the file name and file id for further operations
    file_dict = {}
    fileUploadTime = []
    fileMetadataFetchTime = []
    
    # Capture the starting time
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=num_of_thread) as executor:
        thread_pool = []
        for id,size in enumerate(file_sizes,start=1):
            file_name = f"file_{id}_{file_size}"
            thread_file = executor.submit(upload_file_time_stamp,cloudtier_api, file_name,size)
            # print("Thread file is: {}".format(thread_file))
            thread_pool.append(thread_file)
 
        for thread in as_completed(thread_pool):
            file_upload_time,metadataFetchTime,fileResponse = thread.result()
            file_name = fileResponse.json().get('filename')
            file_id = fileResponse.json().get('file_id')
            file_dict[file_name] = file_id
            fileUploadTime.append(file_upload_time)
            fileMetadataFetchTime.append(metadataFetchTime)
            print("{} total time taken to upload  the {} file".format(file_upload_time,file_name))

    end_time= time.time()
    totalTimetaken = end_time - start_time

    # Fetch the details and write the result to the csv file.
    avgUploadTime = statistics.mean(fileUploadTime)
    avgMetadataTime = statistics.mean(fileMetadataFetchTime)
    avgTimeTakenPerFile = statistics.mean([x+y for x,y in zip(fileUploadTime,fileMetadataFetchTime)])
    throughPut = num_of_files / totalTimetaken
    print("*" * 208)
    print(f"Totale time taken to complete the test is: {totalTimetaken}")
    print("File dict is: {}".format(file_dict))
    print("*" * 208)

    # Write the dtaat to file
    with open(csv_file,"a",newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([num_of_files,file_size,num_of_thread,
                         round(totalTimetaken,2),round(avgUploadTime,2),round(avgMetadataTime,2),
                         round(avgTimeTakenPerFile,2), round(throughPut,2)])

# In the below test we are going to test the benchamrking testing of file upload scenarios
@pytest.mark.parametrize("num_of_files,file_size",[(10,"1M"),(10,"5M"),(15,"10M")])
@pytest.mark.benchmark(min_rounds = 1, disable_gc=True)
def test_fileUploadPerformanceTest(cloudtier_api, benchmark, num_of_files,file_size):
    """
    - In this test we are going to perform the benchamrking testing of 
      diffeent sizes of file upload scenarios.
    - The test will use the different datasets with differnt block sizes.
    - The test will capoture the cpu utilization, memory utilization and
      capture the time taken to complete the test.
    """
    file_sizes = [file_size for i in range(1,num_of_files+1)]
    
    def uploadSmallFiles():
        for id,size in enumerate(file_sizes):
            file_name = f"file{id}_{file_size}"
            uploadRes = cloudtier_api.upload_file(file_name=file_name,dir_name="file_dir",file_size=file_size)
            assert uploadRes.status_code == 201, "File Upload Gets Failed"

    # capture teh cpu and memory brfor ebenchmark run
    cpuStatBeforeRun = psutil.cpu_percent(interval=None)
    memStartBeforeRun = psutil.virtual_memory().percent

    # Start the benchmark test
    benchmark(uploadSmallFiles)

    # capture the cpu and mem stat afte rbenchmark run

    cpuStatAfterRun = psutil.cpu_percent(interval=None)
    memStartAfterRun = psutil.virtual_memory().percent

    # print the stat details
    print(f"CPU utilization during test is: {cpuStatAfterRun - cpuStatBeforeRun}")
    print(f"memoru utilization during test: {memStartAfterRun - memStartBeforeRun}")

    

