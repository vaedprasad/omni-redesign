/**
 * Home page template.
 *
 * Usage: node templates/home.cjs <content dir>
 *
 * Prints the home page's main content to stdout. The copy lives in
 * content/home.json (each value is an HTML fragment); reviews, branch names
 * and branch taglines are read from the page snapshot, and the app features
 * from the store listing, so no text is written here.
 *
 * sitegen/home.py fills the <!--mock:*--> and <!--site-index--> slots.
 */
const fs = require('fs');
const path = require('path');

const contentDir = process.argv[2] || path.join(__dirname, '..', 'content');
const readJson = (name) => JSON.parse(fs.readFileSync(path.join(contentDir, name), 'utf8'));

const copy = readJson('home.json');
const pages = readJson('pages.json');
const appListing = fs.readFileSync(path.join(contentDir, 'app_listing.txt'), 'utf8');
const icons = require('./icons.json');

const UPLOADS = 'https://www.omnimilitaryloans.com/wp-content/uploads/';

/* Each service branch gets its own camouflage color and icon. */
const SERVICE_BRANCHES = [
  { slug: 'army-loans', color: '#4B5320', icon: 'army' },
  { slug: 'navy-loans', color: '#3B4A4C', icon: 'navy' },
  { slug: 'air-force-loans', color: '#5A665C', icon: 'airforce' },
  { slug: 'marine-corps-loans', color: '#6C541E', icon: 'marines' },
  { slug: 'career-retired-military-loans', color: '#7A5C3A', icon: 'retired' },
  { slug: 'space-force-loans', color: '#2F3327', icon: 'space' },
  { slug: 'coast-guard-loans', color: '#4F5F4A', icon: 'coast' },
  { slug: 'dod', color: '#45483F', icon: 'dod' },
];
const APPLY_PANEL_COLORS = ['#7A5C3A', '#4B5320', '#3E4A3D'];

/* What the phone shows while each app feature is on screen (see home.js). */
const FEATURE_SCREENS = ['tx', 'tx', 'card', 'acct', 'shield', 'lock', 'side', 'chat'];
const PHONE_SLICES = 15;

/* ---- helpers ---- */

const escapeHtml = (value) =>
  String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

