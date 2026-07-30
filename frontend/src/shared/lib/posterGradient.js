/** Единая палитра градиентов-постеров для всех карточек и страниц событий. */

export const POSTER_GRADIENTS = [
  'linear-gradient(135deg, #FF6B6B, #F7C35C)',
  'linear-gradient(135deg, #3B9EFF, #7A73FF)',
  'linear-gradient(135deg, #00D2FF, #3A7BD5)',
  'linear-gradient(135deg, #F97316, #FFB347)',
  'linear-gradient(135deg, #B84AFF, #F27AFF)',
  'linear-gradient(135deg, #FF2E6B, #FFA07A)',
  'linear-gradient(135deg, #00C9A7, #00B4D8)',
  'linear-gradient(135deg, #F5A623, #F76B1C)',
  'linear-gradient(135deg, #667EEA, #764BA2)',
  'linear-gradient(135deg, #11998E, #38EF7D)',
  'linear-gradient(135deg, #FC5C7D, #6A82FB)',
  'linear-gradient(135deg, #4FACFE, #00F2FE)',
]

export function posterGradient(id) {
  const idx = parseInt(id.replace(/-/g, '').slice(0, 8), 16) % POSTER_GRADIENTS.length
  return POSTER_GRADIENTS[idx]
}

export function eventPosterStyle(event) {
  const url = event?.poster_urls?.[0]
  const id = event?.id ?? event?.event_id
  return url
    ? { backgroundImage: `url(${url})` }
    : { background: posterGradient(id) }
}
