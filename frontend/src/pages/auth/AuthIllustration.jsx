/** SVG-иллюстрация для правой колонки страниц авторизации. */
export function AuthIllustration() {
  return (
    <svg
      viewBox="0 20 280 200"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ width: '100%', maxWidth: '280px', overflow: 'visible', display: 'block' }}
    >
      <defs>
        <linearGradient id="g1" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#aa3bff" />
          <stop offset="100%" stopColor="#c084fc" />
        </linearGradient>
        <linearGradient id="g2" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ede9fe" />
          <stop offset="100%" stopColor="#ddd6fe" />
        </linearGradient>
      </defs>

      {/* Крупные фоновые круги */}
      <circle cx="240" cy="20"  r="55" fill="url(#g2)" opacity="0.75" />
      <circle cx="30"  cy="190" r="45" fill="url(#g2)" opacity="0.60" />
      <circle cx="260" cy="170" r="40" fill="url(#g2)" opacity="0.45" />
      <circle cx="-10" cy="60"  r="42" fill="url(#g2)" opacity="0.35" />

      {/* Средние круги */}
      <circle cx="200" cy="90"  r="22" fill="url(#g1)" opacity="0.12" />
      <circle cx="60"  cy="30"  r="18" fill="url(#g1)" opacity="0.18" />
      <circle cx="270" cy="110" r="16" fill="url(#g2)" opacity="0.55" />
      <circle cx="150" cy="-10" r="20" fill="url(#g2)" opacity="0.40" />
      <circle cx="10"  cy="130" r="14" fill="url(#g1)" opacity="0.14" />
      <circle cx="230" cy="210" r="18" fill="url(#g1)" opacity="0.20" />
      <circle cx="100" cy="210" r="15" fill="url(#g2)" opacity="0.50" />

      {/* Мелкие акцентные точки */}
      <circle cx="178" cy="15"  r="7"  fill="url(#g1)" opacity="0.50" />
      <circle cx="255" cy="65"  r="6"  fill="#c084fc"  opacity="0.55" />
      <circle cx="285" cy="145" r="5"  fill="#aa3bff"  opacity="0.40" />
      <circle cx="220" cy="195" r="6"  fill="url(#g1)" opacity="0.45" />
      <circle cx="75"  cy="170" r="5"  fill="#c084fc"  opacity="0.50" />
      <circle cx="40"  cy="80"  r="4"  fill="#aa3bff"  opacity="0.30" />
      <circle cx="130" cy="195" r="4"  fill="url(#g1)" opacity="0.35" />
      <circle cx="195" cy="155" r="4"  fill="#dbb8ff"  opacity="0.60" />
      <circle cx="-5"  cy="165" r="5"  fill="url(#g2)" opacity="0.45" />
      <circle cx="248" cy="48"  r="4"  fill="#aa3bff"  opacity="0.35" />
      <circle cx="165" cy="210" r="5"  fill="url(#g1)" opacity="0.30" />
      <circle cx="85"  cy="-5"  r="6"  fill="url(#g2)" opacity="0.45" />

      {/* «2» — большая, акцентный градиент, слева */}
      <text
        x="10" y="178"
        fontFamily="system-ui, -apple-system, sans-serif"
        fontWeight="900"
        fontSize="175"
        fill="url(#g1)"
        letterSpacing="-6"
      >2</text>

      {/* «Show» — верхняя строка справа */}
      <text
        x="118" y="100"
        fontFamily="system-ui, -apple-system, sans-serif"
        fontWeight="800"
        fontSize="56"
        fill="#6d28d9"
        letterSpacing="-2"
      >Show</text>

      {/* «GO» — нижняя строка справа */}
      <text
        x="118" y="178"
        fontFamily="system-ui, -apple-system, sans-serif"
        fontWeight="900"
        fontSize="96"
        fill="#4c1d95"
        letterSpacing="-3"
      >GO</text>
    </svg>
  )
}
