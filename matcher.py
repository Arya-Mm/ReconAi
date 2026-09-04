import pandas as pd
from rapidfuzz import fuzz
from rules import RuleEngine

class Matcher:
    def __init__(self, ledger_df, settlement_df, bank_df):
        self.ledger_df = ledger_df
        self.settlement_df = settlement_df
        self.bank_df = bank_df
        
        self.matches = []
        self.exceptions = []
        
        self.settlement_used = set()
        self.bank_used = set()
        
        self.rule_engine = RuleEngine()
        
    def run_pass_1_and_2(self, audit_ledger):
        # Exact Match and Deterministic Rules
        for idx, l_row in self.ledger_df.iterrows():
            l_id = l_row.get('record_id')
            
            # Skip if it's already an exception or matched
            
            s_candidates = self.settlement_df[~self.settlement_df.index.isin(self.settlement_used)]
            matched = False
            
            for s_idx, s_row in s_candidates.iterrows():
                # Try Exact
                is_exact, reason = self.rule_engine.evaluate_exact(l_row, s_row)
                if is_exact:
                    self._record_match(l_id, s_row['record_id'], None, 'exact', 100, reason, l_row, s_row, idx, s_idx, None, audit_ledger)
                    matched = True
                    break
                    
                # Try Rules
                is_rule, reason = self.rule_engine.evaluate_rules(l_row, s_row)
                if is_rule:
                    self._record_match(l_id, s_row['record_id'], None, 'rule', 100, reason, l_row, s_row, idx, s_idx, None, audit_ledger)
                    matched = True
                    break
                    
    def _record_match(self, l_id, s_id, b_id, match_type, confidence, reason, l_row, s_row, l_idx, s_idx, b_idx, audit_ledger):
        self.settlement_used.add(s_idx)
        if b_idx is not None:
            self.bank_used.add(b_idx)
            
        self.matches.append({
            'ledger_record_id': l_id,
            'settlement_record_id': s_id,
            'match_type': match_type,
            'confidence': confidence,
            'reason': reason,
            'amount': l_row.get('amount', 0),
            'l_idx': l_idx
        })
        
        audit_ledger.log_event(
            event_type='MATCH_AUTO_APPROVED',
            source_records=l_id,
            candidate_records=s_id,
            algorithm_pass=match_type,
            confidence=confidence,
            reasoning=reason,
            final_status='AUTO_RECONCILED'
        )

    def fuzzy_score(self, l_row, other_row):
        score = 0
        
        # Amount similarity (30%)
        l_amt = l_row.get('amount', 0)
        o_amt = other_row.get('amount', 0)
        if l_amt == o_amt and l_amt != 0:
            score += 30
        elif abs(l_amt - o_amt) / max(abs(l_amt), 1) < 0.05:
            score += 15
            
        # Reference similarity (35%)
        l_ref = l_row.get('transaction_reference', '')
        o_ref = other_row.get('transaction_reference', '')
        if l_ref and o_ref:
            ref_sim = fuzz.ratio(l_ref, o_ref)
            score += (ref_sim / 100) * 35
            
        # Name similarity (20%)
        l_name = l_row.get('normalized_name', '')
        o_name = other_row.get('normalized_name', '')
        if l_name and o_name:
            name_sim = fuzz.token_set_ratio(l_name, o_name)
            score += (name_sim / 100) * 20
            
        # Date similarity (15%)
        l_date = l_row.get('transaction_date')
        o_date = other_row.get('transaction_date')
        if l_date and o_date:
            try:
                days_diff = abs((l_date - o_date).days)
                if days_diff == 0:
                    score += 15
                elif days_diff == 1:
                    score += 12
                elif days_diff <= 3:
                    score += 8
            except:
                pass
                
        return score

    def run_pass_3_fuzzy(self, audit_ledger, fuzzy_threshold=85, ai_threshold=65):
        matched_l_indices = [m['l_idx'] for m in self.matches]
        unmatched_ledger = self.ledger_df[~self.ledger_df.index.isin(matched_l_indices)]
        
        ai_candidates = []
        
        for idx, l_row in unmatched_ledger.iterrows():
            l_id = l_row.get('record_id')
            l_amt = l_row.get('amount', 0)
            
            best_s_score = -1
            best_s_idx = -1
            
            s_candidates = self.settlement_df[~self.settlement_df.index.isin(self.settlement_used)]
            for s_idx, s_row in s_candidates.iterrows():
                s_amt = s_row.get('amount', 0)
                if abs(l_amt - s_amt) / max(abs(l_amt), 1) > 0.1:
                    continue
                score = self.fuzzy_score(l_row, s_row)
                if score > best_s_score:
                    best_s_score = score
                    best_s_idx = s_idx
                    
            if best_s_score >= fuzzy_threshold:
                s_row = self.settlement_df.loc[best_s_idx]
                s_id = s_row['record_id']
                self._record_match(l_id, s_id, None, 'fuzzy', round(best_s_score), 'High fuzzy similarity', l_row, s_row, idx, best_s_idx, None, audit_ledger)
            elif best_s_score >= ai_threshold:
                s_row = self.settlement_df.loc[best_s_idx].to_dict()
                s_id = s_row['record_id']
                
                ai_candidates.append({
                    'l_idx': idx,
                    's_idx': best_s_idx,
                    'ledger_row': l_row['raw_record'], # Send raw for AI
                    'settlement_row': s_row['raw_record'],
                    'ledger_record_id': l_id,
                    'settlement_record_id': s_id,
                    's_score': round(best_s_score),
                    'candidate_type': 'ambiguous_match'
                })
            else:
                pass # Handled in split or remains exception
                
        return ai_candidates

    def run_pass_4_split(self, ai_candidates):
        # Look for 1:N splits
        matched_l_indices = [m['l_idx'] for m in self.matches] + [c['l_idx'] for c in ai_candidates]
        unmatched_ledger = self.ledger_df[~self.ledger_df.index.isin(matched_l_indices)]
        
        available_s = self.settlement_df[~self.settlement_df.index.isin(self.settlement_used)]
        
        for idx, l_row in unmatched_ledger.iterrows():
            l_id = l_row.get('record_id')
            l_amt = l_row.get('amount', 0)
            
            found_split = False
            for s1_idx, s1_row in available_s.iterrows():
                for s2_idx, s2_row in available_s.iterrows():
                    if s1_idx >= s2_idx: continue
                    
                    if abs((s1_row.get('amount',0) + s2_row.get('amount',0)) - l_amt) < 0.1:
                        found_split = True
                        s1_id = s1_row.get('record_id')
                        s2_id = s2_row.get('record_id')
                        
                        ai_candidates.append({
                            'l_idx': idx,
                            's_idx': s1_idx,
                            'ledger_row': l_row['raw_record'],
                            'settlement_row': f"SPLIT CANDIDATES: {s1_row['raw_record']} AND {s2_row['raw_record']}",
                            'ledger_record_id': l_id,
                            'settlement_record_id': f"{s1_id}, {s2_id}",
                            's_score': 80,
                            'candidate_type': 'split_payment'
                        })
                        break
                if found_split: break
                
            if not found_split:
                self.exceptions.append({
                    'ledger_record_id': l_id,
                    'amount': l_amt,
                    'date': str(l_row.get('transaction_date')),
                    'best_candidate_id': None,
                    'confidence': 0,
                    'reason': 'No candidates found across passes.',
                    'action': 'Manual Review'
                })
        return ai_candidates
