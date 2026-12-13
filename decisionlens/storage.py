"""Local opt-in snapshot. Only a matching browser cookie can restore it."""
import json,sqlite3,hashlib,time
from contextlib import closing
from pathlib import Path
DB=Path(__file__).resolve().parents[1]/'.cache'/'library.sqlite'
def store(token,action,data=None):
    DB.parent.mkdir(exist_ok=True)
    key=hashlib.sha256(token.encode()).hexdigest()
    with closing(sqlite3.connect(DB,timeout=3)) as db,db:
        db.execute('CREATE TABLE IF NOT EXISTS libraries(id TEXT PRIMARY KEY, expires REAL, data TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS votes(id TEXT PRIMARY KEY, value INTEGER)')
        db.execute('DELETE FROM libraries WHERE expires<?',(time.time(),))
        if action=='save':
            db.execute('INSERT OR REPLACE INTO libraries VALUES(?,?,?)',(key,time.time()+604800,json.dumps(data,ensure_ascii=False)))
        elif action=='delete':db.execute('DELETE FROM libraries WHERE id=?',(key,))
        elif action=='vote':
            db.execute('INSERT OR REPLACE INTO votes VALUES(?,?)',(key,data))
        else:
            row=db.execute('SELECT data FROM libraries WHERE id=?',(key,)).fetchone()
            return json.loads(row[0]) if row else None