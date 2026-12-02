"""Read results straight from a HEC-RAS plan HDF file (e.g. Project.p09.hdf).

The layout of these files differs a little between HEC-RAS versions, so this module finds things
by searching the file rather than assuming fixed paths. Start with `inspect()` on one of your own
plan files to see what is there.
"""
import datetime as dt

import h5py
import numpy as np


def inspect(path, contains=None, max_items=200):
    """Print the datasets in an HDF file (path, shape), optionally only those whose path contains a word."""
    found = []

    def visit(name, obj):
        if isinstance(obj, h5py.Dataset) and (contains is None or contains.lower() in name.lower()):
            found.append((name, obj.shape))

    with h5py.File(path, "r") as f:
        f.visititems(visit)
    for name, shape in found[:max_items]:
        print(f"{name}  {shape}")
    if len(found) > max_items:
        print(f"... {len(found) - max_items} more")
    return found


def _times(f):
    """Output times of the unsteady results, as datetimes."""
    for name in ("Time Date Stamp", "Time Date Stamp (ms)"):
        hits = []
        f.visititems(lambda n, o: hits.append(n) if isinstance(o, h5py.Dataset) and n.endswith(name)
                     and "Unsteady Time Series" in n else None)
        if hits:
            raw = f[hits[0]][()]
            out = []
            for v in raw:
                s = v.decode() if isinstance(v, bytes) else str(v)
                for fmt in ("%d%b%Y %H:%M:%S", "%d%b%Y %H:%M:%S:%f", "%d%b%Y %H%M"):
                    try:
                        out.append(dt.datetime.strptime(s.strip().replace(" 24:", " 00:"), fmt))
                        break
                    except ValueError:
                        continue
            if len(out) == len(raw):
                return out
    raise KeyError("No 'Time Date Stamp' dataset found under Unsteady Time Series.")


def reference_line_flow(path, line_name=None):
    """Flow time series of a reference line, as {datetime: flow}.

    Looks for datasets under '.../Unsteady Time Series/Reference Lines/...' whose path contains
    'Flow'. If the file holds several lines, give line_name (as named in RAS Mapper).
    """
    with h5py.File(path, "r") as f:
        times = _times(f)
        cands = []
        f.visititems(lambda n, o: cands.append(n) if isinstance(o, h5py.Dataset)
                     and "Reference Lines" in n and n.split("/")[-1].lower().startswith("flow") else None)
        if not cands:
            raise KeyError("No reference-line flow dataset found; run inspect(path, 'Reference') to look.")
        ds = f[cands[0]]
        data = ds[()]
        if data.ndim == 1:
            series = data
        else:
            names = None
            for key in ("Name", "Names", "Reference Line Names"):
                parent = ds.parent
                if key in parent:
                    names = [x.decode() if isinstance(x, bytes) else str(x) for x in np.ravel(parent[key][()])]
                    break
            if names is None:
                names = [str(i) for i in range(data.shape[1])]
            idx = 0 if line_name is None else [n.strip() for n in names].index(line_name)
            series = data[:, idx]
    return dict(zip(times, map(float, series)))
