import unittest
import numpy as np
import pandas as pd
from dealer_repo_data import SERIES, MARKETS, aggregate

class DealerRepoTests(unittest.TestCase):
    def setUp(self):
        self.idx=pd.to_datetime(["2026-11-18","2026-11-25","2026-12-09"])
        self.raw=pd.DataFrame({s:[10.,12.,14.] if s.startswith("PDSORA") else [8.,9.,10.] for s in SERIES},index=self.idx)

    def test_totals_and_market_net(self):
        d=aggregate(self.raw)
        self.assertEqual(d.Repo.iloc[0],60)
        self.assertEqual(d["Reverse repo"].iloc[0],48)
        self.assertEqual(d["Net repo"].iloc[0],12)
        self.assertEqual(sum(d[f"Net | {m}"].iloc[0] for m in MARKETS),12)
        self.assertEqual(d["Repo / reverse repo"].iloc[0],1.25)
        self.assertEqual(d["Weekly change | Net repo"].iloc[1],6)

    def test_missing_components_and_missing_weeks(self):
        self.raw.loc[self.idx[1],"PDSORA-UBGUTSET"]=np.nan
        d=aggregate(self.raw)
        self.assertTrue(pd.isna(d.Repo.iloc[1]))
        self.assertTrue(pd.isna(d["Net repo"].iloc[1]))
        self.assertTrue(pd.isna(d["Weekly change | Net repo"].iloc[2]))
        self.assertEqual(d["Reverse repo"].iloc[1],54)

    def test_zero_reverse_repo_ratio(self):
        self.raw.loc[self.idx[0],[s for s in SERIES if s.startswith("PDSIRRA")]]=0
        self.assertTrue(pd.isna(aggregate(self.raw)["Repo / reverse repo"].iloc[0]))

if __name__=="__main__": unittest.main()
