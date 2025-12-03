import json
from datetime import datetime

class ClassificationStorage:
    def __init__(self, file_path="results.json"):
        self.file_path = file_path

    def save(self, file_key, classification):
        """Save classification only"""
        try:
            with open(self.file_path, "r") as f:
                data = json.load(f)
        except:
            data = []

        data.append({
            "file": file_key,
            "classification": classification,
            "timestamp": datetime.utcnow().isoformat()
        })

        with open(self.file_path, "w") as f:
            json.dump(data, f, indent=2)

    def get_all(self):
        """Get all results"""
        try:
            with open(self.file_path, "r") as f:
                return json.load(f)
        except:
            return []
    
    def save_with_policy(self, file_key, classification, policy_result):
        """Save both classification AND policy result"""
        try:
            with open(self.file_path, 'r') as f:
                results = json.load(f)
        except:
            results = []
        
        record = {
            "file": file_key,
            "classification": classification,
            "policy": policy_result,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        results.append(record)
        
        with open(self.file_path, 'w') as f:
            json.dump(results, f, indent=2)