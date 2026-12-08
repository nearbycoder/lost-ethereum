// The junk pile in the hero: click a piece and it is thrown into the Burner.
(() => {
  const pile = document.getElementById('pile');
  const burner = document.getElementById('burner');
  const left = document.getElementById('left');
  const say = document.getElementById('say');
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const junk = {
    RubberDuck: 3, PizzaBox: 4, SodaCan: 2, Kettle: 9, Toaster: 14, Keyboard: 11, CrtTv: 38, Guitar: 26, TeddyBear: 6,
    TrafficCone: 5, Tire: 22, OilDrum: 31, Gpu: 120, MiningRig: 400, GasCan: 18, UsbStick0: 0, UsbStick1: 0, HardWallet: 0,
  };
  const lines = {
    UsbStick0: 'A USB stick! That goes in the Stick Reader, not the fire.',
    UsbStick1: 'Another stick. Somebody read these.',
    HardWallet: 'Wait. Was that... no. Wrong colour.',
    GasCan: 'Gas! Double pay for a bit.',
    MiningRig: 'Your old mining rig. Sentimental. Burn it.',
    RubberDuck: 'Rubber. Duck. That\'s two words of twelve.',
  };
  const names = Object.keys(junk);
  let total = 14312980;
  let streak = 0, streakT = 0, gas = 0;
  try { total = +localStorage.getItem('le-left') || total; } catch {}
  const show = () => { left.textContent = total.toLocaleString('en-US'); };
  show();

  const slots = () => {
    const w = pile.clientWidth;
    const room = w - burner.clientWidth - 40;
    const n = Math.max(3, Math.min(9, Math.floor(room / (parseFloat(getComputedStyle(pile).height) * .82))));
    return Array.from({ length: n }, (_, i) => 20 + (room - 20) * (i + .5) / n);
  };
  function add(x, delay) {
    const name = names[Math.floor(Math.random() * names.length)];
    const b = document.createElement('button');
    b.className = 'junk' + (still ? '' : ' in');
    b.style.left = x + 'px';
    b.style.setProperty('--tilt', (Math.random() * 40 - 20).toFixed(0) + 'deg');
    b.style.animationDelay = delay + 'ms';
    b.dataset.name = name;
    b.setAttribute('aria-label', 'Throw the ' + name.replace(/\d|([a-z])([A-Z])/g, '$1 $2').toLowerCase().trim() + ' in the Burner');
    b.innerHTML = `<img src="img/junk/${name}.webp" alt="" draggable="false">`;
    b.addEventListener('click', () => toss(b));
    pile.appendChild(b);
  }
  function lay() {
    pile.querySelectorAll('.junk').forEach(j => j.remove());
    slots().forEach((x, i) => add(x, i * 60));
  }
  function pop(text, x, y) {
    const p = document.createElement('div');
    p.className = 'pay';
    p.textContent = text;
    p.style.left = x + 'px';
    p.style.top = y + 'px';
    pile.appendChild(p);
    setTimeout(() => p.remove(), 1200);
  }
  function toss(b) {
    if (b.classList.contains('fly')) return;
    const name = b.dataset.name, x = parseFloat(b.style.left);
    const mouth = burner.offsetLeft + burner.clientWidth * .5;
    const now = performance.now();
    streak = now - streakT < 1800 ? streak + 1 : 0;
    streakT = now;
    b.classList.add('fly');
    b.style.left = mouth + 'px';
    b.style.bottom = burner.clientHeight * .52 + 'px';
    b.style.scale = '.45';
    setTimeout(() => {
      b.remove();
      burner.classList.remove('gulp');
      void burner.offsetWidth;
      burner.classList.add('gulp');
      if (name === 'GasCan') gas = now + 8000;
      const mult = (1 + streak * .5) * (gas > now ? 2 : 1);
      const pay = Math.round(junk[name] * mult);
      total = Math.max(1, total - 1);
      show();
      try { localStorage.setItem('le-left', total); } catch {}
      if (pay) pop('+$' + pay + (streak > 1 ? ' x' + (1 + streak * .5) : ''), mouth - 30, pile.clientHeight - burner.clientHeight * .9);
      say.textContent = lines[name] || (streak > 2 ? 'Keep them coming: ' + (streak + 1) + ' in a row!' : 'Keep throwing.');
      add(x, 0);
    }, still ? 0 : 760);
  }
  let w = innerWidth;
  addEventListener('resize', () => { if (Math.abs(innerWidth - w) > 60) { w = innerWidth; lay(); } });
  if (burner.complete) lay(); else burner.addEventListener('load', lay);
})();

