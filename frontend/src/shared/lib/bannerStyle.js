/** Генерация градиентного баннера профиля по id пользователя/организатора. */

const BANNER_PALETTES = [
  ['#1a0533', '#4a1a8a'],
  ['#140a2a', '#3a1c6e'],
  ['#1a0a2e', '#5e2a8a'],
  ['#1c0a30', '#6a1a7a'],
  ['#12082a', '#4a1070'],
  ['#200a35', '#5e1a85'],
  ['#0f0525', '#3d1580'],
  ['#250a3a', '#6a2a9e'],
]

export function bannerStyle(id) {
  const idx = parseInt((id || '').replace(/-/g, '').slice(0, 8), 16) % BANNER_PALETTES.length
  const [, to] = BANNER_PALETTES[idx]
  return { background: `linear-gradient(to bottom, ${to} 0%, ${to}00 100%)` }
}
