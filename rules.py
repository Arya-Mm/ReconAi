class RuleEngine:
    def evaluate_exact(self, l_row, s_row):
        # Pass 1: Exact matches
        l_amt = l_row['amount']
        s_amt = s_row['amount']
        l_ref = l_row['transaction_reference']
        s_ref = s_row['transaction_reference']
        
        if l_amt == s_amt and l_ref == s_ref and l_ref != "":
            return True, "Exact match on amount and reference."
        return False, ""

    def evaluate_rules(self, l_row, s_row):
        # Pass 2: Deterministic rules (Fees, Settlement lag)
        l_amt = l_row['amount']
        s_amt = s_row['amount']
        l_date = l_row['transaction_date']
        s_date = s_row['transaction_date']
        l_ref = l_row['transaction_reference']
        s_ref = s_row['transaction_reference']
        l_type = l_row['transaction_type']
        s_type = s_row['transaction_type']
        
        # Must be same transaction type conceptually (payment vs payment, refund vs refund)
        if l_type != s_type:
            return False, ""
            
        if not l_ref or not s_ref or l_ref != s_ref:
            return False, ""
            
        # Rule 1: Settlement Fee (up to 3% difference)
        if 0 < (l_amt - s_amt) / max(l_amt, 1) <= 0.03:
            # Check dates
            if l_date and s_date:
                days_diff = (s_date - l_date).days
                if 0 <= days_diff <= 5: # Settlement lag up to 5 days
                    return True, f"Rule Match: Net settlement with fee deduction ({(l_amt-s_amt):.2f}) and {days_diff} days lag."
        
        # Rule 2: Settlement Lag only (exact amount, delayed date)
        if l_amt == s_amt:
            if l_date and s_date:
                days_diff = (s_date - l_date).days
                if 0 < days_diff <= 5:
                    return True, f"Rule Match: Exact amount with {days_diff} days settlement lag."
                    
        return False, ""
