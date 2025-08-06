# Please find teh bug details here
===================================================================================
# BUG-01 :-> File is able to move to warm tier in 30 days.
# Steps: Followed
    - Created a file of size 10MB.
    - Verified that the file was created successfully.
    - Captured the last_accessed timestamp.
    - Triggered the tiering by updating last_accessed to 30 days ago.
    - As per the design, if the file has not been accessed for more than 30 days, 
      it should be moved to the warm tier.
    - Observed that the file was moved to the warm tier.
===================================================================================
