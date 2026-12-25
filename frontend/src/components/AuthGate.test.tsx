import { render, screen, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import AuthGate from './AuthGate'

const firebase = vi.hoisted(() => ({ subscribe: vi.fn(), signIn: vi.fn(), signOut: vi.fn() }))
vi.mock('../lib/firebase', () => ({ subscribeToAuth: firebase.subscribe, signInWithGoogle: firebase.signIn, signOutUser: firebase.signOut }))

describe('auth session', () => {
  it('waits for session, allows sign in, and shows signed-in content until sign out', async () => {
    let update: (user: { displayName: string | null } | null) => void = () => undefined
    const unsubscribe = vi.fn()
    firebase.subscribe.mockImplementation((callback) => { update = callback; return unsubscribe })
    firebase.signIn.mockResolvedValue(undefined)
    firebase.signOut.mockResolvedValue(undefined)
    const user = userEvent.setup()
    const view = render(<AuthGate><p>Private content</p></AuthGate>)
    expect(screen.getByRole('status')).toHaveTextContent(/loading/i)
    act(() => update(null))
    await user.click(screen.getByRole('button', { name: /sign in with google/i }))
    expect(firebase.signIn).toHaveBeenCalled()
    act(() => update({ displayName: 'Owner' }))
    expect(screen.getByText('Private content')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /sign out/i }))
    expect(firebase.signOut).toHaveBeenCalled()
    act(() => update(null))
    expect(screen.queryByText('Private content')).not.toBeInTheDocument()
    view.unmount()
    expect(unsubscribe).toHaveBeenCalled()
  })

  it('shows a sign-in error', async () => {
    firebase.subscribe.mockImplementation((callback) => { callback(null); return () => undefined })
    firebase.signIn.mockRejectedValueOnce(new Error('popup closed'))
    render(<AuthGate><p>Private content</p></AuthGate>)
    await userEvent.click(screen.getByRole('button', { name: /sign in with google/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/sign in/i)
  })
})
