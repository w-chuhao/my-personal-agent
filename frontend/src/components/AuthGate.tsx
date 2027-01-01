import { useEffect, useRef, useState, type ReactNode } from 'react'
import type { User } from 'firebase/auth'
import { signInWithGoogle, signOutUser, subscribeToAuth } from '../lib/firebase'

export default function AuthGate({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null | undefined>(undefined)
  const [error, setError] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)
  const [photoFailed, setPhotoFailed] = useState(false)
  const accountRef = useRef<HTMLDivElement>(null)
  const accountButtonRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!menuOpen) return
    function dismissOnOutsideClick(event: PointerEvent) {
      if (!accountRef.current?.contains(event.target as Node)) setMenuOpen(false)
    }
    function dismissOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setMenuOpen(false)
        accountButtonRef.current?.focus()
      }
    }
    document.addEventListener('pointerdown', dismissOnOutsideClick)
    document.addEventListener('keydown', dismissOnEscape)
    return () => {
      document.removeEventListener('pointerdown', dismissOnOutsideClick)
      document.removeEventListener('keydown', dismissOnEscape)
    }
  }, [menuOpen])

  useEffect(() => {
    try {
      return subscribeToAuth(setUser)
    } catch {
      setError('Firebase authentication could not be initialized. Check your configuration.')
    }
  }, [])

  async function signIn() {
    setError('')
    try {
      await signInWithGoogle()
    } catch {
      setError('Could not sign in. Please try again.')
    }
  }

  async function signOut() {
    setError('')
    try {
      await signOutUser()
    } catch {
      setError('Could not sign out. Please try again.')
    }
  }

  if (error && user === undefined) return <p role="alert">{error}</p>
  if (user === undefined) return <p role="status">Loading session...</p>
  if (!user) return <main className="page"><section className="content"><h1>Sign in to Lumi</h1><button onClick={signIn}>Sign in with Google</button>{error && <p role="alert">{error}</p>}</section></main>
  const initials = (user.displayName || user.email || 'Account').trim().split(/\s+/).slice(0, 2).map(part => part[0]).join('').toUpperCase() || 'A'
  return <><div className="account-bar"><div className="account" ref={accountRef}>
    <button ref={accountButtonRef} className="account-trigger" type="button" aria-label="Account" aria-expanded={menuOpen} aria-controls="account-panel" onClick={() => setMenuOpen(open => !open)}>
      {user.photoURL && !photoFailed ? <img src={user.photoURL} alt="" onError={() => setPhotoFailed(true)} /> : initials}
    </button>
    {menuOpen && <div className="account-panel" id="account-panel">
      {user.displayName && <p className="account-name">{user.displayName}</p>}
      {user.email && <p className="account-email">{user.email}</p>}
      <button className="account-sign-out" type="button" onClick={signOut}>Sign out</button>
    </div>}
  </div></div>{error && <p role="alert">{error}</p>}{children}</>
}
