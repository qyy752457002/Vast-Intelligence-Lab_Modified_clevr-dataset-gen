# Copyright 2017-present, Facebook, Inc.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree. An additional grant
# of patent rights can be found in the PATENTS file in the same directory.

import argparse, json, os

"""
Collect processed CLEVR scene files (from scenes_processed, e.g. after
semantic_mapping_replacement.py) into a single JSON file CLEVR_processed_scenes.json.
Same structure as collect_scenes.py but defaults to processed input/output paths.
"""

parser = argparse.ArgumentParser(
    description="Collect processed CLEVR scene JSONs from scenes_processed into CLEVR_processed_scenes.json."
)
parser.add_argument(
    "--output_dir",
    default="output",
    help="Output directory; input_dir and output_file default to output_dir/scenes_processed and output_dir/CLEVR_processed_scenes.json (default: output)",
)
parser.add_argument(
    "--input_dir",
    default=None,
    help="Directory containing processed scene JSON files (default: <output_dir>/scenes_processed)",
)
parser.add_argument(
    "--output_file",
    default=None,
    help="Output JSON file (default: <output_dir>/CLEVR_processed_scenes.json)",
)
parser.add_argument("--version", default="1.0")
parser.add_argument("--date", default="7/8/2017")
parser.add_argument(
    "--license",
    default="Creative Commons Attribution (CC-BY 4.0)",
)


def main(args):
    if args.input_dir is None:
        args.input_dir = os.path.join(args.output_dir, "scenes_processed")
    if args.output_file is None:
        args.output_file = os.path.join(args.output_dir, "CLEVR_processed_scenes.json")

    if not os.path.isdir(args.input_dir):
        raise FileNotFoundError("Input directory not found: %s" % args.input_dir)

    scenes = []
    split = None
    for filename in os.listdir(args.input_dir):
        if not filename.endswith(".json"):
            continue
        path = os.path.join(args.input_dir, filename)
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            try:
                scene = json.load(f)
            except json.decoder.JSONDecodeError:
                print("Warning: Could not decode JSON from file %s" % filename)
                scene = None
        if scene is None:
            print("Warning: Skipping empty or invalid scene file %s" % filename)
            continue
        scenes.append(scene)
        if split is not None:
            assert scene["split"] == split, (
                "Input directory contains scenes from multiple splits"
            )
        else:
            split = scene["split"]

    scenes.sort(key=lambda s: s["image_index"])
    for s in scenes:
        print(s["image_filename"])

    output = {
        "info": {
            "date": args.date,
            "version": args.version,
            "split": split,
            "license": args.license,
        },
        "scenes": scenes,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output_file)) or ".", exist_ok=True)
    with open(args.output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print("Wrote %d scenes to %s" % (len(scenes), args.output_file))


if __name__ == "__main__":
    args = parser.parse_args()
    main(args)