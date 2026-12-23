"use strict";
/* ========================================================================
   LIBRA — Online Kütüphane Yönetim Sistemi
   Vanilla JS SPA. Hash routing (#/anasayfa, #/kitaplar, #/giris, vb.)
   ======================================================================== */

// ------------------------------------------------------------------ yardımcılar
const $ = (s, k = document) => k.querySelector(s);
const $$ = (s, k = document) => [...k.querySelectorAll(s)];
const e = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tarih = (d) => (d ? new Date(d.length === 10 ? d + "T00:00:00" : d).toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" }) : "-");
const tarihSaat = (d) => new Date(d).toLocaleString("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
const tl = (n) => Number(n || 0).toLocaleString("tr-TR", { style: "currency", currency: "TRY" });

function oku(k) { try { return localStorage.getItem(k); } catch { return null; } }
function yaz(k, v) { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* */ } }

const S = {
  token: oku("token"),
  ben: null,
  kayitModu: false,
  arama: { anahtar: "", kriter: "baslik", musait: false, kategori: "" },
  kitaplar: {},
  okunmamis: 0,
  canliTimer: null,
  seciliKapakDosya: null,
  sadeceKapaksiz: false,
  seciliGecikmeRaporu: null,
};

const KRITERLER = { baslik: "Kitap adı", yazar: "Yazar", isbn: "ISBN", kategori: "Kategori" };
const REZ_DURUM = {
  BEKLIYOR: ["Sırada bekliyor", "uyari"],
  HAZIR: ["Sizin için ayrıldı", "tamam"],
  ALINDI: ["Ödünç alındı", ""],
  IPTAL: ["İptal edildi", ""],
  SURESI_DOLDU: ["Süre doldu", "gecikme"],
};
const UYE_DURUM = {
  AKTIF: ["Aktif", "tamam"],
  BLOKLU: ["Bloklu", "gecikme"],
  MEZUN: ["Mezun", ""],
};

// ---- SVG İkonlar ----
const ICONS = {
  book: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19V5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2Z"/><path d="M4 19a2 2 0 0 0 2 2h12"/><path d="M9 8h6M9 11.5h4"/></svg>`,
  bell: `<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10 21a2 2 0 0 0 4 0"/></svg>`,
  search: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>`,
  plus: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14"/></svg>`,
  return: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/></svg>`,
  lira: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4v12a5 5 0 0 0 5 5M7 12l10-3M7 16l10-3"/></svg>`,
  report: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h6M9 17h6"/></svg>`,
  swap: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3l4 4-4 4"/><path d="M21 7H9a4 4 0 0 0-4 4v1"/><path d="M7 21l-4-4 4-4"/><path d="M3 17h12a4 4 0 0 0 4-4v-1"/></svg>`,
  warn: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 2 20h20L12 3Z"/><path d="M12 10v4M12 17.5v.01"/></svg>`,
  logout: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/></svg>`,
  home: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/></svg>`,
  users: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="4"/><path d="M2 21a7 7 0 0 1 14 0"/><path d="M17 11a3 3 0 1 0 0-6M22 21a6 6 0 0 0-4-5.6"/></svg>`,
  card: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20"/></svg>`,
  chevL: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M15 18l-6-6 6-6"/></svg>`,
  chevR: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M9 18l6-6-6-6"/></svg>`,
  x: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6 6 18M6 6l12 12"/></svg>`,
  cam: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m14.5 2.5 1 1-3 3-1-1z"/></svg>`,
  eye: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>`,
  eyeOff: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/><line x1="2" y1="2" x2="22" y2="22"/></svg>`,
  key: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>`,
  download: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
  checkAll: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6 7 17l-5-5"/><path d="m22 10-7.5 7.5L13 16"/></svg>`,
  edit: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/></svg>`,
  trash: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/></svg>`,
};

// ------------------------------------------------------------------ API
function hataMetni(veri) {
  const d = veri && veri.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return "Girdiğiniz bilgileri kontrol edin: " + d.map((x) => (x.loc || []).slice(1).join(".")).filter(Boolean).join(", ");
  return "İşlem tamamlanamadı";
}

async function api(yol, { method = "GET", body } = {}) {
  const basliklar = {};
  if (!(body instanceof FormData)) {
    basliklar["Content-Type"] = "application/json";
  }
  if (S.token) basliklar.Authorization = "Bearer " + S.token;
  let r;
  try {
    r = await fetch(yol, {
      method,
      headers: basliklar,
      body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body),
    });
  } catch {
    throw new Error("Sunucuya ulaşılamıyor.");
  }
  if (r.status === 204) return null;
  const veri = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (r.status === 401 && S.token) {
      bildir("Oturum süresi doldu. Lütfen tekrar giriş yapın.", true);
      oturumuKapat();
    }
    throw new Error(hataMetni(veri));
  }
  return veri;
}

function bildir(metin, hata = false) {
  const t = document.createElement("div");
  t.className = "toast" + (hata ? " hata" : "");
  t.textContent = metin;
  $("#toasts").append(t);
  setTimeout(() => t.remove(), 4500);
}

function oturumuKapat() {
  S.token = null;
  S.ben = null;
  S.okunmamis = 0;
  if (S.canliTimer) { clearInterval(S.canliTimer); S.canliTimer = null; }
  yaz("token", null);
  location.hash = "#/giris";
  render();
}

// ------------------------------------------------------------------ menü & yönlendirme
const MENU = {
  ogrenci: [
    ["anasayfa", "Ana sayfa"],
    ["kitaplar", "Kitaplar"],
    ["oduncler", "Ödünçlerim"],
    ["borc", "Borcum"],
    ["rezervasyon", "Rezervasyonlarım"],
    ["bildirimler", "Bildirimler"],
  ],
  yonetici: [
    ["anasayfa", "Ana sayfa"],
    ["kitaplar", "Kitaplar"],
    ["oduncler", "Ödünç ve iade"],
    ["cezalar", "Cezalar"],
    ["uyeler", "Üyeler"],
    ["gecikme", "Raporlar"],
  ],
};
const MENU_ICONS = {
  anasayfa: ICONS.home,
  kitaplar: ICONS.book,
  oduncler: ICONS.swap,
  borc: ICONS.lira,
  rezervasyon: ICONS.book,
  bildirimler: ICONS.bell,
  cezalar: ICONS.card,
  uyeler: ICONS.users,
  gecikme: ICONS.report,
};

const rolAnahtari = () => (S.ben && S.ben.rol === "YONETICI" ? "yonetici" : "ogrenci");

