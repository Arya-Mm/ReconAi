class AnomalyEngine:
    def detect_anomalies(self, df):
        anomalies = []
        
        # Look for unusually large amounts or delays in the raw data
        # For simplicity, we just look at the canonical representation
        for idx, row in df.iterrows():
            amt = row.get('amount', 0)
            if abs(amt) > 50000:
                anomalies.append({
                    'record_id': row['record_id'],
                    'source': row['source'],
                    'anomaly_type': 'HIGH_VALUE',
                    'description': f"Unusually large transaction amount: {amt}"
                })
                
            if not row.get('transaction_reference'):
                anomalies.append({
                    'record_id': row['record_id'],
                    'source': row['source'],
                    'anomaly_type': 'MISSING_REFERENCE',
                    'description': "Transaction missing payment reference."
                })
                
        # Detect duplicate references (potential duplicate submission)
        if 'transaction_reference' in df.columns:
            refs = df[df['transaction_reference'] != '']['transaction_reference']
            dupes = refs[refs.duplicated(keep=False)].unique()
            for dup_ref in dupes:
                dup_records = df[df['transaction_reference'] == dup_ref]['record_id'].tolist()
                anomalies.append({
                    'record_id': ", ".join(dup_records),
                    'source': df.iloc[0]['source'],
                    'anomaly_type': 'DUPLICATE_REFERENCE',
                    'description': f"Reference {dup_ref} used multiple times."
                })
                
        return anomalies
