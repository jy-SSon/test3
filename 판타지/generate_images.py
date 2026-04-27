"""Generate 8 fantasy novel images for '에테르의 뿌리' (Ether's Roots) using Pollinations.ai free API."""
import json
import os
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import requests

OUTPUT_DIR = Path("output/images/ether_roots")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

IMAGES = [
    {
        "name": "ean_portrait",
        "title": "이안 (Ean) - 주인공 캐릭터 초상화",
        "prompt": (
            "Full body character portrait of Ean, a pale-skinned young man aged 24 "
            "in a post-apocalyptic underground world set in 2147. "
            "Silver-gray tousled messy hair, heterochromatic eyes: left eye deep sapphire blue, "
            "right eye glowing faint cyan with otherworldly ether energy. "
            "Lean athletic build, wearing a modified dark hazmat suit with exposed glowing blue "
            "ether-conductive circuit patches on arms and chest. Worn leather gloves, "
            "cracked aviator goggles pushed up on forehead. "
            "Background: vast underground cavern with bioluminescent teal-green moss "
            "covering the ceiling like aurora borealis, casting ethereal blue-green glow. "
            "Cinematic dramatic lighting, concept art style, highly detailed, "
            "dark fantasy atmosphere, digital painting, artstation quality"
        ),
        "seed": 2147,
    },
    {
        "name": "ella_portrait",
        "title": "엘라 (Ella) - 조력자 캐릭터 초상화",
        "prompt": (
            "Full body character portrait of Ella, an East-Asian young woman aged 22 "
            "in a post-apocalyptic underground world set in 2147. "
            "Straight black hair with a single luminous teal streak from temple. "
            "Sharp intelligent dark brown eyes, compact confident posture. "
            "Wearing a reinforced olive-gray field jacket with faintly glowing circuit lines "
            "sewn along the seams. Leather messenger satchel across chest, fingerless gloves, "
            "map fragments tucked in belt. "
            "Background: underground tunnel junction with industrial pipes and cables, "
            "dim amber lantern light mixing with blue bioluminescent moss glow. "
            "Concept art style, cinematic lighting, highly detailed, "
            "dark fantasy atmosphere, digital painting, artstation quality"
        ),
        "seed": 2022,
    },
    {
        "name": "malik_portrait",
        "title": "말리크 (Malik) - 적대자 캐릭터 초상화",
        "prompt": (
            "Full body villain portrait of Malik, a tall imposing man in his late 30s, "
            "post-apocalyptic dystopian world 2147. "
            "Shaved head with geometric scarification tattoos, cold amber predatory eyes, "
            "dark brown skin. Heavy militaristic black leather coat with crude oil-stain motifs "
            "and industrial metal buckles. Steel-toed boots, dark gauntlets. "
            "Background: industrial factory silhouette belching dark smoke, "
            "orange flames reflected in his eyes, oppressive atmosphere. "
            "He leads the Black Oil Coalition that exploits ether energy. "
            "Dark cinematic lighting, villain concept art, intimidating pose, "
            "highly detailed, digital painting, artstation quality"
        ),
        "seed": 666,
    },
    {
        "name": "underground_city",
        "title": "지하 도시 파노라마 - 세계관",
        "prompt": (
            "Breathtaking panoramic view of a massive underground city built inside "
            "a colossal natural cavern, post-apocalyptic world 2147. "
            "Multi-level structures carved into cavern walls connected by suspension bridges "
            "and cable systems. Makeshift buildings from salvaged metal and concrete. "
            "Cavern ceiling covered with bioluminescent Mother Moss glowing teal-green "
            "like a living aurora borealis providing natural light. "
            "Small market stalls with warm amber lantern light, water channels and aqueducts. "
            "Tiny human figures in daily life. Epic scale, wonder and hardship of "
            "underground civilization. Matte painting style, cinematic lighting, "
            "concept art, dark fantasy, teal and amber color palette, artstation quality"
        ),
        "seed": 5050,
    },
    {
        "name": "mother_moss_cavern",
        "title": "어머니 이끼 동굴 - 핵심 장소",
        "prompt": (
            "Sacred underground cavern completely covered in bioluminescent Mother Moss, "
            "post-apocalyptic fantasy world 2147. "
            "Moss covers every surface: walls, ceiling, stalactites, emitting intense "
            "teal-green and electric blue glow. "
            "At center a massive ancient tree trunk (Ether Tree) rises from a pool of "
            "luminous water, bark pulsing with blue neural-network-like energy veins. "
            "Delicate spores and particles float like fireflies. Mystical reverent atmosphere. "
            "Crystalline formations reflect bioluminescent light. "
            "A narrow stone path leads to the tree base. Living cathedral of nature. "
            "Fantasy concept art, ethereal atmosphere, cinematic blue-green lighting, "
            "highly detailed, digital painting, artstation quality"
        ),
        "seed": 7777,
    },
    {
        "name": "surface_wasteland",
        "title": "지표면 폐허 - 포스트아포칼립스",
        "prompt": (
            "Vast desolate post-apocalyptic surface wasteland stretching to horizon, year 2147. "
            "Crumbling skyscraper ruins half-buried in toxic sand, skeletal highway remains, "
            "acid-rain-eroded concrete structures overtaken by mutated dark vegetation. "
            "Sickly amber-orange sky with swirling toxic clouds and faint lightning. "
            "In foreground a lone figure in patched hazmat suit stands on rubble hill "
            "looking out at devastation. Muted desaturated colors with toxic green and rust orange. "
            "Epic scale, matte painting style, cinematic atmosphere, "
            "post-apocalyptic concept art, highly detailed, artstation quality"
        ),
        "seed": 2099,
    },
    {
        "name": "ether_energy",
        "title": "에테르 에너지 시각화 - 컨셉 아트",
        "prompt": (
            "Stunning visualization of Ether Energy, post-apocalyptic fantasy world 2147. "
            "A human hand reaching out palm up with streams of luminous blue energy "
            "flowing from fingertips like a neural network made of light. "
            "Ether energy forms intricate branching patterns resembling tree roots "
            "and synaptic connections. Electric blue core fading to teal edges. "
            "Bioluminescent moss particles respond to energy glowing brighter. "
            "Dark underground cavern background. Ether connects to organic matter: "
            "moss, fungi, roots, making them pulse with blue light. "
            "Dark fantasy concept art, magical realism, cinematic lighting, "
            "particle effects, highly detailed, digital painting, artstation quality"
        ),
        "seed": 1111,
    },
    {
        "name": "book_cover",
        "title": "에테르의 뿌리 - 표지 콘셉트",
        "prompt": (
            "Epic book cover art for post-apocalyptic fantasy novel 'Roots of Ether'. "
            "A young man with silver-gray hair (Ean) stands center, one hand reaching upward "
            "toward a massive glowing tree made of pure blue ether energy filling upper half. "
            "Tree roots spread downward through underground cavern layers in cross-section. "
            "Bioluminescent teal-green moss covers cave walls. "
            "Below ground: underground city with tiny lights. "
            "Above ground: devastated surface with toxic orange sky and ruined buildings. "
            "Ether tree connects both worlds, branches like neural network of blue light. "
            "Dark fantasy color palette: deep charcoal, electric blue, teal green, gold accents. "
            "Epic cinematic composition, book cover art, highly detailed, "
            "symmetrical composition, digital painting, artstation quality"
        ),
        "seed": 9999,
    },
]