function aktifRota() {
  const raw = location.hash.replace(/^#\/?/, "").split("?")[0];
  if (!S.token) return raw === "kayit" ? "kayit" : "giris";
  if (raw === "giris" || raw === "kayit" || !raw) return "anasayfa";
  return raw;
}

function navHTML() {
  const rol = rolAnahtari();
  const rota = aktifRota();
  const initials = S.ben.ad_soyad.split(" ").map(w => w[0]).join("").slice(0, 2).toUpperCase();
  const rolAd = S.ben.rol === "YONETICI" ? "Yönetici" : "Öğrenci";
  return `
  <header class="nav" role="banner">
    <div class="logo"><div class="mark" aria-hidden="true">${ICONS.book}</div><b class="gt">LIBRA</b></div>
    <nav class="tabs" aria-label="Ana menü">
      ${MENU[rol].map(([k, ad]) => `<a href="#/${k}" class="${k === rota ? "on" : ""}" ${k === rota ? 'aria-current="page"' : ""}>${ad}</a>`).join("")}
    </nav>
    <div class="sp"></div>
    <div class="ib" role="button" aria-label="Bildirimler" tabindex="0" onclick="location.hash='#/bildirimler'">
      ${ICONS.bell}${S.okunmamis ? "<i></i>" : ""}
    </div>
    <div class="me" data-act="profilMenuAc" role="button" tabindex="0" aria-label="Kullanıcı profili" style="cursor:pointer">
      <div class="av" title="${e(S.ben.ad_soyad)}">${e(initials)}</div>
      <div><b>${e(S.ben.ad_soyad)}</b><small>${e(rolAd)}</small></div>
    </div>
  </header>
  <div class="profil-popover" id="profil-popover">
    <div class="header-info">
      <b>${e(S.ben.ad_soyad)}</b>
      <small>${e(S.ben.email)} · ${e(rolAd)}</small>
      ${S.ben.ogrenci_no ? `<small style="display:block;margin-top:2px">Öğr No: ${e(S.ben.ogrenci_no)}</small>` : ""}
    </div>
    ${S.ben.rol === "YONETICI" ? `<button class="menu-item" onclick="arkaplanAyarModalAc()">${ICONS.cam} Giriş arka plan videosu</button>` : ""}
    <button class="menu-item" data-act="sifreDegistirModal">${ICONS.key} Şifre değiştir</button>
    <button class="menu-item cikis" data-act="cikis">${ICONS.logout} Güvenli çıkış</button>
  </div>`;
}

function tabBarHTML() {
  const rol = rolAnahtari();
  const rota = aktifRota();
  const items = rol === "yonetici"
    ? [["anasayfa", "Ana sayfa"], ["kitaplar", "Kitaplar"], ["oduncler", "Ödünçler"], ["cezalar", "Cezalar"], ["uyeler", "Üyeler"]]
    : [["anasayfa", "Ana sayfa"], ["kitaplar", "Kitaplar"], ["oduncler", "Ödünçler"], ["borc", "Borcum"], ["bildirimler", "Bildirimler"]];
  return items.map(([k, ad]) =>
    `<a href="#/${k}" class="${k === rota ? "on" : ""}">${MENU_ICONS[k] || ""}${ad}</a>`
  ).join("");
}

// ------------------------------------------------------------------ Drawer
function drawerAc(html) {
  const d = $("#drawer");
  const o = $("#drawer-overlay");
  if (d && o) {
    d.innerHTML = html;
    d.classList.add("acik");
    o.classList.add("acik");
    document.body.style.overflow = "hidden";
  }
}
function drawerKapat() {
  const d = $("#drawer");
  const o = $("#drawer-overlay");
  if (d && o) {
    d.classList.remove("acik");
    o.classList.remove("acik");
    document.body.style.overflow = "";
  }
}

// ------------------------------------------------------------------ Render döngüsü
async function render() {
  const app = $("#app");
  const tabbar = $("#tabbar");

  // Giriş / Kayıt ekranı (Giriş yapılmamışsa)
  if (!S.token) {
    const isKayit = aktifRota() === "kayit";
    app.innerHTML = girisEkrani(isKayit);
    if (tabbar) tabbar.style.display = "none";
    setTimeout(() => initGirisMedya(), 50);
    return;
  }

  if (girisAnimId) { cancelAnimationFrame(girisAnimId); girisAnimId = null; }
  const gv = $("#giris-video");
  if (gv) gv.pause();

  // Token var, kullanıcı bilgisi çek
  if (!S.ben) {
    try {
      S.ben = await api("/auth/ben");
    } catch (err) {
      if (!S.token) return;
      oturumuKapat();
      return;
    }
  }

  if (tabbar) tabbar.style.display = "";
  app.innerHTML = navHTML() + `<div class="wrap" id="icerik-wrap"><main id="icerik" aria-live="polite"></main></div>`;
  $("#tabbar").innerHTML = tabBarHTML();
  await sayfaYukle(true);
}

async function sayfaYukle(ilk = false) {
  const kutu = $("#icerik");
  if (!kutu) return;
  const rol = rolAnahtari();
  const rota = aktifRota();

  if (S.canliTimer) { clearInterval(S.canliTimer); S.canliTimer = null; }

  // Yetki kontrolü: öğrenci yönetici sayfalarına giremez
  const digerRol = rol === "yonetici" ? "ogrenci" : "yonetici";
  if (SAYFALAR[digerRol] && SAYFALAR[digerRol][rota] && !SAYFALAR[rol][rota]) {
    bildir("Bu sayfayı görüntüleme yetkiniz yok.", true);
    location.hash = "#/anasayfa";
    return;
  }

  const sayfaFonksiyonu = SAYFALAR[rol][rota];
  if (!sayfaFonksiyonu) {
    kutu.innerHTML = sayfaBulunamadi(rota);
    return;
  }

  try {
    kutu.innerHTML = await sayfaFonksiyonu();
    kutu.classList.toggle("ilk", ilk);
  } catch (err) {
    if (S.token) kutu.innerHTML = `<div class="bos"><strong>Sayfa yüklenemedi</strong>${e(err.message)}</div>`;
  }

  // Aktif sekmeleri güncelle
  $$(".tabs a").forEach(a => { a.classList.toggle("on", a.getAttribute("href") === "#/" + rota); });
  $$(".tabbar a").forEach(a => { a.classList.toggle("on", a.getAttribute("href") === "#/" + rota); });
  rozetGuncelle();
}

async function rozetGuncelle() {
  if (!S.token) return;
  try {
    const b = await api("/bildirimler");
    S.okunmamis = b.filter((x) => !x.okundu).length;
    const r = $(".ib i");
    if (r) r.style.display = S.okunmamis ? "" : "none";
  } catch { /* */ }
}

window.addEventListener("hashchange", () => {
  const rota = aktifRota();
  if (!S.token && rota !== "giris" && rota !== "kayit") {
    location.hash = "#/giris";
    return;
  }
  if (S.token && (rota === "giris" || rota === "kayit")) {
    location.hash = "#/anasayfa";
    return;
  }
  if (S.token && S.ben) sayfaYukle();
  else render();
});

// Klavye kısayolları (Ctrl+K ve Escape)
document.addEventListener("keydown", (ev) => {
  if ((ev.ctrlKey || ev.metaKey) && ev.key === "k") {
    ev.preventDefault();
    const q = $("#hero-search") || $("#q");
    if (q) { q.focus(); q.select(); }
  }
  if (ev.key === "Escape") {
    pencereKapat();
    drawerKapat();
    profilMenuKapat();
  }
});

// ------------------------------------------------------------------ 404 Sayfası
function sayfaBulunamadi(rota) {
  return `
  <div style="text-align:center;padding:70px 20px">
    <h1 class="gt" style="font-size:3.8rem;font-family:var(--font-head);margin-bottom:8px">404</h1>
    <h2 style="font-size:1.6rem;margin-bottom:14px">Sayfa Bulunamadı</h2>
    <p style="color:var(--mu);margin-bottom:28px">"${e(rota)}" yolu kütüphane sisteminde mevcut değil.</p>
    <a href="#/anasayfa" class="btn-gold" style="display:inline-flex">Ana sayfaya dön</a>
  </div>`;
}

let girisAnimId = null;

async function initGirisMedya() {
  const video = $("#giris-video");
  const canvas = $("#giris-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  let w = canvas.width = window.innerWidth;
  let h = canvas.height = window.innerHeight;
  const onResize = () => {
    if (!canvas) return;
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  };
  window.addEventListener("resize", onResize);

  const particles = Array.from({ length: 45 }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: Math.random() * 2 + 0.8,
    vx: (Math.random() - 0.5) * 0.35,
    vy: -Math.random() * 0.5 - 0.15,
    alpha: Math.random() * 0.55 + 0.2,
  }));

  function renderParticles() {
    if (!$("#giris-canvas")) return;
    ctx.clearRect(0, 0, w, h);
    particles.forEach(p => {
      p.x += p.vx;
      p.y += p.vy;
      if (p.y < -10) { p.y = h + 10; p.x = Math.random() * w; }
      if (p.x < -10) p.x = w + 10;
      if (p.x > w + 10) p.x = -10;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(212, 175, 55, ${p.alpha})`;
      ctx.fill();
    });
    girisAnimId = requestAnimationFrame(renderParticles);
  }
  renderParticles();

  if (video) {
    try {
      video.muted = true;
      video.defaultMuted = true;
      video.playsInline = true;
      const res = await fetch("/ayarlar/arkaplan?t=" + Date.now()).then(r => r.json()).catch(() => ({}));
      const vUrl = res.video_url || "/static/media/giris-arkaplan.mp4";
      if (vUrl) {
        // Tarayıcının eski 404 cevabını önbellekten kullanmasını kesin olarak engelle
        const sep = vUrl.includes("?") ? "&" : "?";
        video.src = vUrl + sep + "v=" + Date.now();
        const baslat = () => {
          video.play().then(() => {
            video.style.opacity = "1";
            const cv = $("#giris-canvas");
            if (cv) cv.style.opacity = "0.25";
          }).catch((err) => {
            console.warn("Otomatik oynatma kısıtlandı:", err);
          });
        };
        video.oncanplay = baslat;
        video.onloadeddata = baslat;
        if (video.readyState >= 2) baslat();
        video.load();
      }
    } catch {
      /* sessizce parçacıklara kalır */
    }
  }

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      if (video) video.pause();
      if (girisAnimId) cancelAnimationFrame(girisAnimId);
    } else {
      if (video && video.style.opacity === "1") video.play().catch(() => {});
      if ($("#giris-canvas")) renderParticles();
    }
  });
}

// ------------------------------------------------------------------ Split Giriş / Kayıt Ekranı
function girisEkrani(isKayit = false) {
  return `
  <div class="giris-video-kapsayici" aria-hidden="true">
    <video id="giris-video" autoplay muted loop playsinline preload="auto" style="opacity:0;transition:opacity .6s ease"></video>
    <canvas id="giris-canvas" class="giris-canvas-fallback"></canvas>
    <div class="giris-video-overlay"></div>
  </div>
  <div class="giris-split">
    <!-- Sol Sütun: Prestij Vitrini -->
    <div class="giris-sol" aria-hidden="true">
      <div class="logo">
        <div class="mark">${ICONS.book}</div>
        <b class="gt">LIBRA</b>
      </div>
      <h1><span>Aradığın kitap,</span><br><span class="gt">rafta seni bekliyor.</span></h1>
      <p class="spot">Tüm kütüphane envanteri, ödünç takipleri, anlık cezalar ve rezervasyonlar tek bir modern cam panelde.</p>
      <div class="sol-fan">
        <div class="cv k1"><i class="orn"></i><h3>Simyacı</h3><em>Coelho</em></div>
        <div class="cv k2"><i class="orn"></i><h3>Temiz Kod</h3><em>Martin</em></div>
        <div class="cv k3"><i class="orn"></i><h3>1984</h3><em>Orwell</em></div>
        <div class="cv k4"><i class="orn"></i><h3>Dönüşüm</h3><em>Kafka</em></div>
      </div>
    </div>

    <!-- Sağ Sütun: Form Kartı -->
    <div class="giris-sag">
      <div class="sekmeler" role="tablist">
        <button role="tab" aria-selected="${!isKayit}" onclick="location.hash='#/giris'">Giriş yap</button>
        <button role="tab" aria-selected="${isKayit}" onclick="location.hash='#/kayit'">Kayıt ol</button>
      </div>

      ${!isKayit ? `
      <!-- Giriş Formu -->
      <form data-form="giris" id="form-giris">
        <div class="alan">
          <label for="g-email">E-posta Adresi</label>
          <input id="g-email" name="email" type="email" required autocomplete="email" placeholder="ornek@ogr.firat.edu.tr">
          <span class="alan-hata" id="hata-email"></span>
        </div>
        <div class="alan">
          <label for="g-sifre">Şifre</label>
          <div class="sifre-kapsul">
            <input id="g-sifre" name="sifre" type="password" required autocomplete="current-password" placeholder="••••••••">
            <button type="button" class="sifre-toggle" data-act="sifreToggle" data-target="g-sifre" aria-label="Şifreyi göster">${ICONS.eye}</button>
          </div>
          <span class="alan-hata" id="hata-sifre"></span>
        </div>
        <div id="genel-giris-hata" class="alan-hata" style="margin-bottom:12px;font-size:13px"></div>
        <button class="btn-gold" type="submit" id="btn-giris" style="width:100%;margin-top:8px">Giriş yap</button>
      </form>` : `
      <!-- Kayıt Formu (Yalnızca Öğrenci) -->
      <form data-form="kayit" id="form-kayit">
        <div class="alan">
          <label for="k-ad">Ad Soyad</label>
          <input id="k-ad" name="ad_soyad" required minlength="2" autocomplete="name" placeholder="Adınız Soyadınız">
          <span class="alan-hata" id="hata-k-ad"></span>
        </div>
        <div class="ikili">
          <div class="alan">
            <label for="k-no">Öğrenci Numarası</label>
            <input id="k-no" name="ogrenci_no" required minlength="3" placeholder="900000001">
            <span class="alan-hata" id="hata-k-no"></span>
          </div>
          <div class="alan">
            <label for="k-bol">Bölüm</label>
            <input id="k-bol" name="bolum" placeholder="Yazılım Müh.">
          </div>
        </div>
        <div class="alan">
          <label for="k-email">E-posta Adresi</label>
          <input id="k-email" name="email" type="email" required autocomplete="email" placeholder="ad@ogr.firat.edu.tr">
          <span class="alan-hata" id="hata-k-email"></span>
        </div>
        <div class="alan">
          <label for="k-sifre">Şifre (en az 8 karakter)</label>
          <div class="sifre-kapsul">
            <input id="k-sifre" name="sifre" type="password" required minlength="8" autocomplete="new-password" placeholder="••••••••" oninput="sifreGucuKontrol(this.value)">
            <button type="button" class="sifre-toggle" data-act="sifreToggle" data-target="k-sifre" aria-label="Şifreyi göster">${ICONS.eye}</button>
          </div>
          <div class="sifre-guc-bar"><div class="sifre-guc-dolgu" id="sifre-bar"></div></div>
          <span class="sifre-guc-metin" id="sifre-metin">Şifre gücü</span>
        </div>
        <div class="alan">
          <label for="k-sifre-tekrar">Şifre Tekrar</label>
          <div class="sifre-kapsul">
            <input id="k-sifre-tekrar" name="sifre_tekrar" type="password" required minlength="8" autocomplete="new-password" placeholder="••••••••">
            <button type="button" class="sifre-toggle" data-act="sifreToggle" data-target="k-sifre-tekrar" aria-label="Şifreyi göster">${ICONS.eye}</button>
          </div>
          <span class="alan-hata" id="hata-k-sifre-tekrar"></span>
        </div>
        <div id="genel-kayit-hata" class="alan-hata" style="margin-bottom:12px;font-size:13px"></div>
        <button class="btn-gold" type="submit" id="btn-kayit" style="width:100%;margin-top:6px">Öğrenci Olarak Kayıt Ol</button>
      </form>`}
    </div>
  </div>`;
}

function sifreGucuKontrol(val) {
  const bar = $("#sifre-bar");
  const metin = $("#sifre-metin");
  if (!bar || !metin) return;
  let puan = 0;
  if (val.length >= 8) puan += 30;
  if (/[A-Z]/.test(val)) puan += 25;
  if (/[a-z]/.test(val)) puan += 20;
  if (/[0-9]/.test(val)) puan += 25;

  bar.style.width = puan + "%";
  if (puan < 40) {
    bar.style.backgroundColor = "var(--rose)";
    metin.textContent = "Zayıf şifre (en az 8 karakter, büyük-küçük harf ve rakam önerilir)";
    metin.style.color = "var(--rose)";
  } else if (puan < 75) {
    bar.style.backgroundColor = "var(--g2)";
    metin.textContent = "Orta seviye şifre";
    metin.style.color = "var(--g2)";
  } else {
    bar.style.backgroundColor = "#4ade80";
    metin.textContent = "Güçlü şifre";
    metin.style.color = "#4ade80";
  }
}

// ------------------------------------------------------------------ Kitap Kapak Bileşeni
const coverClass = (idx) => ["k1", "k2", "k3", "k4", "k5"][idx % 5];
const bosDurum = (baslik, aciklama = "") => `<div class="bos"><strong>${e(baslik)}</strong>${e(aciklama)}</div>`;
const sayfaBasligi = (baslik, alt = "", sag = "") => `<div class="baslik-satir"><div><h1>${e(baslik)}</h1>${alt ? `<p class="alt">${e(alt)}</p>` : ""}</div>${sag}</div>`;

function coverHTML(kitap, idx = 0, rank) {
  const cls = coverClass(idx);
  const imgHTML = kitap.kapak_url
    ? `<img class="cv-img" src="${e(kitap.kapak_url)}" alt="${e(kitap.baslik)}" loading="lazy" onerror="this.remove()">`
    : "";
  return `
  <div class="cv ${cls}">
    ${imgHTML}
    ${rank !== undefined ? `<span class="rk">#${rank}</span>` : ""}
    <i class="orn"></i>
    <h3>${e(kitap.baslik)}</h3>
    <em>${e(kitap.yazar ? kitap.yazar.split(" ").pop() : "")}</em>
  </div>`;
}

// ------------------------------------------------------------------ Arama ve Kitap Listesi
function aramaFormu() {
  const a = S.arama;
  return `<form class="arama" data-form="ara" role="search">
    <div class="alan"><label for="q">Ara</label><input id="q" name="anahtar" value="${e(a.anahtar)}" placeholder="Kitap adı, yazar, ISBN..."></div>
    <div class="alan"><label for="kr">Ölçüt</label><select id="kr" name="kriter">${Object.entries(KRITERLER).map(([k, ad]) => `<option value="${k}" ${a.kriter === k ? "selected" : ""}>${ad}</option>`).join("")}</select></div>
    <label class="onay"><input type="checkbox" name="musait" ${a.musait ? "checked" : ""}>Sadece rafta</label>
    <button class="btn-gold" style="height:40px;padding:0 16px">Ara</button>
  </form>`;
}

async function kitapListesi() {
  const q = new URLSearchParams({ anahtar: S.arama.anahtar, kriter: S.arama.kriter, sadece_musait: S.arama.musait });
  const liste = await api("/kitaplar?" + q);
  S.kitaplar = Object.fromEntries(liste.map((k) => [k.isbn, k]));
  return liste;
}

// ================================================================
// ANA SAYFA (Yönetici)
// ================================================================
async function anasayfaYonetici() {
  const [ist, kitaplar] = await Promise.all([
    api("/yonetici/istatistik"),
    api("/kitaplar?anahtar=&kriter=baslik&sadece_musait=false"),
  ]);
  let hareketler = [];
  try { hareketler = await api("/yonetici/hareketler"); } catch { /* opsiyonel */ }
  let geciken = [];
  try { const r = await api("/yonetici/gecikme-raporu"); geciken = r.satirlar || []; } catch { /* */ }

  const heroKitaplar = (ist.en_cok_okunanlar || []).slice(0, 4);
  while (heroKitaplar.length < 4 && kitaplar[heroKitaplar.length]) {
    heroKitaplar.push(kitaplar[heroKitaplar.length]);
  }

  const feedItems = hareketler.slice(0, 5);
  const feedHTML = feedItems.length ? feedItems.map((h, i) => {
    const isIade = !!h.iade_tarihi;
    const isGecikme = h.gecikme_gunu > 0;
    const icon = isGecikme ? ICONS.warn : isIade ? ICONS.return : ICONS.logout;
    const desc = isGecikme && h.kayip ? "Kayıp olarak işlendi" : isGecikme ? `${h.gecikme_gunu} gün gecikme` : isIade ? "İade alındı" : "Ödünç verildi";
    return `<div class="f ${isIade ? "w" : ""}">
      <div class="icon">${icon}</div>
      <div><b>${e(h.ogrenci_adi)} · "${e(h.baslik)}"</b><small>${e(desc)}</small></div>
      <time>${i + 1} dk</time>
    </div>`;
  }).join("") : `<div class="bos" style="padding:20px"><strong>Henüz işlem yok</strong></div>`;

  const enCok = ist.en_cok_okunanlar || [];
  const enCokKitapData = [];
  for (const ec of enCok) {
    const k = kitaplar.find(b => b.baslik === ec.baslik);
    enCokKitapData.push({ ...ec, ...(k || {}), isbn: k ? k.isbn : "" });
  }

  const gecikListe = geciken.slice(0, 4);

  const katMap = {};
  for (const k of kitaplar) {
    if (!katMap[k.kategori]) katMap[k.kategori] = { toplam: 0, rafta: 0 };
    katMap[k.kategori].toplam += k.toplam_adet;
    katMap[k.kategori].rafta += k.mevcut_adet;
  }

  const chartData = [0, 0, 0, 0, 0, 0, 0, 0];
  const iadeData = [0, 0, 0, 0, 0, 0, 0, 0];
  for (const h of hareketler) {
    const d = new Date(h.alis_tarihi + "T12:00:00");
    const slot = Math.min(7, Math.max(0, Math.floor((d.getHours() - 8) / 2)));
    if (h.iade_tarihi) iadeData[slot]++; else chartData[slot]++;
  }
  const chartId = "chart-" + Date.now();

  const html = `
  <section class="hero">
    <div>
      <span class="eyebrow">Online Kütüphane Sistemi</span>
      <h1><span>Tüm kütüphane,</span><span class="gt">tek ekranda.</span></h1>
      <p class="l">Kitapları, ödünçleri, cezaları ve üyeleri tek yerden yönet. Aradığın her şey bir arama uzağında.</p>
      <div class="big">
        ${ICONS.search}
        <input type="text" id="hero-search" placeholder="Kitap, yazar, ISBN veya üye numarası ara…" aria-label="Ara">
        <button class="btn-gold" style="height:48px;padding:0 22px" data-act="heroSearchBtn">Ara</button>
      </div>
      <div class="chips">
        <span class="chip" data-act="kitapEkleModal">${ICONS.plus}Kitap ekle</span>
        <span class="chip" data-act="kioskAc" data-tab="iade">${ICONS.return}İade al</span>
        <span class="chip" onclick="location.hash='#/cezalar'">${ICONS.lira}Borç öde</span>
        <span class="chip" onclick="location.hash='#/gecikme'">${ICONS.report}Rapor al</span>
      </div>
    </div>
    <div class="fan" aria-hidden="true">
      <div class="float a"><small>Şu an ödünçte</small><b class="gt">${ist.aktif_odunc} kitap</b></div>
      <div class="float b"><small>Toplam kitap</small><b>${ist.toplam_nusha} nüsha</b></div>
      ${heroKitaplar.map((k, i) => coverHTML(k, i)).join("")}
    </div>
  </section>

  <!-- İSTATİSTİKLER (Uydurma oranlar kaldırıldı, gerçek veriler gösteriliyor) -->
  <section class="stats" aria-label="İstatistikler">
    <div class="st">
      <div class="h">${ICONS.book}Toplam kitap</div>
      <b>${ist.toplam_nusha}</b>
      <small>${ist.kitap_cesidi} farklı kitap çeşidi</small>
    </div>
    <div class="st">
      <div class="h">${ICONS.swap}Şu an ödünçte</div>
      <b>${ist.aktif_odunc}</b>
      <small>${ist.mevcut_nusha} nüsha rafta müsait</small>
    </div>
    <div class="st warn">
      <div class="h">${ICONS.warn}Geciken</div>
      <b>${ist.gecikmis_odunc}</b>
      <small>Gecikmiş ödünç kaydı</small>
    </div>
    <div class="st">
      <div class="h">${ICONS.lira}Tahsil edilen ceza</div>
      <b>${tl(ist.toplam_ceza_geliri)}</b>
      <small>Toplam kasa geliri</small>
    </div>
  </section>

  <!-- CHART + LIVE FEED -->
  <section class="row r1">
    <div class="card">
      <h2><span class="gt">Ödünç ve iade hareketi</span><button onclick="location.hash='#/gecikme'">Rapor</button></h2>
      <p class="sub">Günün saatlik işlem yoğunluğu</p>
      <div class="leg"><span><i style="background:#d4af37"></i>Ödünç verilen</span><span><i style="background:#fff;border-radius:50%"></i>İade alınan</span></div>
      <div id="${chartId}" style="width:100%;height:200px"></div>
    </div>
    <div class="card">
      <h2><span class="gt">Canlı akış</span><span class="live"><i></i>Canlı</span></h2>
      <p class="sub">Son kütüphane işlemleri (30 sn yenilenir)</p>
      <div class="feed" id="live-feed">${feedHTML}</div>
    </div>
  </section>

  <!-- 3D TWIN -->
  <section class="row" style="margin-top:18px">
    <div style="width:100%">
      <div class="card twin-card" id="twin-container">
        <div class="twin-overlay">
          <div>
            <h2 style="margin:0"><span class="gt">Salon Dijital İkizi</span></h2>
            <p class="sub" style="margin-bottom:8px">Kategori bazlı raf doluluk oranları (Raf seçip kitapları listeleyin)</p>
            <div class="twin-pills" id="twin-pills"></div>
          </div>
          <button class="twin-reset" data-act="twinReset" aria-label="Kamerayı sıfırla">${ICONS.cam} Sıfırla</button>
        </div>
        <div id="twin-tooltip" class="twin-tooltip"></div>
      </div>
      <div id="twin-kategori-panel" class="twin-kategori-panel" style="display:none"></div>
    </div>
  </section>

  <!-- TOP BOOKS + LATE BOOKS -->
  <section class="row r2">
    <div class="card">
      <h2><span class="gt">En çok okunanlar</span><a href="#/kitaplar">Tüm kitaplar</a></h2>
      <p class="sub">En çok ödünç alınan başlıklar</p>
      <div style="position:relative">
        <div class="shelf-scroll" id="shelf-scroll">
          <div class="shelf" style="display:flex;gap:16px;min-width:min-content">
            ${enCokKitapData.map((k, i) => {
              const kitapFull = kitaplar.find(b => b.baslik === k.baslik);
              const rafta = kitapFull ? kitapFull.mevcut_adet : 0;
              const toplam = kitapFull ? kitapFull.toplam_adet : 0;
              const yok = rafta === 0;
              return `<article class="bk" style="flex:0 0 160px;scroll-snap-align:start;cursor:pointer" onclick="kitapDetayAc('${e(k.isbn)}')">
                ${coverHTML(kitapFull || k, i, i + 1)}
                <p>${e(k.baslik)}</p>
                <small>${e(k.yazar || "")}</small>
                <div class="d ${yok ? "x" : ""}"><i></i>${yok ? "Rafta yok" : `${rafta} / ${toplam} rafta`}</div>
                <button class="bb ${yok ? "l" : ""}" onclick="event.stopPropagation();${yok ? `rezerveEt('${e(k.isbn)}')` : `oduncVer('${e(k.isbn)}')`}">${yok ? "Sıraya gir" : "Ödünç ver"}</button>
              </article>`;
            }).join("")}
          </div>
        </div>
        <button class="shelf-nav prev" data-act="shelfPrev" aria-label="Önceki">${ICONS.chevL}</button>
        <button class="shelf-nav next" data-act="shelfNext" aria-label="Sonraki">${ICONS.chevR}</button>
      </div>
    </div>
    <div class="card">
      <h2><span class="gt">Geciken kitaplar</span><a href="#/gecikme">Rapor</a></h2>
      <p class="sub">Ceza işleyen ödünçler</p>
      <div class="late">
        ${gecikListe.length ? gecikListe.map(g => `
          <div class="lr">
            <b>${e(g.baslik)}</b>
            <div class="t"><span>${tl(g.tahmini_ceza)}</span><em>${g.gecikme_gunu} gün</em></div>
            <small>${e(g.ogrenci_adi)} · ${e(g.ogrenci_no || "")}</small>
          </div>
        `).join("") : `<div class="bos" style="padding:20px"><strong>Geciken kitap yok</strong>Tüm kitaplar zamanında teslim edildi.</div>`}
      </div>
    </div>
  </section>

  <!-- FOOTER -->
  <footer class="footer">
    <div><span class="brand gt">LIBRA</span><span class="copy"> · © 2026</span></div>
    <div class="status" id="sys-status"><i></i>Sistem kontrolü...</div>
  </footer>`;

  setTimeout(() => {
    drawSimpleChart(chartId, chartData, iadeData);
    init3DTwin(katMap);
    startLiveFeed();
    checkHealth();
  }, 50);

  return html;
}

// ================================================================
// ANA SAYFA (Öğrenci)
// ================================================================
async function anasayfaOgrenci() {
  const [aktif, borc, rezler] = await Promise.all([
    api("/odunc/aktif"),
    api("/borc"),
    api("/rezervasyon"),
  ]);
  let kitaplar = [];
  try { kitaplar = await api("/kitaplar?anahtar=&kriter=baslik&sadece_musait=false"); } catch { /* */ }

  const heroKitaplar = kitaplar.slice(0, 4);
  const siradakiRez = rezler.find(r => r.durum === "HAZIR" || r.durum === "BEKLIYOR");
  const yaklasanTeslim = aktif.reduce((en, k) => {
    if (!en || new Date(k.son_teslim_tarihi) < new Date(en.son_teslim_tarihi)) return k;
    return en;
  }, null);

  const enYakinGun = yaklasanTeslim ? Math.max(0, Math.ceil((new Date(yaklasanTeslim.son_teslim_tarihi) - new Date()) / 86400000)) : null;

  const html = `
  <section class="hero">
    <div>
      <span class="eyebrow">Öğrenci Portalı</span>
      <h1><span>Aradığın bilgi,</span><span class="gt">tek tıkla elinde.</span></h1>
      <p class="l">Kitap ara, ödünç al, iade et. Kütüphane kuralları gereği aynı anda en fazla 3 kitap alabilirsiniz.</p>
      <div class="big">
        ${ICONS.search}
        <input type="text" id="hero-search" placeholder="Kitap, yazar veya ISBN ara…" aria-label="Ara">
        <button class="btn-gold" style="height:48px;padding:0 22px" data-act="heroSearchBtn">Ara</button>
      </div>
      <div class="chips">
        <span class="chip" onclick="location.hash='#/kitaplar'">${ICONS.search}Kitap ara</span>
        <span class="chip" onclick="location.hash='#/oduncler'">${ICONS.return}İade et</span>
        <span class="chip" onclick="location.hash='#/borc'">${ICONS.lira}Borç öde</span>
        <span class="chip" onclick="location.hash='#/rezervasyon'">${ICONS.book}Rezervasyonlarım</span>
      </div>
    </div>
    <div class="fan" aria-hidden="true">
      <div class="float a"><small>Ödünçte olan</small><b class="gt">${aktif.length} / 3</b></div>
      ${yaklasanTeslim ? `<div class="float b"><small>Sıradaki iade</small><b>${e(yaklasanTeslim.baslik.length > 12 ? yaklasanTeslim.baslik.slice(0, 12) + "…" : yaklasanTeslim.baslik)} · ${enYakinGun} gün</b></div>` : ""}
      ${heroKitaplar.map((k, i) => coverHTML(k, i)).join("")}
    </div>
  </section>

  <section class="stats" aria-label="İstatistikler">
    <div class="st">
      <div class="h">${ICONS.book}Ödünçte</div>
      <b>${aktif.length} / 3</b>
      <small>Kalan hak: ${3 - aktif.length} kitap</small>
    </div>
    <div class="st ${borc.toplam_borc > 0 ? "warn" : ""}">
      <div class="h">${ICONS.lira}Toplam Borç</div>
      <b>${tl(borc.toplam_borc)}</b>
      <small>${borc.toplam_borc > 0 ? "Borç bitene kadar yeni ödünç alınamaz" : "Borcunuz bulunmuyor"}</small>
    </div>
    <div class="st">
      <div class="h">${ICONS.book}Rezervasyon</div>
      <b>${rezler.filter(r => r.durum === "BEKLIYOR" || r.durum === "HAZIR").length}</b>
      <small>${siradakiRez ? `Sıradaki: "${e(siradakiRez.baslik)}"` : "Aktif rezervasyon yok"}</small>
    </div>
    <div class="st">
      <div class="h">${ICONS.bell}Yaklaşan teslim</div>
      <b>${enYakinGun !== null ? enYakinGun + " gün" : "—"}</b>
      <small>${yaklasanTeslim ? e(yaklasanTeslim.baslik) : "Üzerinizde kitap yok"}</small>
    </div>
  </section>

  <!-- Sende Olan Kitaplar -->
  <section class="row" style="margin-top:20px">
    <div class="card" style="width:100%">
      <h2><span class="gt">Sende Olan Kitaplar</span><a href="#/oduncler">Ödünçlerime git</a></h2>
      <p class="sub">Şu an okumakta olduğunuz ödünç kayıtları</p>
      ${aktif.length ? `<div class="shelf" style="grid-template-columns:repeat(auto-fill, minmax(200px, 1fr))">
        ${aktif.map((k, i) => {
          const gec = k.gecikme_gunu > 0;
          return `<article class="bk" style="cursor:pointer" onclick="kitapDetayAc('${e(k.isbn)}')">
            ${coverHTML(k, i)}
            <p>${e(k.baslik)}</p>
            <small>${gec ? `<span style="color:var(--rose);font-weight:700">${k.gecikme_gunu} gün gecikti (${tl(k.gecikme_gunu * 5)})</span>` : `Son teslim: ${tarih(k.son_teslim_tarihi)}`}</small>
            <div style="display:flex;gap:6px;margin-top:8px">
              <button class="btn kucuk" onclick="event.stopPropagation();iadeEt(${k.id})">İade et</button>
              <button class="btn kucuk" ${k.uzatildi || gec ? "disabled title='Süre daha önce uzatılmış veya gecikmiş'" : ""} onclick="event.stopPropagation();sureUzat(${k.id})">Uzat</button>
            </div>
          </article>`;
        }).join("")}
      </div>` : bosDurum("Üzerinizde kitap yok", "Kitaplar sayfasından ilginizi çeken bir kitabı ödünç alabilirsiniz.")}
    </div>
  </section>

  <footer class="footer">
    <div><span class="brand gt">LIBRA</span><span class="copy"> · © 2026</span></div>
    <div class="status" id="sys-status"><i></i>Sistem kontrolü...</div>
  </footer>`;

  setTimeout(() => checkHealth(), 50);
  return html;
}

// ================================================================
// KİTAPLAR SAYFASI (Öğrenci & Yönetici ortak zengin arayüz)
// ================================================================
async function ogrKitaplar() {
  const [liste, aktif, rezler] = await Promise.all([
    kitapListesi(),
    api("/odunc/aktif"),
    api("/rezervasyon"),
  ]);
  const sizde = new Set(aktif.map((o) => o.isbn));
  const rezByIsbn = {};
  for (const r of rezler) if (r.durum === "BEKLIYOR" || r.durum === "HAZIR") rezByIsbn[r.isbn] = r;

  // Kategoriler
  const kategoriler = ["Tümü", ...new Set(liste.map(k => k.kategori).filter(Boolean))];

  return `
  ${sayfaBasligi("Kitap Kataloğu", "Kütüphanedeki tüm eserleri inceleyin, ödünç alın veya sıraya girin.")}
  ${aramaFormu()}

  <!-- Kategori çipleri -->
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:24px">
    ${kategoriler.map(kat => `
      <button class="chip ${S.arama.kategori === kat || (kat === 'Tümü' && !S.arama.kategori) ? 'on' : ''}"
        onclick="kategoriFiltrele('${kat === 'Tümü' ? '' : e(kat)}')">${e(kat)}</button>
    `).join("")}
  </div>

  ${liste.length ? `
  <div class="shelf" style="grid-template-columns:repeat(auto-fill, minmax(180px, 1fr));gap:20px">
    ${liste.filter(k => !S.arama.kategori || k.kategori === S.arama.kategori).map((k, i) => {
      const rez = rezByIsbn[k.isbn];
      let eylemBtn = "";
      if (sizde.has(k.isbn)) {
        eylemBtn = `<span class="badge">Sizde</span>`;
      } else if (rez && rez.durum === "HAZIR") {
        eylemBtn = `<button class="btn kucuk" style="background:var(--g);color:#26040d" onclick="event.stopPropagation();oduncVer('${e(k.isbn)}')">Ödünç al</button>`;
      } else if (rez) {
        eylemBtn = `<span class="badge">Sıradasınız</span>`;
      } else if (k.musait) {
        eylemBtn = `<button class="btn kucuk" onclick="event.stopPropagation();oduncVer('${e(k.isbn)}')">Ödünç al</button>`;
      } else {
        eylemBtn = `<button class="btn kucuk" onclick="event.stopPropagation();rezerveEt('${e(k.isbn)}')">Sıraya gir</button>`;
      }

      return `
      <article class="bk" style="cursor:pointer" onclick="kitapDetayAc('${e(k.isbn)}')">
        ${coverHTML(k, i)}
        <p title="${e(k.baslik)}">${e(k.baslik)}</p>
        <small>${e(k.yazar)}</small>
        <div class="d ${k.musait ? "" : "x"}"><i></i>${k.musait ? `${k.mevcut_adet} / ${k.toplam_adet} rafta` : "Rafta yok"}</div>
        <div style="margin-top:10px">${eylemBtn}</div>
      </article>`;
    }).join("")}
  </div>` : bosDurum("Sonuç bulunamadı", "Arama kriterlerinizi değiştirmeyi deneyin.")}`;
}

async function yonKitaplar() {
  const liste = await kitapListesi();
  const filtrelenmis = S.sadeceKapaksiz ? liste.filter(k => !k.kapak_url) : liste;

  return `
  ${sayfaBasligi("Kitap Yönetimi", "Kitap ekleyin, düzenleyin, nüsha artırın ve kapak fotoğraflarını yönetin.",
    `<button class="btn-gold" data-act="kitapEkleModal">${ICONS.plus} Yeni Kitap Ekle</button>`)}
  ${aramaFormu()}

  <div style="display:flex;align-items:center;justify-content:space-between;margin:10px 0 16px;flex-wrap:wrap;gap:12px">
    <label style="display:inline-flex;align-items:center;gap:8px;font-size:13.5px;cursor:pointer;background:rgba(38,4,13,.6);padding:6px 14px;border-radius:20px;border:1px solid var(--ln)">
      <input type="checkbox" id="chk-kapaksiz" ${S.sadeceKapaksiz ? "checked" : ""} onchange="S.sadeceKapaksiz=this.checked;sayfaYukle()">
      <span>Yalnızca kapağı olmayan kitapları göster (${liste.filter(k => !k.kapak_url).length})</span>
    </label>
    <small style="color:var(--mu)">Toplam ${liste.length} kitap çeşidi listeleniyor</small>
  </div>

  <div class="tablo-kapsayici">
    <table class="tablo">
      <thead>
        <tr>
          <th>Kapak</th>
          <th>ISBN</th>
          <th>Kitap Adı</th>
          <th>Yazar</th>
          <th>Kategori</th>
          <th>Fiyat</th>
          <th>Stok (Rafta/Toplam)</th>
          <th style="text-align:right">Eylemler</th>
        </tr>
      </thead>
      <tbody>
        ${filtrelenmis.length ? filtrelenmis.map(k => `
          <tr>
            <td>
              <div style="cursor:pointer" onclick="kapakYukleModalAc('${e(k.isbn)}')" title="Kapağı değiştir veya yükle">
                ${k.kapak_url
                  ? `<img src="${e(k.kapak_url)}" alt="${e(k.baslik)}" class="tablo-kapak" onerror="this.src='/static/images/fallback.png'">`
                  : `<div class="tablo-kapak" style="display:grid;place-items:center;color:var(--g2);font-size:10px">${ICONS.cam}</div>`}
              </div>
            </td>
            <td><code>${e(k.isbn)}</code></td>
            <td><strong style="cursor:pointer;color:var(--g2)" onclick="kitapDetayAc('${e(k.isbn)}')">${e(k.baslik)}</strong></td>
            <td>${e(k.yazar)}</td>
            <td><span class="badge">${e(k.kategori)}</span></td>
            <td>${tl(k.fiyat)}</td>
            <td>
              <span class="badge ${k.musait ? "yesil" : "kirmizi"}">${k.mevcut_adet} / ${k.toplam_adet}</span>
            </td>
            <td style="text-align:right;white-space:nowrap">
              <button class="btn kucuk" onclick="kapakYukleModalAc('${e(k.isbn)}')">${ICONS.cam} Kapak</button>
              <button class="btn kucuk" onclick="nushaModalAc('${e(k.isbn)}')">${ICONS.plus} Nüsha</button>
              <button class="btn kucuk" onclick="kitapDuzenleModalAc('${e(k.isbn)}')">${ICONS.edit} Düzenle</button>
              <button class="btn kucuk tehlike" onclick="kitapSilOnay('${e(k.isbn)}')">${ICONS.trash} Sil</button>
            </td>
          </tr>
        `).join("") : `<tr><td colspan="8" style="text-align:center;padding:30px">Kriterlere uygun kitap bulunamadı.</td></tr>`}
      </tbody>
    </table>
  </div>`;
}

// ================================================================
// ÖDÜNÇ VE İADE SAYFASI
// ================================================================
async function ogrOduncler() {
  const [aktif, gecmis] = await Promise.all([api("/odunc/aktif"), api("/odunc/gecmis")]);
  const kapali = gecmis.filter((k) => k.iade_tarihi);

  return sayfaBasligi("Ödünçlerim", "Aynı anda en fazla 3 kitap alabilirsiniz. Ödünç süresi 15 gündür.") +
    (aktif.length ? `
    <div style="display:grid;gap:16px;margin-bottom:30px">
      ${aktif.map(k => {
        const gec = k.gecikme_gunu > 0;
        return `
        <article class="fis ${gec ? "gecikti" : ""}">
          <div class="fis-sol">
            <h3>${e(k.baslik)}</h3>
            <p class="daktilo">Barkod: ${e(k.barkod)} · Alış: ${tarih(k.alis_tarihi)}</p>
            ${gec ? `<p class="gec">${k.gecikme_gunu} gün gecikme (İşleyen Ceza: ${tl(k.gecikme_gunu * 5)})</p>` : ""}
          </div>
          <div class="fis-sag">
            <p class="daktilo">Son Teslim</p>
            <div class="damga">${tarih(k.son_teslim_tarihi)}</div>
            <div class="eylem">
              <button class="btn kucuk" onclick="iadeEt(${k.id})">İade et</button>
              <button class="btn kucuk" ${k.uzatildi || gec ? "disabled title='Süre daha önce uzatılmış veya gecikmiş'" : ""} onclick="sureUzat(${k.id})">Süre uzat (+7 gün)</button>
            </div>
          </div>
        </article>`;
      }).join("")}
    </div>` : bosDurum("Üzerinizde aktif ödünç kitap bulunmuyor.")) +
    (kapali.length ? `
    <details class="gecmis">
      <summary style="font-weight:700;font-size:1.1rem;cursor:pointer;color:var(--g2);padding:10px 0">Geçmiş İadelerim (${kapali.length})</summary>
      <div style="display:grid;gap:12px;margin-top:14px">
        ${kapali.map(k => `
          <div class="fis kapali">
            <div class="fis-sol">
              <h3>${e(k.baslik)}</h3>
              <p class="daktilo">Alış: ${tarih(k.alis_tarihi)} · İade: ${tarih(k.iade_tarihi)}</p>
              ${k.kayip ? `<p class="gec">Kayıp kitap olarak işlendi</p>` : ""}
            </div>
            <div class="fis-sag">
              <div class="damga">İADE EDİLDİ</div>
            </div>
          </div>
        `).join("")}
      </div>
    </details>` : "");
}

async function yonOduncler() {
  const liste = await api("/yonetici/oduncler");
  return `
  ${sayfaBasligi("Ödünç ve İade Yönetimi", "Kütüphanedeki tüm aktif ödünçleri görüntüleyin ve iade işlemlerini gerçekleştirin.",
    `<button class="btn-gold" data-act="kioskAc" data-tab="odunc">Hızlı Kiosk</button>`)}

  <div class="tablo-kapsayici">
    <table class="tablo">
      <thead>
        <tr>
          <th>Barkod</th>
          <th>Kitap</th>
          <th>Öğrenci Adı</th>
          <th>Öğrenci No</th>
          <th>Alış Tarihi</th>
          <th>Son Teslim</th>
          <th>Durum</th>
          <th style="text-align:right">Eylemler</th>
        </tr>
      </thead>
      <tbody>
        ${liste.length ? liste.map(k => {
          const gec = k.gecikme_gunu > 0;
          return `
          <tr>
            <td><code>${e(k.barkod)}</code></td>
            <td><strong>${e(k.baslik)}</strong></td>
            <td>${e(k.ogrenci_adi)}</td>
            <td>${e(k.ogrenci_no || "-")}</td>
            <td>${tarih(k.alis_tarihi)}</td>
            <td>${tarih(k.son_teslim_tarihi)}</td>
            <td>${gec ? `<span class="badge kirmizi">${k.gecikme_gunu} gün gecikti</span>` : `<span class="badge yesil">Zamanında</span>`}</td>
            <td style="text-align:right;white-space:nowrap">
              <button class="btn kucuk" onclick="yoneticiIadeEt(${k.id})">İade Al</button>
              <button class="btn kucuk tehlike" onclick="kayipIsaretleOnay(${k.id})">Kayıp</button>
            </td>
          </tr>`;
        }).join("") : `<tr><td colspan="8" style="text-align:center;padding:30px">Şu anda ödünçte kitap bulunmuyor.</td></tr>`}
      </tbody>
    </table>
  </div>`;
}

// ================================================================
// CEZALAR SAYFASI (Yönetici & Öğrenci Borç)
// ================================================================
async function ogrBorc() {
  const b = await api("/borc");
  const acik = b.cezalar.filter((c) => c.kalan_borc > 0);
  const kapali = b.cezalar.filter((c) => c.kalan_borc <= 0);

  return `
  ${sayfaBasligi("Ceza ve Borç Durumu")}
  <div class="ozet">
    <div>
      <span style="font-size:12px;color:var(--mu);text-transform:uppercase;letter-spacing:.06em">Ödenmemiş Toplam Borç</span>
      <strong style="display:block;font-size:2rem;color:${b.toplam_borc > 0 ? "var(--rose)" : "var(--g2)"}">${tl(b.toplam_borc)}</strong>
      <p class="alt">${b.toplam_borc > 0 ? "Ödenmemiş borcunuz varken yeni kitap ödünç alamazsınız." : "Tebrikler! Ödenmemiş ceza borcunuz bulunmuyor."}</p>
    </div>
  </div>

  ${acik.length ? `
  <h2 style="font-family:var(--font-head);margin-bottom:14px">Ödenmesi Gereken Cezalar</h2>
  <div style="display:grid;gap:12px;margin-bottom:30px">
    ${acik.map(c => `
      <div class="satir" style="background:rgba(70,8,28,.4);border-radius:14px;border:1px solid var(--ln);padding:16px 20px">
        <div class="bilgi">
          <h3>${c.neden === "KAYIP" ? "Kayıp Kitap Tazmini" : `${c.gecikme_gunu} Günlük Gecikme Cezası`}</h3>
          <p><span>Toplam: ${tl(c.tutar)}</span> · <span>Ödenen: ${tl(c.odenen)}</span></p>
        </div>
        <div class="sag">
          <span class="badge kirmizi" style="font-size:14px">Kalan: ${tl(c.kalan_borc)}</span>
          <button class="btn-gold" style="height:36px;padding:0 14px;font-size:13px" onclick="odemeModalAc(${c.id}, ${c.kalan_borc})">Borç Öde</button>
        </div>
      </div>
    `).join("")}
  </div>` : ""}

  ${kapali.length ? `
  <details class="gecmis">
    <summary style="font-weight:700;font-size:1.1rem;cursor:pointer;color:var(--g2);padding:10px 0">Kapanan Cezalarım (${kapali.length})</summary>
    <div style="display:grid;gap:10px;margin-top:12px">
      ${kapali.map(c => `
        <div class="satir" style="border-radius:12px;background:rgba(38,4,13,.5);border:1px solid var(--ln);padding:12px 18px">
          <div>
            <strong>${c.neden === "KAYIP" ? "Kayıp Kitap" : `${c.gecikme_gunu} gün gecikme`}</strong>
            <small style="display:block;color:var(--mu)">Toplam: ${tl(c.tutar)}</small>
          </div>
          <span class="badge yesil">${c.affedildi ? "Affedildi" : "Tamamen Ödendi"}</span>
        </div>
      `).join("")}
    </div>
  </details>` : ""}`;
}

async function yonCezalar() {
  const [acikCezalar, tumCezalar] = await Promise.all([
    api("/yonetici/cezalar?sadece_borclu=true"),
    api("/yonetici/cezalar?sadece_borclu=false"),
  ]);

  return `
  ${sayfaBasligi("Ceza Yönetimi", "Gecikme ve kayıp kitap cezalarını takip edin veya af işlemi uygulayın.")}

  <div class="tablo-kapsayici">
    <table class="tablo">
      <thead>
        <tr>
          <th>Öğrenci Adı</th>
          <th>Öğrenci No</th>
          <th>Kitap</th>
          <th>Neden</th>
          <th>Toplam Tutar</th>
          <th>Kalan Borç</th>
          <th>Durum</th>
          <th style="text-align:right">Eylemler</th>
        </tr>
      </thead>
      <tbody>
        ${tumCezalar.length ? tumCezalar.map(c => {
          const borclu = c.kalan_borc > 0;
          return `
          <tr>
            <td><strong>${e(c.ogrenci_adi)}</strong></td>
            <td>${e(c.ogrenci_no || "-")}</td>
            <td>${e(c.baslik)}</td>
            <td>${c.neden === "KAYIP" ? "Kayıp Kitap" : `${c.gecikme_gunu} gün gecikme`}</td>
            <td>${tl(c.tutar)}</td>
            <td><strong style="color:${borclu ? "var(--rose)" : "#4ade80"}">${tl(c.kalan_borc)}</strong></td>
            <td>${borclu ? `<span class="badge kirmizi">Borçlu</span>` : c.affedildi ? `<span class="badge">Affedildi</span>` : `<span class="badge yesil">Ödendi</span>`}</td>
            <td style="text-align:right">
              ${borclu ? `<button class="btn kucuk" onclick="cezaAfOnay(${c.id})">Affet</button>` : `<span style="color:var(--mu);font-size:12px">—</span>`}
            </td>
          </tr>`;
        }).join("") : `<tr><td colspan="8" style="text-align:center;padding:30px">Ceza kaydı bulunamadı.</td></tr>`}
      </tbody>
    </table>
  </div>`;
}

// ================================================================
// REZERVASYONLAR SAYFASI
// ================================================================
async function ogrRezervasyon() {
  const liste = await api("/rezervasyon");
  return `
  ${sayfaBasligi("Rezervasyonlarım", "Rafta olmayan kitaplar için sıraya girdiğiniz rezervasyon listesi.")}
  ${liste.length ? `
  <div style="display:grid;gap:14px">
    ${liste.map(r => {
      const [durumMetin, durumTon] = REZ_DURUM[r.durum] || [r.durum, ""];
      const isHazir = r.durum === "HAZIR";
      let countdownMetin = "";
      if (isHazir && r.hazir_tarihi) {
        const hazirZaman = new Date(r.hazir_tarihi).getTime();
        const bitisZaman = hazirZaman + (48 * 3600 * 1000);
        const simdi = Date.now();
        const kalanMs = Math.max(0, bitisZaman - simdi);
        const kalanSa = Math.floor(kalanMs / (3600 * 1000));
        const kalanDk = Math.floor((kalanMs % (3600 * 1000)) / (60 * 1000));
        countdownMetin = `⏱ Kalan Süre: ${kalanSa} sa ${kalanDk} dk`;
      }

      return `
      <div class="satir" style="background:rgba(70,8,28,.4);border-radius:14px;border:1px solid var(--ln);padding:18px 22px">
        <div style="display:flex;gap:14px;align-items:center;flex:1">
          <div style="width:50px;height:70px;flex:none;border-radius:6px;overflow:hidden;background:#26040d">
            ${r.kapak_url
              ? `<img src="${e(r.kapak_url)}" alt="${e(r.baslik)}" style="width:100%;height:100%;object-fit:cover" onerror="this.remove()">`
              : `<div class="cv-mini ${coverClass(0)}" style="width:100%;height:100%"></div>`}
          </div>
          <div class="bilgi">
            <h3 style="font-size:1.1rem;margin-bottom:4px">${e(r.baslik)}</h3>
            <p>
              <span>Sıraya Girilme: ${tarihSaat(r.tarih)}</span>
              ${countdownMetin ? `<span class="rez-countdown">${countdownMetin}</span>` : ""}
            </p>
          </div>
        </div>
        <div class="sag" style="display:flex;align-items:center;gap:10px">
          <span class="rez-sira-rozet">Sıra #${r.sira || 1}</span>
          <span class="badge ${isHazir ? "yesil" : ""}">${durumMetin}</span>
          ${isHazir ? `<button class="btn-gold" style="height:36px;padding:0 14px;font-size:13px" onclick="oduncVer('${e(r.isbn)}')">Ödünç Al</button>` : ""}
          <button class="btn kucuk tehlike" onclick="rezervasyonIptal(${r.id})">İptal Et</button>
        </div>
      </div>`;
    }).join("")}
  </div>` : bosDurum("Aktif rezervasyonunuz bulunmuyor.", "Rezervasyon yalnızca rafta nüshası kalmayan kitaplar için yapılır. Rafta olan kitabı doğrudan ödünç alabilirsiniz.")}`;
}

// ================================================================
// BİLDİRİMLER SAYFASI
// ================================================================
async function ogrBildirimler() {
  const liste = await api("/bildirimler");
  return `
  ${sayfaBasligi("Bildirimler", "Teslim hatırlatmaları, gecikme uyarıları ve rezervasyon durumları.",
    liste.length ? `<button class="btn" onclick="tumBildirimleriOkunduYap()">${ICONS.checkAll} Tümünü okundu yap</button>` : "")}

  ${liste.length ? `
  <div style="display:grid;gap:12px">
    ${liste.map(b => {
      const isGecikme = b.mesaj.includes("gecik") || b.mesaj.includes("ceza");
      const isHazir = b.mesaj.includes("ayrıldı") || b.mesaj.includes("hazır");
      const icon = isGecikme ? ICONS.warn : isHazir ? ICONS.book : ICONS.bell;
      return `
      <div class="satir ${!b.okundu ? "okunmamis" : ""}" style="background:${!b.okundu ? "rgba(70,8,28,.6)" : "rgba(38,4,13,.5)"};border-radius:14px;border:1px solid ${!b.okundu ? "var(--g)" : "var(--ln)"};padding:16px 20px">
        <div style="display:flex;align-items:center;gap:14px">
          <div style="color:${isGecikme ? "var(--rose)" : "var(--g2)"}">${icon}</div>
          <div>
            <p style="font-weight:${!b.okundu ? "700" : "500"};font-size:14px;color:#fff">${e(b.mesaj)}</p>
            <small style="color:var(--mu)">${tarihSaat(b.tarih)}</small>
          </div>
        </div>
        <div class="sag">
          ${!b.okundu ? `<button class="btn kucuk" onclick="bildirimOkunduYap(${b.id})">Okundu</button>` : `<span style="color:var(--mu);font-size:12px">Okundu</span>`}
        </div>
      </div>`;
    }).join("")}
  </div>` : bosDurum("Bildiriminiz yok.", "Kütüphanenizle ilgili tüm güncellemeler burada listelenecektir.")}`;
}

// ================================================================
// RAPORLAR (Gecikme Raporu Yönetici)
// ================================================================
async function yonGecikme() {
  const [aktifRapor, gecmisRaporlar] = await Promise.all([
    S.seciliGecikmeRaporu ? Promise.resolve(S.seciliGecikmeRaporu) : api("/yonetici/gecikme-raporu"),
    api("/yonetici/gecikme-raporlari").catch(() => []),
  ]);
  const r = aktifRapor;

  return `
  ${sayfaBasligi("Gecikme ve Ceza Raporu", `Rapor oluşturulma: ${tarih(r.olusturma_tarihi)}`, `
    <div style="display:flex;gap:10px;flex-wrap:wrap">
      <button class="btn-gold" style="height:40px;padding:0 16px" onclick="raporOlustur()">${ICONS.plus} Rapor Oluştur</button>
      <button class="btn" onclick="csvIndir(${r.id || ''})">${ICONS.download} CSV İndir</button>
      <button class="btn" onclick="raporYazdir()">${ICONS.cam} Yazdır / PDF</button>
      <button class="btn" onclick="bildirimleriUret()">${ICONS.bell} Hatırlatmaları Gönder</button>
    </div>`)}

  <div class="ozet" style="margin-bottom:20px">
    <div>
      <span style="font-size:12px;color:var(--mu);text-transform:uppercase">Gecikmiş Toplam Kitap</span>
      <strong style="display:block;font-size:1.8rem;color:var(--rose)">${(r.satirlar || []).length} adet</strong>
    </div>
    <div>
      <span style="font-size:12px;color:var(--mu);text-transform:uppercase">Tahmini Ceza Alacağı</span>
      <strong style="display:block;font-size:1.8rem;color:var(--g2)">${tl(r.toplam_ceza)}</strong>
    </div>
    <div>
      <span style="font-size:12px;color:var(--mu);text-transform:uppercase">Rapor Tarihi</span>
      <strong style="display:block;font-size:1.4rem;color:#fff">${tarihSaat(r.olusturma_tarihi)}</strong>
    </div>
  </div>

  <div class="tablo-kapsayici" style="margin-bottom:30px">
    <table class="tablo">
      <thead>
        <tr>
          <th>Ödünç No</th>
          <th>Öğrenci No</th>
          <th>Öğrenci Adı</th>
          <th>Kitap Başlığı</th>
          <th>Son Teslim Tarihi</th>
          <th>Gecikme Günü</th>
          <th>Tahmini Ceza</th>
          <th style="text-align:right" class="yazdir-gizle">İşlem</th>
        </tr>
      </thead>
      <tbody>
        ${(r.satirlar || []).length ? r.satirlar.map(s => `
          <tr>
            <td><code>#${s.odunc_id}</code></td>
            <td>${e(s.ogrenci_no || "-")}</td>
            <td><strong>${e(s.ogrenci_adi)}</strong></td>
            <td>${e(s.baslik)}</td>
            <td>${tarih(s.son_teslim_tarihi)}</td>
            <td><span class="badge kirmizi">${s.gecikme_gunu} gün</span></td>
            <td><strong style="color:var(--rose)">${tl(s.tahmini_ceza)}</strong></td>
            <td style="text-align:right" class="yazdir-gizle">
              <button class="btn kucuk" onclick="yoneticiIadeEt(${s.odunc_id})">İade Al</button>
            </td>
          </tr>
        `).join("") : `<tr><td colspan="8" style="text-align:center;padding:30px">Gecikmiş kitap bulunmuyor.</td></tr>`}
      </tbody>
    </table>
  </div>

  ${gecmisRaporlar && gecmisRaporlar.length ? `
  <div class="card yazdir-gizle" style="margin-top:20px">
    <h2><span class="gt">Geçmiş Raporlar</span></h2>
    <p class="sub">Arşivlenmiş gecikme raporları (${gecmisRaporlar.length} kayıt)</p>
    <div class="rapor-gecmis-grid">
      ${gecmisRaporlar.map(gr => `
        <div class="rapor-kart ${gr.id === r.id ? "aktif" : ""}" onclick="gecmisRaporYukle(${gr.id})">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
            <strong>${tarih(gr.olusturma_tarihi)}</strong>
            <span class="badge ${gr.kayit_sayisi > 0 ? "kirmizi" : "yesil"}">${gr.kayit_sayisi} Gecikme</span>
          </div>
          <small style="color:var(--mu);display:block">Toplam Ceza: <b style="color:var(--g2)">${tl(gr.toplam_ceza)}</b></small>
        </div>
      `).join("")}
  </div>` : ""}
  `;
}

// ================================================================
// ÜYELER SAYFASI (Yönetici)
// ================================================================
async function yonUyeler() {
  const uyeler = await api("/yonetici/uyeler");
  return `
  ${sayfaBasligi("Üye Yönetimi", "Kayıtlı öğrencileri inceleyin, durumlarını değiştirin veya detaylı geçmişlerine bakın.")}

  <div class="tablo-kapsayici">
    <table class="tablo">
      <thead>
        <tr>
          <th>Öğrenci No</th>
          <th>Ad Soyad</th>
          <th>E-posta</th>
          <th>Bölüm</th>
          <th>Durum</th>
          <th style="text-align:right">Eylemler</th>
        </tr>
      </thead>
      <tbody>
        ${uyeler.length ? uyeler.map(u => {
          const [durumMetin, ton] = UYE_DURUM[u.durum] || [u.durum, ""];
          return `
          <tr>
            <td><code>${e(u.ogrenci_no || "-")}</code></td>
            <td><strong style="cursor:pointer;color:var(--g2)" onclick="uyeDetayAc(${u.id})">${e(u.ad_soyad)}</strong></td>
            <td>${e(u.email)}</td>
            <td>${e(u.bolum || "-")}</td>
            <td><span class="badge ${u.durum === "AKTIF" ? "yesil" : u.durum === "BLOKLU" ? "kirmizi" : ""}">${durumMetin}</span></td>
            <td style="text-align:right;white-space:nowrap">
              <button class="btn kucuk" onclick="uyeDetayAc(${u.id})">Detay</button>
              ${u.durum !== "AKTIF" ? `<button class="btn kucuk" onclick="uyeDurumDegistir(${u.id}, 'aktif-et')">Aktif Et</button>` : ""}
              ${u.durum !== "BLOKLU" ? `<button class="btn kucuk tehlike" onclick="uyeDurumDegistir(${u.id}, 'blokla')">Blokla</button>` : ""}
              ${u.durum !== "MEZUN" ? `<button class="btn kucuk" onclick="uyeDurumDegistir(${u.id}, 'mezun-et')">Mezun</button>` : ""}
            </td>
          </tr>`;
        }).join("") : `<tr><td colspan="6" style="text-align:center;padding:30px">Kayıtlı üye bulunamadı.</td></tr>`}
      </tbody>
    </table>
  </div>`;
}

// Sayfa haritası
const SAYFALAR = {
  ogrenci: {
    anasayfa: anasayfaOgrenci,
    kitaplar: ogrKitaplar,
    oduncler: ogrOduncler,
    borc: ogrBorc,
    rezervasyon: ogrRezervasyon,
    bildirimler: ogrBildirimler,
  },
  yonetici: {
    anasayfa: anasayfaYonetici,
    kitaplar: yonKitaplar,
    oduncler: yonOduncler,
    cezalar: yonCezalar,
    gecikme: yonGecikme,
    uyeler: yonUyeler,
  },
};

// ------------------------------------------------------------------ Dialog / Modal Fonksiyonları
const dlg = () => $("#dlg");
function pencereAc(html) {
  dlg().innerHTML = html;
  dlg().showModal();
}
function pencereKapat() {
  if (dlg() && dlg().open) dlg().close();
}

function profilMenuAc() {
  const p = $("#profil-popover");
  if (p) p.classList.toggle("acik");
}
function profilMenuKapat() {
  const p = $("#profil-popover");
  if (p) p.classList.remove("acik");
}

// ------------------------------------------------------------------ Çekmeceler (Drawers)
async function kitapDetayAc(isbn) {
  try {
    const k = await api("/kitaplar/" + encodeURIComponent(isbn));
    const rol = rolAnahtari();
    drawerAc(`
      <div class="drawer-header">
        <h2>Kitap Detayı</h2>
        <div class="drawer-close" onclick="drawerKapat()">${ICONS.x}</div>
      </div>
      <div style="display:flex;gap:20px;align-items:flex-start">
        <div style="width:130px;flex:none">
          ${coverHTML(k, 0)}
        </div>
        <div style="flex:1">
          <h3 style="font-family:var(--font-head);font-size:1.3rem;margin-bottom:6px">${e(k.baslik)}</h3>
          <p style="color:var(--g2);font-weight:600;margin-bottom:8px">${e(k.yazar)}</p>
          <div style="display:grid;gap:4px;font-size:13px;color:var(--mu)">
            <div><strong>ISBN:</strong> <code>${e(k.isbn)}</code></div>
            <div><strong>Kategori:</strong> <span class="badge">${e(k.kategori)}</span></div>
            <div><strong>Yayınevi:</strong> ${e(k.yayinevi || "-")}</div>
            <div><strong>Bedel:</strong> ${tl(k.fiyat)}</div>
            <div><strong>Mevcut Durum:</strong> ${k.musait ? `<span style="color:#4ade80">${k.mevcut_adet} / ${k.toplam_adet} rafta</span>` : `<span style="color:var(--rose)">Rafta Yok</span>`}</div>
            <div><strong>Bekleyen Rezervasyon:</strong> ${k.bekleyen_rezervasyon_sayisi || 0} kişi</div>
          </div>
        </div>
      </div>

      <div style="border-top:1px solid var(--ln);padding-top:16px">
        <h4 style="font-size:14px;color:var(--g2);margin-bottom:10px">Nüshalar (${(k.nushalar || []).length})</h4>
        <div style="display:grid;gap:8px;max-height:160px;overflow-y:auto">
          ${(k.nushalar || []).map(n => `
            <div style="display:flex;justify-content:space-between;padding:8px 12px;border-radius:8px;background:rgba(38,4,13,.6);border:1px solid var(--ln);font-size:12.5px">
              <code>${e(n.barkod)}</code>
              <span class="badge ${n.durum === "MEVCUT" ? "yesil" : n.durum === "ODUNCTE" ? "kirmizi" : ""}">${e(n.durum)}</span>
            </div>
          `).join("")}
        </div>
      </div>

      <div style="margin-top:auto;padding-top:20px;border-top:1px solid var(--ln);display:flex;gap:10px">
        ${rol === "ogrenci" ? `
          ${k.musait
            ? `<button class="btn-gold" style="flex:1" onclick="oduncVer('${e(k.isbn)}');drawerKapat();">Hemen Ödünç Al</button>`
            : `<button class="btn-gold" style="flex:1" onclick="rezerveEt('${e(k.isbn)}');drawerKapat();">Sıraya Gir (Rezerve Et)</button>`}
        ` : `
          <button class="btn-gold" style="flex:1" onclick="kitapDuzenleModalAc('${e(k.isbn)}');drawerKapat();">Kitabı Düzenle</button>
          <button class="btn" onclick="nushaModalAc('${e(k.isbn)}');drawerKapat();">+ Nüsha Ekle</button>
        `}
      </div>
    `);
  } catch (err) {
    bildir("Kitap bilgisi yüklenemedi: " + err.message, true);
  }
}

async function uyeDetayAc(uyeId) {
  try {
    const d = await api("/yonetici/uyeler/" + uyeId);
    const u = d.uye;
    drawerAc(`
      <div class="drawer-header">
        <h2>Üye Profili & Detay</h2>
        <div class="drawer-close" onclick="drawerKapat()">${ICONS.x}</div>
      </div>
      <div style="padding:16px;border-radius:16px;background:rgba(70,8,28,.4);border:1px solid var(--ln)">
        <h3 style="font-size:1.2rem;margin-bottom:4px">${e(u.ad_soyad)}</h3>
        <p style="color:var(--mu);font-size:13px">${e(u.email)} · Öğr No: <code>${e(u.ogrenci_no || "-")}</code></p>
        <p style="font-size:13px;margin-top:4px">Bölüm: ${e(u.bolum || "-")} · Durum: <span class="badge">${e(u.durum)}</span></p>
        <div style="margin-top:12px;padding-top:10px;border-top:1px solid var(--ln);display:flex;justify-content:space-between">
          <span>Toplam Ceza Borcu:</span>
          <strong style="color:${d.toplam_borc > 0 ? "var(--rose)" : "#4ade80"};font-size:16px">${tl(d.toplam_borc)}</strong>
        </div>
      </div>

      <div>
        <h4 style="font-size:14px;color:var(--g2);margin:16px 0 8px">Şu Anki Ödünçleri (${d.aktif_oduncler.length}/3)</h4>
        <div style="display:grid;gap:8px">
          ${d.aktif_oduncler.length ? d.aktif_oduncler.map(o => `
            <div style="padding:10px 14px;border-radius:10px;background:rgba(38,4,13,.6);border:1px solid var(--ln);font-size:13px">
              <strong>${e(o.baslik)}</strong>
              <small style="display:block;color:var(--mu)">Son teslim: ${tarih(o.son_teslim_tarihi)} ${o.gecikme_gunu > 0 ? `· <span style='color:var(--rose)'>${o.gecikme_gunu} gün gecikme</span>` : ""}</small>
            </div>
          `).join("") : `<p style="color:var(--mu);font-size:13px">Aktif ödünç bulunmuyor.</p>`}
        </div>
      </div>

      <div>
        <h4 style="font-size:14px;color:var(--g2);margin:16px 0 8px">Ceza Geçmişi (${d.cezalar.length})</h4>
        <div style="display:grid;gap:8px;max-height:160px;overflow-y:auto">
          ${d.cezalar.length ? d.cezalar.map(c => `
            <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-radius:10px;background:rgba(38,4,13,.6);border:1px solid var(--ln);font-size:13px">
              <div>
                <span>${c.neden === "KAYIP" ? "Kayıp Kitap" : `${c.gecikme_gunu} gün gecikme`}</span>
                <small style="display:block;color:var(--mu)">Kalan: ${tl(c.kalan_borc)}</small>
              </div>
              ${c.kalan_borc > 0 ? `<button class="btn kucuk" onclick="cezaAfOnay(${c.id})">Affet</button>` : `<span class="badge yesil">Kapandı</span>`}
            </div>
          `).join("") : `<p style="color:var(--mu);font-size:13px">Ceza kaydı bulunmuyor.</p>`}
        </div>
      </div>
    `);
  } catch (err) {
    bildir("Üye detayı yüklenemedi: " + err.message, true);
  }
}

// ------------------------------------------------------------------ Modallar (Kitap Ekle / Düzenle / vb.)
function kitapEkleModalAc() {
  S.seciliKapakDosya = null;
  pencereAc(`
    <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-family:var(--font-head);font-size:1.4rem">Yeni Kitap Ekle</h2>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <form data-form="kitapEkle" id="form-kitap-ekle">
      <div class="ikili">
        <div class="alan"><label for="ke-isbn">ISBN Numarası (10 veya 13 hane)</label><input id="ke-isbn" name="isbn" required placeholder="9780132350884"></div>
        <div class="alan"><label for="ke-baslik">Kitap Adı</label><input id="ke-baslik" name="baslik" required placeholder="Clean Code"></div>
      </div>
      <div class="ikili">
        <div class="alan"><label for="ke-yazar">Yazar</label><input id="ke-yazar" name="yazar" required placeholder="Robert C. Martin"></div>
        <div class="alan"><label for="ke-kat">Kategori</label><input id="ke-kat" name="kategori" required placeholder="Mühendislik"></div>
      </div>
      <div class="ucli">
        <div class="alan"><label for="ke-yay">Yayınevi</label><input id="ke-yay" name="yayinevi" placeholder="Prentice Hall"></div>
        <div class="alan"><label for="ke-fiyat">Bedel (TL)</label><input id="ke-fiyat" name="fiyat" type="number" step="0.01" min="1" value="100" required></div>
        <div class="alan"><label for="ke-adet">Nüsha Adedi</label><input id="ke-adet" name="adet" type="number" min="1" max="500" value="1" required></div>
      </div>

      <!-- Kapak Fotoğrafı Yükleme Alanı -->
      <div class="alan">
        <label>Kitap Kapak Fotoğrafı (Opsiyonel, JPEG/PNG/WEBP, max 2MB)</label>
        <div class="cover-upload-zone" id="upload-zone" onclick="$('#ke-dosya').click()">
          <input type="file" id="ke-dosya" accept="image/jpeg,image/png,image/webp" onchange="kapakSecildi(this)">
          <div id="upload-zone-text" style="color:var(--mu);font-size:13px">
            <span style="color:var(--g2);font-weight:700">Fotoğraf seçin</span> veya buraya sürükleyip bırakın
          </div>
        </div>
        <div id="kapak-onizleme-kutu" style="display:none" class="cover-preview">
          <img id="kapak-onizleme-img" src="" alt="Önizleme">
          <div style="flex:1">
            <span id="kapak-dosya-ad" style="font-size:13px;font-weight:600;display:block"></span>
            <small style="color:var(--mu)">Yüklemeye hazır</small>
          </div>
          <button type="button" class="btn kucuk tehlike" onclick="kapakSeciminiKaldir()">Kaldır</button>
        </div>
      </div>

      <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:16px">
        <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
        <button class="btn-gold" type="submit" id="btn-kitap-ekle">Kitabı Kaydet</button>
      </div>
    </form>
  `);
}

async function kitapDuzenleModalAc(isbn) {
  try {
    const k = await api("/kitaplar/" + encodeURIComponent(isbn));
    S.seciliKapakDosya = null;
    pencereAc(`
      <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
        <h2 style="font-family:var(--font-head);font-size:1.4rem">Kitabı Düzenle</h2>
        <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
      </div>
      <form data-form="kitapGuncelle" data-isbn="${e(k.isbn)}">
        <div class="alan"><label>ISBN (Değiştirilemez)</label><input value="${e(k.isbn)}" disabled style="opacity:.6"></div>
        <div class="alan"><label for="kd-baslik">Kitap Adı</label><input id="kd-baslik" name="baslik" value="${e(k.baslik)}" required></div>
        <div class="ikili">
          <div class="alan"><label for="kd-yazar">Yazar</label><input id="kd-yazar" name="yazar" value="${e(k.yazar)}" required></div>
          <div class="alan"><label for="kd-kat">Kategori</label><input id="kd-kat" name="kategori" value="${e(k.kategori)}" required></div>
        </div>
        <div class="ikili">
          <div class="alan"><label for="kd-yay">Yayınevi</label><input id="kd-yay" name="yayinevi" value="${e(k.yayinevi || "")}"></div>
          <div class="alan"><label for="kd-fiyat">Bedel (TL)</label><input id="kd-fiyat" name="fiyat" type="number" step="0.01" min="1" value="${k.fiyat}" required></div>
        </div>

        <!-- Kapak Güncelleme -->
        <div class="alan">
          <label>Kapak Fotoğrafı</label>
          ${k.kapak_url ? `
            <div class="cover-preview" style="margin-bottom:10px">
              <img src="${e(k.kapak_url)}" alt="Mevcut kapak">
              <div style="flex:1"><strong style="font-size:13px">Mevcut Kapak</strong><small style="display:block;color:var(--mu)">Yüklü görsel aktif</small></div>
              <button type="button" class="btn kucuk tehlike" onclick="kapakSilOnay('${e(k.isbn)}')">Kapağı Kaldır</button>
            </div>
          ` : ""}
          <div class="cover-upload-zone" id="upload-zone" onclick="$('#kd-dosya').click()">
            <input type="file" id="kd-dosya" accept="image/jpeg,image/png,image/webp" onchange="kapakSecildi(this)">
            <div id="upload-zone-text" style="color:var(--mu);font-size:13px">
              <span style="color:var(--g2);font-weight:700">Yeni kapak seç</span> veya sürükleyin
            </div>
          </div>
          <div id="kapak-onizleme-kutu" style="display:none" class="cover-preview">
            <img id="kapak-onizleme-img" src="" alt="Önizleme">
            <div style="flex:1"><span id="kapak-dosya-ad" style="font-size:13px;font-weight:600"></span><small style="display:block;color:var(--mu)">Yeni görsel yüklenecek</small></div>
            <button type="button" class="btn kucuk tehlike" onclick="kapakSeciminiKaldir()">Vazgeç</button>
          </div>
        </div>

        <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:16px">
          <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
          <button class="btn-gold" type="submit">Değişiklikleri Kaydet</button>
        </div>
      </form>
    `);
  } catch (err) {
    bildir("Kitap bilgisi açılamadı: " + err.message, true);
  }
}

function kapakSecildi(input) {
  const file = input.files && input.files[0];
  if (!file) return;
  if (file.size > 2 * 1024 * 1024) {
    bildir("Dosya boyutu 2 MB'tan büyük olamaz.", true);
    input.value = "";
    return;
  }
  S.seciliKapakDosya = file;
  const box = $("#kapak-onizleme-kutu");
  const img = $("#kapak-onizleme-img");
  const name = $("#kapak-dosya-ad");
  if (box && img && name) {
    img.src = URL.createObjectURL(file);
    name.textContent = file.name;
    box.style.display = "flex";
  }
}

function kapakSeciminiKaldir() {
  S.seciliKapakDosya = null;
  const f = $("#ke-dosya") || $("#kd-dosya");
  if (f) f.value = "";
  const box = $("#kapak-onizleme-kutu");
  if (box) box.style.display = "none";
}

async function kapakSilOnay(isbn) {
  if (!confirm("Kitap kapağı kaldırılsın mı?")) return;
  try {
    await api(`/yonetici/kitaplar/${encodeURIComponent(isbn)}/kapak`, { method: "DELETE" });
    bildir("Kapak fotoğrafı kaldırıldı.");
    pencereKapat();
    await sayfaYukle();
  } catch (err) {
    bildir("Kapak silinemedi: " + err.message, true);
  }
}

function kapakYukleModalAc(isbn) {
  S.seciliKapakDosya = null;
  const k = S.kitaplar && S.kitaplar[isbn];
  const baslik = k ? k.baslik : isbn;
  pencereAc(`
    <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-family:var(--font-head);font-size:1.3rem">Kapak Fotoğrafı Yükle</h2>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <p class="sub" style="margin-bottom:12px"><strong>${e(baslik)}</strong> (ISBN: ${e(isbn)})</p>
    <form data-form="kapakYukle" data-isbn="${e(isbn)}">
      <div class="alan">
        <label>Fotoğraf Dosyası (JPEG, PNG, WEBP, en fazla 2 MB)</label>
        <div class="cover-upload-zone" id="upload-zone" onclick="$('#ky-dosya').click()">
          <input type="file" id="ky-dosya" accept="image/jpeg,image/png,image/webp" required onchange="kapakSecildi(this)">
          <div id="upload-zone-text" style="color:var(--mu);font-size:13px">
            <span style="color:var(--g2);font-weight:700">Fotoğraf seçin</span> veya buraya sürükleyin
          </div>
        </div>
        <div id="kapak-onizleme-kutu" style="display:none" class="cover-preview">
          <img id="kapak-onizleme-img" src="" alt="Önizleme">
          <div style="flex:1">
            <span id="kapak-dosya-ad" style="font-size:13px;font-weight:600;display:block"></span>
            <small style="color:var(--mu)">Yüklemeye hazır</small>
          </div>
          <button type="button" class="btn kucuk tehlike" onclick="kapakSeciminiKaldir()">Kaldır</button>
        </div>
      </div>
      <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:20px">
        <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
        <button class="btn-gold" type="submit">Fotoğrafı Yükle</button>
      </div>
    </form>
  `);
}

async function arkaplanAyarModalAc() {
  profilMenuKapat();
  let bgUrl = null;
  try {
    const res = await api("/ayarlar/arkaplan");
    bgUrl = res.video_url;
  } catch {}

  pencereAc(`
    <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-family:var(--font-head);font-size:1.3rem">Giriş Arka Plan Videosu</h2>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <p class="sub" style="margin-bottom:14px">Giriş ve kayıt ekranlarında döngüsel video oynatılır (MP4 veya WEBM, en fazla 40 MB).</p>
    ${bgUrl ? `
      <div style="margin-bottom:16px;border-radius:12px;overflow:hidden;border:1px solid var(--ln)">
        <video src="${e(bgUrl)}" controls style="width:100%;max-height:180px;object-fit:cover;display:block"></video>
        <div style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;background:rgba(38,4,13,.8)">
          <small style="color:var(--g2)">Mevcut Özel Video Aktif</small>
          <button type="button" class="btn kucuk tehlike" onclick="arkaplanVideoSifirla()">Varsayılana Dön</button>
        </div>
      </div>
    ` : `
      <div style="margin-bottom:16px;padding:12px 16px;border-radius:12px;background:rgba(38,4,13,.5);border:1px solid var(--ln);color:var(--mu);font-size:13px">
        Şu anda varsayılan video veya parçacık animasyonu aktif.
      </div>
    `}
    <form data-form="arkaplanVideo">
      <div class="alan">
        <label for="bg-video-input">Yeni Video Seç (MP4 / WEBM)</label>
        <input type="file" id="bg-video-input" name="dosya" accept="video/mp4,video/webm" required>
      </div>
      <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:20px">
        <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
        <button class="btn-gold" type="submit">Videoyu Yükle</button>
      </div>
    </form>
  `);
}

async function arkaplanVideoSifirla() {
  if (!confirm("Giriş arka plan videosu varsayılana sıfırlansın mı?")) return;
  try {
    await api("/yonetici/ayarlar/arkaplan-video", { method: "DELETE" });
    bildir("Arka plan videosu varsayılana sıfırlandı.");
    pencereKapat();
  } catch (err) {
    bildir("Sıfırlanamadı: " + err.message, true);
  }
}

async function csvIndir(raporId) {
  try {
    const url = raporId ? `/yonetici/gecikme-raporu/csv?rapor_id=${raporId}` : `/yonetici/gecikme-raporu/csv`;
    const res = await fetch(url, {
      headers: { "Authorization": "Bearer " + S.token }
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "CSV indirilemedi.");
    }
    const blob = await res.blob();
    const d = new Date().toISOString().split("T")[0];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `gecikme_raporu_${d}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    bildir("CSV raporu başarıyla indirildi.");
  } catch (err) {
    bildir("CSV indirme hatası: " + err.message, true);
  }
}

async function raporOlustur() {
  await calistir(async () => {
    const r = await api("/yonetici/gecikme-raporu/olustur", { method: "POST" });
    S.seciliGecikmeRaporu = r;
    return r;
  }, "Yeni gecikme raporu oluşturuldu ve arşive kaydedildi.");
}

async function gecmisRaporYukle(id) {
  try {
    const r = await api(`/yonetici/gecikme-raporlari/${id}`);
    S.seciliGecikmeRaporu = r;
    await sayfaYukle();
    bildir(`${tarih(r.olusturma_tarihi)} tarihli rapor yüklendi.`);
  } catch (err) {
    bildir("Rapor yüklenemedi: " + err.message, true);
  }
}

function raporYazdir() {
  window.print();
}

function nushaModalAc(isbn) {
  pencereAc(`
    <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-family:var(--font-head);font-size:1.3rem">Nüsha Ekle</h2>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <form data-form="nusha" data-isbn="${e(isbn)}">
      <div class="alan">
        <label for="nu-adet">Eklenecek Nüsha Sayısı</label>
        <input id="nu-adet" name="adet" type="number" min="1" max="100" value="1" required autofocus>
      </div>
      <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:16px">
        <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
        <button class="btn-gold" type="submit">Nüshaları Ekle</button>
      </div>
    </form>
  `);
}

function odemeModalAc(cezaId, kalanBorc) {
  pencereAc(`
    <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-family:var(--font-head);font-size:1.3rem">Borç Ödeme</h2>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <p class="sub" style="margin-bottom:16px">Kalan Ceza Borcu: <strong style="color:var(--rose)">${tl(kalanBorc)}</strong></p>
    <form data-form="borcOde" data-id="${cezaId}">
      <div class="alan">
        <label for="od-tutar">Ödenecek Tutar (TL)</label>
        <input id="od-tutar" name="tutar" type="number" step="0.01" min="0.01" max="${kalanBorc}" value="${kalanBorc}" required autofocus>
        <small style="color:var(--mu);display:block;margin-top:4px">Kısmi veya tam ödeme yapabilirsiniz.</small>
      </div>
      <div class="alan">
        <label for="od-yontem">Ödeme Yöntemi</label>
        <select id="od-yontem" name="yontem">
          <option value="KART">Kredi / Banka Kartı</option>
          <option value="NAKIT">Nakit (Kütüphane Danışma)</option>
        </select>
      </div>
      <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:20px">
        <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
        <button class="btn-gold" type="submit">Ödemeyi Tamamla</button>
      </div>
    </form>
  `);
}

function sifreDegistirModal() {
  profilMenuKapat();
  pencereAc(`
    <div class="dlg-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h2 style="font-family:var(--font-head);font-size:1.3rem">Şifre Değiştir</h2>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <form data-form="sifreDegistir">
      <div class="alan">
        <label for="sd-eski">Mevcut Şifre</label>
        <input id="sd-eski" name="eski" type="password" required placeholder="••••••••">
      </div>
      <div class="alan">
        <label for="sd-yeni">Yeni Şifre (En az 8 karakter)</label>
        <input id="sd-yeni" name="yeni" type="password" required minlength="8" placeholder="••••••••">
      </div>
      <div class="alan">
        <label for="sd-tekrar">Yeni Şifre Tekrar</label>
        <input id="sd-tekrar" name="tekrar" type="password" required minlength="8" placeholder="••••••••">
      </div>
      <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px;margin-top:20px">
        <button type="button" class="btn" onclick="pencereKapat()">Vazgeç</button>
        <button class="btn-gold" type="submit">Şifreyi Güncelle</button>
      </div>
    </form>
  `);
}

function kioskModal(tab = "odunc") {
  const isOdunc = tab !== "iade";
  pencereAc(`
    <div class="dlg-tabs" style="display:flex;gap:8px;margin-bottom:16px;border-bottom:1px solid var(--ln);padding-bottom:12px">
      <button class="btn ${isOdunc ? "btn-gold" : ""}" onclick="kioskModal('odunc')">Hızlı Ödünç Ver</button>
      <button class="btn ${!isOdunc ? "btn-gold" : ""}" onclick="kioskModal('iade')">Hızlı İade Al</button>
      <div style="flex:1"></div>
      <button class="dlg-close" onclick="pencereKapat()">${ICONS.x}</button>
    </div>
    <div id="kiosk-body">
      ${isOdunc ? `
      <h2>Hızlı Ödünç</h2>
      <p class="sub">Kitap ISBN numarası girerek hızlı ödünç kaydı oluşturun.</p>
      <form data-form="kioskOdunc">
        <div class="alan"><label for="kiosk-isbn">Kitap ISBN / Barkod</label><input id="kiosk-isbn" name="isbn" required placeholder="9780132350884" autofocus></div>
        <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px"><button class="btn-gold" type="submit">Ödünç Ver</button></div>
      </form>` : `
      <h2>Hızlı İade</h2>
      <p class="sub">İade alınacak ödünç kayıt numarasını girin.</p>
      <form data-form="kioskIade">
        <div class="alan"><label for="kiosk-kayit">Ödünç Kayıt No (#)</label><input id="kiosk-kayit" name="kayit_id" type="number" required placeholder="1" autofocus></div>
        <div class="dlg-actions" style="display:flex;justify-content:flex-end;gap:10px"><button class="btn-gold" type="submit">İadeyi Al</button></div>
      </form>`}
    </div>
  `);
}

// ------------------------------------------------------------------ Eylemler
async function oduncVer(isbn) {
  await calistir(() => api("/odunc", { method: "POST", body: { isbn } }), (k) => `"${k.baslik}" ödünç alındı. Son teslim: ${tarih(k.son_teslim_tarihi)}`);
}

async function rezerveEt(isbn) {
  await calistir(() => api("/rezervasyon", { method: "POST", body: { isbn } }), "Sıraya girdiniz. Kitap iade edildiğinde adınıza ayrılacaktır.");
}

async function rezervasyonIptal(id) {
  if (!confirm("Rezervasyon sıranızı iptal etmek istiyor musunuz?")) return;
  await calistir(() => api("/rezervasyon/" + id, { method: "DELETE" }), "Rezervasyon iptal edildi.");
}

async function iadeEt(oduncId) {
  await calistir(() => api(`/odunc/${oduncId}/iade`, { method: "POST" }), (r) => (r.ceza ? `İade edildi. ${r.ceza.gecikme_gunu} gün gecikme için ${tl(r.ceza.tutar)} ceza işlendi.` : "Kitap başarıyla iade edildi."));
}

async function sureUzat(oduncId) {
  await calistir(() => api(`/odunc/${oduncId}/uzat`, { method: "POST" }), (k) => `Süre 7 gün uzatıldı. Yeni son teslim: ${tarih(k.son_teslim_tarihi)}`);
}

async function yoneticiIadeEt(oduncId) {
  await calistir(() => api(`/odunc/${oduncId}/iade`, { method: "POST" }), (r) => (r.ceza ? `İade alındı. ${tl(r.ceza.tutar)} ceza kaydı oluştu.` : "İade başarıyla alındı."));
}

async function kayipIsaretleOnay(oduncId) {
  if (!confirm("Bu kitap kayıp olarak işaretlensin mi? (Öğrenciye kitap bedeli + 20 TL ceza yansıtılacaktır)")) return;
  await calistir(() => api(`/yonetici/odunc/${oduncId}/kayip`, { method: "POST" }), (c) => `Kayıp işlemi tamamlandı. Yansıtılan ceza: ${tl(c.tutar)}`);
}

async function cezaAfOnay(cezaId) {
  if (!confirm("Bu ceza borcu affedilsin mi?")) return;
  await calistir(() => api(`/yonetici/ceza/${cezaId}/af`, { method: "POST" }), "Ceza affedildi.");
}

async function uyeDurumDegistir(uyeId, islem) {
  const islemAd = islem === "blokla" ? "bloklansın" : islem === "aktif-et" ? "aktif edilsin" : "mezun edilsin";
  if (!confirm(`Bu üye ${islemAd} mi?`)) return;
  await calistir(() => api(`/yonetici/uyeler/${uyeId}/${islem}`, { method: "POST" }), "Üye durumu güncellendi.");
}

async function kitapSilOnay(isbn) {
  if (!confirm("Bu kitabı ve nüshalarını silmek istediğinize emin misiniz?")) return;
  await calistir(() => api("/yonetici/kitaplar/" + encodeURIComponent(isbn), { method: "DELETE" }), "Kitap başarıyla silindi.");
}

async function bildirimleriUret() {
  await calistir(() => api("/yonetici/bildirimleri-uret", { method: "POST" }), (r) => `${r.hatirlatma} teslim hatırlatması, ${r.gecikme_uyarisi} gecikme uyarısı gönderildi.`);
}

async function tumBildirimleriOkunduYap() {
  await calistir(() => api("/bildirimler/tumunu-oku", { method: "POST" }), "Tüm bildirimler okundu olarak işaretlendi.");
}

async function bildirimOkunduYap(id) {
  await calistir(() => api(`/bildirimler/${id}/okundu`, { method: "POST" }));
}

function kategoriFiltrele(kat) {
  S.arama.kategori = kat;
  sayfaYukle();
}

async function calistir(is, basari) {
  try {
    const sonuc = await is();
    if (basari) bildir(typeof basari === "function" ? basari(sonuc) : basari);
    await sayfaYukle();
  } catch (err) {
    bildir(err.message, true);
  }
}

// ------------------------------------------------------------------ Form İşleyicileri
const alanlar = (f) => Object.fromEntries(new FormData(f).entries());

const FORMLAR = {
  async giris(f) {
    const v = alanlar(f);
    const genelHata = $("#genel-giris-hata");
    if (genelHata) genelHata.textContent = "";

    try {
      const t = await api("/auth/giris", { method: "POST", body: { email: v.email, sifre: v.sifre } });
      S.token = t.access_token;
      S.ben = null;
      yaz("token", S.token);
      location.hash = "#/anasayfa";
      render();
      bildir("Giriş başarılı. Hoş geldiniz!");
    } catch (err) {
      if (genelHata) genelHata.textContent = err.message;
      else bildir(err.message, true);
    }
  },

  async kayit(f) {
    const v = alanlar(f);
    const genelHata = $("#genel-kayit-hata");
    const hataTekrar = $("#hata-k-sifre-tekrar");
    if (genelHata) genelHata.textContent = "";
    if (hataTekrar) hataTekrar.textContent = "";

    if (v.sifre !== v.sifre_tekrar) {
      if (hataTekrar) hataTekrar.textContent = "Girdiğiniz şifreler birbiriyle eşleşmiyor.";
      return;
    }
    if (v.sifre.length < 8) {
      if (genelHata) genelHata.textContent = "Şifreniz en az 8 karakter olmalıdır.";
      return;
    }

    delete v.sifre_tekrar;
    if (!v.bolum) delete v.bolum;

    try {
      await api("/auth/kayit", { method: "POST", body: v });
      // Otomatik giriş
      const t = await api("/auth/giris", { method: "POST", body: { email: v.email, sifre: v.sifre } });
      S.token = t.access_token;
      S.ben = null;
      yaz("token", S.token);
      location.hash = "#/anasayfa";
      render();
      bildir("Hesabınız başarıyla oluşturuldu!");
    } catch (err) {
      const msg = err.message;
      if (msg.includes("e-posta")) {
        const eHata = $("#hata-k-email");
        if (eHata) eHata.textContent = msg;
      } else if (msg.includes("numara")) {
        const nHata = $("#hata-k-no");
        if (nHata) nHata.textContent = msg;
      } else {
        if (genelHata) genelHata.textContent = msg;
      }
      bildir(msg, true);
    }
  },

  async ara(f) {
    const v = alanlar(f);
    S.arama.anahtar = v.anahtar.trim();
    S.arama.kriter = v.kriter;
    S.arama.musait = !!v.musait;
    await sayfaYukle();
    const q = $("#q");
    if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); }
  },

  async kitapEkle(f) {
    const v = alanlar(f);
    v.fiyat = Number(v.fiyat);
    v.adet = Number(v.adet);
    if (!v.yayinevi) delete v.yayinevi;

    const yeniKitap = await api("/yonetici/kitaplar", { method: "POST", body: v });

    // Eğer kapak fotoğrafı seçilmişse yükle
    if (S.seciliKapakDosya) {
      try {
        const fd = new FormData();
        fd.append("dosya", S.seciliKapakDosya);
        await api(`/yonetici/kitaplar/${encodeURIComponent(yeniKitap.isbn)}/kapak`, { method: "POST", body: fd });
      } catch (err) {
        bildir("Kitap eklendi ancak kapak fotoğrafı yüklenemedi: " + err.message, true);
      }
    }

    S.seciliKapakDosya = null;
    pencereKapat();
    bildir(`"${yeniKitap.baslik}" başarıyla eklendi.`);
    await sayfaYukle();
  },

  async kitapGuncelle(f) {
    const isbn = f.dataset.isbn;
    const v = alanlar(f);
    v.fiyat = Number(v.fiyat);
    if (!v.yayinevi) delete v.yayinevi;

    await api(`/yonetici/kitaplar/${encodeURIComponent(isbn)}`, { method: "PUT", body: v });

    // Yeni kapak seçilmişse yükle
    if (S.seciliKapakDosya) {
      try {
        const fd = new FormData();
        fd.append("dosya", S.seciliKapakDosya);
        await api(`/yonetici/kitaplar/${encodeURIComponent(isbn)}/kapak`, { method: "POST", body: fd });
      } catch (err) {
        bildir("Kapak fotoğrafı güncellenemedi: " + err.message, true);
      }
    }

    S.seciliKapakDosya = null;
    pencereKapat();
    bildir("Kitap bilgileri güncellendi.");
    await sayfaYukle();
  },

  async nusha(f) {
    const isbn = f.dataset.isbn;
    const v = alanlar(f);
    await api(`/yonetici/kitaplar/${encodeURIComponent(isbn)}/nusha`, { method: "POST", body: { adet: Number(v.adet) } });
    pencereKapat();
    bildir("Nüsha başarıyla eklendi.");
    await sayfaYukle();
  },

  async borcOde(f) {
    const cezaId = f.dataset.id;
    const v = alanlar(f);
    await api(`/ceza/${cezaId}/ode`, { method: "POST", body: { tutar: Number(v.tutar), yontem: v.yontem } });
    pencereKapat();
    bildir("Ödeme başarıyla alındı!");
    await sayfaYukle();
  },

  async sifreDegistir(f) {
    const v = alanlar(f);
    if (v.yeni !== v.tekrar) {
      bildir("Yeni şifreler birbiriyle eşleşmiyor.", true);
      return;
    }
    await api("/auth/sifre-degistir", { method: "POST", body: { eski: v.eski, yeni: v.yeni } });
    pencereKapat();
    bildir("Şifreniz başarıyla değiştirildi.");
  },

  async kioskOdunc(f) {
    const v = alanlar(f);
    await calistir(() => api("/odunc", { method: "POST", body: { isbn: v.isbn } }), (k) => `"${k.baslik}" ödünç verildi.`);
    pencereKapat();
  },

  async kioskIade(f) {
    const v = alanlar(f);
    await calistir(() => api(`/odunc/${v.kayit_id}/iade`, { method: "POST" }), (r) => (r.ceza ? `İade alındı. Ceza: ${tl(r.ceza.tutar)}` : "İade başarıyla alındı."));
    pencereKapat();
  },

  async kapakYukle(f) {
    const isbn = f.dataset.isbn;
    const file = S.seciliKapakDosya || (f.querySelector("input[type=file]") && f.querySelector("input[type=file]").files[0]);
    if (!file) {
      bildir("Lütfen bir fotoğraf dosyası seçin.", true);
      return;
    }
    const fd = new FormData();
    fd.append("dosya", file);
    await api(`/yonetici/kitaplar/${encodeURIComponent(isbn)}/kapak`, { method: "POST", body: fd });
    S.seciliKapakDosya = null;
    pencereKapat();
    bildir("Kapak fotoğrafı başarıyla yüklendi.");
    await sayfaYukle();
  },

  async arkaplanVideo(f) {
    const file = f.querySelector("input[type=file]") && f.querySelector("input[type=file]").files[0];
    if (!file) {
      bildir("Lütfen bir video dosyası seçin.", true);
      return;
    }
    const fd = new FormData();
    fd.append("dosya", file);
    await api("/yonetici/ayarlar/arkaplan-video", { method: "POST", body: fd });
    pencereKapat();
    bildir("Giriş arka plan videosu başarıyla yüklendi!");
  },
};

// Form gönderim dinleyicisi
document.addEventListener("submit", async (ev) => {
  const f = ev.target.closest("[data-form]");
  if (!f) return;
  ev.preventDefault();
  const is = FORMLAR[f.dataset.form];
  if (!is) return;
  const dugme = f.querySelector("button:not([type=button])");
  if (dugme) dugme.disabled = true;
  try {
    await is(f);
  } catch (err) {
    bildir(err.message, true);
  } finally {
    if (dugme && dugme.isConnected) dugme.disabled = false;
  }
});

// Tıklama dinleyicisi
document.addEventListener("click", (ev) => {
  // Şifre göster / gizle
  const tBtn = ev.target.closest("[data-act='sifreToggle']");
  if (tBtn) {
    const targetId = tBtn.dataset.target;
    const inp = document.getElementById(targetId);
    if (inp) {
      const isPass = inp.type === "password";
      inp.type = isPass ? "text" : "password";
      tBtn.innerHTML = isPass ? ICONS.eyeOff : ICONS.eye;
    }
    return;
  }

  // Profil menü aç
  if (ev.target.closest("[data-act='profilMenuAc']")) {
    profilMenuAc();
    return;
  }
  if (!ev.target.closest(".profil-popover") && !ev.target.closest("[data-act='profilMenuAc']")) {
    profilMenuKapat();
  }

  // Şifre değiştir modal
  if (ev.target.closest("[data-act='sifreDegistirModal']")) {
    sifreDegistirModal();
    return;
  }

  // Çıkış
  if (ev.target.closest("[data-act='cikis']")) {
    oturumuKapat();
    return;
  }

  // Kitap ekle modal
  if (ev.target.closest("[data-act='kitapEkleModal']")) {
    kitapEkleModalAc();
    return;
  }

  // Kiosk aç
  const kioskBtn = ev.target.closest("[data-act='kioskAc']");
  if (kioskBtn) {
    kioskModal(kioskBtn.dataset.tab || "odunc");
    return;
  }

  // Shelf kaydırma
  if (ev.target.closest("[data-act='shelfPrev']")) shelfScroll(-1);
  if (ev.target.closest("[data-act='shelfNext']")) shelfScroll(1);

  // Twin kamera sıfırla
  if (ev.target.closest("[data-act='twinReset']")) twinResetCamera();

  // Hero search
  if (ev.target.closest("[data-act='heroSearchBtn']")) {
    const q = $("#hero-search");
    if (q && q.value.trim()) {
      S.arama.anahtar = q.value.trim();
      S.arama.kriter = "baslik";
      location.hash = "#/kitaplar";
    }
  }

  // Drawer overlay kapat
  if (ev.target.id === "drawer-overlay") {
    drawerKapat();
  }
});

// Enter tuşu ile Hero arama
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && ev.target.id === "hero-search") {
    ev.preventDefault();
    const q = ev.target;
    if (q && q.value.trim()) {
      S.arama.anahtar = q.value.trim();
      S.arama.kriter = "baslik";
      location.hash = "#/kitaplar";
    }
  }
});

