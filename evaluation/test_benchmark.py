import unittest
from collections import Counter
import benchmark as b


class BenchmarkTests(unittest.TestCase):
    def test_sets(self):
        for name in b.SETS:
            rows = b.cases(name)
            self.assertEqual(len({r['id'] for r in rows}),30)
            self.assertEqual(Counter(r['type'] for r in rows),
                             dict(fact=8,multi=7,summary=6,paraphrase=5,unknown=4))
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

    def test_reference_coverage(self):
        self.assertEqual(set(b.SETS), {'nv'})
        refs = b.read('evaluation/nv-references.json')
        self.assertEqual(set(refs), {r['id'] for r in b.cases('nv') if r['time_windows']})
        self.assertEqual(len(refs), 26)

    def test_each_half_has_two_unknowns(self):
        rows = b.cases('nv')
        self.assertEqual([r['id'] for r in rows], [f'nv{i}' for i in range(1,31)])
        for group in (rows[:15],rows[15:]):
            self.assertEqual(sum(not r['time_windows'] for r in group),2)
