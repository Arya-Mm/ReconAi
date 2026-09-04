import streamlit as st
import pandas as pd
import os
import io

from ingestion import IngestionLayer
from normalization import NormalizationLayer
from anomaly import AnomalyEngine
from matcher import Matcher
from ai_adjudicator import AIAdjudicator
from decision_engine import DecisionEngine
from audit import AuditLedger

st.set_page_config(page_title="ReconAI", layout="wide")

st.title("ReconAI")
st.subheader("AI Finance Control Plane")
st.markdown("Financial correctness first → deterministic reasoning → AI-assisted ambiguity → human control → complete auditability.")

# Sidebar Configuration
st.sidebar.header("Configuration")
ai_threshold = st.sidebar.slider("AI Policy Threshold", min_value=0, max_value=100, value=80, step=1)
fuzzy_threshold = st.sidebar.slider("Fuzzy Match Threshold (High)", min_value=0, max_value=100, value=85, step=1)
ambiguous_threshold = st.sidebar.slider("Fuzzy Match Threshold (Ambiguous)", min_value=0, max_value=100, value=65, step=1)

# Step 1: Data
st.header("Step 1 — Data Ingestion")

col1, col2, col3 = st.columns(3)
bank_file = col1.file_uploader("Upload Bank CSV", type=["csv"])
settlement_file = col2.file_uploader("Upload Settlement CSV", type=["csv"])
ledger_file = col3.file_uploader("Upload Ledger CSV", type=["csv"])

demo_loaded = st.button("Load Demo Dataset")

if demo_loaded:
    try:
        st.session_state['bank_raw'] = open('data/bank_v2.csv', 'rb')
        st.session_state['settlement_raw'] = open('data/settlement_v2.csv', 'rb')
        st.session_state['ledger_raw'] = open('data/ledger_v2.csv', 'rb')
        st.success("Demo dataset loaded successfully!")
    except Exception as e:
        st.error(f"Failed to load demo data: {e}")
elif bank_file and settlement_file and ledger_file:
    st.session_state['bank_raw'] = bank_file
    st.session_state['settlement_raw'] = settlement_file
    st.session_state['ledger_raw'] = ledger_file
    st.success("Custom datasets loaded successfully!")

# Step 2: Run
st.header("Step 2 — Recon Engine")
run_btn = st.button("Execute Reconciliation Run", type="primary")

