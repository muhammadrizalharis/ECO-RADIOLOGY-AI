import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from conftest import Client

TEMPLATES = Path(__file__).resolve().parents[1] / "app" / "templates"
WARNING = "bukan untuk pelayanan medis"
EVIL = "<img src=x onerror=alert(1)>\"'{{ 7*7 }}</textarea><script>alert(1)</script>"


class Page(HTMLParser):
    """Mengumpulkan unsur yang diperiksa di bawah."""

    def __init__(self, text):
        super().__init__()
        self.tags, self.labels, self.inside_label = [], set(), 0
        self.unlabelled = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        self.inside_label += tag == "label"
        if tag in ("input", "select", "textarea") and not self.inside_label and "hidden" not in attrs:
            self.unlabelled.append(attrs)

    def handle_endtag(self, tag):
        self.inside_label -= tag == "label"


@pytest.fixture
def pages(app, pita, dodi, danu, sari):
    """Semua halaman, dengan teks jahat di setiap isian bebas."""
    number = pita.new_exam(note=EVIL)
    dodi.post(f"/api/exams/{number}/readings", json={"findings": EVIL, "impression": EVIL})
    referral = danu.redeem(pita.new_card(number)["code"]).json()["id"]
    visits = [(Client(app), ["/masuk"]),
              (pita, ["/", "/pemeriksaan", f"/pemeriksaan?q={EVIL[:50]}", "/pemeriksaan/baru", f"/pemeriksaan/{number}",
                      f"/pemeriksaan/{number}/kartu", "/pindai", "/rujukan", "/akun", "/bantuan", "/tidak-ada",
                      "/kelola/rs", "/pemeriksaan/abc", "/pemeriksaan?hal=0"]),
              (dodi, [f"/pemeriksaan/{number}"]), (danu, ["/rujukan", f"/rujukan/{referral}"]),
              (sari, ["/", "/kelola/rs", "/kelola/pengguna", "/kelola/audit"])]
    return {f"{path} ({i})": client.get(path).text for i, (client, paths) in enumerate(visits) for path in paths}


def test_text_from_users_never_becomes_html(pages):
    for path, text in pages.items():
        assert "<script>alert" not in text and "<img src=x" not in text, path
        assert not any("onerror" in attrs for _, attrs in Page(text).tags), path
    assert sum("&lt;script&gt;alert(1)" in text for text in pages.values()) == 3
    assert not any("49</textarea" in text for text in pages.values())


def test_nothing_inline_that_the_policy_would_block(pages):
    for path, text in pages.items():
        for tag, attrs in Page(text).tags:
            assert not any(name == "style" or name.startswith("on") for name in attrs), (path, tag)
            assert tag != "style" and (tag != "script" or attrs["src"].startswith("/static/")), path


def test_every_field_has_a_label_and_every_page_the_warning(pages):
    for path, text in pages.items():
        assert Page(text).unlabelled == [], path
        assert WARNING in text and '<html lang="id">' in text, path


def test_forms_are_sent_by_script_or_only_read(pages):
    """Tanpa method=post, kata sandi bisa masuk ke alamat bila JavaScript mati."""
    forms = [attrs for text in pages.values() for tag, attrs in Page(text).tags if tag == "form"]
    assert len(forms) > 15
    for form in forms:
        assert form["method"] == ("post" if "data-api" in form else "get")
        assert form.get("data-api", "/api/").startswith("/api/")


def test_templates_never_switch_off_escaping():
    for file in TEMPLATES.glob("*.html"):
        assert not re.search(r"\|\s*safe|autoescape|Markup", file.read_text(encoding="utf-8")), file.name


def test_scripts_never_build_html():
    for file in (TEMPLATES.parent / "static").glob("*.js"):
        text = file.read_text(encoding="utf-8")
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(", text), file.name


def test_signed_in_people_skip_the_login_page(pita):
    assert pita.get("/masuk").headers["location"] == "/"


def test_errors_do_not_show_internals(pita):
    for path in ("/pemeriksaan/abc", "/pemeriksaan/99999999999999999999999", "/rujukan/-1"):
        response = pita.get(path)
        assert response.status_code == 404 and "Traceback" not in response.text and "sqlite" not in response.text.lower()
