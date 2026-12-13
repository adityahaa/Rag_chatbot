"""Pretrained local embeddings, BM25 and equal-weight reciprocal rank fusion."""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from pathlib import Path
import math, re, threading, os, hashlib, sqlite3
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
MODEL_PATH=ROOT/'models'/'minilm'
MODEL_ID='sentence-transformers/all-MiniLM-L6-v2'
_MODEL_LOCK=threading.Lock()

def tokens(text):
    return re.findall(r'[\w]+',text.lower())

@lru_cache(maxsize=1)
def encoder():
    if not (MODEL_PATH/'config.json').exists():
        raise RuntimeError('Local semantic model missing. Run Setup.ps1 (or scripts/prepare_models.py). Choose Keyword to work without it.')
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(2)
    return SentenceTransformer(str(MODEL_PATH),device='cpu',local_files_only=True,trust_remote_code=False)

def encode(texts):
    with _MODEL_LOCK:
        return encoder().encode(texts,normalize_embeddings=True,show_progress_bar=False,batch_size=32)

class Index:
    def __init__(self,chunks,semantic=True,cache=None,persistent=False):
        self.chunks=chunks
        self.terms=[Counter(tokens(c['product']+' '+c['text'])) for c in chunks]
        self.length=np.array([sum(t.values()) for t in self.terms],dtype=float)
        self.avg=float(self.length.mean()) if len(self.length) else 1
        self.df=Counter(t for terms in self.terms for t in terms)
        self.vectors=None
        self.queries={}
        if semantic and chunks:
            cache={} if cache is None else cache
            new=[c for c in chunks if c['id'] not in cache]
            if new:
                texts=[c['product']+' '+c['text'] for c in new]
                vectors=cached_vectors(texts) if persistent or os.getenv('DL_CACHE')=='1' else encode(texts)
                cache.update(zip([c['id'] for c in new],vectors))
            self.vectors=np.stack([cache[c['id']] for c in chunks])

    def keyword_scores(self,query):
        scores=np.zeros(len(self.chunks))
        for term in set(tokens(query)):
            n=self.df.get(term,0)
            idf=math.log(1+(len(self.chunks)-n+.5)/(n+.5))
            tf=np.array([t.get(term,0) for t in self.terms],dtype=float)
            scores += idf*tf*2.5/(tf+1.5*(.25+.75*self.length/(self.avg or 1)))
        return scores

    def search(self,query,k=3,method='hybrid',ids=None):
        if method not in ('semantic','keyword','hybrid'):
            raise ValueError('Unknown retrieval method.')
        if not self.chunks:
            return []
        lex=self.keyword_scores(query)
        if method != 'keyword':
            if self.vectors is None:
                raise RuntimeError('Semantic index is unavailable; explicitly select Keyword or prepare the local model.')
            if query not in self.queries:
                if len(self.queries)>=32: self.queries.clear()
                self.queries[query]=encode([query])[0]
            dense=self.vectors @ self.queries[query]
        if method=='semantic':
            scores=dense
        elif method=='keyword':
            scores=lex
        else:
            scores=np.zeros(len(self.chunks))
            # RRF includes ranks from both methods over the same corpus; ties stable by input order.
            for values in (dense,lex):
                for rank,i in enumerate(np.argsort(-values,kind='stable')):
                    scores[i]+=1/(60+rank+1)
        chosen=[i for i in np.argsort(-scores,kind='stable') if ids is None or self.chunks[i]['doc_id'] in ids][:k]
        return [dict(self.chunks[i],retrieval_score=float(scores[i]),method=method) for i in chosen]


def cached_vectors(texts):
    path=ROOT/'.cache'
    path.mkdir(exist_ok=True)
    keys=[hashlib.sha256((MODEL_ID+'-v2'+t).encode()).hexdigest() for t in texts]
    db=sqlite3.connect(path/'vectors.sqlite')
    try:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS embeddings(key TEXT PRIMARY KEY,v BLOB)')
            saved={k:np.frombuffer(v,dtype=np.float32) for k,v in db.execute('SELECT key,v FROM embeddings') if len(v)==1536}
            missing={k:t for k,t in zip(keys,texts) if k not in saved}
            if missing:
                saved.update(zip(missing,encode(list(missing.values()))))
                db.executemany('INSERT OR REPLACE INTO embeddings VALUES (?,?)',[(k,saved[k].tobytes()) for k in missing])
                db.execute('DELETE FROM embeddings WHERE rowid NOT IN (SELECT rowid FROM embeddings ORDER BY rowid DESC LIMIT 10000)')
            return [saved[k] for k in keys]
    finally:
        db.close()
