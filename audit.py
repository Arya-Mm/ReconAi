import pandas as pd
from datetime import datetime
import uuid

class AuditLedger:
    def __init__(self):
        self.events = []
        self.run_id = f"RUN-{uuid.uuid4().hex[:8]}"
        
    def log_event(self, event_type, source_records, candidate_records, algorithm_pass, confidence, reasoning, final_status, metadata=None):
        self.events.append({
            'run_id': self.run_id,
            'timestamp': datetime.now().isoformat(),
            'event_type': event_type,
            'source_records': str(source_records),
            'candidate_records': str(candidate_records),
            'algorithm_pass': algorithm_pass,
            'confidence': confidence,
            'reasoning': reasoning,
            'final_status': final_status,
            'metadata': str(metadata) if metadata else ""
        })
        
    def get_logs_df(self):
        return pd.DataFrame(self.events)
