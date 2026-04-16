#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mmrag.query_selection.context_independence import (
    apply_cli_overrides,
    build_parser,
    load_pipeline_config,
    run_context_independence_pipeline,
)


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    config = load_pipeline_config(
        config_path=Path(args.config).resolve(),
        output_root_override=Path(args.output_root).resolve() if args.output_root else None,
    )
    config = apply_cli_overrides(config, args)
    summaries = run_context_independence_pipeline(config)
    print(json.dumps(summaries, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
