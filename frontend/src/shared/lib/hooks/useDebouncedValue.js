/** Debounce значения для поиска-по-вводу.
 *  Возвращает [debounced, flush]:
 *   - debounced обновляется через `delay` мс после последнего изменения value;
 *   - flush() применяет текущее value немедленно (например, по нажатию Enter). */
import { useState, useEffect, useRef, useCallback } from 'react'

export function useDebouncedValue(value, delay = 350) {
  const [debounced, setDebounced] = useState(value)
  const timerRef = useRef(null)

  useEffect(() => {
    timerRef.current = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(timerRef.current)
  }, [value, delay])

  const flush = useCallback(() => {
    clearTimeout(timerRef.current)
    setDebounced(value)
  }, [value])

  return [debounced, flush]
}
