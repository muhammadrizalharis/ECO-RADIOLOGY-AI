"""Phantom abdomen: hati, limpa, ginjal, tulang belakang, usus, dan kadang satu lesi."""
from .shapes import Canvas, Ellipsoid, Lesion

FAT, MUSCLE, LIVER, KIDNEY = -95, 52, 58, 34


def _bowel(canvas: Canvas, rng, cavity) -> None:
    for _ in range(rng.integers(4, 7)):
        center = (rng.uniform(-0.05, 0.55), rng.uniform(-0.36, -0.02), rng.uniform(-0.7, 0.9))
        radii = (rng.uniform(0.07, 0.13), rng.uniform(0.06, 0.10), rng.uniform(0.2, 0.5))
        canvas.fill(Ellipsoid(center, radii), 44, cavity)
        inner = Ellipsoid(center, tuple(r * 0.72 for r in radii))
        content = rng.choice([-850, 14, 160], p=[0.4, 0.45, 0.15])  # gas, cairan, sisa kontras
        canvas.fill(inner, content, cavity)


def draw(canvas: Canvas, rng) -> list[Lesion]:
    width, depth = rng.uniform(0.86, 0.94), rng.uniform(0.62, 0.70)

    def layer(shrink: float) -> Ellipsoid:
        return Ellipsoid((0, 0, 0), (width - shrink, depth - shrink, 9))

    canvas.fill(layer(0), FAT)
    canvas.fill(layer(0.07), MUSCLE)
    cavity = canvas.inside(layer(0.13))
    canvas.hu[cavity] = FAT
    _bowel(canvas, rng, cavity)

    liver = Ellipsoid((-0.40, -0.08, -0.2), (0.33, 0.38, 1.3), 0.25)
    canvas.fill(liver, LIVER, cavity)
    canvas.fill(Ellipsoid((0.60, 0.02, -0.4), (0.13, 0.22, 0.8), -0.3), 50, cavity)
    for side in (-1, 1):
        canvas.fill(Ellipsoid((side * 0.24, 0.42, 0), (0.17, 0.13, 9)), MUSCLE)
        kidney = (side * 0.34, 0.24, 0.15)
        canvas.fill(Ellipsoid(kidney, (0.115, 0.15, 0.75), side * 0.3), KIDNEY)
        canvas.fill(Ellipsoid((side * 0.30, 0.24, 0.15), (0.035, 0.05, 0.35)), -40)
        rib = (side * (width - 0.10), 0.05, 0)
        canvas.fill(Ellipsoid(rib, (0.018, 0.09, 9)), 480)
    canvas.fill(Ellipsoid((0, 0.32, 0), (0.135, 0.115, 9)), 520)
    canvas.fill(Ellipsoid((0, 0.32, 0), (0.115, 0.095, 9)), 230)
    canvas.fill(Ellipsoid((0, 0.49, 0), (0.05, 0.10, 9)), 480)
    canvas.fill(Ellipsoid((0, 0.46, 0), (0.045, 0.04, 9)), 22)
    canvas.fill(Ellipsoid((0.05, 0.14, 0), (0.05, 0.05, 9)), 42)
    canvas.fill(Ellipsoid((-0.08, 0.15, 0), (0.05, 0.04, 9)), 40)
    if rng.random() < 0.3:  # perkapuran dinding aorta, sengaja dibuat mengecoh penanda
        canvas.fill(Ellipsoid((0.09, 0.13, rng.uniform(-0.6, 0.6)), (0.014, 0.022, 0.12)), rng.uniform(250, 600))

    kind = rng.choice(["terang", "gelap", ""], p=[0.4, 0.3, 0.3])
    if kind == "terang":  # mirip batu di ginjal
        side, size = rng.choice([-1, 1]), rng.uniform(0.008, 0.04)
        center = (side * rng.uniform(0.31, 0.39), rng.uniform(0.17, 0.31), rng.uniform(-0.25, 0.5))
        shape = Ellipsoid(center, (size, size * rng.uniform(0.8, 1.2), max(size * 2, 0.08)))
        hu, tissue = rng.uniform(120, 700), KIDNEY
    elif kind == "gelap":  # mirip nodul di hati
        size = rng.uniform(0.03, 0.13)
        center = (rng.uniform(-0.52, -0.30), rng.uniform(-0.22, 0.05), rng.uniform(-0.6, 0.4))
        shape = Ellipsoid(center, (size, size * rng.uniform(0.8, 1.1), max(size * 2, 0.13)))
        hu, tissue = rng.uniform(10, 52), LIVER
    else:
        return []
    canvas.fill(shape, hu)
    return [Lesion(str(kind), shape, hu, abs(hu - tissue))]