// ------------------------------------------------------------------ 3D Digital Twin (Three.js)
let twinScene, twinCamera, twinRenderer, twinAnimId, twinAutoRotate = true;
let twinShelfObjects = [];
let twinTargetCamera = null;
let twinCurrentLookAt = { x: 0, y: 1.4, z: 0 };
let twinTargetLookAt = { x: 0, y: 1.4, z: 0 };

async function twinKategoriKitaplariGoster(kat) {
  const panel = document.getElementById("twin-kategori-panel");
  if (!panel) return;
  panel.style.display = "block";
  panel.innerHTML = `<div style="padding:16px;color:var(--mu);text-align:center"><small>Kitaplar yükleniyor...</small></div>`;

  try {
    const kitaplar = await api(`/kitaplar?kriter=kategori&anahtar=${encodeURIComponent(kat)}&sadece_musait=false`);
    if (!kitaplar.length) {
      panel.innerHTML = `
        <div class="twin-panel-header">
          <h3><span class="gt">${e(kat)}</span> Rafı</h3>
          <span class="badge">0 Kitap</span>
        </div>
        <div style="padding:20px 14px;color:var(--mu);font-size:13.5px">Bu kategoride kitap yok.</div>
      `;
      return;
    }

    panel.innerHTML = `
      <div class="twin-panel-header">
        <h3><span class="gt">${e(kat)}</span> Rafındaki Eserler</h3>
        <span class="badge yesil">${kitaplar.length} Kitap Başlığı</span>
      </div>
      <div class="twin-kitap-grid">
        ${kitaplar.map((k, i) => {
          const yok = !k.musait || k.mevcut_adet === 0;
          return `
          <div class="twin-kitap-satir" onclick="kitapDetayAc('${e(k.isbn)}')">
            <div class="tks-kapak">
              ${k.kapak_url
                ? `<img src="${e(k.kapak_url)}" alt="${e(k.baslik)}" onerror="this.remove()">`
                : `<div class="cv-mini ${coverClass(i)}"></div>`}
            </div>
            <div class="tks-info">
              <strong>${e(k.baslik)}</strong>
              <small>${e(k.yazar)}</small>
            </div>
            <div class="tks-stok">
              <span class="badge ${yok ? "kirmizi" : "yesil"}">${k.mevcut_adet} / ${k.toplam_adet} rafta</span>
            </div>
            <div class="tks-btn" onclick="event.stopPropagation()">
              ${yok
                ? `<button class="btn kucuk" onclick="rezerveEt('${e(k.isbn)}')">Sıraya gir</button>`
                : `<button class="btn-gold" style="height:32px;padding:0 12px;font-size:12px" onclick="oduncVer('${e(k.isbn)}')">Ödünç al</button>`}
            </div>
          </div>
          `;
        }).join("")}
      </div>
    `;
  } catch (err) {
    panel.innerHTML = `<div style="padding:16px;color:var(--rose)">Kitaplar getirilemedi: ${e(err.message)}</div>`;
  }
}

