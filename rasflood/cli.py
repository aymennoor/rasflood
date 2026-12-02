"""Command line: python -m rasflood <command> ...

Commands
  discharge  TABLE OBSERVED.csv              score a RAS Mapper reference-line table
  extent     DEPTH.tif WATER.tif [--domain shp] [--clear-band 2]
 res = connectivity.connectivity(args.depth, args.channel, touch=args.touch)
  exposure   ZONE.shp POP.tif DEPTH.tif [DEPTH.tif ...] [--crs EPSG:32643]
  hdf-inspect PLAN.hdf [--contains word]
  batch      CONFIG.yaml                      score every run in a config and write one CSV
"""
import argparse
import csv
import json
import sys

from . import connectivity, discharge, exposure, extent, hdf


def _batch(cfg_path):
    import yaml
    cfg = yaml.safe_load(open(cfg_path, encoding="utf-8"))
    obs = discharge.read_observed_csv(cfg["observed_discharge"]) if cfg.get("observed_discharge") else None
    dates = cfg.get("satellite_dates", {})
    rows = []
    for run in cfg["runs"]:
        row = {"run": run["name"]}
        if obs and run.get("discharge_table"):
            row.update(discharge.score(discharge.read_ras_table(run["discharge_table"]), obs))
        elif obs and run.get("plan_hdf"):
            row.update(discharge.score(hdf.reference_line_flow(run["plan_hdf"], run.get("reference_line")), obs))
        for date, depth in run.get("depth", {}).items():
            d = dates[date]
            r = extent.f_index(depth, d["water"], cfg.get("domain"), cfg.get("threshold", 0.3),
                               clear_band=d.get("clear_band"))
            row[f"F_{date}"] = r["F"]
            row[f"H_{date}"] = r["H"]
            row[f"FAR_{date}"] = r["FAR"]
        if run.get("connectivity_depth") and cfg.get("channel"):
            for k, v in connectivity.connectivity(run["connectivity_depth"], cfg["channel"],
                                                  cfg.get("threshold", 0.3)).items():
                row[f"conn_{k}"] = v
        rows.append(row)
        print(json.dumps(row, default=str), flush=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    out = cfg.get("output", "scores.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="rasflood", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("discharge"); a.add_argument("table"); a.add_argument("observed")
    a = sub.add_parser("extent"); a.add_argument("depth"); a.add_argument("water")
    a.add_argument("--domain"); a.add_argument("--clear-band", type=int); a.add_argument("--threshold", type=float, default=0.3)
    a = sub.add_parser("connect"); a.add_argument("depth"); a.add_argument("channel"); a.add_argument("--touch", action="store_true")
    a = sub.add_parser("exposure"); a.add_argument("zone"); a.add_argument("pop"); a.add_argument("depth", nargs="+")
    a.add_argument("--crs", default="EPSG:32643")
    a = sub.add_parser("hdf-inspect"); a.add_argument("plan"); a.add_argument("--contains")
    a = sub.add_parser("batch"); a.add_argument("config")
    args = p.parse_args(argv)

    if args.cmd == "discharge":
        res = discharge.score(discharge.read_ras_table(args.table), discharge.read_observed_csv(args.observed))
    elif args.cmd == "extent":
        res = extent.f_index(args.depth, args.water, args.domain, args.threshold, clear_band=args.clear_band)
    elif args.cmd == "connect":
        res = connectivity.connectivity(args.depth, args.channel, touch=args.touch)
    elif args.cmd == "exposure":
        res = exposure.people_exposed(args.zone, args.pop, args.depth, args.crs)
    elif args.cmd == "hdf-inspect":
        hdf.inspect(args.plan, args.contains); return
    else:
        _batch(args.config); return
    print(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    sys.exit(main())
