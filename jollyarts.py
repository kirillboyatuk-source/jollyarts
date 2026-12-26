import os
import sys
import math
import random
import numpy as np
import pygame

pygame.init()

WIDTH, HEIGHT = 960, 540
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Vintage Ink Sketchbook — Перо и цветные карандаши")
clock = pygame.time.Clock()

font_md = pygame.font.SysFont("Arial", 16, bold=True)
font_sm = pygame.font.SysFont("Arial", 14)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def create_ink_layer(w, h):
    y, x = np.ogrid[:h, :w]
    swirl = np.sin(x * 0.015) * np.cos(y * 0.015) * 12 + np.sin((x + y) * 0.03) * 8
    noise = np.random.randint(-6, 7, (h, w))
    r = np.clip(16 + swirl * 0.4 + noise, 8, 35).astype(np.uint8)
    g = np.clip(18 + swirl * 0.5 + noise, 10, 38).astype(np.uint8)
    b = np.clip(32 + swirl * 1.1 + noise, 20, 62).astype(np.uint8)
    rgb = np.dstack((r, g, b))
    return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2))).convert()

def generate_vintage_paper(w, h):
    y, x = np.ogrid[:h, :w]
    nx = (x - w / 2.0) / (w / 2.0)
    ny = (y - h / 2.0) / (h / 2.0)
    vignette = np.clip(1.0 - 0.25 * (nx**2 + ny**2), 0.70, 1.0)
    grain = np.random.randint(-7, 8, (h, w))
    waves = np.sin(x * 0.018) * np.cos(y * 0.022) * 5

    stain1 = np.exp(-(((x - w * 0.82) ** 2 + (y - h * 0.22) ** 2) / 5500.0)) * 22
    stain2 = np.exp(-(((x - w * 0.16) ** 2 + (y - h * 0.78) ** 2) / 7200.0)) * 18

    r = np.clip((237 + waves + grain - stain1 * 0.6 - stain2 * 0.5) * vignette, 145, 250).astype(np.uint8)
    g = np.clip((219 + waves + grain - stain1 * 0.9 - stain2 * 0.8) * vignette, 125, 238).astype(np.uint8)
    b = np.clip((184 + waves + grain - stain1 * 1.3 - stain2 * 1.2) * vignette, 95, 210).astype(np.uint8)

    rgb = np.dstack((r, g, b))
    base = pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2))).convert()
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.blit(base, (0, 0))
    return surf

ink_underlayer = create_ink_layer(WIDTH, HEIGHT)
paper_base = generate_vintage_paper(WIDTH, HEIGHT)
paper_mask = paper_base.copy()
pencil_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

COLOR_PENCILS = [
    {"key": pygame.K_4, "name": "Красный", "rgb": (210, 55, 50)},
    {"key": pygame.K_5, "name": "Оранжевый", "rgb": (230, 130, 40)},
    {"key": pygame.K_6, "name": "Жёлтый", "rgb": (235, 195, 45)},
    {"key": pygame.K_7, "name": "Зелёный", "rgb": (65, 165, 80)},
    {"key": pygame.K_8, "name": "Синий", "rgb": (55, 115, 200)},
    {"key": pygame.K_9, "name": "Коричневый", "rgb": (135, 85, 50)},
]

tool = "ink"
active_color = COLOR_PENCILS[0]["rgb"]
prev_pos = None
auto_draw = False
auto_step = 0
def reset_canvas():
    global paper_mask, pencil_layer, auto_draw, auto_step
    paper_mask = paper_base.copy()
    pencil_layer.fill((0, 0, 0, 0))
    auto_draw = False
    auto_step = 0

def cut_ink_hole(p1, p2, radius):
    dist = max(1, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1])))
    stamp = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(stamp, (0, 0, 0, 130), (radius + 2, radius + 2), radius + 1)
    pygame.draw.circle(stamp, (0, 0, 0, 255), (radius + 2, radius + 2), radius)
    for i in range(dist + 1):
        t = i / dist
        cx = int(p1[0] + (p2[0] - p1[0]) * t) - (radius + 2)
        cy = int(p1[1] + (p2[1] - p1[1]) * t) - (radius + 2)
        paper_mask.blit(stamp, (cx, cy), special_flags=pygame.BLEND_RGBA_SUB)

def draw_graphite_stroke(p1, p2):
    pygame.draw.line(pencil_layer, (115, 110, 105, 145), p1, p2, 2)

def draw_color_pencil(p1, p2, rgb):
    dist = max(1, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1])))
    r, g, b = rgb
    for i in range(dist + 1):
        t = i / dist
        cx = int(p1[0] + (p2[0] - p1[0]) * t)
        cy = int(p1[1] + (p2[1] - p1[1]) * t)
        for _ in range(14):
            ox = random.randint(-7, 7)
            oy = random.randint(-7, 7)
            if ox * ox + oy * oy <= 49:
                pygame.draw.circle(pencil_layer, (r, g, b, random.randint(45, 95)), (cx + ox, cy + oy), 1)

