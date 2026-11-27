// Generated cover pictures for listings: a small SVG scene per property type.
// The scene is seeded by the listing id, so each listing always gets the same picture
// and different listings look different. No image files, no external services.

const PALETTES = [
  { skyTop: '#ffd1e3', skyBottom: '#fff1f6', wall: '#ffffff', accent: '#ff6fa5', roof: '#e2558c', ground: '#f9b7cf' },
  { skyTop: '#fbc4dc', skyBottom: '#ffe9f2', wall: '#fff6fa', accent: '#d94a86', roof: '#b83b70', ground: '#f4a6c4' },
  { skyTop: '#ffd9c9', skyBottom: '#fff3ec', wall: '#fffaf6', accent: '#ff7f9f', roof: '#e46a7f', ground: '#f7c0c8' },
  { skyTop: '#e9c8f5', skyBottom: '#fbefff', wall: '#ffffff', accent: '#c75ab0', roof: '#a8458f', ground: '#e7b4dc' },
  { skyTop: '#ffc8d8', skyBottom: '#fff0f5', wall: '#fff8fb', accent: '#f0568c', roof: '#c9406f', ground: '#fbb0c8' },
];

// Small deterministic random generator (mulberry32).
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const pick = (rand, items) => items[Math.floor(rand() * items.length)];

function windowsGrid(x, y, cols, rows, w, h, gap, p, rand) {
  let out = '';
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const lit = rand() > 0.55;
      out += `<rect x="${x + c * (w + gap)}" y="${y + r * (h + gap)}" width="${w}" height="${h}" rx="2"
        fill="${lit ? '#fff4c2' : p.skyTop}" stroke="${p.roof}" stroke-width="1.2"/>`;
    }
  }
  return out;
}

function tree(x, y, scale, p) {
  return `<g transform="translate(${x} ${y}) scale(${scale})">
    <rect x="-3" y="0" width="6" height="22" rx="2" fill="#b07a8c"/>
    <circle cx="0" cy="-8" r="16" fill="#8fd1a8"/>
    <circle cx="-9" cy="0" r="10" fill="#7cc499"/>
    <circle cx="9" cy="-2" r="11" fill="#9fdcb5"/>
    <circle cx="5" cy="-12" r="3" fill="${p.accent}"/>
    <circle cx="-6" cy="-4" r="2.5" fill="${p.accent}"/>
  </g>`;
}

function cloud(x, y, s) {
  return `<g transform="translate(${x} ${y}) scale(${s})" fill="#ffffff" opacity="0.9">
    <ellipse cx="0" cy="0" rx="22" ry="10"/><ellipse cx="14" cy="-6" rx="14" ry="10"/><ellipse cx="-12" cy="-4" rx="12" ry="8"/>
  </g>`;
}

function outdoor(p, rand, building) {
  const sunX = 40 + rand() * 60;
  return `
    <circle cx="${sunX}" cy="42" r="18" fill="#fff3b0" opacity="0.95"/>
    ${cloud(150 + rand() * 60, 34 + rand() * 12, 0.9 + rand() * 0.4)}
    ${cloud(300 + rand() * 50, 52 + rand() * 12, 0.7 + rand() * 0.3)}
    <path d="M0 170 Q100 150 200 165 T400 160 V250 H0 Z" fill="${p.ground}" opacity="0.6"/>
    ${building}
    <rect x="0" y="210" width="400" height="40" fill="${p.ground}"/>
    ${tree(40 + rand() * 20, 195, 1.1, p)}
    ${tree(345 + rand() * 20, 198, 0.95, p)}`;
}

function apartment(p, rand) {
  const floors = 3 + Math.floor(rand() * 2);
  const h = floors * 30 + 20;
  const top = 210 - h;
  return outdoor(p, rand, `
    <rect x="120" y="${top}" width="160" height="${h}" rx="6" fill="${p.wall}" stroke="${p.roof}" stroke-width="2"/>
    <rect x="114" y="${top - 8}" width="172" height="12" rx="4" fill="${p.roof}"/>
    ${windowsGrid(134, top + 14, 5, floors, 20, 18, 10, p, rand)}
    <rect x="186" y="186" width="28" height="24" rx="3" fill="${p.accent}"/>
    ${Array.from({ length: floors - 1 }, (_, i) => `<rect x="128" y="${top + 34 + i * 28}" width="144" height="3" fill="${p.accent}" opacity="0.5"/>`).join('')}`);
}

function house(p, rand) {
  const chimney = rand() > 0.4;
  return outdoor(p, rand, `
    ${chimney ? `<rect x="240" y="88" width="16" height="34" fill="${p.roof}"/>` : ''}
    <rect x="135" y="130" width="130" height="80" rx="4" fill="${p.wall}" stroke="${p.roof}" stroke-width="2"/>
    <path d="M120 134 L200 76 L280 134 Z" fill="${p.roof}"/>
    <circle cx="200" cy="112" r="9" fill="#fff4c2" stroke="${p.wall}" stroke-width="2"/>
    <rect x="186" y="166" width="28" height="44" rx="3" fill="${p.accent}"/>
    <circle cx="208" cy="190" r="2" fill="#fff"/>
    ${windowsGrid(148, 146, 1, 1, 26, 22, 0, p, rand)}
    ${windowsGrid(226, 146, 1, 1, 26, 22, 0, p, rand)}
    <path d="M150 210 h100" stroke="${p.accent}" stroke-width="3" stroke-dasharray="4 6"/>`);
}

