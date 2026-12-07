// Navbar: tambah bayangan saat halaman di-scroll
const navbar = document.querySelector(".navbar-findit");
if (navbar) {
  const onScroll = () => navbar.classList.toggle("scrolled", window.scrollY > 8);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });
}

// Tampilkan / sembunyikan password
document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const input = document.querySelector(btn.dataset.togglePassword);
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.innerHTML = show ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
  });
});

// Indikator kekuatan password (halaman register)
const pass = document.querySelector("[data-strength]");
const bar = document.getElementById("strength-bar");
const text = document.getElementById("strength-text");
if (pass && bar && text) {
  const levels = [
    { w: "0%", c: "#e2e8f0", t: "Gunakan kombinasi huruf, angka, dan simbol." },
    { w: "25%", c: "#ef4444", t: "Lemah" },
    { w: "50%", c: "#f97316", t: "Cukup" },
    { w: "75%", c: "#eab308", t: "Baik" },
    { w: "100%", c: "#10b981", t: "Kuat" },
  ];
  pass.addEventListener("input", () => {
    const v = pass.value;
    let score = 0;
    if (v.length >= 8) score++;
    if (/[A-Z]/.test(v) && /[a-z]/.test(v)) score++;
    if (/\d/.test(v)) score++;
    if (/[^A-Za-z0-9]/.test(v)) score++;
    const l = v ? levels[Math.max(score, 1)] : levels[0];
    bar.style.width = l.w;
    bar.style.background = l.c;
    text.textContent = l.t;
  });
}

// Pesan flash hilang otomatis setelah 5 detik
document.querySelectorAll(".flash-wrap .alert").forEach((el) => {
  setTimeout(() => bootstrap.Alert.getOrCreateInstance(el).close(), 5000);
});


// Navbar di halaman Beranda: menu ikut menyala sesuai bagian yang sedang terlihat
const spyLinks = document.querySelectorAll("[data-spy]");
const spySections = [...spyLinks].map((a) => document.getElementById(a.dataset.spy)).filter(Boolean);
if (spySections.length) {
  const homeLink = document.querySelector("[data-spy-home]");
  const updateSpy = () => {
    let current = null;
    spySections.forEach((s) => {
      if (s.getBoundingClientRect().top <= 120) current = s.id;   // 120px = tinggi navbar + jarak
    });
    spyLinks.forEach((a) => a.classList.toggle("active", a.dataset.spy === current));
    if (homeLink) homeLink.classList.toggle("active", current === null);
  };
  updateSpy();
  window.addEventListener("scroll", updateSpy, { passive: true });
}