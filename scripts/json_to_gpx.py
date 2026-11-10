#!/usr/bin/env python3
"""Unified Amap route JSON to GPX converter."""

import argparse
import json
import sys
from pathlib import Path

import bicycle
import bus
import car
import foot
from route_gpx_common import parse_start_time, today_start_time, write_gpx


PARSERS = {
    "bus": bus,
    "car": car,
    "foot": foot,
    "bicycle": bicycle,
}
ACTIVITY_TYPES = {
    "bus": "transit",
    "car": "drive",
    "foot": "walk",
    "bicycle": "bike",
}
LABELS = {"bus": "公交", "car": "驾车", "foot": "步行", "bicycle": "骑行"}


def detect_type(document):
    matched = [kind for kind, parser in PARSERS.items() if parser.matches(document)]
    if len(matched) == 1:
        return matched[0]
    if len(matched) > 1:
        raise ValueError(f"自动判断存在歧义（{', '.join(matched)}），请使用 --type 指定类型")
    raise ValueError("无法自动识别路线类型，请使用 --type 指定 bus、car、foot 或 bicycle")


def main():
    parser = argparse.ArgumentParser(
        description="统一转换高德公交、驾车、步行、骑行路线 JSON 为 GPX"
    )
    parser.add_argument("input", type=Path, help="输入 JSON 文件")
    parser.add_argument("output", nargs="?", type=Path, help="输出 GPX 文件，默认与输入同名")
    parser.add_argument(
        "--type", choices=("auto", "bus", "car", "foot", "bicycle"), default="auto",
        help="路线类型，默认自动判断",
    )
    parser.add_argument("--route", type=int, default=1, help="候选路线序号，从 1 开始")
    parser.add_argument("--name", help="轨迹名称，默认使用输入文件名")
    parser.add_argument(
        "--start-time",
        help="合成时间的起始时间，默认运行当日中国时区 00:00",
    )
    parser.add_argument(
        "--coordinate-system", choices=("gcj02", "wgs84"), default="gcj02",
        help="输入坐标系，默认 gcj02；输出转换为 WGS-84 以匹配 LifeLog OSM 底图",
    )
    args = parser.parse_args()

    try:
        document = json.loads(args.input.read_text(encoding="utf-8-sig"))
        kind = detect_type(document) if args.type == "auto" else args.type
        route_parser = PARSERS[kind]
        candidates = route_parser.find_candidates(document)
        if args.route < 1 or args.route > len(candidates):
            raise ValueError(f"路线序号超出范围：文件中共有 {len(candidates)} 条候选路线")
        candidate = candidates[args.route - 1]
        segments = route_parser.extract_route(candidate)
        duration_seconds = route_parser.estimated_duration(candidate)
        start_time = parse_start_time(args.start_time) if args.start_time else today_start_time()
        output_path = args.output or args.input.with_suffix(".gpx")
        track_name = args.name or args.input.stem
        point_count = write_gpx(
            segments, output_path, track_name, ACTIVITY_TYPES[kind], duration_seconds,
            args.coordinate_system, start_time,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"转换失败：{exc}", file=sys.stderr)
        return 1

    segment_summary = ", ".join(
        f"{segment.get('mode', kind)}:{len(segment['coordinates'])}点" for segment in segments
    )
    print(
        f"已输出 {output_path}（类型：{LABELS[kind]}，路线 {args.route}/{len(candidates)}，"
        f"{point_count} 点，预计 {duration_seconds // 60}分{duration_seconds % 60}秒；{segment_summary}）"
    )
    print("轨迹点时间按路线预计耗时生成，不是实际记录时间；可在 LifeLog 中调整起始时间。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