def erase_pencil(pos, radius=18):
    pygame.draw.circle(pencil_layer, (0, 0, 0, 0), pos, radius)

CAT_DEMO_STROKES = [
    [(420, 290), (420, 410), (455, 410), (455, 320)],
    [(475, 320), (475, 410), (510, 410), (510, 290)],
    [(510, 265), (565, 305), (585, 375), (535, 405), (510, 395)],
    [(420, 265), (415, 215), (422, 165), (448, 198), (485, 198), (512, 165), (518, 215), (512, 265)],
    [(438, 224), (446, 220), (452, 228), (442, 232), (438, 224)],
    [(482, 224), (492, 220), (496, 228), (486, 232), (482, 224)],
    [(446, 252), (466, 262), (488, 252)],
    [(392, 238), (432, 242)], [(390, 250), (432, 250)],
    [(502, 242), (542, 238)], [(502, 250), (544, 250)],
]
running = True
while running:
    dt = clock.tick(60) / 1000.0
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_1:
                tool = "pencil"
            elif event.key == pygame.K_2:
                tool = "ink"
            elif event.key == pygame.K_3:
                tool = "eraser"
            elif event.key == pygame.K_c:
                reset_canvas()
            elif event.key == pygame.K_SPACE:
                reset_canvas()
                auto_draw = True
            elif event.key == pygame.K_s:
                pygame.image.save(screen, os.path.join(BASE_DIR, "sketch_result.png"))
            else:
                for cp in COLOR_PENCILS:
                    if event.key == cp["key"]:
                        tool = "color"
                        active_color = cp["rgb"]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if event.pos[1] <= 42:
                for idx, cp in enumerate(COLOR_PENCILS):
                    cx = 465 + idx * 32
                    if math.hypot(event.pos[0] - cx, event.pos[1] - 21) <= 13:
                        tool = "color"
                        active_color = cp["rgb"]
            else:
                prev_pos = event.pos
                if tool == "ink":
                    cut_ink_hole(event.pos, event.pos, 3)
                elif tool == "color":
                    draw_color_pencil(event.pos, event.pos, active_color)
                elif tool == "eraser":
                    erase_pencil(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            prev_pos = None
        elif event.type == pygame.MOUSEMOTION and prev_pos is not None:
            curr = event.pos
            if tool == "pencil":
                draw_graphite_stroke(prev_pos, curr)
            elif tool == "color":
                draw_color_pencil(prev_pos, curr, active_color)
            elif tool == "ink":
                speed = math.hypot(curr[0] - prev_pos[0], curr[1] - prev_pos[1])
                nib_r = max(2, min(5, int(5.5 - speed * 0.12)))
                cut_ink_hole(prev_pos, curr, nib_r)
            elif tool == "eraser":
                erase_pencil(curr)
            prev_pos = curr

    if auto_draw:
        if auto_step < len(CAT_DEMO_STROKES):
            pts = CAT_DEMO_STROKES[auto_step]
            for j in range(len(pts) - 1):
                cut_ink_hole(pts[j], pts[j + 1], 3)
            auto_step += 1
            pygame.time.delay(55)
        else:
            auto_draw = False

    screen.blit(ink_underlayer, (0, 0))
    screen.blit(paper_mask, (0, 0))
    screen.blit(pencil_layer, (0, 0))

    hud = pygame.Surface((WIDTH, 42), pygame.SRCALPHA)
    hud.fill((25, 22, 18, 195))
    screen.blit(hud, (0, 0))
    info = "[1] Графит  [2] Перо  [3] Ластик  |  Карандаши [4-9]:"
    screen.blit(font_sm.render(info, True, (245, 235, 215)), (14, 13))

    for idx, cp in enumerate(COLOR_PENCILS):
        cx = 465 + idx * 32
        pygame.draw.circle(screen, cp["rgb"], (cx, 21), 11)
        if tool == "color" and active_color == cp["rgb"]:
            pygame.draw.circle(screen, (255, 255, 255), (cx, 21), 13, 2)

    right_info = "[Пробел] Авто-кот   [C] Очистить   [S] Сохранить"
    screen.blit(font_sm.render(right_info, True, (215, 205, 185)), (665, 13))

    mx, my = pygame.mouse.get_pos()
    if my > 44:
        cur_col = active_color if tool == "color" else (40, 35, 30)
        cur_r = 7 if tool == "color" else (16 if tool == "eraser" else 4)
        pygame.draw.circle(screen, cur_col, (mx, my), cur_r, 1)

    pygame.display.flip()

pygame.quit()
sys.exit()