// Clips play only while they are on screen.
(() => {
  const vids = document.querySelectorAll('video[data-src]');
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still) return;
  const io = new IntersectionObserver(es => es.forEach(e => {
    const v = e.target;
    if (e.isIntersecting) {
      if (!v.src) v.src = v.dataset.src;
      v.play().catch(() => {});
    } else v.pause();
  }), { rootMargin: '120px' });
  vids.forEach(v => io.observe(v));
})();

// The trailer goes up later; until then a silent montage of play stands in for it.
(() => {
  const film = document.getElementById('film');
  let swapped = false;
  const montage = () => {
    if (swapped) return;
    swapped = true;
    Object.assign(film, { muted: true, loop: true, autoplay: true, controls: false });
    film.src = 'media/montage.mp4';
    new IntersectionObserver(es => es.forEach(e => e.isIntersecting ? film.play().catch(() => {}) : film.pause())).observe(film);
  };
  film.addEventListener('error', montage, { once: true });
  fetch('trailer.mp4', { method: 'HEAD' }).then(r => { if (!r.ok) montage(); }).catch(montage);
})();

// Play in the page.
(() => {
  const start = document.getElementById('start');
  const screen = document.getElementById('screen');
  start.addEventListener('click', () => {
    const f = document.createElement('iframe');
    f.src = 'play/';
    f.title = 'Lost Ethereum';
    f.allow = 'fullscreen; gamepad; autoplay';
    f.allowFullscreen = true;
    screen.replaceChildren(f);
    f.focus();
  });
})();

// Put the visitor's own system first.
(() => {
  const ua = navigator.userAgent;
  if (/Android/i.test(ua)) {
    const dd = document.querySelector('[data-os="android"]');
    if (dd) dd.classList.add('mine');
    const get = document.getElementById('get');
    if (get) { get.textContent = 'Download for Android'; get.href = document.getElementById('apk').href; }
    return;
  }
  // phones and tablets can't run the desktop builds (and iPhones and iPads say "like Mac OS X")
  if (/iPhone|iPad|Mobile/.test(ua) || navigator.maxTouchPoints > 1 && /Mac/.test(ua)) return;
  const os = /Mac/.test(ua) ? 'mac' : /Win/.test(ua) ? 'windows' : /Linux|X11/.test(ua) ? 'linux' : null;
  if (!os) return;
  const li = document.querySelector(`.get li[data-os="${os}"]`);
  li.classList.add('mine');
  li.parentNode.prepend(li);
  const get = document.getElementById('get');
  get.textContent = 'Download for ' + { mac: 'Mac', windows: 'Windows', linux: 'Linux' }[os];
  get.href = li.querySelector('a').href;
})();

// One-tap copy for DroidDeck's Add -> GitHub flow.
document.querySelectorAll('[data-copy]').forEach(btn => {
  const label = btn.textContent;
  btn.addEventListener('click', () => {
    const text = btn.dataset.copy;
    const done = () => {
      btn.textContent = 'Copied ' + text;
      btn.classList.add('copied');
      clearTimeout(btn._t);
      btn._t = setTimeout(() => { btn.textContent = label; btn.classList.remove('copied'); }, 2400);
    };
    const fallback = () => {
      const ta = Object.assign(document.createElement('textarea'), { value: text, style: 'position:fixed;opacity:0' });
      document.body.append(ta); ta.select(); try { document.execCommand('copy'); } catch {} ta.remove(); done();
    };
    if (navigator.clipboard?.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  });
});
