"""Free AI campaign photos: puts a real product boot into a photorealistic scene with an open image-edit model on
Hugging Face Spaces (no key; anonymous GPU quota per day, set HF_TOKEN env for more).
usage: python3 ai_scene.py scenes.json [name ...]     results: WORK/ai/<name>.png, inputs: WORK/ai/<name>_in.jpg
scenes.json: {"keep": "...", "scenes": {"wall": "..."}, "shots": {"name": {"boot": [handle, "0m", rot, scale, cx, cy], "scene": "wall", "pose": "..."}}}"""
import sys, os, json, shutil; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packs_post import *
W, H = 864, 1152; SPACE = os.environ.get("AI_SPACE", "linoyts/Qwen-Image-Edit-2511-Fast")

def make_input(cat, b, f):
    h, j, rot, sc, cx, cy = (list(b) + [0, "0", 0, .84, .5, .5][len(b):])
    cv = Image.new("RGB", (W, H), (236, 236, 236)); paste_c(cv, boot(cat, h, j, rot, (W, H * .8), sc), W * cx, H * cy, shadow=0); cv.save(f, quality=96)

def generate(f, prompt, out, seed=0):
    from gradio_client import Client, handle_file
    c = Client(SPACE, verbose=False, token=os.environ.get("HF_TOKEN"))
    r = c.predict(images=[{"image": handle_file(f), "caption": None}], prompt=prompt, seed=seed, randomize_seed=False, true_guidance_scale=1.0,
                  num_inference_steps=int(os.environ.get("AI_STEPS", 4)), height=H, width=W, rewrite_prompt=False, api_name="/infer")
    g = r[0][0]["image"]; Image.open(g["path"] if isinstance(g, dict) else g).convert("RGB").save(out)

if __name__ == "__main__":
    S = json.load(open(sys.argv[1])); cat = catalog(); D = os.path.join(WORK, "ai"); os.makedirs(D, exist_ok=True)
    for n in sys.argv[2:] or S["shots"]:
        s = S["shots"][n]; f = f"{D}/{n}_in.jpg"; make_input(cat, s["boot"], f)
        try: generate(f, " ".join([S["keep"], S["scenes"][s["scene"]], s.get("pose", "")]), f"{D}/{n}.png", s.get("seed", 0)); print("ok", n, flush=True)
        except Exception as e: print("FAIL", n, str(e)[:250], flush=True)
