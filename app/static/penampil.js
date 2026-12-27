// Penampil citra. Semua irisan diunduh sekali sebagai HU mentah, lalu diwarnai di peramban menurut level dan window.
const UKURAN = 192;
const akar = document.querySelector(".penampil");
const kanvas = akar.querySelector("canvas");
const pena = kanvas.getContext("2d");
const irisanKecil = new OffscreenCanvas(UKURAN, UKURAN);
const penaKecil = irisanKecil.getContext("2d");
const mmPerPiksel = Number(akar.dataset.piksel);

const kendali = Object.fromEntries([...akar.querySelectorAll("[name]")]
  .filter((el) => el.type !== "radio").map((el) => [el.name, el]));
const angka = (nama) => Number(kendali[nama].value);
const awal = Object.fromEntries(["irisan", "zoom", "level", "window"].map((nama) => [nama, kendali[nama].value]));

let hu = null;
let tanda = null; // { findings, answer }
let geser = { x: 0, y: 0 };
let ukur = null; // { dari, ke, selesai } dalam piksel citra
let penunjuk = { x: UKURAN / 2, y: UKURAN / 2 };

const modus = () => akar.querySelector("[name=mode]:checked").value;
const pilihModus = (nama) => { akar.querySelector(`[name=mode][value=${nama}]`).checked = true; };
const batasi = (nilai, bawah, atas) => Math.min(atas, Math.max(bawah, nilai));

function atur(nama, nilai) {
  kendali[nama].value = nilai;
  gambar();
}

// Letak citra di kanvas: skala dan sudut kiri atasnya.
function letak() {
  const skala = (kanvas.width / UKURAN) * angka("zoom");
  const tepi = (sumbu) => kanvas.width / 2 - (UKURAN / 2 - geser[sumbu]) * skala;
  return { skala, kiri: tepi("x"), atas: tepi("y") };
}

function keCitra(kejadian) {
  const kotak = kanvas.getBoundingClientRect();
  const { skala, kiri, atas } = letak();
  const rasio = kanvas.width / kotak.width;
  return {
    x: batasi(((kejadian.clientX - kotak.left) * rasio - kiri) / skala, 0, UKURAN - 0.01),
    y: batasi(((kejadian.clientY - kotak.top) * rasio - atas) / skala, 0, UKURAN - 0.01),
  };
}

function warnai() {
  const awalIrisan = (angka("irisan") - 1) * UKURAN * UKURAN;
  const [bawah, lebar] = [angka("level") - angka("window") / 2, angka("window")];
  const citra = penaKecil.createImageData(UKURAN, UKURAN);
  const warna = new Uint32Array(citra.data.buffer);
  for (let i = 0; i < warna.length; i += 1) {
    const terang = batasi(((hu[awalIrisan + i] - bawah) / lebar) * 255, 0, 255) & 255;
    warna[i] = 0xff000000 | (terang << 16) | (terang << 8) | terang;
  }
  penaKecil.putImageData(citra, 0, 0);
}

function gambarKotak(daftar, warna, putus, nama) {
  const { skala, kiri, atas } = letak();
  const irisan = angka("irisan") - 1;
  pena.strokeStyle = pena.fillStyle = warna;
  pena.setLineDash(putus);
  for (const { box: [x0, y0, x1, y1], slices, kind } of daftar) {
    if (irisan < slices[0] || irisan > slices[1]) continue;
    const [x, y] = [kiri + (x0 - 1) * skala, atas + (y0 - 1) * skala];
    const tinggi = (y1 - y0 + 3) * skala;
    pena.strokeRect(x, y, (x1 - x0 + 3) * skala, tinggi);
    // Nama penanda di atas kotak, lesi sebenarnya di bawahnya, supaya tidak bertumpuk.
    pena.fillText(`${nama}: ${kind}`, x, putus.length ? y + tinggi + pena.lineWidth * 9 : y - pena.lineWidth * 3);
  }
  pena.setLineDash([]);
}