function twinOdaklanKategori(kat) {
  twinAutoRotate = false;
  // Pill aktiflik güncelle
  document.querySelectorAll(".twin-pill").forEach(p => {
    p.classList.toggle("on", p.dataset.cat === kat);
  });

  // 3D raf bul ve odaklan
  const shelf = twinShelfObjects.find(s => s.userData.kategori === kat);
  if (shelf && twinCamera) {
    const targetX = shelf.position.x;
    twinTargetCamera = {
      x: targetX,
      y: 2.2,
      z: 4.8
    };
    twinTargetLookAt = {
      x: targetX,
      y: 1.4,
      z: 0
    };
  }

  // Kitap listesini yükle
  twinKategoriKitaplariGoster(kat);
}

function init3DTwin(katMap) {
  const container = document.getElementById("twin-container");
  if (!container) return;

  // WebGL kontrolü ve yedek
  const hasWebGL = (() => {
    try {
      const c = document.createElement("canvas");
      return !!(window.WebGLRenderingContext && (c.getContext("webgl") || c.getContext("experimental-webgl")));
    } catch {
      return false;
    }
  })();

  const cats = Object.entries(katMap);
  if (cats.length === 0) {
    container.style.display = "none";
    return;
  }

  // Kategori butonlarını doldur
  const pills = document.getElementById("twin-pills");
  if (pills) {
    pills.innerHTML = cats.map(([kat], i) =>
      `<button class="twin-pill ${i === 0 ? "on" : ""}" data-cat="${e(kat)}">${e(kat)}</button>`
    ).join("");

    pills.querySelectorAll(".twin-pill").forEach(btn => {
      btn.addEventListener("click", () => {
        twinOdaklanKategori(btn.dataset.cat);
      });
    });
  }

  // WebGL veya Three.js yoksa 2B şık yedek göster
  if (!hasWebGL || typeof THREE === "undefined") {
    container.innerHTML = `
      <div style="padding:24px;text-align:center">
        <h3 style="font-family:var(--font-head);color:var(--g2);margin-bottom:8px">Salon Rafları (2B Görünüm)</h3>
        <p class="sub" style="margin-bottom:16px">Tarayıcınızda 3B WebGL hızlandırma aktif değil. Raflar liste olarak sunulmaktadır.</p>
        <div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(180px, 1fr));gap:14px">
          ${cats.map(([kat, data]) => `
            <div class="card" style="cursor:pointer;padding:16px;text-align:left;border:1px solid var(--ln)" onclick="twinOdaklanKategori('${e(kat)}')">
              <strong style="color:var(--g2);display:block;margin-bottom:4px">${e(kat)}</strong>
              <small style="color:var(--mu);display:block">Müsait: ${data.rafta} / ${data.toplam}</small>
              <div class="st-bar" style="margin-top:8px"><div class="st-dolgu" style="width:${data.toplam ? Math.round((data.rafta / data.toplam) * 100) : 0}%"></div></div>
            </div>
          `).join("")}
        </div>
      </div>
    `;
    if (cats.length > 0) twinKategoriKitaplariGoster(cats[0][0]);
    return;
  }

  // Önceki sahneyi temizle
  if (twinAnimId) cancelAnimationFrame(twinAnimId);
  const oldCanvas = container.querySelector("canvas");
  if (oldCanvas) oldCanvas.remove();

  const w = container.clientWidth || 600;
  const h = 300; // Kadraja tam oturan orantılı sahne yüksekliği

  twinScene = new THREE.Scene();
  twinScene.fog = new THREE.Fog(0x120106, 6, 22);

  twinCamera = new THREE.PerspectiveCamera(45, w / h, 0.1, 100);
  twinCamera.position.set(0, 2.4, 7.2);
  twinCurrentLookAt = { x: 0, y: 1.3, z: 0 };
  twinTargetLookAt = { x: 0, y: 1.3, z: 0 };
  twinTargetCamera = null;
  twinCamera.lookAt(twinCurrentLookAt.x, twinCurrentLookAt.y, twinCurrentLookAt.z);

  twinRenderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  twinRenderer.setSize(w, h);
  twinRenderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  twinRenderer.setClearColor(0x000000, 0);
  container.appendChild(twinRenderer.domElement);

  // Işıklandırma (bordo-altın paletinde parlak ve okunur)
  twinScene.add(new THREE.AmbientLight(0xedd07e, 0.55));
  const dLight = new THREE.DirectionalLight(0xd4af37, 1.1);
  dLight.position.set(5, 7, 5);
  twinScene.add(dLight);

  const fillLight = new THREE.PointLight(0xff8fa0, 0.4, 15);
  fillLight.position.set(-4, 3, 2);
  twinScene.add(fillLight);

  // Zemin
  const floorGeo = new THREE.PlaneGeometry(24, 24);
  const floorMat = new THREE.MeshStandardMaterial({ color: 0x120106, roughness: 0.85, metalness: 0.1 });
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.rotation.x = -Math.PI / 2;
  twinScene.add(floor);

  const gridHelper = new THREE.GridHelper(18, 18, 0xd4af37, 0x46081c);
  gridHelper.material.opacity = 0.22;
  gridHelper.material.transparent = true;
  twinScene.add(gridHelper);

  // Raflar
  const shelfGroup = new THREE.Group();
  twinShelfObjects = [];
  const spacing = 2.4;
  const startX = -(cats.length - 1) * spacing / 2;

  cats.forEach(([kat, data], i) => {
    const pct = data.toplam > 0 ? data.rafta / data.toplam : 0;
    const shelf = createShelf(pct, i, kat, data.rafta, data.toplam);
    shelf.position.x = startX + i * spacing;
    shelf.userData = { kategori: kat, rafta: data.rafta, toplam: data.toplam, pct };
    shelfGroup.add(shelf);
    twinShelfObjects.push(shelf);
  });
  twinScene.add(shelfGroup);

  // Fare ve dokunmatik etkileşim
  let isDragging = false, prevMouse = { x: 0, y: 0 };
  const canvas = twinRenderer.domElement;
  canvas.style.borderRadius = "20px";
  canvas.style.cursor = "grab";

  // Mouse drag
  canvas.addEventListener("mousedown", (ev) => {
    isDragging = true;
    prevMouse = { x: ev.clientX, y: ev.clientY };
    canvas.style.cursor = "grabbing";
    twinAutoRotate = false;
    twinTargetCamera = null;
  });
  window.addEventListener("mouseup", () => {
    isDragging = false;
    canvas.style.cursor = "grab";
  });
  window.addEventListener("mousemove", (ev) => {
    if (!isDragging) return;
    const dx = ev.clientX - prevMouse.x;
    const dy = ev.clientY - prevMouse.y;
    shelfGroup.rotation.y += dx * 0.005;
    twinCamera.position.y = Math.max(1, Math.min(5, twinCamera.position.y - dy * 0.015));
    twinCamera.lookAt(twinCurrentLookAt.x, twinCurrentLookAt.y, twinCurrentLookAt.z);
    prevMouse = { x: ev.clientX, y: ev.clientY };
  });

  // Touch desteği
  canvas.addEventListener("touchstart", (ev) => {
    if (ev.touches.length === 1) {
      isDragging = true;
      prevMouse = { x: ev.touches[0].clientX, y: ev.touches[0].clientY };
      twinAutoRotate = false;
      twinTargetCamera = null;
    }
  }, { passive: true });
  window.addEventListener("touchend", () => { isDragging = false; });
  window.addEventListener("touchmove", (ev) => {
    if (!isDragging || ev.touches.length !== 1) return;
    const dx = ev.touches[0].clientX - prevMouse.x;
    const dy = ev.touches[0].clientY - prevMouse.y;
    shelfGroup.rotation.y += dx * 0.006;
    twinCamera.position.y = Math.max(1, Math.min(5, twinCamera.position.y - dy * 0.015));
    twinCamera.lookAt(twinCurrentLookAt.x, twinCurrentLookAt.y, twinCurrentLookAt.z);
    prevMouse = { x: ev.touches[0].clientX, y: ev.touches[0].clientY };
  }, { passive: true });

  // Tekerlek ile yakınlaştırma (Wheel Zoom)
  canvas.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    twinAutoRotate = false;
    twinTargetCamera = null;
    twinCamera.position.z = Math.max(3.2, Math.min(13, twinCamera.position.z + ev.deltaY * 0.008));
    twinCamera.lookAt(twinCurrentLookAt.x, twinCurrentLookAt.y, twinCurrentLookAt.z);
  }, { passive: false });

  // Hover Tooltip ve tıklama
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  const tooltip = document.getElementById("twin-tooltip");

  canvas.addEventListener("mousemove", (ev) => {
    if (isDragging || !tooltip) return;
    const rect = canvas.getBoundingClientRect();
    mouse.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouse, twinCamera);
    const intersects = raycaster.intersectObjects(shelfGroup.children, true);
    if (intersects.length > 0) {
      let obj = intersects[0].object;
      while (obj.parent && !obj.userData.kategori) obj = obj.parent;
      if (obj.userData.kategori) {
        tooltip.innerHTML = `<b>${e(obj.userData.kategori)}</b>Müsait: ${obj.userData.rafta} / ${obj.userData.toplam} (%${Math.round(obj.userData.pct * 100)})`;
        tooltip.classList.add("show");
        tooltip.style.left = (ev.clientX - container.getBoundingClientRect().left + 12) + "px";
        tooltip.style.top = (ev.clientY - container.getBoundingClientRect().top - 10) + "px";
      }
    } else {
      tooltip.classList.remove("show");
    }
  });

  canvas.addEventListener("click", (ev) => {
    const rect = canvas.getBoundingClientRect();
    mouse.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouse, twinCamera);
    const intersects = raycaster.intersectObjects(shelfGroup.children, true);
    if (intersects.length > 0) {
      let obj = intersects[0].object;
      while (obj.parent && !obj.userData.kategori) obj = obj.parent;
      if (obj.userData.kategori) {
        twinOdaklanKategori(obj.userData.kategori);
      }
    }
  });

  canvas.addEventListener("mouseleave", () => { if (tooltip) tooltip.classList.remove("show"); });

  // Render loop
  function animate() {
    twinAnimId = requestAnimationFrame(animate);

    // Otomatik dönme (prefers-reduced-motion açıkken kapalı)
    if (twinAutoRotate && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      shelfGroup.rotation.y += 0.0025;
    }

    // Yumuşak kamera odaklanma animasyonu
    if (twinTargetCamera) {
      twinCamera.position.x += (twinTargetCamera.x - twinCamera.position.x) * 0.08;
      twinCamera.position.y += (twinTargetCamera.y - twinCamera.position.y) * 0.08;
      twinCamera.position.z += (twinTargetCamera.z - twinCamera.position.z) * 0.08;

      twinCurrentLookAt.x += (twinTargetLookAt.x - twinCurrentLookAt.x) * 0.08;
      twinCurrentLookAt.y += (twinTargetLookAt.y - twinCurrentLookAt.y) * 0.08;
      twinCurrentLookAt.z += (twinTargetLookAt.z - twinCurrentLookAt.z) * 0.08;
      twinCamera.lookAt(twinCurrentLookAt.x, twinCurrentLookAt.y, twinCurrentLookAt.z);

      const dist = Math.hypot(
        twinTargetCamera.x - twinCamera.position.x,
        twinTargetCamera.y - twinCamera.position.y,
        twinTargetCamera.z - twinCamera.position.z
      );
      if (dist < 0.05) twinTargetCamera = null;
    }

    twinRenderer.render(twinScene, twinCamera);
  }
  animate();

  const ro = new ResizeObserver(() => {
    const nw = container.clientWidth;
    const nh = 300;
    twinCamera.aspect = nw / nh;
    twinCamera.updateProjectionMatrix();
    twinRenderer.setSize(nw, nh);
  });
  ro.observe(container);

  // Sayfa ilk yüklendiğinde ilk kategorinin kitaplarını aç
  if (cats.length > 0) {
    twinKategoriKitaplariGoster(cats[0][0]);
  }
}

