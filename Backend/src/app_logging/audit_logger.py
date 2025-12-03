import logging
from datetime import datetime

class AuditLogger:
    def __init__(self, logfile: str = "audit.log"):
        self.logger = logging.getLogger("audit_logger")
        self.logger.setLevel(logging.INFO)

        handler = logging.FileHandler(logfile)
        formatter = logging.Formatter("%(asctime)s | %(message)s")
        handler.setFormatter(formatter)

        if not self.logger.handlers:
            self.logger.addHandler(handler)

    def log_classification(self, file_key: str, classification: dict):
        sensitivity = classification.get("sensitivity_level", "unknown")
        risk = classification.get("risk_score", "unknown")
        self.logger.info(
            f"CLASSIFICATION | file={file_key} | sensitivity={sensitivity} | risk={risk}"
        )

    def log_policy_applied(self, file_key: str, actions: list):
        actions_str = ",".join(actions) if actions else "none"
        self.logger.info(
            f"POLICY_APPLIED | file={file_key} | actions={actions_str}"
        )
