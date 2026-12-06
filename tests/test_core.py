import unittest, sys, itertools
from pathlib import Path
from fractions import Fraction as Q
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from certification import minimum_range, coupled_local_range, fixed_path

class CoreTests(unittest.TestCase):
    def test_interval_clipping_exhaustive_integer_boxes(self):
        boxes=list(itertools.combinations_with_replacement(range(4),2))
        for intervals in itertools.product(boxes,repeat=3):
            actual,vec=minimum_range(intervals)
            expected=min(max(v)-min(v) for v in itertools.product(*(range(l,u+1) for l,u in intervals)))
            self.assertEqual(actual,expected)
            self.assertTrue(all(l<=v<=u for (l,u),v in zip(intervals,vec)))
    def test_coupled_fixed_prefix(self):
        w,vec=coupled_local_range([1,2],[2,1],2,'1/4')
        self.assertEqual(w,Q(1,4)); self.assertEqual(max(vec)-min(vec),w)
    def test_first_crossing_counterexample(self):
        rows={'A':[1,2,1],'B':[1,1,3],'C':[1,1,1],'D':[1,1,1]}
        r=fixed_path(rows,('A','B'),['A','B','C','D'],['1/3']*3,[0,1,2]); self.assertEqual(r['first'],(1,Q(1,3),0));self.assertEqual(r['full'],-Q(1,3));self.assertEqual(r['status'],'WRONG_OR_TIE_INVALID')
        rows['D']=[1,1,3];r=fixed_path(rows,('A','B'),['C','D'],['1/3']*3,[0,1,2]); self.assertEqual(r['first'][0],2);self.assertEqual(r['status'],'RECORDED_SIGN_AGREES')
    def test_strict_equality_and_tie(self):
        rows={'A':[1,2,1],'B':[1,1,2],'C':[1,1,1],'D':[1,1,2]}
        r=fixed_path(rows,('A','B'),['C','D'],['1/3']*3,[0,1,2]);self.assertEqual(r['status'],'NO_ACCEPTANCE')
        rows['D']=[1,1,1];self.assertEqual(fixed_path(rows,('A','B'),['C','D'],['1/3']*3,[0,1,2])['status'],'WRONG_OR_TIE_INVALID')
    def test_validation(self):
        with self.assertRaises(ValueError):minimum_range([(1,0),(0,1)])
        with self.assertRaises(ValueError):coupled_local_range([1],[1],0,0)

if __name__=='__main__':unittest.main()
