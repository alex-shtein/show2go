/** Модальный оверлей редактирования профиля. */
import { useState, useRef } from 'react'
import { RiCloseLine, RiCameraLine, RiDeleteBinLine } from 'react-icons/ri'
import { updateMe, uploadAvatar } from '../../../../entities/user/api/user'
import { updateMyOrganizer } from '../../../../entities/organizer/api/user'
import { CityAutocomplete } from '../../../../shared/ui/CityAutocomplete'
import { Modal } from '../../../../shared/ui/Modal'
import styles from './EditProfileModal.module.css'

export function EditProfileModal({ profile, isOrganizer, organizerData, onSave, onClose }) {
  const [form, setForm] = useState({
    first_name: profile.first_name ?? '',
    last_name: profile.last_name ?? '',
    username: profile.username ?? '',
    bio: profile.bio ?? '',
    location: profile.location ?? '',
  })

  const [orgForm, setOrgForm] = useState({
    brand_name: organizerData?.brand_name ?? '',
    inn: organizerData?.inn ?? '',
    description: organizerData?.description ?? '',
    website_url: organizerData?.website_url ?? '',
  })

  const [avatarFile, setAvatarFile] = useState(null)
  const [avatarPreview, setAvatarPreview] = useState(profile.avatar_url || null)
  const [avatarRemoved, setAvatarRemoved] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const fileInputRef = useRef(null)

  function handleChange(e) {
    const { name, value } = e.target
    setForm(prev => ({ ...prev, [name]: value }))
  }

  function handleOrgChange(e) {
    const { name, value } = e.target
    setOrgForm(prev => ({ ...prev, [name]: value }))
  }

  function handleFileChange(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setAvatarFile(file)
    setAvatarPreview(URL.createObjectURL(file))
    setAvatarRemoved(false)
  }

  function handleAvatarRemove(e) {
    e.stopPropagation()
    setAvatarFile(null)
    setAvatarPreview(null)
    setAvatarRemoved(true)
  }

  async function handleSave() {
    setSaving(true)
    setError(null)
    try {
      let updatedProfile = profile
      let updatedOrganizer = organizerData

      if (avatarFile) {
        updatedProfile = await uploadAvatar(avatarFile)
      } else if (avatarRemoved) {
        updatedProfile = await updateMe({ clear_avatar: true })
      }

      const profilePayload = {}
      if (form.first_name !== profile.first_name) profilePayload.first_name = form.first_name
      if (form.last_name !== profile.last_name) profilePayload.last_name = form.last_name
      if (form.username !== profile.username) profilePayload.username = form.username
      if (form.bio !== (profile.bio ?? '')) profilePayload.bio = form.bio
      if (form.location !== (profile.location ?? '')) profilePayload.location = form.location

      const orgPayload = {}
      if (isOrganizer && organizerData) {
        if (orgForm.brand_name !== (organizerData.brand_name ?? '')) orgPayload.brand_name = orgForm.brand_name
        if (orgForm.inn !== (organizerData.inn ?? '')) orgPayload.inn = orgForm.inn
        if (orgForm.description !== (organizerData.description ?? '')) orgPayload.description = orgForm.description
        if (orgForm.website_url !== (organizerData.website_url ?? '')) orgPayload.website_url = orgForm.website_url
      }

      const requests = []
      if (Object.keys(profilePayload).length > 0) {
        requests.push(updateMe(profilePayload).then(r => { updatedProfile = { ...r, avatar_url: updatedProfile.avatar_url } }))
      }
      if (Object.keys(orgPayload).length > 0) {
        requests.push(updateMyOrganizer(orgPayload).then(r => { updatedOrganizer = r }))
      }
      await Promise.all(requests)

      onSave(updatedProfile, updatedOrganizer)
    } catch (e) {
      setError(e.message || 'Ошибка сохранения')
    } finally {
      setSaving(false)
    }
  }

  const initials = `${profile.first_name ?? ''} ${profile.last_name ?? ''}`
    .trim().split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase()

  return (
    <Modal onClose={onClose}>
      <div className={styles.scrollArea} style={{
        background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: '16px',
        width: '100%', maxWidth: '480px', maxHeight: '90vh', overflowY: 'auto',
        display: 'flex', flexDirection: 'column',
      }}>
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          padding: '16px 20px', borderBottom: '1px solid var(--border)',
        }}>
          <span style={{ fontWeight: 700, fontSize: '17px' }}>Редактировать профиль</span>
          <button onClick={onClose} style={{
            background: 'none', border: 'none', cursor: 'pointer',
            color: 'var(--text-muted)', fontSize: '22px', lineHeight: 1,
          }}>
            <RiCloseLine />
          </button>
        </div>

        <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <div style={{ position: 'relative', flexShrink: 0 }}>
              <div onClick={() => fileInputRef.current?.click()} className={styles.avatarWrap}>
                {avatarPreview
                  ? <img src={avatarPreview} alt="avatar" className={styles.avatarImg} />
                  : <span style={{ fontSize: '26px', fontWeight: 700, color: 'var(--text-muted)' }}>{initials}</span>
                }
                <div className={styles.avatarOverlay}><RiCameraLine /></div>
              </div>
              {avatarPreview && (
                <button onClick={handleAvatarRemove} title="Удалить фото" style={{
                  position: 'absolute', top: -4, right: -4, width: '22px', height: '22px',
                  borderRadius: '50%', border: 'none', background: 'var(--danger, #f4212e)',
                  color: '#fff', fontSize: '12px', display: 'flex', alignItems: 'center',
                  justifyContent: 'center', cursor: 'pointer', padding: 0,
                }}>
                  <RiDeleteBinLine />
                </button>
              )}
            </div>
            <div>
              <div style={{ fontSize: '14px', fontWeight: 600 }}>Фото профиля</div>
              <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>JPEG, PNG или WebP, до 5 МБ</div>
            </div>
            <input ref={fileInputRef} type="file" accept="image/jpeg,image/png,image/webp"
              style={{ display: 'none' }} onChange={handleFileChange} />
          </div>

          <Field label="Имя" name="first_name" value={form.first_name} onChange={handleChange} />
          <Field label="Фамилия" name="last_name" value={form.last_name} onChange={handleChange} />
          <Field label="Имя пользователя" name="username" value={form.username} onChange={handleChange} />
          <Field label="О себе" name="bio" value={form.bio} onChange={handleChange} multiline />
          <div className={styles.field}>
            <div className={styles.fieldLabelRow}>
              <label className={styles.fieldLabel}>Город</label>
            </div>
            <CityAutocomplete
              value={form.location}
              onChange={val => setForm(prev => ({ ...prev, location: val }))}
              inputClassName={styles.fieldInput}
            />
          </div>

          {isOrganizer && (
            <>
              <div className={styles.sectionTitle}>Организатор</div>
              <Field label="Бренд" name="brand_name" value={orgForm.brand_name} onChange={handleOrgChange} />
              <Field label="ИНН" name="inn" value={orgForm.inn} onChange={handleOrgChange} readOnly />
              <Field label="Описание организатора" name="description" value={orgForm.description} onChange={handleOrgChange} multiline />
              <Field label="Сайт" name="website_url" value={orgForm.website_url} onChange={handleOrgChange} />
            </>
          )}

          {error && <div style={{ fontSize: '14px', color: 'var(--danger, #f4212e)', padding: '8px 0' }}>{error}</div>}
        </div>

        <div style={{ display: 'flex', gap: '12px', padding: '16px 20px', borderTop: '1px solid var(--border)' }}>
          <button onClick={onClose} disabled={saving} style={{
            flex: 1, padding: '10px', borderRadius: '10px', border: '1px solid var(--border)',
            background: 'none', color: 'var(--text)', fontWeight: 600, fontSize: '14px', cursor: 'pointer',
          }}>
            Отмена
          </button>
          <button onClick={handleSave} disabled={saving} style={{
            flex: 1, padding: '10px', borderRadius: '10px', border: 'none',
            background: 'var(--accent, #1d9bf0)', color: '#fff', fontWeight: 600, fontSize: '14px',
            cursor: saving ? 'not-allowed' : 'pointer', opacity: saving ? 0.7 : 1,
          }}>
            {saving ? 'Сохранение…' : 'Сохранить'}
          </button>
        </div>
      </div>
    </Modal>
  )
}

function Field({ label, name, value, onChange, multiline, readOnly }) {
  return (
    <div className={`${styles.field}${readOnly ? ` ${styles.fieldReadonly}` : ''}`}>
      <div className={styles.fieldLabelRow}>
        <label className={styles.fieldLabel}>{label}</label>
        {readOnly && <span className={styles.fieldHint}>нельзя изменить</span>}
      </div>
      {multiline
        ? <textarea name={name} value={value} onChange={onChange} rows={3} className={styles.fieldInput} readOnly={readOnly} />
        : <input name={name} value={value} onChange={onChange} className={styles.fieldInput} autoComplete="off" readOnly={readOnly} />
      }
    </div>
  )
}
