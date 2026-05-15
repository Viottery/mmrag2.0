#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from datasets import load_from_disk


def read_jsonl(path: Path):
    with path.open('r', encoding='utf-8') as f:
        for line in f:
            line=line.strip()
            if line:
                yield json.loads(line)


def save_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def collect_needed_record_ids(selected_root: Path) -> dict[str, set[str]]:
    need={'docvqa':set(), 'chartqa':set()}
    for p in selected_root.rglob('selected_queries.jsonl'):
        for row in read_jsonl(p):
            ds=str(row.get('dataset') or '')
            rid=str(row.get('record_id') or '')
            if ds in need and rid:
                need[ds].add(rid)
    return need


def parse_rid(rid: str):
    parts=rid.split('_')
    if len(parts)<4:
        return None,None
    split=parts[-2]
    try:
        idx=int(parts[-1])
    except Exception:
        return None,None
    return split, idx


def export_docvqa(src: Path, out_dir: Path, needed: set[str]) -> dict:
    ds=load_from_disk(str(src))
    img_dir=out_dir/'docvqa'
    img_dir.mkdir(parents=True, exist_ok=True)
    record_map={}
    saved=0
    for rid in sorted(needed):
        split, idx = parse_rid(rid)
        if split not in ds or idx is None or idx<0 or idx>=len(ds[split]):
            continue
        row=ds[split][idx]
        img=row.get('image')
        meta=row.get('other_metadata') or {}
        name=str(meta.get('image') or f'{rid}.png')
        tgt=img_dir/name
        if not tgt.exists():
            img.save(tgt)
            saved += 1
        record_map[rid]=str(tgt)
    save_json(out_dir/'docvqa_record_to_path.json', record_map)
    return {'needed':len(needed),'resolved':len(record_map),'saved_new_images':saved,'image_dir':str(img_dir)}


def export_chartqa(src: Path, out_dir: Path, needed: set[str]) -> dict:
    ds=load_from_disk(str(src))
    img_dir=out_dir/'chartqa'
    img_dir.mkdir(parents=True, exist_ok=True)
    record_map={}
    saved=0
    for rid in sorted(needed):
        split, idx = parse_rid(rid)
        if split not in ds or idx is None or idx<0 or idx>=len(ds[split]):
            continue
        row=ds[split][idx]
        img=row.get('image')
        tgt=img_dir/f'{rid}.png'
        if not tgt.exists():
            img.save(tgt)
            saved += 1
        record_map[rid]=str(tgt)
    save_json(out_dir/'chartqa_record_to_path.json', record_map)
    return {'needed':len(needed),'resolved':len(record_map),'saved_new_images':saved,'image_dir':str(img_dir)}


def main() -> int:
    ap=argparse.ArgumentParser(description='Materialize only needed visual assets for current selected set')
    ap.add_argument('--selected-root', default='outputs/query_context_independent_filtering_formal_complete_current')
    ap.add_argument('--out-dir', default='data/processed/visual_assets')
    ap.add_argument('--docvqa-src', default='data/raw/docvqa/qa/hf_saved')
    ap.add_argument('--chartqa-src', default='data/raw/chartqa/qa/hf_saved')
    args=ap.parse_args()

    selected_root=Path(args.selected_root)
    out_dir=Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    needed=collect_needed_record_ids(selected_root)
    summary={'needed_counts': {k: len(v) for k,v in needed.items()}}

    if Path(args.docvqa_src).exists():
        summary['docvqa']=export_docvqa(Path(args.docvqa_src), out_dir, needed['docvqa'])
    else:
        summary['docvqa']={'warning':f'missing:{args.docvqa_src}'}

    if Path(args.chartqa_src).exists():
        summary['chartqa']=export_chartqa(Path(args.chartqa_src), out_dir, needed['chartqa'])
    else:
        summary['chartqa']={'warning':f'missing:{args.chartqa_src}'}

    save_json(out_dir/'summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
