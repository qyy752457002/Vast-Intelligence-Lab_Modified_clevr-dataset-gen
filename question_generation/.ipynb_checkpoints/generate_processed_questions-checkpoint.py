# Copyright 2017-present, Facebook, Inc.
# All rights reserved.
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree. An additional grant
# of patent rights can be found in the PATENTS file in the same directory.

"""
Generate questions for *processed* CLEVR scenes (e.g. after semantic_mapping_replacement).
Reads CLEVR_processed_scenes.json and writes CLEVR_processed_questions.json under the given output directory.
Otherwise identical to generate_questions.py.
"""

from __future__ import print_function
import argparse
import json
import os
import tempfile
import generate_questions as gq

parser = argparse.ArgumentParser(
    description="Generate questions for processed CLEVR scenes (CLEVR_processed_questions.json)."
)
parser.add_argument(
    "--output_dir",
    default=os.path.join(os.path.dirname(__file__), "..", "output"),
    help="Output directory; input scene and output questions default to <output_dir>/CLEVR_processed_scenes.json and <output_dir>/CLEVR_processed_questions.json (default: ../output relative to script)",
)

def _parse_object_name_from_reality_object(reality_object):
    """
    reality_object format (from semantic_mapping_replacement_V2.py):
      "realistic <size> <color> <material> <object name...>"
    We return "<object name...>" (can be 1-2+ words, e.g. "wine glass", "trash can").
    """
    if not reality_object or not isinstance(reality_object, str):
        return None
    s = reality_object.strip()
    if not s:
        return None
    s = s.replace("Realistic ", "realistic ")
    if s.startswith("realistic "):
        s = s[len("realistic ") :].strip()
    toks = s.split()
    if len(toks) < 4:
        # Not enough tokens to reliably drop size/color/material
        return None
    # Drop <size> <color> <material>
    obj_name = " ".join(toks[3:]).strip()
    return obj_name or None


def _normalize_processed_scene_for_questions(scene_struct):
    """
    Mutate a processed scene into a form compatible with CLEVR question templates:
    - Use mapped_* attributes (if present) for filtering/querying (color/material/size)
    - Replace 'shape' with the *real* object name derived from reality_object, so that
      filter_shape/query_shape become object-type questions (thermos, wine glass, ...).
    """
    objects = scene_struct.get("objects", [])
    for obj in objects:
        # Prefer mapped_* attributes when available
        if "mapped_color" in obj:
            obj["color"] = obj["mapped_color"]
        if "mapped_material" in obj:
            obj["material"] = obj["mapped_material"]
        if "mapped_size" in obj:
            obj["size"] = obj["mapped_size"]

        obj_name = _parse_object_name_from_reality_object(obj.get("reality_object"))
        if obj_name:
            obj["shape"] = obj_name
    return scene_struct


def _build_metadata_for_processed_shapes(base_metadata, shape_values):
    """
    Create a metadata dict compatible with generate_questions.py but with an updated
    Shape domain equal to the set of processed object names.
    """
    md = json.loads(json.dumps(base_metadata))  # deep copy without importing copy
    md_types = md.get("types", {})
    # IMPORTANT: Do NOT add "thing" as an actual Shape value.
    # In CLEVR templates, the "NULL" shape is represented by *omitting* a filter_shape node,
    # while the text slot may use the literal word "thing". If we include "thing" here,
    # templates can instantiate filter_shape("thing") which makes many questions degenerate.
    md_types["Shape"] = sorted(shape_values)
    md["types"] = md_types
    md["dataset"] = "CLEVR-v1.0"
    return md


def _postprocess_question_text(q):
    # Fix a common CLEVR pluralization artifact: "wine glasss" / "glasss"
    q = q.replace("wine glasss", "wine glasses")
    q = q.replace("glasss", "glasses")
    return q


def main():
    args_output, unknown = parser.parse_known_args()
    output_dir = args_output.output_dir

    input_scene_file = os.path.join(output_dir, "CLEVR_processed_scenes.json")
    output_questions_file = os.path.join(output_dir, "CLEVR_processed_questions.json")

    # Load processed scenes, normalize attributes, and collect object-name domain
    with open(input_scene_file, "r", encoding="utf-8") as f:
        scene_data = json.load(f)
    scenes = scene_data.get("scenes", [])
    shape_values = set()
    for sc in scenes:
        _normalize_processed_scene_for_questions(sc)
        for obj in sc.get("objects", []):
            shp = obj.get("shape")
            if isinstance(shp, str) and shp and shp != "thing":
                shape_values.add(shp)

    # Load base metadata.json (same default path generate_questions.py uses unless user overrides)
    # and write a derived metadata file with updated Shape values.
    # We keep everything else unchanged so templates still work.
    tmp_dir = os.path.join(output_dir, "_tmp_question_gen")
    os.makedirs(tmp_dir, exist_ok=True)
    tmp_scene_file = os.path.join(tmp_dir, "CLEVR_processed_scenes__normalized.json")
    tmp_metadata_file = os.path.join(tmp_dir, "metadata_processed.json")

    base_metadata_path = gq.parser.get_default("metadata_file")
    if not os.path.isabs(base_metadata_path):
        # generate_questions.py defaults use relative paths (e.g. "metadata.json"),
        # so resolve relative to this directory for robustness.
        base_metadata_path = os.path.join(os.path.dirname(__file__), base_metadata_path)
    with open(base_metadata_path, "r", encoding="utf-8") as f:
        base_md = json.load(f)
    processed_md = _build_metadata_for_processed_shapes(base_md, shape_values)
    with open(tmp_metadata_file, "w", encoding="utf-8") as f:
        json.dump(processed_md, f, indent=2, ensure_ascii=False)

    # Write normalized scenes to a temp file and run the original generator on it.
    with open(tmp_scene_file, "w", encoding="utf-8") as f:
        json.dump(scene_data, f)
    # Resolve other relative defaults in generate_questions.py
    default_template_dir = gq.parser.get_default("template_dir")
    if not os.path.isabs(default_template_dir):
        default_template_dir = os.path.join(os.path.dirname(__file__), default_template_dir)
    default_synonyms_json = gq.parser.get_default("synonyms_json")
    if not os.path.isabs(default_synonyms_json):
        default_synonyms_json = os.path.join(os.path.dirname(__file__), default_synonyms_json)

    gq.parser.set_defaults(
        input_scene_file=tmp_scene_file,
        output_questions_file=output_questions_file,
        metadata_file=tmp_metadata_file,
        template_dir=default_template_dir,
        synonyms_json=default_synonyms_json,
    )
    args = gq.parser.parse_args(unknown)
    if args.profile:
        import cProfile
        cProfile.run("gq.main(args)")
    else:
        gq.main(args)

    # Postprocess output text for small grammar fixes (does not touch programs/answers).
    try:
        with open(output_questions_file, "r", encoding="utf-8") as f:
            out = json.load(f)
        changed = False
        for qu in out.get("questions", []):
            t = qu.get("question")
            if isinstance(t, str):
                t2 = _postprocess_question_text(t)
                if t2 != t:
                    qu["question"] = t2
                    changed = True
        if changed:
            with open(output_questions_file, "w", encoding="utf-8") as f:
                json.dump(out, f)
    except Exception:
        # Keep generation successful even if postprocess fails
        pass

if __name__ == "__main__":
    main()