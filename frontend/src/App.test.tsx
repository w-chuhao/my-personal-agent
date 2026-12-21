import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import App from './App'

describe('message form', () => {
  it('shows loading and the reply after a successful submission', async () => {
    let finish!: (response: Response) => void
    const fetchMock = vi.fn(() => new Promise<Response>((resolve) => { finish = resolve }))
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Your message'), 'Hello')
    await user.click(screen.getByRole('button', { name: /send message/i }))
    expect(screen.getByRole('button', { name: /sending/i })).toBeDisabled()
    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/dry-run/message', expect.objectContaining({ method: 'POST', body: JSON.stringify({ message: 'Hello' }) }))
    finish(new Response(JSON.stringify({ reply: 'Received: Hello' }), { status: 200 }))
    expect(await screen.findByText('Received: Hello')).toBeInTheDocument()
  })

  it('shows an error and retries the message after a failed request', async () => {
    const fetchMock = vi.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce(new Response(JSON.stringify({ reply: 'Received: Hello' }), { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()
    render(<App />)
    await user.type(screen.getByLabelText('Your message'), 'Hello')
    await user.click(screen.getByRole('button', { name: /send message/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not send')
    await user.click(screen.getByRole('button', { name: /try again/i }))
    expect(await screen.findByText('Received: Hello')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })
})