function loft(p, rand) {
  const skyline = Array.from({ length: 7 }, (_, i) => {
    const w = 30 + rand() * 20;
    const h = 40 + rand() * 60;
    return `<rect x="${i * 60 - 10}" y="${170 - h}" width="${w}" height="${h}" fill="${p.roof}" opacity="0.25"/>`;
  }).join('');
  return outdoor(p, rand, `
    ${skyline}
    <rect x="110" y="70" width="180" height="140" rx="4" fill="#d98b8b" stroke="${p.roof}" stroke-width="2"/>
    ${Array.from({ length: 7 }, (_, i) => `<rect x="110" y="${80 + i * 18}" width="180" height="1.5" fill="#c06d77" opacity="0.6"/>`).join('')}
    ${[0, 1, 2].map((i) => `
      <rect x="${126 + i * 54}" y="88" width="42" height="70" rx="2" fill="#fff4c2" stroke="#4a3a44" stroke-width="3"/>
      <path d="M${147 + i * 54} 88 v70 M${126 + i * 54} 123 h42" stroke="#4a3a44" stroke-width="2"/>`).join('')}
    <rect x="182" y="176" width="36" height="34" rx="2" fill="#4a3a44"/>`);
}

function indoor(p, rand, furniture) {
  const frame = pick(rand, ['🌸', '🌷', '🌼']);
  return `
    <rect width="400" height="250" fill="${p.wall}"/>
    <rect width="400" height="185" fill="${p.skyBottom}"/>
    <rect x="0" y="185" width="400" height="65" fill="${p.ground}" opacity="0.7"/>
    ${Array.from({ length: 9 }, (_, i) => `<rect x="${i * 48}" y="185" width="2" height="65" fill="${p.roof}" opacity="0.15"/>`).join('')}
    <rect x="40" y="40" width="96" height="84" rx="4" fill="${p.skyTop}" stroke="${p.wall}" stroke-width="6"/>
    <circle cx="70" cy="68" r="10" fill="#fff3b0"/>
    ${cloud(102, 90, 0.6)}
    <path d="M88 40 v84 M40 82 h96" stroke="${p.wall}" stroke-width="4"/>
    <rect x="300" y="44" width="54" height="40" rx="3" fill="#fff" stroke="${p.roof}" stroke-width="2"/>
    <text x="327" y="72" font-size="20" text-anchor="middle">${frame}</text>
    <g transform="translate(350 150)">
      <rect x="-10" y="20" width="20" height="18" rx="3" fill="${p.accent}"/>
      <ellipse cx="0" cy="12" rx="14" ry="12" fill="#8fd1a8"/><ellipse cx="-8" cy="4" rx="7" ry="10" fill="#7cc499"/>
    </g>
    ${furniture}`;
}

function studio(p, rand) {
  return indoor(p, rand, `
    <ellipse cx="200" cy="222" rx="120" ry="14" fill="${p.roof}" opacity="0.15"/>
    <rect x="110" y="150" width="180" height="50" rx="14" fill="${p.accent}"/>
    <rect x="98" y="160" width="28" height="48" rx="10" fill="${p.roof}"/>
    <rect x="274" y="160" width="28" height="48" rx="10" fill="${p.roof}"/>
    <rect x="124" y="176" width="152" height="30" rx="8" fill="${p.roof}" opacity="0.85"/>
    <rect x="140" y="138" width="34" height="26" rx="8" fill="#fff4c2"/>
    <rect x="230" y="138" width="34" height="26" rx="8" fill="${p.skyTop}"/>
    <path d="M200 40 v30" stroke="#4a3a44" stroke-width="2"/>
    <path d="M184 86 L216 86 L208 70 L192 70 Z" fill="#fff3b0" stroke="#4a3a44" stroke-width="2"/>`);
}

function room(p, rand) {
  return indoor(p, rand, `
    <ellipse cx="210" cy="228" rx="130" ry="12" fill="${p.roof}" opacity="0.15"/>
    <rect x="110" y="120" width="16" height="104" rx="4" fill="${p.roof}"/>
    <rect x="110" y="170" width="200" height="40" rx="8" fill="#ffffff" stroke="${p.roof}" stroke-width="2"/>
    <rect x="200" y="166" width="114" height="46" rx="10" fill="${p.accent}"/>
    <rect x="132" y="150" width="50" height="26" rx="10" fill="#fff" stroke="${p.roof}" stroke-width="2"/>
    <rect x="300" y="196" width="10" height="28" fill="${p.roof}"/>
    <rect x="236" y="120" width="40" height="34" rx="4" fill="#fff" stroke="${p.roof}" stroke-width="2"/>
    <text x="256" y="144" font-size="18" text-anchor="middle">💖</text>`);
}

const SCENES = { apartment, house, studio, room, loft };

export function listingArt(listing) {
  const id = Number(listing.id) || 1;
  const rand = rng(id * 7919);
  const p = PALETTES[id % PALETTES.length];
  const scene = (SCENES[listing.property_type] || apartment)(p, rand);
  const gid = `sky-${id}-${Math.floor(rand() * 1e6)}`;
  return `
    <svg class="cover-art" viewBox="0 0 400 250" preserveAspectRatio="xMidYMid slice"
         role="img" aria-label="Picture of ${listing.property_type || 'home'}" xmlns="http://www.w3.org/2000/svg">
      <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${p.skyTop}"/><stop offset="1" stop-color="${p.skyBottom}"/>
      </linearGradient></defs>
      <rect width="400" height="250" fill="url(#${gid})"/>
      ${scene}
    </svg>`;
}
