import unittest
from collect import classify,parse_gcn,record,update
class Tests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify('GRB 260101'), 'GRB')
        self.assertEqual(classify('Protostar observation'), 'Protostars')
        self.assertIsNone(classify('Unknown'))
    def test_baseline_and_dedup(self):
        s={}
        a=record('GCN','1','GRB','GRB','circular','https://gcn.nasa.gov/circulars/1',{})
        b=dict(a,id='GCN:2')
        self.assertTrue(update(s,'GCN',[a]))
        self.assertFalse(s.get('pending'))
        self.assertFalse(update(s,'GCN',[a,b,b]))
        self.assertEqual(len(s['pending']),1)
        self.assertEqual(len(s['records']),2)
    def test_parse(self):
        x=parse_gcn('<a href="/circulars/123">GRB 260101</a>')
        self.assertEqual(x[0]['id'],'GCN:123')
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_gcn('<html>error</html>')
if __name__=='__main__': unittest.main()
