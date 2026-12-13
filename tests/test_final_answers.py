from decisionlens.qa import answer
from decisionlens.documents import parse_document,chunk_documents
from decisionlens.retrieval import Index
from decisionlens.server import Question

def ask(q,b='3 m'):
    docs=[parse_document('North.txt',b'Height: 4 m'),parse_document('South.txt',('Height: '+b).encode())]
    return answer(Index(chunk_documents(docs),semantic=False),q,'keyword',budget=6)

def test_direction_and_units():
    q='Which has higher height, North or South?'
    assert 'Higher value: North.txt' in ask(q)['text']
    assert 'Higher value:' not in ask(q,'20 cm')['text']

def test_abstain_qualifier():
    assert not ask('North height restriction waiver?')['rows']
    assert not ask('What height fits my requirements?')['rows']
    assert ask('North height')['rows']

def test_default():
    q=Question(query='height')
    assert (q.method,q.k)==('hybrid',6)
