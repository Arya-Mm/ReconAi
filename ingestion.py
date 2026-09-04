import pandas as pd

class IngestionLayer:
    def __init__(self):
        self.files_processed = set()
        
    def ingest(self, file_obj, source_name):
        # Read CSV
        try:
            df = pd.read_csv(file_obj)
        except Exception as e:
            raise ValueError(f"Failed to read CSV for {source_name}: {str(e)}")
            
        # Basic Validation
        if len(df) == 0:
            raise ValueError(f"File {source_name} is empty.")
            
        # Check for absolute required columns based on source
        if source_name == 'ledger':
            required = ['record_id', 'amount', 'transaction_date']
        elif source_name == 'settlement':
            required = ['record_id', 'amount', 'transaction_date']
        else: # bank
            required = ['record_id', 'amount', 'transaction_date']
            
        for col in required:
            if col not in df.columns:
                raise ValueError(f"Missing required column '{col}' in {source_name}")
                
        # Drop perfect row duplicates
        before_drop = len(df)
        df = df.drop_duplicates()
        dupes_dropped = before_drop - len(df)
        
        # Inject source metadata
        df['source'] = source_name
        
        return df, dupes_dropped