def generate_image(img_info: dict, max_retries: int = 3) -> dict:
    """Generate a single image using Pollinations.ai free API with retries."""
    name = img_info["name"]
    prompt = img_info["prompt"]
    seed = img_info.get("seed", 42)

    encoded = urllib.parse.quote(prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=1024&height=1024&model=flux&nologo=true&seed={seed}"
    )

    for attempt in range(1, max_retries + 1):
        print(f"  [{name}] attempt {attempt}/{max_retries}...")
        try:
            resp = requests.get(url, timeout=180)
            if resp.status_code == 200 and len(resp.content) > 5000:
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{ts}__{name}.png"
                png_path = OUTPUT_DIR / filename
                meta_path = OUTPUT_DIR / f"{filename}.json"

                png_path.write_bytes(resp.content)

                meta = {
                    "filename": filename,
                    "project": "ether_roots",
                    "prompt": prompt,
                    "model": "flux (pollinations.ai)",
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "size_bytes": len(resp.content),
                    "title": img_info["title"],
                }
                meta_path.write_text(
                    json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
                )

                print(f"  [{name}] OK - {len(resp.content):,} bytes -> {filename}")
                return {"name": name, "status": "ok", "filename": filename, "size": len(resp.content)}
            elif resp.status_code == 429:
                wait = 15 * attempt
                print(f"  [{name}] rate limited, waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"  [{name}] status {resp.status_code}, retrying...")
                time.sleep(5)
        except Exception as e:
            print(f"  [{name}] error: {e}, retrying...")
            time.sleep(10)

    return {"name": name, "status": "failed", "error": "max retries exceeded"}


def main():
    # Check which images already exist (skip them)
    existing = set()
    for png in OUTPUT_DIR.glob("*.png"):
        for part in IMAGES:
            if part["name"] in png.name:
                existing.add(part["name"])

    todo = [img for img in IMAGES if img["name"] not in existing]
    print(f"=== Ether Roots - Image Generation ===")
    print(f"Total: {len(IMAGES)}, Already done: {len(existing)}, Remaining: {len(todo)}\n")

    if not todo:
        print("All images already generated!")
        return

    results = []
    for i, img in enumerate(todo):
        result = generate_image(img)
        results.append(result)
        # Wait between requests to avoid rate limiting
        if i < len(todo) - 1:
            print(f"  -- waiting 8s before next --")
            time.sleep(8)

    print(f"\n=== Done ===")
    ok = sum(1 for r in results if r["status"] == "ok")
    print(f"Success: {ok}/{len(todo)}")
    for r in results:
        status = "OK" if r["status"] == "ok" else "FAIL"
        extra = f" ({r.get('size', 0):,} bytes)" if r["status"] == "ok" else f" ({r.get('error', '')})"
        print(f"  [{status}] {r['name']}{extra}")


if __name__ == "__main__":
    main()
