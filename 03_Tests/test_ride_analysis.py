from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"02_Analysis"))
from ride_analysis import quality, uniform, welch_psd, band_metrics, band_rms_trace, progress, select_range

class RideTests(unittest.TestCase):
    def setUp(self):
        self.fs = 64
        self.t = np.arange(64*32)/64
        self.x = 2*np.sin(2*np.pi*5*self.t)

    def test_known_frequency_and_amplitude(self):
        f,p,n = welch_psd(self.x,self.fs)
        rms,peak = band_metrics(f,p,(1,15))
        self.assertAlmostEqual(peak,5,places=6)
        self.assertAlmostEqual(rms,np.sqrt(2),places=5)
        self.assertGreater(n,1)

    def test_constant_removal(self):
        f,p,_ = welch_psd(np.ones_like(self.t),self.fs)
        self.assertLess(np.max(p),1e-12)

    def test_matching_laps(self):
        f,p,_ = welch_psd(self.x,self.fs)
        _,p2,_ = welch_psd(self.x,self.fs)
        np.testing.assert_array_equal(p,p2)

    def test_gain(self):
        f,p,_ = welch_psd(self.x,self.fs)
        _,p2,_ = welch_psd(2*self.x,self.fs)
        np.testing.assert_allclose(p2,4*p,atol=1e-12)

    def test_moving_band_rms(self):
        rms = band_rms_trace(self.x,self.fs,(1,15),2)
        self.assertAlmostEqual(np.nanmedian(rms),np.sqrt(2),places=2)
        self.assertTrue(np.isnan(rms[0]))

    def test_timestamp_gap(self):
        df = pd.DataFrame({"time_s":self.t,"x":self.x}).drop(index=range(10,20))
        with self.assertRaises(ValueError):
            uniform(df,["x"],self.fs)

    def test_duplicate_timestamp(self):
        df = pd.DataFrame({"time_s":np.r_[self.t,self.t[-1]]})
        with self.assertRaises(ValueError):
            quality(df)

    def test_uniform_sampling(self):
        df=pd.DataFrame({"time_s":self.t,"x":self.x})
        np.testing.assert_allclose(uniform(df,["x"],self.fs).x,self.x)

    def test_reference_laps(self):
        laps = sorted((ROOT/"01_Inputs"/"Reference").glob("Spa_Lap_*.parquet"))
        self.assertEqual(len(laps),4)
        for path in laps:
            df=pd.read_parquet(path)
            q=quality(df)
            self.assertTrue(60<q["median_fs_hz"]<70)
            self.assertEqual(progress(df)[1],"distance")
            part=select_range(df,(20,40))
            self.assertGreater(len(part),1000)
            u=uniform(part,["heave_proxy_mm"],q["median_fs_hz"])
            self.assertTrue(np.isfinite(u.heave_proxy_mm).all())

if __name__=="__main__":
    unittest.main()
