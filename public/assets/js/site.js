/* Behavior shared by every page. */
(() => {
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Forms are for show: this site has nowhere to send them. */
  document.querySelectorAll('form[data-inert]').forEach((form) => {
    form.addEventListener('submit', (event) => event.preventDefault());
  });

  /* Content below the fold rises into place as it scrolls into view. */
  if (!reducedMotion) {
    document.querySelectorAll('.pg-in > *, .g.item').forEach((el) => el.classList.add('rv'));
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('in');
          observer.unobserve(entry.target);
        });
      },
      { threshold: 0.08 },
    );
    document.querySelectorAll('.rv').forEach((el) => {
      if (el.getBoundingClientRect().top > innerHeight) observer.observe(el);
    });
  }

  /* Review rows drift in a loop. The cards are duplicated so the loop has no seam. */
  document.querySelectorAll('[data-revs] .revs-track').forEach((track) => {
    const count = track.children.length;
    track.innerHTML += track.innerHTML;
    [...track.children].slice(count).forEach((card) => card.setAttribute('aria-hidden', 'true'));
    track.style.setProperty('--mq', `${count * 5}s`);
  });

  /* The debit card leans toward the pointer. */
  document.querySelectorAll('[data-tilt]').forEach((card) => {
    const zone = card.closest('section') || card;
    zone.addEventListener('pointermove', (event) => {
      const box = zone.getBoundingClientRect();
      const x = (event.clientX - box.left) / box.width - 0.5;
      const y = (event.clientY - box.top) / box.height - 0.5;
      card.style.setProperty('--ry', `${x * 16}deg`);
      card.style.setProperty('--rx', `${-y * 12}deg`);
    });
    zone.addEventListener('pointerleave', () => {
      card.style.setProperty('--ry', '0deg');
      card.style.setProperty('--rx', '0deg');
    });
  });
})();