if run_btn:
    if 'ledger_raw' not in st.session_state:
        st.error("Please load data first.")
    else:
        status = st.status("Initializing ReconAI Control Plane...")
        
        ingestion = IngestionLayer()
        normalizer = NormalizationLayer()
        anomaly_engine = AnomalyEngine()
        audit_ledger = AuditLedger()
        
        status.update(label="1. Ingestion & Validation...", state="running")
        
        # Ingest
        try:
            # Re-seek files if needed
            for file_obj in [st.session_state['ledger_raw'], st.session_state['settlement_raw'], st.session_state['bank_raw']]:
                if hasattr(file_obj, 'seek'): file_obj.seek(0)
                
            ledger_df, l_dupes = ingestion.ingest(st.session_state['ledger_raw'], 'ledger')
            settlement_df, s_dupes = ingestion.ingest(st.session_state['settlement_raw'], 'settlement')
            bank_df, b_dupes = ingestion.ingest(st.session_state['bank_raw'], 'bank')
        except ValueError as e:
            st.error(str(e))
            st.stop()
            
        status.update(label="2. Normalization...", state="running")
        ledger_norm = normalizer.normalize(ledger_df, 'ledger')
        settlement_norm = normalizer.normalize(settlement_df, 'settlement')
        bank_norm = normalizer.normalize(bank_df, 'bank')
        
        status.update(label="3. Integrity & Anomaly Detection...", state="running")
        anomalies = anomaly_engine.detect_anomalies(pd.concat([ledger_norm, settlement_norm, bank_norm]))
        
        status.update(label="4. Deterministic Matching (Exact + Rules)...", state="running")
        matcher = Matcher(ledger_norm, settlement_norm, bank_norm)
        matcher.run_pass_1_and_2(audit_ledger)
        exact_rule_count = len(matcher.matches)
        
        status.update(label="5. Fuzzy Matching...", state="running")
        ai_candidates = matcher.run_pass_3_fuzzy(audit_ledger, fuzzy_threshold, ambiguous_threshold)
        fuzzy_count = len(matcher.matches) - exact_rule_count
        
        status.update(label="6. Relationship Matching (Split/Refund)...", state="running")
        ai_candidates = matcher.run_pass_4_split(ai_candidates)

        status.update(label="7. AI Adjudication & Policy Engine...", state="running")
        adjudicator = AIAdjudicator()
        decision_engine = DecisionEngine(ai_threshold)
        
        ai_examples = []
        ai_match_count = 0
        ai_calls = 0
        
        for cand in ai_candidates:
            ai_calls += 1
            decision_data = adjudicator.evaluate_candidate(cand)
            
            # Policy Engine Evaluation
            policy_result = decision_engine.evaluate(cand, decision_data)
            
            audit_ledger.log_event(
                event_type='AI_EVALUATION',
                source_records=cand['ledger_record_id'],
                candidate_records=cand['settlement_record_id'],
                algorithm_pass='AI_Pass',
                confidence=decision_data['confidence'],
                reasoning=decision_data['reason'],
                final_status=policy_result['final_status'],
                metadata={'relationship': decision_data['relationship'], 'policy': policy_result['policy_result']}
            )
            
            if policy_result['final_status'] == 'AUTO_RECONCILED':
                ai_match_count += 1
                matcher.matches.append({
                    'ledger_record_id': cand['ledger_record_id'],
                    'settlement_record_id': cand['settlement_record_id'],
                    'match_type': 'ai',
                    'confidence': decision_data['confidence'],
                    'reason': f"AI ({decision_data['relationship']}): {decision_data['reason']}",
                    'amount': cand['ledger_row'].get('amount', 0),
                    'l_idx': cand['l_idx']
                })
            else:
                matcher.exceptions.append({
                    'ledger_record_id': cand['ledger_record_id'],
                    'amount': cand['ledger_row'].get('amount', 0),
                    'date': cand['ledger_row'].get('transaction_date', ''),
                    'best_candidate_id': cand['settlement_record_id'],
                    'confidence': decision_data['confidence'],
                    'reason': f"{policy_result['final_status']} | AI: {decision_data['reason']} | Policy: {policy_result['policy_result']}",
                    'action': 'Manual Review'
                })
                
            if len(ai_examples) < 5:
                ai_examples.append({
                    'candidate': cand,
                    'decision_data': decision_data,
                    'policy_result': policy_result
                })
                
        status.update(label="Reconciliation complete!", state="complete")
        
        # ---------------- DASHBOARD ----------------
        st.header("Control Health Dashboard")
        
        total_ledger = len(ledger_norm)
        total_matched = len(matcher.matches)
        match_rate = (total_matched / total_ledger) * 100 if total_ledger > 0 else 0
        reconciled_amount = sum([m.get('amount', 0) for m in matcher.matches])
        exceptions_count = len(matcher.exceptions)
        
        # Dashboard Metrics mapping to Stitch Design
        ai_unlocked_value = sum([m.get('amount', 0) for m in matcher.matches if m['match_type'] == 'ai'])
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("OVERALL MATCH RATE", f"{match_rate:.1f}%", f"{total_matched} / {total_ledger} coverage")
        col2.metric("RECONCILED VOLUME", f"₹{reconciled_amount:,.2f}", f"Batch Total: ₹{sum([r['amount'] for idx, r in ledger_norm.iterrows()]):,.2f}")
        col3.metric("UNRESOLVED EXCEPTIONS", f"{exceptions_count}", "Human Review Queue", delta_color="inverse")
        col4.metric("AI ADJUDICATION YIELD", f"{ai_match_count} recovered", f"₹{ai_unlocked_value:,.2f} Value Unlocked")
        
        st.markdown(f"**Intelligence Breakdown:** Deterministic (Exact/Rule): {exact_rule_count} | Fuzzy: {fuzzy_count} | AI-Assisted: {ai_match_count} | AI Calls: {ai_calls}")
        if total_ledger > 0:
            st.markdown(f"**AI Utilization Rate:** {(ai_calls / total_ledger)*100:.1f}% of transactions required LLM evaluation.")
        
        # AI Control Proof
        st.subheader("AI Adjudication & False-Positive Control")
        if ai_examples:
            for i, ex in enumerate(ai_examples):
                decision_data = ex['decision_data']
                policy_result = ex['policy_result']
                
                expander_title = f"Example {i+1} - AI Decision: {decision_data['decision'].upper()} | Confidence: {decision_data['confidence']}% | Final: {policy_result['final_status']}"
                with st.expander(expander_title):
                    cand = ex['candidate']
                    col_l, col_s = st.columns(2)
                    col_l.markdown("**Ledger Record (Raw):**")
                    col_l.json(cand['ledger_row'])
                    col_s.markdown("**Candidate Settlement (Raw):**")
                    col_s.json(cand['settlement_row'])
                    st.info(f"**AI Reasoning:** {decision_data['reason']}")
                    if policy_result['final_status'] == 'HUMAN_REVIEW':
                        st.warning(f"**Policy Engine:** {policy_result['policy_result']}")
                    else:
                        st.success(f"**Policy Engine:** {policy_result['policy_result']}")
        else:
            st.info("No AI adjudication was necessary.")
            
        # Match Table
        st.subheader("Reconciled Transactions")
        if total_matched > 0:
            match_df = pd.DataFrame(matcher.matches)
            st.dataframe(match_df[['ledger_record_id', 'settlement_record_id', 'amount', 'match_type', 'confidence', 'reason']], use_container_width=True)
        else:
            st.info("No matches found.")
            
        # Exception Table
        st.subheader("Exceptions / Human Review Queue")
        if exceptions_count > 0:
            exc_df = pd.DataFrame(matcher.exceptions)
            st.dataframe(exc_df, use_container_width=True)
        else:
            st.success("No exceptions!")
            
        # Anomalies Table
        st.subheader("Anomalies Detected")
        if anomalies:
            st.dataframe(pd.DataFrame(anomalies), use_container_width=True)
        else:
            st.success("No anomalies detected.")

        # Audit Log Download
        st.subheader("Immutable Audit Ledger")
        audit_df = audit_ledger.get_logs_df()
        st.dataframe(audit_df, use_container_width=True)
        csv_audit = audit_df.to_csv(index=False).encode('utf-8')
        st.download_button("Download Audit Log CSV", data=csv_audit, file_name=f"audit_log_{audit_ledger.run_id}.csv", mime="text/csv")