function gambarUkur() {
  const { skala, kiri, atas } = letak();
  const silang = ({ x, y }) => {
    const [px, py, r] = [kiri + x * skala, atas + y * skala, pena.lineWidth * 5];
    pena.moveTo(px - r, py); pena.lineTo(px + r, py);
    pena.moveTo(px, py - r); pena.lineTo(px, py + r);
  };
  pena.strokeStyle = "#ffd27a";
  pena.beginPath();
  silang(ukur ? ukur.dari : penunjuk);
  if (ukur) {
    silang(ukur.ke);
    pena.moveTo(kiri + ukur.dari.x * skala, atas + ukur.dari.y * skala);
    pena.lineTo(kiri + ukur.ke.x * skala, atas + ukur.ke.y * skala);
  }
  pena.stroke();
}

function gambar() {
  if (!hu) return;
  const lebar = Math.round(kanvas.clientWidth * devicePixelRatio);
  if (kanvas.width !== lebar) kanvas.width = kanvas.height = lebar;
  warnai();
  const { skala, kiri, atas } = letak();
  pena.shadowBlur = 0;
  pena.fillStyle = "#000";
  pena.fillRect(0, 0, lebar, lebar);
  pena.drawImage(irisanKecil, kiri, atas, UKURAN * skala, UKURAN * skala);
  pena.lineWidth = Math.max(1.5, lebar / 400);
  pena.shadowColor = "#000";
  pena.shadowBlur = 4;
  pena.font = `${Math.max(12 * devicePixelRatio, lebar / 38)}px system-ui, sans-serif`;
  if (tanda && kendali.penanda.checked) gambarKotak(tanda.findings, "#ffb454", [], "penanda");
  if (tanda?.answer && kendali.kunci.checked) gambarKotak(tanda.answer, "#7ff0e6", [6, 6], "sebenarnya");
  if (modus() === "ukur" || ukur) gambarUkur();

  kendali.posisi.value = `Irisan ${angka("irisan")} dari ${kendali.irisan.max}`;
  const di = (angka("irisan") - 1) * UKURAN * UKURAN + Math.floor(penunjuk.y) * UKURAN + Math.floor(penunjuk.x);
  kendali.nilai.value = `${hu[di]} HU di penunjuk`;
  const mm = ukur && Math.hypot(ukur.ke.x - ukur.dari.x, ukur.ke.y - ukur.dari.y) * mmPerPiksel;
  kendali.jarak.value = ukur ? `Jarak ${mm.toFixed(1).replace(".", ",")} mm` : "";
}

function kembalikan() {
  for (const [nama, nilai] of Object.entries(awal)) kendali[nama].value = nilai;
  geser = { x: 0, y: 0 };
  ukur = null;
  pilihModus("irisan");
  gambar();
}

// Tetikus dan sentuhan. Dua jari memperbesar, satu jari mengikuti pilihan "Geser pada citra untuk".
const jari = new Map();
let sisa = 0;
let cubit = null; // jarak dua jari dan perbesaran saat jari kedua menyentuh

const renggang = () => {
  const [a, b] = [...jari.values()];
  return Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
};

function seret(kejadian, lama) {
  const [dx, dy] = [kejadian.clientX - lama.clientX, kejadian.clientY - lama.clientY];
  if (modus() === "ukur") ukur.ke = penunjuk;
  else if (modus() === "geser") {
    const rasio = kanvas.width / kanvas.clientWidth / letak().skala;
    geser = { x: geser.x + dx * rasio, y: geser.y + dy * rasio };
  } else if (modus() === "jendela") {
    kendali.window.value = angka("window") + dx * 2;
    kendali.level.value = angka("level") - dy;
  } else {
    sisa += dy;
    const langkah = Math.trunc(sisa / 14);
    sisa -= langkah * 14;
    kendali.irisan.value = angka("irisan") + langkah;
  }
}

