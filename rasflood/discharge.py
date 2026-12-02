"""Discharge scoring: read a HEC-RAS reference-line table and score it against observations."""
import csv
import datetime as dt
import math


def _parse_ras_time(text):
    """'23Aug2022 1200' -> datetime; hour '2400' rolls to the next day."""
    day, hhmm = text.split()
    return dt.datetime.strptime(day, "%d%b%Y") + dt.timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[2:4]))


def read_ras_table(path):
    """Read a table copied from RAS Mapper (index, date time, stage, flow per line, tab-separated).

    Returns {datetime: flow}. Lines that do not parse are skipped, so headers can stay in the file.
    """
    series = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = [p for p in line.strip().split("\t") if p]
            if len(parts) < 3:
                continue
            try:
                series[_parse_ras_time(parts[-3])] = float(parts[-1])
            except (ValueError, IndexError):
                continue
    if not series:
        raise ValueError(f"No rows parsed from {path}; expected 'index<TAB>23Aug2022 1200<TAB>stage<TAB>flow'.")
    return series


def read_observed_csv(path):
    """Observed discharge as CSV with columns 'datetime' (ISO, e.g. 2022-08-28 19:00) and 'flow'."""
    obs = []
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            obs.append((dt.datetime.fromisoformat(row["datetime"].strip()), float(row["flow"])))
    return obs


def score(model, observed, max_gap_hours=1.0):
    """NSE, PBIAS (%), RMSE and peak of a modelled series against observed (time, flow) pairs.

    Each observation is matched with the nearest model time; observations further than
    max_gap_hours from any model time are ignored.
    """
    times = sorted(model)
    pairs = []
    for t, o in observed:
        nearest = min(times, key=lambda k: abs(k - t))
        if abs((nearest - t).total_seconds()) <= max_gap_hours * 3600:
            pairs.append((o, model[nearest]))
    if len(pairs) < 2:
        raise ValueError("Fewer than two observations fall inside the model period.")
    obs_mean = sum(o for o, _ in pairs) / len(pairs)
    nse = 1 - sum((o - m) ** 2 for o, m in pairs) / sum((o - obs_mean) ** 2 for o, _ in pairs)
    pbias = 100 * sum(m - o for o, m in pairs) / sum(o for o, _ in pairs)
    rmse = math.sqrt(sum((m - o) ** 2 for o, m in pairs) / len(pairs))
    peak_time = max(model, key=model.get)
    return {"n_obs": len(pairs), "NSE": round(nse, 3), "PBIAS": round(pbias, 1), "RMSE": round(rmse),
            "peak": round(model[peak_time]), "peak_time": peak_time.strftime("%Y-%m-%d %H:%M")}
