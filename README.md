# rasflood

Small Python tools that score HEC-RAS 2D flood runs the way the Nowshera thesis does, so a new run can be checked in minutes instead of by hand in QGIS.

| Command | What it does | Thesis section |
|---|---|---|
| `discharge` | NSE, PBIAS, RMSE and peak of a reference-line flow table against observed readings | 3.5.1 |
| `extent` | F-index, hit rate and false-alarm ratio of a depth raster against a satellite water mask, inside the model domain and on cloud-free pixels | 3.5.2 |
| `connect` | Water deeper than 0.3 m split into patches connected to the river channel and isolated patches | 3.6.4 |
| `exposure` | People living in a zone and on its flooded part, from WorldPop, with each pixel's true area | 3.8.4 |
| `hdf-inspect` | Lists what is inside a HEC-RAS plan HDF file | — |
| `batch` | Runs all of the above for many runs from one YAML file and writes `scores.csv` | — |

All checks were run against the thesis data and reproduce its numbers (for example F = 0.744 on 29 August for the adopted FABDEM run, NSE = 0.978 for FAB_SwatLow, 971 isolated patches for the filled SRTM run).

## Install (Windows, once)

1. Install Python 3.11 or newer from python.org (tick "Add Python to PATH").
2. Open a terminal in this folder and run:

```
python -m pip install -r requirements.txt
```

If `rasterio` fails to install, install it with `conda install -c conda-forge rasterio` instead (QGIS's own Python also has it).

## Use

One run:

```
python -m rasflood discharge exports\FAB_refline.txt examples\observed_nowshera.csv
python -m rasflood extent exports\Depth_29AUG.tif data\optical_water_LS_20220829.tif --domain data\model_domain_utm.shp --clear-band 2
python -m rasflood connect exports\Depth_05SEP.tif data\ChannelMask_UTM43N_30m.tif
python -m rasflood exposure data\protected_strip.shp data\pop_clipp.tif exports\dmax_FAB_br27_f.tif exports\dmax_GLO_br27_f.tif
```

Many runs: copy `examples/config_example.yaml`, fill in your paths and run

```
python -m rasflood batch my_runs.yaml
```

The discharge table is the one you copy from RAS Mapper (reference line → table → copy): `index, 23Aug2022 1200, stage, flow`, one line per hour. Hour `2400` is read as midnight of the next day.

## Notes on the method

- A cell is wet when its depth exceeds 0.3 m. Depth rasters are put onto the satellite grid by nearest-neighbour resampling.
- `connect` uses 4-connected patches, as GDAL Polygonize does. By default a patch that only touches the channel counts as connected; add `--overlap` to require overlap.
- `exposure` samples the zone on a 3 m grid, so cells cut by the zone boundary are counted by the part inside.

## Next steps

1. **Read results straight from the plan HDF.** `rasflood.hdf.reference_line_flow()` already looks for the reference-line flow in a plan file (`*.p09.hdf`), which would remove the copy-paste step. It has not been tested on your files yet: run `python -m rasflood hdf-inspect Nowshera.p09.hdf --contains Reference` once and send the output, and the paths can be fixed for HEC-RAS 7.
2. **Depth maps from the HDF.** The same file holds the depth of every mesh cell at every output time. Reading it directly would remove the RAS Mapper export for each date.
3. **Run plans from Python.** HEC-RAS on Windows can be driven through its COM interface (or with the `ras-commander` package), so a batch of plans could be set up and run without clicking through the GUI.
