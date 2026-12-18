"""Local, citation-bearing TF-IDF retrieval prototype; no external LLM or network calls."""
from __future__ import annotations
from dataclasses import dataclass
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    text: str
    access_group: str = "engineering"

class TelecomKnowledgeBase:
    def __init__(self, documents:list[Document]):
        if not documents: raise ValueError("At least one document is required")
        self.documents=documents
        self.vectorizer=TfidfVectorizer(ngram_range=(1,2),stop_words="english")
        self.matrix=self.vectorizer.fit_transform([d.text for d in documents])

    def retrieve(self, query:str, user_groups:set[str], top_k:int=3, min_score:float=.05)->list[dict]:
        if not query.strip(): raise ValueError("Query cannot be empty")
        allowed=[i for i,d in enumerate(self.documents) if d.access_group in user_groups]
        if not allowed: return []
        q=self.vectorizer.transform([query]); scores=cosine_similarity(q,self.matrix[allowed]).ravel()
        ranked=sorted(zip(allowed,scores),key=lambda x:x[1],reverse=True)
        return [{"doc_id":self.documents[i].doc_id,"title":self.documents[i].title,
                 "snippet":self.documents[i].text[:240],"score":float(score)}
                for i,score in ranked[:top_k] if score>=min_score]

    def answer(self, query:str, user_groups:set[str])->dict:
        hits=self.retrieve(query,user_groups)
        if not hits:
            return {"answer":"Insufficient authorized evidence to answer. Please consult the approved runbook owner.",
                    "citations":[],"abstained":True}
        excerpts=" ".join(h["snippet"] for h in hits)
        return {"answer":"Retrieved operational guidance (verify the current approved procedure before acting): "+excerpts,
                "citations":[{"doc_id":h["doc_id"],"title":h["title"]} for h in hits],"abstained":False}

if __name__=="__main__":
    docs=[Document("RUN-001","Link degradation","For packet loss, verify interface counters, recent maintenance, and peer-link status before escalation.")]
    kb=TelecomKnowledgeBase(docs)
    print(kb.answer("How do I investigate packet loss?",{"engineering"}))