kanvas.addEventListener("pointerdown", (kejadian) => {
  kanvas.setPointerCapture(kejadian.pointerId);
  jari.set(kejadian.pointerId, kejadian);
  sisa = 0;
  penunjuk = keCitra(kejadian);
  if (jari.size === 2) cubit = { jarak: renggang(), zoom: angka("zoom") };
  if (modus() === "ukur" && jari.size === 1) ukur = { dari: penunjuk, ke: penunjuk, selesai: true };
  gambar();
});
kanvas.addEventListener("pointermove", (kejadian) => {
  const lama = jari.get(kejadian.pointerId);
  penunjuk = keCitra(kejadian);
  if (lama) jari.set(kejadian.pointerId, kejadian);
  if (jari.size === 2) kendali.zoom.value = cubit.zoom * (renggang() / cubit.jarak);
  else if (lama) seret(kejadian, lama);
  gambar();
});
for (const nama of ["pointerup", "pointercancel"]) {
  kanvas.addEventListener(nama, (kejadian) => jari.delete(kejadian.pointerId));
}
kanvas.addEventListener("wheel", (kejadian) => {
  const tujuan = angka("irisan") + Math.sign(kejadian.deltaY);
  if (tujuan < 1 || tujuan > Number(kendali.irisan.max)) return; // di irisan ujung, halaman ikut bergulir
  kejadian.preventDefault();
  atur("irisan", tujuan);
}, { passive: false });

// Papan ketik
const PANAH = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };

function tekanSaatMengukur({ key, shiftKey }) {
  if (key in PANAH) {
    const jauh = shiftKey ? 10 : 1;
    const [x, y] = [penunjuk.x + PANAH[key][0] * jauh, penunjuk.y + PANAH[key][1] * jauh];
    penunjuk = { x: batasi(x, 0, UKURAN - 0.01), y: batasi(y, 0, UKURAN - 0.01) };
    if (ukur && !ukur.selesai) ukur.ke = penunjuk;
    else ukur = null;
  } else if (key === "Enter") {
    if (ukur && !ukur.selesai) ukur.selesai = true;
    else ukur = { dari: penunjuk, ke: penunjuk, selesai: false };
  } else return false;
  gambar();
  return true;
}

const PINTASAN = {
  ArrowUp: () => atur("irisan", angka("irisan") - 1),
  ArrowDown: () => atur("irisan", angka("irisan") + 1),
  ArrowLeft: () => atur("level", angka("level") - 5),
  ArrowRight: () => atur("level", angka("level") + 5),
  "[": () => atur("window", angka("window") - 10),
  "]": () => atur("window", angka("window") + 10),
  "+": () => atur("zoom", angka("zoom") + 0.5),
  "=": () => atur("zoom", angka("zoom") + 0.5),
  "-": () => atur("zoom", angka("zoom") - 0.5),
  u: () => { pilihModus(modus() === "ukur" ? "irisan" : "ukur"); ukur = null; gambar(); },
  0: kembalikan,
};

kanvas.addEventListener("keydown", (kejadian) => {
  if (kejadian.ctrlKey || kejadian.metaKey || kejadian.altKey) return;
  const pintas = PINTASAN[kejadian.key.length === 1 ? kejadian.key.toLowerCase() : kejadian.key];
  if (modus() === "ukur" && tekanSaatMengukur(kejadian)) kejadian.preventDefault();
  else if (pintas) {
    kejadian.preventDefault();
    pintas();
  }
});

akar.addEventListener("input", async ({ target }) => {
  if (target.name === "mode") ukur = null;
  if ((target === kendali.penanda || target === kendali.kunci) && !tanda) {
    tanda = await (await fetch(`${akar.dataset.sumber}/markers`)).json();
  }
  gambar();
});
akar.addEventListener("click", ({ target }) => {
  if ("ulang" in target.dataset) kembalikan();
  if (target.dataset.jendela) {
    [kendali.level.value, kendali.window.value] = target.dataset.jendela.split(" ");
    gambar();
  }
});
addEventListener("resize", gambar);

const jawaban = await fetch(`${akar.dataset.sumber}/volume`);
const keterangan = akar.querySelector(".memuat");
if (jawaban.ok) {
  hu = new Int16Array(await jawaban.arrayBuffer());
  keterangan.hidden = true;
  gambar();
} else keterangan.textContent = "Citra tidak bisa dimuat. Muat ulang halaman ini.";
