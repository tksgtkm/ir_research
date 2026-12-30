import pytest

from ir_research.models import Dataset, Document, Qrel, Query

DOC = Document("d1", "文書")
QUERY = Query("q1", "検索")
QREL = Qrel("q1", "d1", 1)


@pytest.mark.parametrize(
    "documents, queries, qrels",
    [
        ((DOC, DOC), (QUERY,), ()),
        ((DOC,), (QUERY, QUERY), ()),
        ((Document(" ", "text"),), (QUERY,), ()),
        ((DOC,), (QUERY,), (QREL, QREL)),
        ((DOC,), (QUERY,), (Qrel("q2", "d1", 1),)),
        ((DOC,), (QUERY,), (Qrel("q1", "d2", 1),)),
    ],
)
def test_invalid_dataset(documents, queries, qrels):
    with pytest.raises(ValueError):
        Dataset(documents, queries, qrels)
