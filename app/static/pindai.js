// Membaca QR dari kamera bila peramban punya BarcodeDetector. Gambar kamera tidak pernah dikirim ke mana pun.
const tombol = document.querySelector("[data-kamera]");
const video = document.querySelector("video");
const form = tombol.form;

async function bisaMembacaQr() {
  if (!("BarcodeDetector" in window) || !navigator.mediaDevices) return false;
  return (await BarcodeDetector.getSupportedFormats()).includes("qr_code");
}

function matikan() {
  video.srcObject?.getTracks().forEach((jalur) => jalur.stop());
  video.srcObject = null;
  video.hidden = true;
  tombol.textContent = "Pakai kamera";
}

async function nyalakan() {
  video.srcObject = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  video.hidden = false;
  tombol.textContent = "Matikan kamera";
  await video.play();
  const pembaca = new BarcodeDetector({ formats: ["qr_code"] });
  while (video.srcObject) {
    const [kode] = await pembaca.detect(video);
    if (kode) {
      form.elements.code.value = kode.rawValue.slice(0, 80);
      matikan();
      form.requestSubmit();
    }
    await new Promise((lanjut) => { setTimeout(lanjut, 200); });
  }
}

if (await bisaMembacaQr()) {
  tombol.hidden = false;
  document.querySelector("[data-tanpa-kamera]").hidden = true;
  tombol.addEventListener("click", () => {
    if (video.srcObject) return matikan();
    nyalakan().catch(() => {
      matikan();
      const galat = form.querySelector("[role=alert]");
      Object.assign(galat, { textContent: "Kamera tidak bisa dipakai. Ketik kodenya saja.", hidden: false });
    });
  });
}
