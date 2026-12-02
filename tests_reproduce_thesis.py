"""Checks that the package reproduces numbers already in the thesis. Run: python tests_reproduce_thesis.py DATA_DIR"""
import sys, os
from rasflood import discharge, extent, connectivity
D = sys.argv[1]
j = lambda f: os.path.join(D, f)
obs = discharge.read_observed_csv("examples/observed_nowshera.csv")
assert discharge.score(discharge.read_ras_table(j("FAB_SwatLow_refline.txt")), obs)["NSE"] == 0.978
assert extent.f_index(j("Depth_29aug-lag12_ch5m.tif"), j("optical_water_LS_20220829.tif"),
                      j("model_domain_utm.shp"), clear_band=2)["F"] == 0.744
assert connectivity.connectivity(j("Depth_05SEP_SRTM_filled.tif"), j("ChannelMask_UTM43N_30m.tif"))["isolated_patches"] == 971
print("all checks passed")
