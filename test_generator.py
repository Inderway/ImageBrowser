import os
import random
from PIL import Image

COLORS = [
    (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255),
    (0, 255, 255), (128, 0, 0), (0, 128, 0), (0, 0, 128), (128, 128, 0),
    (128, 0, 128), (0, 128, 128), (255, 128, 0), (255, 0, 128), (128, 255, 0),
    (0, 255, 128), (128, 0, 255), (0, 128, 255), (192, 192, 192), (64, 64, 64),
    (255, 128, 128), (128, 255, 128), (128, 128, 255), (255, 200, 0),
    (200, 0, 255), (0, 200, 255), (255, 100, 50), (50, 100, 255),
]

TAG_DIRS = [
    "杨晨晨",
    "陆萱萱",
    "杨晨晨/黑连",
    "杨晨晨/jk",
    "陆萱萱/黑连",
    "陆萱萱/和风",
    "赵佳/旗袍",
    "赵佳/jk/黑长",
    "周妍/日常",
    "周妍/和风/黑长",
]


def generate_test_images(output_base):
    os.makedirs(output_base, exist_ok=True)
    total = 0
    for color_idx, color in enumerate(COLORS):
        count = random.randint(1, 20)
        tag_dir = TAG_DIRS[color_idx % len(TAG_DIRS)]
        out_dir = os.path.join(output_base, tag_dir)
        os.makedirs(out_dir, exist_ok=True)

        d1 = color_idx + 1
        d2 = 1
        ext = random.choice(["png", "jpg", "gif", "bmp", "webp"])

        for _ in range(count):
            d2_str = f"{d2:03d}"
            fn = f"{d1} ({d2_str}).{ext}"
            fp = os.path.join(out_dir, fn)
            img = Image.new("RGB", (128, 128), color)
            img.save(fp)
            d2 += 1
            if d2 > 200:
                d1 += 1
                d2 = 1
                ext = random.choice(["png", "jpg", "gif", "bmp", "webp"])
            total += 1

    print(f"生成完成，共 {total} 张图片")


if __name__ == "__main__":
    import sys

    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "test_img"
    )
    generate_test_images(base)
