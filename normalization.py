import pandas as pd
import re

def normalize_string(s):
    if pd.isna(s): return ""
    s = str(s).lower()
    s = re.sub(r'[^a-z0-9\s]', '', s)
    s = s.replace("pvt", "").replace("ltd", "").replace("limited", "").replace("private", "").replace("corp", "").replace("technologies", "").replace("tech", "")
    return " ".join(s.split())

def normalize_reference(s):
    if pd.isna(s): return ""
    return str(s).upper().replace(" ", "").replace("-", "")

def normalize_date(d):
    try:
        return pd.to_datetime(d).date()
    except:
        return None

def normalize_amount(a):
    try:
        return round(float(a), 2)
    except:
        return 0.0

class NormalizationLayer:
    def normalize(self, df, source):
        # Create canonical dataframe
        canonical = pd.DataFrame()
        
        canonical['record_id'] = df['record_id']
        canonical['source'] = source
        
        if 'amount' in df.columns:
            canonical['amount'] = df['amount'].apply(normalize_amount)
            
        if 'transaction_date' in df.columns:
            canonical['transaction_date'] = df['transaction_date'].apply(normalize_date)
            
        # Reference
        if source == 'bank' and 'reference' in df.columns:
            canonical['transaction_reference'] = df['reference'].apply(normalize_reference)
        elif 'payment_reference' in df.columns:
            canonical['transaction_reference'] = df['payment_reference'].apply(normalize_reference)
        else:
            canonical['transaction_reference'] = ""
            
        # Customer name
        if 'customer_name' in df.columns:
            canonical['normalized_name'] = df['customer_name'].apply(normalize_string)
        elif 'description' in df.columns:
            canonical['normalized_name'] = df['description'].apply(normalize_string)
        else:
            canonical['normalized_name'] = ""
            
        # Transaction Type
        if 'transaction_type' in df.columns:
            canonical['transaction_type'] = df['transaction_type'].str.lower()
        else:
            canonical['transaction_type'] = 'payment'
            
        # Store original raw dict for AI
        canonical['raw_record'] = df.apply(lambda row: row.to_dict(), axis=1)
        
        return canonical
