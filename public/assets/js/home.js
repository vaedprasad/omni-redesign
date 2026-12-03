/* Home page motion. Every carousel runs on its own timer, and only while it is
   on screen. Nothing waits for a hover and nothing takes over scrolling. */
(() => {
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => [...scope.querySelectorAll(selector)];

  /** Mark the item at `index` as the active one. */
  const activate = (items, index) =>
    items.forEach((item, i) => item.classList.toggle('on', i === index));

  /** Call `step` every `interval` ms while `element` is on screen and the tab is visible. */
  function every(element, interval, step) {
    if (!element || reducedMotion) return;
    let onScreen = false;
    new IntersectionObserver(([entry]) => (onScreen = entry.isIntersecting), {
      threshold: 0.1,
    }).observe(element);
    setInterval(() => {
      if (onScreen && !document.hidden) step();
    }, interval);
  }

  /* Hero: each clip plays through once, then the next one fades in. */
  function heroReel() {
    const hero = $('[data-reel]');
    const shots = $$('.f-shot', hero);
    const videos = shots.map((shot) => $('video', shot));
    const ticks = $$('.f-ticks i', hero);
    const FADE_MS = 1100;
    let current = 0;
    let onScreen = true;

    const play = () => {
      if (onScreen && !document.hidden && !reducedMotion) videos[current].play().catch(() => {});
    };

    const show = (index) => {
      const previous = videos[current];
      shots[current].classList.remove('on');
      current = (index + shots.length) % shots.length;
      shots[current].classList.add('on');

      const video = videos[current];
      if (previous !== video) setTimeout(() => previous.pause(), FADE_MS);
      video.currentTime = 0;
      play();
      videos[(current + 1) % videos.length].preload = 'auto';

      /* The progress ticks take their timing from the clip itself. */
      const restartTicks = () => {
        ticks.forEach((tick) => {
          tick.className = '';
          tick.style.setProperty('--dur', `${video.duration || 8}s`);
        });
        void hero.offsetWidth; // restart the CSS animation
        ticks.forEach((tick, i) => {
          tick.className = i < current ? 'done' : i === current ? 'on' : '';
        });
      };
      if (video.readyState > 0) restartTicks();
      else video.addEventListener('loadedmetadata', restartTicks, { once: true });
    };

    videos.forEach((video, index) => {
      video.addEventListener('ended', () => {
        if (index === current) show(current + 1);
      });
    });
    if (reducedMotion) {
      videos.forEach((video) => {
        video.removeAttribute('autoplay');
        video.pause();
      });
    }
    show(0);

    new IntersectionObserver(
      ([entry]) => {
        onScreen = entry.isIntersecting;
        if (onScreen) play();
        else videos[current].pause();
      },
      { threshold: 0.1 },
    ).observe(hero);
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) videos[current].pause();
      else play();
    });
    $$('[data-step]', hero).forEach((button) => {
      button.addEventListener('click', () => show(current + Number(button.dataset.step)));
    });
  }

  /* Who we Serve: the color field, icon and tagline change with each branch. */
  function serviceBranches() {
    const section = $('[data-serve]');
    const links = $$('.f-br', section);
    const groups = [links, $$('.f-art', section), $$('.f-tag', section)];
    const progress = $('.f-prog b', section);
    let current = 0;

    const pick = (index) => {
      current = (index + links.length) % links.length;
      section.style.setProperty('--field', links[current].dataset.color);
      groups.forEach((items) => activate(items, current));
      progress.classList.remove('run');
      void progress.offsetWidth; // restart the CSS animation
      if (!reducedMotion) progress.classList.add('run');
    };
    pick(0);
    every(section, 4200, () => pick(current + 1));
  }

  /* Loan process: the three steps light up in turn. */
  function loanSteps() {
    const steps = $$('.f-feat');
    let current = 0;
    every($('.f-orbit'), 2600, () => {
      current = (current + 1) % steps.length;
      activate(steps, current);
    });
  }

  /* Deposit account: the "$0" fees roll past one at a time. */
  function feeReel() {
    const fees = $$('.f-zero');
    const EXIT_MS = 750;
    let current = 0;
    every($('.f-zero-reel'), 2200, () => {
      const previous = fees[current];
      current = (current + 1) % fees.length;
      previous.classList.remove('on');
      previous.classList.add('out');
      setTimeout(() => previous.classList.remove('out'), EXIT_MS);
      fees[current].classList.add('on');
    });
  }

  /* Reviews: the cards are duplicated so the drifting rows loop without a seam. */
  function reviewRows() {
    $$('.f-mq-in').forEach((row) => {
      row.innerHTML += row.innerHTML;
      row.style.setProperty('--mq', `${row.children.length * 4}s`);
    });
  }

  /* Mission: the four points highlight in turn. */
  function missionPoints() {
    const points = $$('.f-mi');
    let current = 0;
    every($('.f-mis-l'), 1900, () => {
      current = (current + 1) % points.length;
      activate(points, current);
    });
  }

  /* Omni Command showcase: scrolling through the pinned section turns the phone
     and steps through the app's features. Desktop only; on small screens the
     features are a plain list. */
  function appShowcase() {
    const section = $('[data-app-show]');
    if (!section) return;

    const desktop = matchMedia('(min-width: 901px)');
    const phone = $('.f-app-phone', section);
    const features = $$('.f-af', section);
    const indexItems = $$('.f-app-index li', section);
    const screens = { tx: $('[data-s="tx"]', section), acct: $('[data-s="acct"]', section) };
    const overlays = {
      shield: $('.f-ov-shield', section),
      lock: $('.f-ov-lock', section),
      chat: $('.f-ov-chat', section),
    };
    const card = $('.f-app-card', section);
    const closing = $('.f-app-end', section);

    /* The features share the first 90% of the scroll; the rest is the closing panel. */
    const FEATURES_SPAN = 0.9;
    const MAX_TURN = 38;
    let shown = null;
    let frameQueued = false;

    const update = () => {
      frameQueued = false;
      if (!desktop.matches) return;

      const box = section.getBoundingClientRect();
      const progress = Math.min(1, Math.max(0, -box.top / (box.height - innerHeight)));
      section.style.setProperty('--p', progress.toFixed(4));

      const count = features.length;
      const finished = progress >= FEATURES_SPAN;
      const position = (progress / FEATURES_SPAN) * count;
      const index = finished ? count : Math.min(count - 1, Math.floor(position));
      const within = finished ? 1 : position - index; // 0..1 through the current feature
      const mode = finished ? 'end' : features[index].dataset.screen;

      /* The phone sways as the features pass and leans over to show its edge for
         the "side" feature. It never turns far enough to hide the screen. */
      const sway = Math.sin(within * Math.PI);
      let turn = -22 + progress * 44 + sway * 6;
      if (mode === 'side') turn -= sway * 26;
      if (mode === 'end') turn = 0;
      turn = Math.max(-MAX_TURN, Math.min(MAX_TURN, turn));
      phone.style.setProperty('--ry', `${turn.toFixed(2)}deg`);
      phone.style.setProperty('--rx', `${(6 - progress * 10).toFixed(2)}deg`);
      phone.style.setProperty('--sc', mode === 'end' ? '1.06' : '1');
      section.style.setProperty('--ryn', turn.toFixed(2));

      if (index === shown) return;
      shown = index;
      activate(features, index);
      activate(indexItems, index);
      const showAccount = mode === 'acct' || mode === 'shield';
      screens.acct.classList.toggle('on', showAccount);
      screens.tx.classList.toggle('on', !showAccount);
      card.classList.toggle('on', mode === 'card');
      Object.entries(overlays).forEach(([name, overlay]) =>
        overlay.classList.toggle('on', mode === name),
      );
      closing.classList.toggle('on', mode === 'end');
      section.classList.toggle('done', mode === 'end');
    };

    addEventListener(
      'scroll',
      () => {
        if (frameQueued) return;
        frameQueued = true;
        requestAnimationFrame(update);
      },
      { passive: true },
    );
    desktop.addEventListener('change', () => {
      shown = null;
      update();
    });
    update();
  }

  /* Product frames: the brackets settle in once each shot is on screen. */
  function productFrames() {
    if (reducedMotion) return;
    const frames = $$('.tgt');
    frames.forEach((frame) => frame.classList.add('pre'));
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          setTimeout(() => entry.target.classList.remove('pre'), 120);
          observer.unobserve(entry.target);
        });
      },
      { threshold: 0.3 },
    );
    frames.forEach((frame) => observer.observe(frame));
  }

  /* Closing photo: opens out to full width once it arrives. */
  function closingPhoto() {
    const media = $('.f-fin-media');
    if (reducedMotion) {
      media.classList.add('open');
      return;
    }
    new IntersectionObserver(
      (entries, observer) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        media.classList.add('open');
        observer.disconnect();
      },
      { threshold: 0.35 },
    ).observe(media);
  }

  heroReel();
  serviceBranches();
  loanSteps();
  feeReel();
  reviewRows();
  missionPoints();
  appShowcase();
  productFrames();
  closingPhoto();
})();
