"""
    - Here, we will take the file size as input from the user and create a file with the specified size.
    - This file will then be used for the POST operation.
"""
import os
import io
import re

class LargeFile(io.RawIOBase):
    """
    - This class is mainly used for large file.
    - If the file size is more than 2gb then it will create in memory.
    - If the file size in less than 2gb then it will be create on disk.
    """
    def __init__(self,fileSizeInBytes=None):
        self.size = fileSizeInBytes
        self.readInBytes = 0
    
    def read(self,read_size = -1):
        if self.size:
            remaining_size = self.size - self.readInBytes
            if remaining_size <= 0:
                return b""
            data_chunk_size = min(read_size if read_size != -1 else 1024 * 1024 * 1024,remaining_size)
            self.readInBytes += data_chunk_size
        return b"0" * data_chunk_size
    
    def readable(self):
        return True

class FileIO:
    def __init__(self, parent_dir=None):
        # Go one level up from the current file's directory (../)
        current_file_dir = os.path.dirname(os.path.abspath(__file__))
        self.parent_dir = parent_dir or os.path.dirname(current_file_dir)

        print("Parent directory is: {}".format(self.parent_dir))

    def convert_to_bytes(self,size):
        res = ""
        num = ""
        if not size or not isinstance(size, str):
                print("Not valid input size")
                return
        
        match = re.match(r"^\s*([0-9]*\.?[0-9]+)\s*([kKmMgG][bB]?)?\s*$", size)
        if not match:
            print("Not valid input size")
            return
        
        num, file_size_unit = match.groups()
        num = float(num)

        if file_size_unit is None:
            return int(num)
        elif file_size_unit.lower() in ["k", "kb"]:
            return int(num * 1024)
        elif file_size_unit.lower() in ["m", "mb"]:
            return int(num * 1024 * 1024)
        elif file_size_unit.lower() in ["g", "gb"]:
            return int(num * 1024 * 1024 * 1024)
        else:
            print("Unsupported unit")
            return

    def file_create(self, file_name=None,dir_name=None,size=None):
        """This function will create the file in parent directory"""

        # Full path to the target directory inside cloud_
        dir_path = os.path.join(self.parent_dir, dir_name)

        if not os.path.isdir(dir_path):
            os.makedirs(dir_path)
            print("Directory created:", dir_path)

        file_path = os.path.join(dir_path, file_name)

        with open(file_path, "wb+") as fh:
            if size:
                file_size = self.convert_to_bytes(size)
                fh.write(b"A"*file_size)

        return file_path

# # Create an instance
# obj = FileIO()

# # Call the method on the instance
# obj.file_create(file_name="a.txt", dir_name="file_dir",size="10M")