/** Text of a heading, keeping only its footnote markers. */
const headingText = (html) =>
  html
    .replace(/<(?!\/?sup)[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();

/** Every non-container node of a content tree, in document order. */
const leaves = (nodes, found = []) => {
  for (const node of nodes) {
    if (node.children) leaves(node.children, found);
    else found.push(node);
  }
  return found;
};

const on = (index) => (index === 0 ? ' on' : '');

const ARROW = '<i class="arr" aria-hidden="true"></i>';
const STAR =
  '<svg viewBox="0 0 24 24"><path d="M12 2.6l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5l-5.9 3.1 1.2-6.5-4.8-4.6 6.6-.9z"/></svg>';
const FIVE_STARS = `<span class="stars" role="img" aria-label="5 stars">${STAR.repeat(5)}</span>`;

/** A single-weight line icon. */
const plainIcon = (name) =>
  `<svg class="fi fi-n" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons.plain[name]}</svg>`;

/** A line icon with one detail picked out in the accent color. */
const accentedIcon = (name) => {
  const { body, accent } = icons.accented[name];
  return `<svg class="fi" viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}<g class="fi-a" stroke="#C8B88A">${accent}</g></svg>`;
};

/** Viewfinder brackets around a product shot. */
const FRAME_MARKS =
  ['tl', 'tr', 'bl', 'br'].map((corner) => `<span class="tg-c ${corner}"></span>`).join('') +
  ['t', 'r', 'b', 'l'].map((side) => `<span class="tg-t ${side}"></span>`).join('') +
  '<span class="tg-ring"></span>';
const frame = (inner, size = '') =>
  `<div class="${`tgt ${size}`.trim()}">${FRAME_MARKS}<div class="tgt-in">${inner}</div></div>`;

const applyButton = (label) => `<a class="btn f-btn" href="${copy.apply_url}">${label}${ARROW}</a>`;

const storeBadges = () =>
  `<div class="stores">${copy.app.stores
    .map(
      (store) =>
        `<a href="${store.href}"><img src="${UPLOADS}${store.badge}" alt="" loading="lazy"></a>`,
    )
    .join('')}</div>`;

/* ---- content read from the snapshot ---- */

const home = pages.home;

const reviews = (
  leaves(home.main).find((node) => node.type === 'reviews' && node.items.length) || { items: [] }
).items;

/* Branch names, in the order the footer lists them. */
const branchNames = leaves(home.footer)
  .filter((node) => node.type === 'list' && node.nav && /^(Army|Career)/.test(node.items[0].html))
  .flatMap((node) => node.items)
  .map((item) => item.html);

/* Each branch's headline and tagline come from its own page. */
const serviceBranches = SERVICE_BRANCHES.map((branch, index) => {
  const headings = leaves(pages[branch.slug].main).filter((node) => node.type === 'heading');
  const title = headings.find((node) => node.tag === 'h1');
  const tagline = headings.find((node) => headingText(node.html).length > 70);
  return {
    ...branch,
    name: branchNames[index] || '',
    title: title ? headingText(title.html) : '',
    tagline: tagline ? headingText(tagline.html) : '',
  };
});

/* "• Feature – Description" lines from the store listing. */
const appFeatures = [...appListing.matchAll(/• (.+?) – (.+)/g)].map((match) => ({
  title: match[1],
  body: match[2].replace(/\*$/, ''),
}));

/* ---- sections ---- */

const hero = () => {
  const content = copy.hero;
  const shots = content.reel
    .map(
      (clip, index) =>
        `<div class="f-shot${on(index)}"><video class="ph" src="/assets/video/${clip}.mp4" poster="/assets/video/${clip}.jpg" muted playsinline preload="${index === 0 ? 'auto' : 'metadata'}"${index === 0 ? ' autoplay' : ''}></video></div>`,
    )
    .join('');
  const ticks = content.reel
    .map((_, index) => `<i class="${on(index).trim()}"><b></b></i>`)
    .join('');
  return `
<section class="f-hero" data-reel>
  ${shots}
  <div class="f-shade"></div>
  <button type="button" class="f-chev l" data-step="-1" aria-label="Previous"><i></i><i></i><i></i></button>
  <button type="button" class="f-chev r" data-step="1" aria-label="Next"><i></i><i></i><i></i></button>
  <div class="f-hero-in">
    <h1 class="f-mega">${content.title}</h1>
    <div class="f-hero-row"><p class="f-amt">${content.amount}</p><p class="f-sdf">${content.tagline}</p>${applyButton(content.cta)}</div>
    <p class="fine">${content.disclosure}</p>
  </div>
  <div class="f-hero-mock">${frame('<!--mock:duo-->')}</div>
  <div class="f-ticks" aria-hidden="true">${ticks}</div>
</section>`;
};

/* The data-app attribute marks text quoted from the store listing, which
   tools/verify.py checks against content/app_listing.txt. */
const appShowcase = () => {
  const { app } = copy;
  const slices = Array.from(
    { length: PHONE_SLICES },
    (_, index) => `<i class="f-ph-sl" style="--i:${index}"></i>`,
  ).join('');
  const features = appFeatures
    .map(
      (feature, index) =>
        /* The listing marks early pay with an asterisk; the page uses footnote 4. */
        `<div class="f-af${on(index)}" data-screen="${FEATURE_SCREENS[index] || 'tx'}"><h3>${feature.title}</h3><p>${feature.body}${index === 0 ? '<sup>4</sup>' : ''}</p></div>`,
    )
    .join('');
  const index = appFeatures
    .map((feature, i) => `<li class="${on(i).trim()}">${feature.title}</li>`)
    .join('');
  return `
<section class="f-app" data-app-show>
  <div class="f-app-stick">
    <div class="f-app-bg" aria-hidden="true" data-app>${app.name}</div>
    <div class="f-app-head" data-app><p class="f-kicker">${app.name}</p><h2>${app.headline}</h2></div>
    <div class="f-app-stage"><div class="tgt tgt-stage">${FRAME_MARKS}</div>
      <div class="f-app-shadow" aria-hidden="true"></div>
      <div class="f-app-phone">
        ${slices}
        <div class="f-ph-back" aria-hidden="true"><span class="f-ph-cam"><b></b><b></b><b></b></span></div>
        <i class="f-ph-btn act" aria-hidden="true"></i><i class="f-ph-btn vup" aria-hidden="true"></i><i class="f-ph-btn vdn" aria-hidden="true"></i><i class="f-ph-btn pwr" aria-hidden="true"></i>
        <div class="f-ph-front">
        <div class="f-scr on" data-s="tx"><!--mock:transactions--></div>
        <div class="f-scr" data-s="acct"><!--mock:account--></div>
        </div>
        <div class="f-ov f-ov-shield">${accentedIcon('shield')}</div><div class="f-ov f-ov-lock">${accentedIcon('vault')}</div><div class="f-ov f-ov-chat">${accentedIcon('call')}</div>
      </div>
      <div class="f-app-card"><!--mock:card--></div>
    </div>
    <div class="f-app-feats" data-app>${features}</div>
    <ol class="f-app-index" data-app>${index}</ol>
    <div class="f-app-end" data-app><h3>${app.closing.title}</h3><p>${app.closing.body}</p>${storeBadges()}</div>
    <div class="f-app-bar"><b></b></div>
  </div>
</section>`;
};

const reviewCard = (review) => {
  const avatar = review.avatar
    ? `<img src="${escapeHtml(review.avatar)}" alt="" loading="lazy" referrerpolicy="no-referrer">`
    : '';
  return `<article class="f-rc">${FIVE_STARS}<p>${review.text}</p><div class="f-rc-who">${avatar}<span><b><a href="${escapeHtml(review.href)}">${escapeHtml(review.name)}</a></b><small>${escapeHtml(review.time)}</small></span></div></article>`;
};

/* Two rows of review cards that drift in opposite directions. */
const reviewRows = () => {
  const half = Math.ceil(reviews.length / 2);
  const row = (items, direction) =>
    `<div class="f-mq ${direction}"><div class="f-mq-in">${items.map(reviewCard).join('')}</div></div>`;
  return `
<section class="f-rev">
  <div class="f-rev-h"><h2 class="f-sec-h">${copy.reviews.title}</h2><div>${FIVE_STARS}<p>${copy.reviews.subtitle}</p></div></div>
  ${row(reviews.slice(0, half), 'l')}${row(reviews.slice(half), 'r')}
</section>`;
};

/* The data-from attribute marks text quoted from another page, which
   tools/verify.py checks against that page instead of this one. */
const whoWeServe = () => {
  const art = serviceBranches
    .map((branch, index) => `<div class="f-art${on(index)}">${plainIcon(branch.icon)}</div>`)
    .join('');
  const links = serviceBranches
    .map(
      (branch, index) =>
        `<a class="f-br${on(index)}" href="/${branch.slug}/" data-color="${branch.color}"><span class="f-br-n">${escapeHtml(branch.name)}</span></a>`,
    )
    .join('');
  const taglines = serviceBranches
    .map(
      (branch, index) =>
        `<div class="f-tag${on(index)}" data-from="${branch.slug}"><h2>${branch.title}</h2><p>${branch.tagline}</p></div>`,
    )
    .join('');
  return `
<section class="f-serve" data-serve style="--field:${serviceBranches[0].color}">
  <div class="f-serve-g">
    <div class="f-serve-art">${art}</div>
    <div class="f-serve-list">
      <p class="f-kicker">${copy.serve.title}</p>
      ${links}
    </div>
  </div>
  <div class="f-serve-foot">${taglines}<div class="f-prog"><b></b></div></div>
</section>`;
};

const loanProcess = () => {
  const loan = copy.process;
  const card =
    '<div class="f-card-float"><!--mock:card--><span class="f-card-shadow"></span></div>';
  return `
<section class="f-orbit"><div class="f-ring"></div>
  <div class="f-orbit-head"><h2>${loan.title}</h2><p class="lead">${loan.intro}</p></div>
  <div class="f-orbit-c">${frame(card, 'wide')}</div>
  ${loan.steps
    .map(
      (step, index) =>
        `<div class="f-feat f-feat${index}${on(index)}"><span>${step.number}</span><h3>${step.title}</h3><p>${step.body}</p></div>`,
    )
    .join('')}
</section>`;
};

const waysToApply = () => `
<section class="f-ways"><h2 class="f-sec-h">${copy.apply.title}</h2>
  <div class="f-panels">${copy.apply.options
    .map(
      (option, index) =>
        `<a class="f-panel" href="${option.href}" style="--field:${APPLY_PANEL_COLORS[index]}">${accentedIcon(option.icon)}<h3>${option.title}</h3><span class="f-go">${option.label}${ARROW}</span></a>`,
    )
    .join('')}</div>
</section>`;

const depositAccount = () => {
  const { deposit } = copy;
  const noFees = deposit.no_fees
    .map((fee, index) => `<div class="f-zero${on(index)}"><b>$0</b><span>${fee}</span></div>`)
    .join('');
  const facts = deposit.facts
    .map(
      (fact) =>
        `<div class="f-spec">${accentedIcon(fact.icon)}<small>${fact.label}</small><b>${fact.value}</b></div>`,
    )
    .join('\n    ');
  return `
<section class="f-dep">
  <div class="f-dep-g">
    <div class="f-dep-copy"><h2>${deposit.title}</h2><p class="lead">${deposit.body}</p>
      <div class="f-zero-reel">${noFees}</div></div>
    <div class="f-dep-m">${frame('<!--mock:card-->', 'wide')}</div>
  </div>
  <div class="f-specs">
    <div class="f-spec"><small>${deposit.early_pay.label}</small><b>${deposit.early_pay.value}</b></div>
    ${facts}
  </div>
  <div class="f-early"><div class="f-acct">${frame('<!--mock:account-->', 'sm')}</div><div><p>${deposit.early_pay.body}</p>${storeBadges()}</div></div>
</section>`;
};

const mission = () => `
<section class="f-mis"><h2 class="f-sec-h">${copy.mission.title}</h2>
  <ol class="f-mis-l">${copy.mission.points
    .map(
      (point, index) =>
        `<li class="f-mi${on(index)}">${accentedIcon(point.icon)}<h3>${point.title}</h3></li>`,
    )
    .join('')}</ol>
</section>`;

const closing = () => {
  const content = copy.closing;
  const testimonials = content.testimonials
    .map(
      (testimonial) =>
        `<figure class="f-test"><blockquote>${testimonial.quote}</blockquote><figcaption>${testimonial.name}</figcaption></figure>`,
    )
    .join('');
  return `
<section class="f-fin">
  <div class="f-fin-media"><img class="ph f-fin-ph" src="/assets/photo/${content.photo}.jpg" alt="" loading="lazy"><div class="f-shade"></div>
    <div class="f-fin-c"><h2 class="f-mega sm">${content.title}</h2><p class="lead">${content.body}</p>${applyButton(content.cta)}</div></div>
  <div class="f-tests">${testimonials}</div>
</section>`;
};

const sections = [
  hero,
  appShowcase,
  reviewRows,
  whoWeServe,
  loanProcess,
  waysToApply,
  depositAccount,
  mission,
  closing,
];

process.stdout.write(sections.map((section) => section()).join('\n') + '\n<!--site-index-->');
