import { useEffect, useState, type ReactNode } from 'react'
import type { User } from 'firebase/auth'
import { signInWithGoogle, signOutUser, subscribeToAuth } from '../lib/firebase'

export default function AuthGate({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null | undefined>(undefined)
  const [error, setError] = useState('')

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
  return <><div><span>{user.displayName}</span> <button onClick={signOut}>Sign out</button></div>{error && <p role="alert">{error}</p>}{children}</>
}
