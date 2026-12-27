// Perilaku bersama. Semua perubahan data dikirim lewat fetch dengan header X-Requested-With, yang tidak bisa
// ditambahkan oleh situs lain. Itulah perlindungan CSRF-nya, bersama cookie SameSite=Strict.

function kumpulkan(form) {
  const isi = {};
  for (const el of form.elements) {
    if (!el.name || (el.type === "radio" && !el.checked)) continue;
    if (el.type === "checkbox") isi[el.name] = el.checked;
    else if (el.type === "radio") Object.assign(isi, el.dataset, { [el.name]: Number(el.value) });
    else if ("angka" in el.dataset) isi[el.name] = el.value === "" ? null : Number(el.value);
    else isi[el.name] = el.value;
  }
  return isi;
}

function tampilkanGalat(form, pesan, salah = []) {
  const tempat = form.querySelector("[role=alert]");
  if (tempat) Object.assign(tempat, { textContent: pesan, hidden: false });
  const isian = [...form.elements].filter((el) => el.name);
  for (const el of isian) el.toggleAttribute("aria-invalid", salah.includes(el.name));
  isian.find((el) => salah.includes(el.name))?.focus();
}

// Isi elemen [data-isi] dengan jawaban server. Selalu sebagai teks, tidak pernah sebagai HTML.
function tampilkanHasil(tujuan, hasil) {
  for (const el of tujuan.querySelectorAll("[data-isi]")) {
    const nilai = hasil[el.dataset.isi];
    if (el.tagName === "IMG") el.src = nilai;
    else if (el.dataset.zona) {
      const bentuk = { dateStyle: "long", timeStyle: "short", timeZone: el.dataset.zona };
      el.textContent = new Date(`${nilai}Z`).toLocaleString("id-ID", bentuk);
    } else el.textContent = nilai;
  }
  tujuan.hidden = false;
  tujuan.scrollIntoView({ block: "start" });
}

async function kirim(form) {
  const { api, metode, lanjut, tampilkan, tanya } = form.dataset;
  if (tanya && !confirm(tanya)) return;
  const tombol = form.querySelectorAll("button");
  tombol.forEach((el) => { el.disabled = true; });
  try {
    const jawaban = await fetch(api, {
      method: metode ?? "POST",
      headers: { "Content-Type": "application/json", "X-Requested-With": "eco" },
      body: JSON.stringify(kumpulkan(form)),
    });
    const hasil = jawaban.status === 204 ? {} : await jawaban.json();
    if (jawaban.status === 401 && api !== "/api/auth/login") location.assign("/masuk");
    else if (!jawaban.ok) tampilkanGalat(form, hasil.detail, hasil.fields);
    else if (tampilkan) {
      if (tampilkan === "#jadi") form.hidden = true;
      tampilkanHasil(document.querySelector(tampilkan), hasil);
    } else if (lanjut) location.assign(lanjut.replace("{id}", hasil.id));
    else location.reload();
  } catch {
    tampilkanGalat(form, "Server tidak bisa dihubungi. Coba lagi.");
  } finally {
    tombol.forEach((el) => { el.disabled = false; });
  }
}

document.addEventListener("submit", (kejadian) => {
  if (!("api" in kejadian.target.dataset)) return;
  kejadian.preventDefault();
  kirim(kejadian.target);
});

document.querySelector("[data-cetak]")?.addEventListener("click", () => print());

const menu = document.querySelector(".tombol-menu");
menu?.addEventListener("click", () => {
  menu.setAttribute("aria-expanded", String(menu.getAttribute("aria-expanded") !== "true"));
});
