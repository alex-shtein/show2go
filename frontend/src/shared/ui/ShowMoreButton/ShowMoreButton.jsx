/** Кнопка «Показать ещё» для пошаговой подгрузки списков. */
export function ShowMoreButton({ onClick, loading }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'center', padding: '20px 0' }}>
      <button
        type="button"
        onClick={onClick}
        disabled={loading}
        style={{
          padding: '10px 28px',
          borderRadius: 999,
          background: 'var(--bg-input)',
          color: 'var(--text)',
          border: '1px solid var(--border)',
          fontWeight: 700,
          fontSize: 14,
          cursor: loading ? 'default' : 'pointer',
          opacity: loading ? 0.6 : 1,
        }}
      >
        {loading ? 'Загрузка…' : 'Показать ещё'}
      </button>
    </div>
  )
}