function createShelf(fillPct, colorIdx, katAd, rafta, toplam) {
  const group = new THREE.Group();
  const colors = [0x46081c, 0x5a0b24, 0x26040d, 0x46081c];
  const shelfColor = colors[colorIdx % colors.length];
  const frameMat = new THREE.MeshStandardMaterial({ color: shelfColor, roughness: 0.5, metalness: 0.2 });

  // Raf yan panelleri
  const side = new THREE.BoxGeometry(0.08, 2.6, 0.7);
  const leftSide = new THREE.Mesh(side, frameMat);
  leftSide.position.set(-0.75, 1.3, 0);
  group.add(leftSide);

  const rightSide = new THREE.Mesh(side, frameMat);
  rightSide.position.set(0.75, 1.3, 0);
  group.add(rightSide);

  // Raf zeminleri
  const shelfGeo = new THREE.BoxGeometry(1.58, 0.05, 0.7);
  for (let i = 0; i < 4; i++) {
    const shelf = new THREE.Mesh(shelfGeo, frameMat);
    shelf.position.y = i * 0.8;
    group.add(shelf);
  }

  // Kitaplar
  const bookMatGold = new THREE.MeshStandardMaterial({ color: 0xd4af37, roughness: 0.3, metalness: 0.3 });
  const bookMatRose = new THREE.MeshStandardMaterial({ color: 0xedd07e, roughness: 0.4 });
  const emptyMat = new THREE.MeshStandardMaterial({ color: 0x120106, roughness: 0.9 });

  for (let level = 0; level < 3; level++) {
    const numBooks = 6;
    const filled = Math.round(numBooks * fillPct);
    for (let b = 0; b < numBooks; b++) {
      const h = 0.45 + (Math.sin(b * 2 + level) * 0.12 + 0.12);
      const bookGeo = new THREE.BoxGeometry(0.18, h, 0.55);
      const bMat = b < filled ? (b % 2 === 0 ? bookMatGold : bookMatRose) : emptyMat;
      const book = new THREE.Mesh(bookGeo, bMat);
      book.position.set(-0.55 + b * 0.22, level * 0.8 + 0.025 + h / 2, 0);
      group.add(book);
    }
  }

  // Raf üstü doluluk rozeti (küçük altın kutucuk)
  const rozetGeo = new THREE.BoxGeometry(0.6, 0.12, 0.1);
  const rozetMat = new THREE.MeshStandardMaterial({ color: fillPct > 0 ? 0xd4af37 : 0xff8fa0, roughness: 0.2 });
  const rozet = new THREE.Mesh(rozetGeo, rozetMat);
  rozet.position.set(0, 2.5, 0);
  group.add(rozet);

  return group;
}

