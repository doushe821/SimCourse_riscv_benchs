import re
from dataclasses import dataclass
from typing import Dict, Any


# -------------------------
# Config Structures
# -------------------------

@dataclass
class BranchPredictorConfig:
    type: str
    params: Dict[str, Any]


@dataclass
class L1DCacheConfig:
    size: str
    assoc: int = None
    replacement_policy: str = None
    params: Dict[str, Any] = None


@dataclass
class Gem5Config:
    branch_pred: BranchPredictorConfig
    l1d_cache: L1DCacheConfig


@dataclass
class Gem5Stats:
    ipc: float
    cmr: float
    avg_miss_latency: float
    mpki: float
    flush_per_1000: float


@dataclass
class Gem5Result:
    stats: Gem5Stats
    config: Gem5Config


# -------------------------
# Parsing helpers
# -------------------------

def parse_stats_file(stats_file: str) -> Dict[str, float]:
    stats = {}
    pattern = re.compile(r"^([\w\.\:]+)\s+([-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?\d+)?)")

    with open(stats_file, "r") as f:
        for line in f:
            match = pattern.match(line.strip())
            if match:
                key, val = match.groups()
                stats[key] = float(val)

    return stats


def parse_config_file(config_file: str) -> Dict[str, Dict[str, str]]:
    config = {}
    current_section = None

    with open(config_file, "r") as f:
        for line in f:
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            if line.startswith("[") and line.endswith("]"):
                current_section = line[1:-1]
                config[current_section] = {}
            else:
                if current_section and "=" in line:
                    k, v = line.split("=", 1)
                    config[current_section][k.strip()] = v.strip()

    return config


# -------------------------
# Metric computation
# -------------------------

def compute_metrics(stats: Dict[str, float]) -> Gem5Stats:
    # --- Required stats (may need adaptation for your setup) ---
    instructions = stats.get("simInsts", 0)
    cycles = stats.get("system.cpu.numCycles", 1)

    ipc = stats.get("system.cpu.ipc", 0)

    # L1D cache miss rate
    cmr = stats.get("system.cpu.dcache.overallMissRate::total", 0)
    # L1D miss latency (avg) TODO
    avg_miss_latency = stats.get("system.cpu.dcache.overallAvgMissLatency::total", 0)

    # Branch mispredictions
    mispred = stats.get("system.cpu.branchPred.condIncorrect", 0)
    mpki = (mispred / instructions) * 1000 if instructions else 0

    # Flushes (squashed instructions)
    flushed = stats.get("system.cpu.commit.commitSquashedInsts", 0)
    flush_per_1000 = (flushed / instructions) * 1000 if instructions else 0

    return Gem5Stats(
        ipc=ipc,
        cmr=cmr,
        avg_miss_latency=avg_miss_latency,
        mpki=mpki,
        flush_per_1000=flush_per_1000,
    )


# -------------------------
# Config extraction
# -------------------------

def extract_branch_predictor(config: Dict[str, Dict[str, str]]) -> BranchPredictorConfig:
    for section, params in config.items():
        if "branchPred" in section:
            return BranchPredictorConfig(
                type=params.get("type", "unknown"),
                params=params
            )
    return BranchPredictorConfig(type="unknown", params={})


def extract_l1d_cache(config: Dict[str, Dict[str, str]]) -> L1DCacheConfig:
    for section, params in config.items():
        if "dcache" in section.lower() or "l1d" in section.lower():
            return L1DCacheConfig(
                size=params.get("size"),
                assoc=int(params["assoc"]) if "assoc" in params else None,
                replacement_policy=params.get("replacement_policy"),
                params=params
            )
    return L1DCacheConfig(size="unknown", params={})


# -------------------------
# Main function
# -------------------------

def parse_gem5(stats_file: str, config_file: str) -> Gem5Result:
    stats_raw = parse_stats_file(stats_file)
    config_raw = parse_config_file(config_file)

    stats = compute_metrics(stats_raw)

    config = Gem5Config(
        branch_pred=extract_branch_predictor(config_raw),
        l1d_cache=extract_l1d_cache(config_raw)
    )

    return Gem5Result(stats=stats, config=config)
