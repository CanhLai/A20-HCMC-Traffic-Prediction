"""Reproducible synthetic directed-network pilot. Run from A20-7ngay."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from shared.contract import DATA_COLS, EDGE_COLS, FEATURE_PROFILE, MODES, SPLITS, VERSION, feature_keys
from shared.route_adapter import build_request

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_csv(path, columns, records):
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def noise(seed, *keys):
    """Stateless deterministic U[0,1); never keyed by route or iteration order."""
    payload = json.dumps([seed, *keys], separators=(",", ":")).encode()
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big") / 2**64


def network(version):
    edges, topology, routes = {}, {}, {}
    # Abstract coordinates, NOT streets or place names. B is spatially separate.
    shape = {"s": (0, 0), "j": (.002, 0), "u": (.004, 0),
             "v": (.003, .002), "t": (.006, 0)}
    links = [("s", "j"), ("j", "u"), ("u", "t"), ("j", "v"), ("v", "u")]
    for area, offset in (("A", 0.0), ("B", 1.0)):
        nodes = {n: [x + offset, y + offset] for n, (x, y) in shape.items()}
        for a, b in links + [(b, a) for a, b in links]:
            eid = f"{area}:{a}>{b}"
            raw = dict(schema=VERSION, source_kind="fixture", network_version=version,
                       mode="motorcycle", as_of="2026-01-05T00:00:00+07:00", reference="R0",
                       routes=[dict(route_id="R0", allowed_modes=list(MODES),
                                    geometry=dict(type="LineString", coordinates=[nodes[a], nodes[b]]))])
            normalized = build_request(raw)
            if len(normalized["edges"]) != 1:
                raise ValueError("Synthetic topology expects one segment per link")
            edge = next(iter(normalized["edges"].values()))
            edges[eid] = dict(edge, edge_id=eid, area=area)
            topology[eid] = dict(start=a, end=b, coordinates=[nodes[a], nodes[b]])
        routes[area] = {"R0": [f"{area}:{a}>{b}" for a, b in links[:3]],
                        "R1": [f"{area}:{a}>{b}" for a, b in [links[0], links[3], links[4], links[2]]]}
    return edges, topology, routes


def speed_kmh(edge, mode, now, seed, cfg, stress=False):
    """One shared area/day/time field plus a smaller edge-local component."""
    seconds = now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6
    slot = int(seconds // cfg["state_bin_seconds"])
    minute = (slot + .5) * cfg["state_bin_seconds"] / 60
    peak = max(math.exp(-((minute - 450) / 70)**2), math.exp(-((minute - 1050) / 85)**2))
    day = now.date().isoformat()
    common = noise(seed, edge["area"], day)
    local = noise(seed, edge["edge_id"], day, slot)
    wave = .10 * math.sin(2 * math.pi * minute / 180 + common * 2 * math.pi)
    load = (1.05 + .35 * common) * peak * (.8 if now.weekday() >= 5 else 1)
    load += wave + .08 * (local - .5)
    if stress:
        load += cfg["stress_load"]
    ratio = max(.12, min(1, 1 - .69 * load))
    return cfg["free_speed_kmh"][mode] * ratio


def simulate(edge, mode, entry, seed, cfg, stress=False):
    """Integrate distance at constant speed within each five-minute state bin."""
    remaining = float(edge["length_m"])
    now, travel, heavy = entry, 0.0, 0.0
    while remaining > 1e-8:
        speed = speed_kmh(edge, mode, now, seed, cfg, stress)
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elapsed = (now - midnight).total_seconds()
        size = cfg["state_bin_seconds"]
        boundary = midnight + timedelta(seconds=(int(elapsed // size) + 1) * size)
        seconds = min(remaining / (speed / 3.6), (boundary - now).total_seconds())
        remaining -= seconds * speed / 3.6
        travel += seconds
        if speed <= cfg["heavy_threshold_kmh"]:
            heavy += seconds
        now += timedelta(seconds=seconds)
    return round(travel, 6), round(min(heavy, travel), 6)


def validate_config(cfg):
    for schedule in ("pilot_days", "full_days"):
        if set(cfg[schedule]) != set(SPLITS) or any(type(n) is not int or n < 1 for n in cfg[schedule].values()):
            raise ValueError("Each split needs a positive integer day count")
    minutes = cfg["departure_minutes"]
    if not minutes or len(set(minutes)) != len(minutes) or any(type(m) is not int or not 0 <= m < 1440 for m in minutes):
        raise ValueError("Departure minutes must be unique integers in [0,1440)")
    size = cfg["state_bin_seconds"]
    if type(size) is not int or size <= 0 or 86400 % size:
        raise ValueError("State bin must divide a day")
    for n in [cfg["heavy_threshold_kmh"], *cfg["free_speed_kmh"].values()]:
        if not math.isfinite(n) or n <= 0:
            raise ValueError("Speeds must be finite and positive")
    if set(cfg["free_speed_kmh"]) != set(MODES) or not math.isfinite(cfg["stress_load"]) or cfg["stress_load"] < 0:
        raise ValueError("Invalid modes or stress load")
    datetime.strptime(cfg["start_date"], "%Y-%m-%d")


def generate(out, seed=120, full=False, config_path=HERE / "config.json"):
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    validate_config(cfg)
    version = cfg["generator_version"]
    edges, topology, routes = network(version)
    rows, windows = [], {}
    day_index = 0
    start = datetime.fromisoformat(cfg["start_date"] + "T00:00:00+07:00")
    for split in SPLITS:
        count = cfg["full_days" if full else "pilot_days"][split]
        windows[split] = []
        area = "B" if split == "test_area" else "A"
        for _ in range(count):
            day = start + timedelta(days=day_index)
            windows[split].append(day.date().isoformat())
            run = f"seed{seed}:{area}:{day.date()}:{split}"
            for minute in cfg["departure_minutes"]:
                departure = day + timedelta(minutes=minute)
                for mode in MODES:
                    pair = f"{run}:{minute}:{mode}"
                    for rid, edge_ids in routes[area].items():
                        entry = departure
                        for seq, eid in enumerate(edge_ids):
                            travel, heavy = simulate(edges[eid], mode, entry, seed, cfg, split == "stress")
                            rows.append(dict(network_version=version, run_id=run, split=split,
                                             pair_id=pair, mode=mode, depart_at=departure.isoformat(),
                                             route_id=rid, seq=seq, edge_id=eid, entered_at=entry.isoformat(),
                                             travel_s=travel, heavy_s=heavy))
                            entry += timedelta(seconds=travel)
                        if entry.date() != departure.date():
                            raise ValueError("Traversal crossed date boundary; move departure earlier")
            day_index += 1
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "edges.csv", EDGE_COLS, edges.values())
    write_csv(out / "traversals.csv", DATA_COLS, rows)
    # Safe development handoff excludes both holdouts and stress labels.
    write_csv(out / "development.csv", DATA_COLS, (r for r in rows if r["split"] in ("train", "val", "cal")))
    write_csv(out / "examples.csv", DATA_COLS, rows[:10])
    save_json(out / "topology.json", dict(edges=topology, routes=routes))
    files = ("edges.csv", "traversals.csv", "development.csv", "examples.csv", "topology.json")
    manifest = dict(schema=VERSION, source="synthetic", fixture=False, feature_profile=FEATURE_PROFILE,
                    feature_order=list(feature_keys()), network_version=version, seed=seed,
                    size="full" if full else "pilot", config=cfg,
                    geometry_source="Authored abstract directed network A/B; no real streets or routing provider",
                    geometry_rights="Generated locally by this code; no third-party map/API extract",
                    coordinates_note="WGS84-shaped abstract coordinates near (0,0) and (1,1); not HCMC coverage",
                    labels=dict(travel_s="Integral of distance/speed across state bins, seconds",
                                heavy_s="Seconds within traversal with simulated speed <= heavy_threshold_kmh",
                                api_eta_used=False),
                    state_model="Area/day/time common load plus small edge noise; no route ID in state or labels",
                    time_windows=windows, counts=dict(edges=len(edges), traversals=len(rows),
                    pairs=len({r['pair_id'] for r in rows}), by_split=dict(Counter(r['split'] for r in rows)),
                    by_mode=dict(Counter(r['mode'] for r in rows))),
                    holdouts="traversals.csv is local Data-owner only; hand development.csv to AI before model lock",
                    limitations=["Synthetic pilot only; no measured traffic or verified vehicle access",
                                 "Small artificial topology; no claim of real-world predictive accuracy"],
                    sha256={name: digest(out / name) for name in files},
                    implementation_sha256={"generate.py": digest(__file__), "config.json": digest(config_path),
                                           "shared/contract.py": digest(HERE.parent / "shared/contract.py"),
                                           "shared/route_adapter.py": digest(HERE.parent / "shared/route_adapter.py")})
    save_json(out / "manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=120)
    parser.add_argument("--out", type=Path, default=HERE / "pilot")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--config", type=Path, default=HERE / "config.json")
    args = parser.parse_args()
    result = generate(args.out, args.seed, args.full, args.config)
    print(json.dumps(result["counts"], indent=2))


if __name__ == "__main__":
    main()
