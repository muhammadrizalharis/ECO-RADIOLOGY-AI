import numpy as np
import pytest

from app.imaging import ANATOMIES, build, mark
from app.imaging.components import components
from app.imaging.shapes import SIZE, SLICES, blur


@pytest.mark.parametrize("anatomy", ANATOMIES)
def test_the_number_decides_the_image(anatomy):
    first = build(anatomy, 21).volume
    build.cache_clear()
    assert np.array_equal(first, build(anatomy, 21).volume)
    assert not np.array_equal(first, build(anatomy, 22).volume)
    assert first.shape == (SLICES, SIZE, SIZE) and first.dtype == np.int16
    assert first[:, 0, 0].max() < -900, "sudut citra seharusnya udara"
    with pytest.raises(ValueError):
        first[0, 0, 0] = 1  # citra di tembolok tidak boleh berubah


@pytest.mark.parametrize("anatomy", ANATOMIES)
def test_lesions_are_where_they_are_said_to_be(anatomy):
    phantoms = [build(anatomy, number) for number in range(1, 61)]
    assert 8 < sum(not p.lesions for p in phantoms) < 30
    for phantom in phantoms:
        for lesion in phantom.lesions:
            z, y, x = (round(v) for v in lesion.center)
            left, top, right, bottom = lesion.box
            assert 0 <= left <= x <= right < SIZE and 0 <= top <= y <= bottom < SIZE
            assert lesion.slices[0] <= z <= lesion.slices[1]
            if lesion.radius_px > 6:
                middle = phantom.volume[z, y - 1:y + 2, x - 1:x + 2].mean()
                assert abs(middle - lesion.hu) < 14, "derau 8 HU dirata-ratakan dari 9 piksel"


def test_blur_is_a_plain_average():
    volume = np.random.default_rng(0).normal(size=(2, 9, 9)).astype(np.float32)
    assert blur(volume, 1)[1, 4, 4] == pytest.approx(volume[1, 3:6, 3:6].mean(), abs=1e-5)
    assert blur(volume, 2)[0, 0, 0] == pytest.approx(np.pad(volume[0], 2, mode="edge")[:5, :5].mean(), abs=1e-5)


def flood(mask):
    """Cara lambat tetapi jelas, sebagai pembanding."""
    left, groups = set(zip(*np.nonzero(mask))), []
    while left:
        queue, group = [left.pop()], set()
        while queue:
            point = queue.pop()
            group.add(point)
            for axis in range(3):
                for step in (-1, 1):
                    near = tuple(v + step * (axis == a) for a, v in enumerate(point))
                    if near in left:
                        left.remove(near)
                        queue.append(near)
        groups.append(frozenset(group))
    return set(groups)


@pytest.mark.parametrize("density", [0.0, 0.1, 0.35, 0.6, 1.0])
def test_components_match_flood_fill(density):
    mask = np.random.default_rng(5).random((4, 14, 14)) < density
    index, group, count = components(mask)
    points = list(zip(*np.unravel_index(index, mask.shape)))
    found = {frozenset(p for p, g in zip(points, group) if g == number) for number in range(len(count))}
    assert found == flood(mask)
    assert count.sum() == mask.sum()


def soft_tissue(value=35):
    return np.full((SLICES, SIZE, SIZE), value, dtype=np.int16)


def test_marker_finds_a_planted_lump():
    volume = soft_tissue()
    volume[6:9, 90:100, 40:52] = 70
    (found,) = mark(volume, "kepala")
    assert found.kind == "terang" and found.slices == (6, 8)
    assert found.center == pytest.approx((7, 94.5, 45.5), abs=0.5)
    assert all(abs(a - b) <= 1 for a, b in zip(found.box, (40, 90, 51, 99)))


def test_marker_ignores_what_is_not_a_lump():
    plain, tube, shell = soft_tissue(), soft_tissue(), soft_tissue()
    tube[:, 90:100, 90:100] = 70
    shell[5:10, 50:140, 50:140] = 60
    shell[5:10, 52:138, 52:138] = 35
    for volume in (plain, tube, shell):
        assert mark(volume, "kepala") == []


def test_marker_ignores_lumps_in_fat():
    volume = soft_tissue(-95)
    volume[6:9, 90:100, 40:52] = 20
    assert mark(volume, "abdomen") == []
