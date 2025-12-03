import time
import json
import tempfile
import os
from pathlib import Path
from dotenv import load_dotenv

# Charger le fichier .env a la racine du projet
env_path = Path(__file__).parent.parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

from src.cloud.minio_client import list_files, download_file
from src.llm.classifier import DocumentClassifier
from src.utils.text_extraction import extract_text
from src.policies.policy_engine import PolicyEngine
from src.app_logging.audit_logger import AuditLogger
from src.storage.json_storage import ClassificationStorage




class FileWatcher:
    def __init__(self, bucket_name: str = "staging", results_file: str = "results.json"):
        self.bucket = bucket_name
        self.seen_files = set()
        self.results_file = results_file

        # Utiliser OpenRouter si USE_OPENROUTER=true dans .env
        use_openrouter = os.getenv("USE_OPENROUTER", "false").lower() == "true"
        print(f"[FileWatcher] USE_OPENROUTER={use_openrouter}")
        
        try:
            self.classifier = DocumentClassifier(use_local=not use_openrouter)
        except Exception as e:
            print(f"[FileWatcher] Erreur initialisation classifier: {e}")
            raise
        
        self.audit = AuditLogger()
        self.storage = ClassificationStorage(results_file)

    def load_existing(self):
        """Reload previous results if results file exists."""
        try:
            with open(self.results_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data:
                    if "file" in item:
                        self.seen_files.add(item["file"])
        except FileNotFoundError:
            pass

    def watch(self, interval_seconds: int = 10):
        print(f"Watching bucket '{self.bucket}' for new files...")

        self.load_existing()

        while True:
            try:
                files = list_files(self.bucket)

                for file_key in files:
                    if file_key in self.seen_files:
                        continue

                    print(f"New file detected: {file_key}")

                    # 1) Download file from MinIO
                    content = download_file(self.bucket, file_key)

                    # 2) Save to temp file for extraction
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
                        tmp.write(content)
                        tmp_path = tmp.name

                    # 3) Extract text
                    text = extract_text(tmp_path)

                    # 4) Classify with LLM
                    classification = self.classifier.classify(text)

                    # 5) Apply policies
                    policy_result = PolicyEngine.apply_policies(classification)

                    print(f"Sensitivity: {classification.get('sensitivity_level')}")
                    print(f"Final risk score: {policy_result.get('final_risk_score')}")
                    print(f"Actions: {policy_result.get('actions')}")

                    # 6) Save classification + policy to JSON
                    self.storage.save_with_policy(
                        file_key=file_key,
                        classification=classification,
                        policy_result=policy_result
                    )

                    # 7) Audit logs
                    self.audit.log_classification(file_key, classification)
                    self.audit.log_policy_applied(file_key, policy_result.get("actions", []))

                    # Mark as processed
                    self.seen_files.add(file_key)

                time.sleep(interval_seconds)

            except KeyboardInterrupt:
                print("Stopping watcher...")
                break

            except Exception as e:
                print(f"Error in watcher loop: {e}")
                time.sleep(5)


if __name__ == "__main__":
    watcher = FileWatcher(bucket_name="staging")
    watcher.watch(interval_seconds=10)