function twinResetCamera() {
  twinAutoRotate = true;
  twinTargetCamera = null;
  if (twinScene) {
    twinScene.children.forEach(c => {
      if (c.type === "Group") c.rotation.y = 0;
    });
  }
  if (twinCamera) {
    twinCamera.position.set(0, 2.4, 7.2);
    twinCurrentLookAt = { x: 0, y: 1.3, z: 0 };
    twinTargetLookAt = { x: 0, y: 1.3, z: 0 };
    twinCamera.lookAt(0, 1.3, 0);
  }
  // Pills sıfırla
  document.querySelectorAll(".twin-pill").forEach(p => p.classList.remove("on"));
}

// ------------------------------------------------------------------ Basit SVG Grafik
function drawSimpleChart(containerId, barData, lineData) {
  const el = document.getElementById(containerId);
  if (!el) return;
  const maxVal = Math.max(...barData, ...lineData, 10);
  const W = 700, H = 250, padL = 44, padB = 34;
  const usableH = H - padB;
  const labels = ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00", "22:00"];
  const barW = 34, gap = (W - padL) / barData.length;

  let svg = `<svg class="chart" viewBox="0 0 ${W} ${H}">
    <defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#edd07e"/><stop offset="1" stop-color="#d4af37" stop-opacity=".25"/></linearGradient></defs>`;

  for (let i = 0; i <= 3; i++) {
    const y = usableH - (i / 3) * usableH;
    const val = Math.round((i / 3) * maxVal);
    svg += `<line x1="${padL}" x2="${W}" y1="${y}" y2="${y}" stroke="rgba(212,175,55,.14)" stroke-dasharray="3 5"/>`;
    svg += `<text x="${padL - 10}" y="${y + 4}" fill="rgba(255,255,255,.55)" font-size="11" text-anchor="end">${val}</text>`;
  }

  barData.forEach((v, i) => {
    const x = padL + 12 + i * gap;
    const h = (v / maxVal) * usableH || 2;
    const y = usableH - h;
    svg += `<rect x="${x}" y="${y}" width="${barW}" height="${h}" rx="8" fill="url(#bg)"/>`;
    svg += `<text x="${x + barW / 2}" y="${H - 12}" fill="rgba(255,255,255,.6)" font-size="11" text-anchor="middle">${labels[i]}</text>`;
  });

  const pts = lineData.map((v, i) => {
    const x = padL + 12 + i * gap + barW / 2;
    const y = usableH - (v / maxVal) * usableH;
    return [x, y];
  });
  if (pts.length > 1) {
    svg += `<path d="M${pts.map(p => p.join(",")).join(" L")}" stroke="#fff" stroke-width="2.5" fill="none"/>`;
    pts.forEach(([x, y]) => {
      svg += `<circle cx="${x}" cy="${y}" r="4.5" fill="#fff" stroke="#46081c" stroke-width="2"/>`;
    });
  }

  svg += `</svg>`;
  el.innerHTML = svg;
}

