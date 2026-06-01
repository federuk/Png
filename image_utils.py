"""
image_utils.py — нарезка изображения на квадраты-стикеры.

Логика:
  1. По соотношению сторон W:H вычисляем сетку cols × rows
     так, чтобы cols/rows ≈ W/H и cols*rows ≤ MAX_STICKERS.
  2. Каждый тайл кропаем (без белых полос) и масштабируем до STICKER_SIZE.
"""

import math
from PIL import Image

MAX_STICKERS = 50
STICKER_SIZE = 512  # px, требование Telegram


def calc_grid(width: int, height: int) -> tuple[int, int]:
    """
    Возвращает (cols, rows) — сетку нарезки.

    Алгоритм:
      ratio = width / height
      cols = k, rows = round(k / ratio)  — подбираем k от 1 до 10
      выбираем максимальное cols*rows ≤ MAX_STICKERS
    """
    best = (1, 1)
    best_total = 1

    for cols in range(1, 11):  # cols от 1 до 10
        rows = max(1, round(cols / (width / height)))
        if cols * rows > MAX_STICKERS:
            # Уменьшаем rows
            rows = MAX_STICKERS // cols
        if rows < 1:
            rows = 1
        total = cols * rows
        if total > best_total:
            best_total = total
            best = (cols, rows)

    # Дополнительный проход — попробуем поменять местами, если height > width
    cols, rows = best
    if height > width:
        cols, rows = rows, cols

    return cols, rows


def split_image_to_stickers(img: Image.Image, cols: int, rows: int) -> list[Image.Image]:
    """
    Нарезает изображение на cols×rows равных квадратов.
    Каждый квадрат:
      - кропается из оригинала (tile_w × tile_h)
      - масштабируется до STICKER_SIZE × STICKER_SIZE (с белым фоном)
    Возвращает список PIL.Image (RGBA, 512×512).
    """
    orig_w, orig_h = img.size

    # Размер каждого тайла в пикселях оригинала
    tile_w = orig_w // cols
    tile_h = orig_h // rows

    stickers: list[Image.Image] = []

    for row in range(rows):
        for col in range(cols):
            left = col * tile_w
            upper = row * tile_h
            right = left + tile_w
            lower = upper + tile_h

            # Для последних колонок/строк захватываем остаток
            if col == cols - 1:
                right = orig_w
            if row == rows - 1:
                lower = orig_h

            tile = img.crop((left, upper, right, lower))

            # Масштабируем в квадрат STICKER_SIZE с сохранением пропорций
            sticker = _fit_to_square(tile, STICKER_SIZE)
            stickers.append(sticker)

    return stickers


def _fit_to_square(tile: Image.Image, size: int) -> Image.Image:
    """
    Вписывает тайл в квадрат size×size.
    Если тайл уже квадратный — просто resize.
    Если прямоугольный — scale-fit + белый фон по краям.
    """
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))

    tile_w, tile_h = tile.size
    scale = min(size / tile_w, size / tile_h)
    new_w = int(tile_w * scale)
    new_h = int(tile_h * scale)

    resized = tile.resize((new_w, new_h), Image.LANCZOS)

    offset_x = (size - new_w) // 2
    offset_y = (size - new_h) // 2
    canvas.paste(resized, (offset_x, offset_y), mask=resized if resized.mode == "RGBA" else None)

    return canvas
