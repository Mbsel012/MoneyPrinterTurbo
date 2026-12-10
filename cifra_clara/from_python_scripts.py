"""Convert Cifra Clara Python script files (scripts.py / s1_scripts.py format:
VIDEOS = [{slug, title, scenes: [(title, points, [(es, en), ...], glossary)]}])
into an episode JSON for make_videos.py.

    python cifra_clara/from_python_scripts.py s1_scripts.py --mode shorts > episodes/s1-shorts.json
    python cifra_clara/from_python_scripts.py s1_scripts.py --mode long   > episodes/s1-long.json

--mode shorts: one 9:16 Short per scene (each scene is a complete idea).
--mode long:   one 16:9 video per episode with every scene.
Then add "materials" (your whiteboard clips/images) to each entry.
"""
import argparse
import importlib.util
import json
import re
import unicodedata


def load(path):
    spec = importlib.util.spec_from_file_location("cc_scripts", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.VIDEOS


def slugify(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9\s-]", "", s).strip()
    return re.sub(r"[\s_]+", "-", s)[:40]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script_file")
    ap.add_argument("--mode", choices=["shorts", "long"], default="shorts")
    a = ap.parse_args()
    out = {"defaults": {"aspect": "9:16" if a.mode == "shorts" else "16:9"}, "videos": []}
    for v in load(a.script_file):
        if a.mode == "long":
            lines = [list(p) for sc in v["scenes"] for p in sc[2]]
            out["videos"].append({"slug": v["slug"], "title": v.get("title", v["slug"]), "lines": lines, "materials": [f"media/{v['slug']}"]})
        else:
            for i, sc in enumerate(v["scenes"], 1):
                slug = f"{v['slug'][:12]}-{i:02d}-{slugify(sc[0])}"
                out["videos"].append({"slug": slug, "title": sc[0], "lines": [list(p) for p in sc[2]], "materials": [f"media/{slug}"]})
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
