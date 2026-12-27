"""Phantom kepala: kulit, tulang, otak, ventrikel, dan kadang satu lesi."""
from .shapes import Canvas, Ellipsoid, Lesion

WHITE_MATTER = 31


def draw(canvas: Canvas, rng) -> list[Lesion]:
    width, length = rng.uniform(0.66, 0.74), rng.uniform(0.84, 0.92)
    tilt = rng.uniform(-0.06, 0.06)

    def layer(shrink: float) -> Ellipsoid:
        return Ellipsoid((0, 0, -0.1), (width - shrink, length - shrink, 1.45 - shrink), tilt)

    canvas.fill(layer(0), 40)
    canvas.fill(layer(0.04), 950)
    brain = canvas.inside(layer(0.10))
    canvas.hu[brain] = 37
    canvas.fill(layer(0.19), WHITE_MATTER)
    canvas.fill(Ellipsoid((0, -0.02, 0.1), (0.009, length - 0.12, 1.2), tilt), 46, brain)

    spread = rng.uniform(0.85, 1.25)
    for side in (-1, 1):
        ventricle = Ellipsoid((side * 0.12, -0.06, 0), (0.055 * spread, 0.27, 0.42), side * -0.22)
        canvas.fill(ventricle, 6)
        if rng.random() < 0.3:  # perkapuran kecil yang wajar, sengaja dibuat mengecoh penanda
            spot = (side * 0.16, 0.12 + rng.uniform(-0.03, 0.03), rng.uniform(-0.2, 0.2))
            canvas.fill(Ellipsoid(spot, (0.02, 0.025, 0.09)), rng.uniform(90, 220))
    if rng.random() < 0.3:
        canvas.fill(Ellipsoid((0, 0.17, 0), (0.018, 0.022, 0.08)), rng.uniform(90, 200))

    kind = rng.choice(["terang", "gelap", ""], p=[0.4, 0.3, 0.3])
    if not kind:
        return []
    bright = kind == "terang"
    size = rng.uniform(0.025, 0.14) if bright else rng.uniform(0.05, 0.16)
    side = rng.choice([-1, 1])
    shape = Ellipsoid(
        (side * rng.uniform(0.27, 0.40), rng.uniform(-0.40, 0.40), rng.uniform(-0.45, 0.45)),
        (size * rng.uniform(0.7, 1), size, max(size * 1.6, 0.13)), rng.uniform(-0.8, 0.8),
    )
    hu = rng.uniform(42, 76) if bright else rng.uniform(16, 28)
    canvas.fill(shape, hu, brain)
    return [Lesion(str(kind), shape, hu, abs(hu - WHITE_MATTER))]
