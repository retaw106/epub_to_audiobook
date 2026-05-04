"""按需运行：python run_tests.py t1 t2 t3 t4 t5 t6 t7"""
import sys
import importlib

REGISTRY = {
    "t1": "cases.t1_smoke",
    "t2": "cases.t2_format",
    "t3": "cases.t3_charlimit",
    "t4": "cases.t4_voices",
    "t5": "cases.t5_style",
    "t6": "cases.t6_perf",
    "t7": "cases.t7_ratelimit",
}

if __name__ == "__main__":
    targets = sys.argv[1:] or list(REGISTRY)
    for key in targets:
        if key not in REGISTRY:
            print(f"未知用例: {key}，可选: {', '.join(REGISTRY.keys())}")
            continue
        mod = importlib.import_module(REGISTRY[key])
        print(f"\n###### {key.upper()} ######")
        if hasattr(mod, "main"):
            mod.main()