function startLiveFeed() {
  if (S.canliTimer) clearInterval(S.canliTimer);
  S.canliTimer = setInterval(async () => {
    try {
      const hareketler = await api("/yonetici/hareketler");
      const feed = $("#live-feed");
      if (!feed) { clearInterval(S.canliTimer); return; }
      const items = hareketler.slice(0, 5);
      feed.innerHTML = items.length ? items.map((h, i) => {
        const isIade = !!h.iade_tarihi;
        const isGecikme = h.gecikme_gunu > 0;
        const icon = isGecikme ? ICONS.warn : isIade ? ICONS.return : ICONS.logout;
        const desc = isGecikme && h.kayip ? "Kayıp" : isGecikme ? `${h.gecikme_gunu} gün gecikme` : isIade ? "İade alındı" : "Ödünç verildi";
        return `<div class="f ${isIade ? "w" : ""}">
          <div class="icon">${icon}</div>
          <div><b>${e(h.ogrenci_adi)} · "${e(h.baslik)}"</b><small>${e(desc)}</small></div>
          <time>${i + 1} dk</time>
        </div>`;
      }).join("") : `<div class="bos" style="padding:20px"><strong>Henüz işlem yok</strong></div>`;
    } catch { /* */ }
  }, 30000);
}

function shelfScroll(dir) {
  const el = $("#shelf-scroll");
  if (!el) return;
  el.scrollBy({ left: dir * 200, behavior: "smooth" });
}

async function checkHealth() {
  const el = $("#sys-status");
  if (!el) return;
  try {
    const r = await fetch("/saglik");
    const d = await r.json();
    el.innerHTML = `<i></i>${e(d.durum)}`;
    el.classList.remove("down");
  } catch {
    el.innerHTML = `<i></i>Bağlantı hatası`;
    el.classList.add("down");
  }
}

// Başlat
render();
