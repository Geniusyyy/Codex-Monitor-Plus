import unittest
from MonitorPlus.pricing import calculate, amount

class PricingTest(unittest.TestCase):
    def test_switch_and_duplicate(self):
        a=('1','gpt-6.3-astra','a',(1000,500,100),(1000,500,100))
        b=('2','gpt-6.2-sol','b',(2000,1000,200),(1000,500,100))
        result=calculate([a,a,b])
        self.assertAlmostEqual(result['usd'],.01025)
        self.assertAlmostEqual(result['turn'],.00205)
        self.assertAlmostEqual(result['saved'],.00475)

    def test_missing(self):
        self.assertIsNone(amount('unknown',(1,0,0)))
