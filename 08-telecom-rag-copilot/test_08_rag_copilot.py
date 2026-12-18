import pytest
from rag_copilot import Document,TelecomKnowledgeBase

def test_rag_returns_authorized_citations():
    kb=TelecomKnowledgeBase([Document("A","Transport runbook","Check packet loss and interface counters.","transport"),
                             Document("B","HR policy","Leave requests go to HR.","hr")])
    result=kb.answer("packet loss interface",{"transport"})
    assert result["abstained"] is False
    assert result["citations"][0]["doc_id"]=="A"
    assert all(c["doc_id"]!="B" for c in result["citations"])

def test_rag_abstains_without_authorized_evidence():
    kb=TelecomKnowledgeBase([Document("A","Runbook","Check optical power and alarms.","engineering")])
    assert kb.answer("payroll policy",{"engineering"})["abstained"] is True

def test_empty_query_rejected():
    kb=TelecomKnowledgeBase([Document("A","Runbook","Check link status.")])
    with pytest.raises(ValueError): kb.retrieve(" ",{"engineering"})
