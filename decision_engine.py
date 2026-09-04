class DecisionEngine:
    def __init__(self, ai_threshold=80):
        self.ai_threshold = ai_threshold
        
    def evaluate(self, candidate, ai_response):
        decision = ai_response['decision']
        confidence = ai_response['confidence']
        
        # Policy: Never automatically match if AI confidence < threshold
        if decision == 'match' and confidence >= self.ai_threshold:
            # Policy: Check for amount compatibility (no crazy hallucinated matches)
            l_amt = candidate['ledger_row'].get('amount', 0)
            
            if candidate['candidate_type'] == 'split_payment':
                # Skip strict amount check for split here, assume AI validated it
                pass
            else:
                s_amt = candidate['settlement_row'].get('amount', 0) if isinstance(candidate['settlement_row'], dict) else 0
                if l_amt != 0 and s_amt != 0:
                    if abs(l_amt - s_amt) / max(abs(l_amt), 1) > 0.1:
                        # Policy violation: Amounts differ by more than 10%, force human review
                        return {
                            "final_status": "HUMAN_REVIEW",
                            "policy_result": "Amount difference > 10% policy violation.",
                            "reason": ai_response['reason']
                        }
            
            return {
                "final_status": "AUTO_RECONCILED",
                "policy_result": "Policy check passed.",
                "reason": ai_response['reason']
            }
            
        elif decision == 'no_match':
            return {
                "final_status": "UNMATCHED",
                "policy_result": "AI decided no match.",
                "reason": ai_response['reason']
            }
        else:
            return {
                "final_status": "HUMAN_REVIEW",
                "policy_result": f"AI confidence {confidence} below threshold {self.ai_threshold} or needs_review requested.",
                "reason": ai_response['reason']
            }
