import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import benchmark as b


class BenchmarkTests(unittest.TestCase):
    def test_sets(self):
        for name in b.SETS:
            rows = b.cases(name)
            self.assertEqual(len({r['id'] for r in rows}),15)
            self.assertEqual(Counter(r['type'] for r in rows),
                             dict(fact=4,multi=4,summary=3,paraphrase=2,unknown=2))
            for r in rows:
                self.assertEqual(bool(r['time_windows']),r['type']!='unknown')
                self.assertTrue(r['reference'])

    def test_notes(self):
        claim = dict(claim='approved',reason='vote',ids=['a'],supported=True)
        data = dict(covered={'x':'excerpt'},facts=[claim,dict(claim,supported=False,ids=[])])
        self.assertEqual(b.notes_score(data,dict(x=1,y=2),dict(a='vote')),[.5,.5])
        with self.assertRaises(ValueError):
            b.notes_score(data,dict(x=1),{})

    def test_ranks(self):
        scores = b.measure([{'a'},{'b'}],['c','a','a'],[])
        self.assertEqual(scores['recall_at_10'],.5)
        self.assertEqual(scores['mrr_at_10'],.5)

    def test_incomplete(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            b.report(root)
            self.assertIn('0/39',(root/'scores.md').read_text('utf8'))
