class CloudTierSchema:
    file_upload_schema = {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string"},
                    "filename": {"type": "string"},
                    "size": {"type": "integer"},
                    "tier": {"type": "string"},
                    "created_at": {"type": "string"},
                    "last_accessed": {"type": "string"},
                    "content_type": {"type": "string"},
                    "etag": {"type": "string"}
                },
                "required": ["file_id","filename","size","tier",
                    "created_at","last_accessed","content_type","etag"]
                }
    file_metadata_schema = {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string"},
                    "filename": {"type": "string"},
                    "size": {"type": "integer"},
                    "tier": {"type": "string"},
                    "created_at": {"type": "string"},
                    "last_accessed": {"type": "string"},
                    "content_type": {"type": "string"},
                    "etag": {"type": "string"},
                    },
                    "required": ["file_id","filename","size","tier",
                                 "created_at","last_accessed","content_type","etag"]
                    }
    admin_stat_schema = {
                "type": "object",
                "properties": {
                    "total_files": {"type": "integer"},
                    "total_size": {"type": "integer"},
                "tiers": {
                    "type": "object",
                    "properties": {
                        "HOT": {
                                "type": "object",
                                "properties": {"count": {"type": "integer"},"size": {"type": "integer"}},
                                "required": ["count", "size"]
                                },
                        "WARM": {
                            "type": "object",
                            "properties": {"count": {"type": "integer"},"size": {"type": "integer"}},
                            "required": ["count", "size"]
                                },
                        "COLD": {
                            "type": "object",
                            "properties": {"count": {"type": "integer"},"size": {"type": "integer"}},
                            "required": ["count", "size"]
                                }
                                    },
                    "required": ["HOT", "WARM", "COLD"]
                        }
                            },
                "required": ["total_files", "total_size", "tiers"]
                }
