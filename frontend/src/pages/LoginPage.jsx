import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ArrowRight, ShieldCheck } from 'lucide-react'
import { Button, Input } from '../components/index.js'
import { useAuth } from '../auth/useAuth.js'
import { loginWithEmail } from '../services/api.js'

function LoginPage() {
  const { isAuthenticated, signIn } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const destination = location.state?.from || '/dashboard'

  if (isAuthenticated) {
    return <Navigate replace to={destination} />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)

    try {
      const response = await loginWithEmail(email, password)
      if (!response?.access_token) {
        throw new Error('The server did not return an access token.')
      }

      signIn(response.access_token)
      navigate(destination, { replace: true })
    } catch (loginError) {
      setError(loginError.message || 'Unable to sign in. Check your credentials and try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="dark relative grid min-h-screen place-items-center overflow-hidden bg-slate-950 px-4 py-10 text-white">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(14,165,233,0.18),_transparent_48%),radial-gradient(ellipse_at_bottom_right,_rgba(16,185,129,0.12),_transparent_42%)]" />
      <section className="relative w-full max-w-md">
        <div className="mb-8 flex items-center gap-3">
          <span className="grid size-11 place-items-center rounded-lg bg-cyan-400 text-slate-950">
            <ShieldCheck aria-hidden="true" size={24} />
          </span>
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-cyan-300">AEGIS Platform</p>
            <p className="mt-1 text-sm text-slate-400">Threat Intelligence</p>
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/90 p-6 shadow-2xl sm:p-8">
          <h1 className="text-2xl font-bold">Sign in</h1>
          <p className="mt-2 text-sm text-slate-400">Access your threat intelligence workspace.</p>

          <form className="mt-7 space-y-5" onSubmit={handleSubmit}>
            <Input
              autoComplete="username"
              id="email"
              label="Email address"
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              required
              type="email"
              value={email}
            />
            <Input
              autoComplete="current-password"
              id="password"
              label="Password"
              onChange={(event) => setPassword(event.target.value)}
              required
              type="password"
              value={password}
            />

            {error && (
              <p className="rounded-md border border-danger-700/60 bg-danger-950 px-3 py-2 text-sm text-danger-100" role="alert">
                {error}
              </p>
            )}

            <Button className="w-full" loading={isSubmitting} type="submit">
              Sign in
              {!isSubmitting && <ArrowRight aria-hidden="true" size={16} />}
            </Button>
          </form>
        </div>
      </section>
    </main>
  )
}

export default LoginPage