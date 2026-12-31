"""Project TV2 aggregate metrics onto fixed Markdown columns. No label or receipt I/O."""
from math import isfinite

from tv1_data.qa import require
from tv2_ai import phase03_evaluate as ai

LEVELS = ("edge", "trip_plus0")
MODELS = ("B0", "tree")
TARGETS = ("travel_s", "heavy_s")
ERRORS = ("mae", "rmse")


def _check_groups(groups, split, level, total, fixture):
    """Each family partitions its own population. Never add across families."""
    area_b = split == "test_area"
    routes = {"B1", "B2", "B3"} if area_b else {f"S{i:02d}" for i in range(1, 11)}
    if fixture:
        routes = {"R0", "R1"}
    families = [
        {"motorcycle", "passenger"}, {"hour:06-08", "hour:16-18", "hour:other"},
        {"peak_regime:peak", "peak_regime:off_peak"}, {"day_type:weekday", "day_type:weekend"},
        {"area:B" if area_b else "area:A"}, routes,
    ]
    if level == "edge":
        families.append({"metres:<150", "metres:150-299", "metres:>=300"})
        if not fixture:
            families.append({"all_optional_missing"})
    require(set(groups) <= set.union(*families), "Unexpected group")
    require(routes <= set(groups), "Incomplete route coverage")
    for family in families:
        require(sum(groups[k]["tree"]["n"] for k in family & groups.keys()) == total,
                "Incomplete group coverage")


def _metrics(block):
    n = block["tree"]["n"]
    require(type(n) is int and n > 0 and type(block["B0"]["n"]) is int
            and n == block["B0"]["n"], "Unpaired samples")
    for target in TARGETS:
        for model in MODELS:
            m = block[model][target]
            require(all(type(m[k]) in (int, float) and isfinite(m[k])
                        for k in (*ERRORS, "bias")) and abs(m["bias"]) <= m["mae"] <= m["rmse"],
                    "Invalid metric")
        for metric in ERRORS:
            b0, tree = (block[m][target][metric] for m in MODELS)
            delta = round(tree - b0, 5)
            comparison = block["tree_vs_b0"][target][metric]
            require(comparison["tree_worse"] is (tree > b0)
                    and comparison["delta_tree_minus_b0"] == delta, "Inconsistent comparison")
            if tree > b0:
                yield dict(n=n, target=target, metric=metric, b0=b0, tree=tree,
                           delta_tree_minus_b0=delta)


def _row(*values):
    return "| " + " | ".join(f"{v:.5f}" if type(v) is float else str(v) for v in values) + " |"


def render_tables(splits, validation, *, fixture=False):
    """Only allow fixed keys, validated group names and numbers into the draft."""
    heading = "FIXTURE_ONLY · Chỉ kiểm thử" if fixture else "Bản nháp · Chờ Lai rà soát"
    overall = ["# " + heading, "", "Mô phỏng · Giây · Chuyến chỉ chấm +0 · Δ = cây − B0.", "",
               "| Tập | Cấp | Nhãn | N | MAE B0 | MAE cây | Δ MAE | RMSE B0 | RMSE cây | Δ RMSE | Bias B0 | Bias cây |",
               "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    drift = ["", "## Chênh lệch so với validation (tập đang xét trừ val)", "",
             "| Tập | Cấp | Nhãn | Δ MAE B0 | Δ MAE cây | Δ RMSE B0 | Δ RMSE cây |",
             "|---|---|---|---:|---:|---:|---:|"]
    losses = ["", "## Các trường hợp cây thua B0", "",
              "Một dòng cho mỗi chỉ số tăng. Các nhóm có thể trùng mẫu.", "",
              "| Tập | Cấp | Nhóm | N | Nhãn | Chỉ số | B0 | Cây | Δ |",
              "|---|---|---|---:|---|---|---:|---:|---:|"]
    counts = []
    for split in ai.HOLDOUT_SPLITS:
        data = splits[split]
        version = "fixture-dryrun-tree" if fixture else ai.VERSION
        require(data["unit"] == "seconds" and data["model_version"] == version, "Unexpected model or unit")
        changes = data["drift_vs_fixture_val" if fixture else "drift_vs_phase02_val"]
        expected = []
        for level in LEVELS:
            block = data[level]
            expected.extend(dict(level=level, group="OVERALL", **item) for item in _metrics(block))
            ref = validation[level if fixture or level == "edge" else "trip"]
            for target in TARGETS:
                values, diffs = [], []
                for metric in ERRORS:
                    pair = [block[m][target][metric] for m in MODELS]
                    values.extend([*pair, round(pair[1] - pair[0], 5)])
                    for model, cur in zip(MODELS, pair):
                        baseline = ref[model][target][metric]
                        d = changes[level][model][target][metric]
                        delta = round(cur - baseline, 5)
                        require((d["split"], d["val"], d["delta"]) == (cur, baseline, delta),
                                "Validation drift mismatch")
                        diffs.append(delta)
                overall.append(_row(split, level, target, block["tree"]["n"], *values,
                                    *(block[m][target]["bias"] for m in MODELS)))
                drift.append(_row(split, level, target, *diffs))
        for level in LEVELS:
            groups = data[level + "_groups"]
            _check_groups(groups, split, level, data[level]["tree"]["n"], fixture)
            for group, block in sorted(groups.items()):
                expected.extend(dict(level=level, group=group, **item) for item in _metrics(block))
        require(expected == data["tree_losses_vs_b0"], "Incomplete or inconsistent loss list")
        counts.append(f"{split} = {len(expected)}")
        for item in expected:
            losses.append(_row(split, item["level"], "`" + item["group"] + "`", item["n"],
                               item["target"], item["metric"], item["b0"], item["tree"],
                               item["delta_tree_minus_b0"]))
    return "\n".join([*overall, *drift, *losses, "", "Số dòng thua theo tập · " + " · ".join(counts), ""])


def write_summary(splits, validation, directory):
    content = render_tables(splits, validation)
    with (directory / "summary.md").open("x", encoding="utf-8", newline="\n") as out:
        out.write(content)
