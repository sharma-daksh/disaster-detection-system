import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../AuthContext'

export default function LoginPage() {
  const [tab,      setTab]      = useState('login')   // 'login' | 'signup'
  const [email,    setEmail]    = useState('')
  const [password, setPassword] = useState('')
  const [error,    setError]    = useState('')
  const [loading,  setLoading]  = useState(false)

  const { loginEmail, signupEmail, loginGoogle } = useAuth()
  const navigate = useNavigate()

  const friendlyError = (code) => {
    switch (code) {
      case 'auth/invalid-email':           return 'Invalid email address.'
      case 'auth/user-not-found':          return 'No account found with this email.'
      case 'auth/wrong-password':          return 'Incorrect password.'
      case 'auth/email-already-in-use':    return 'Email already in use. Try logging in.'
      case 'auth/weak-password':           return 'Password must be at least 6 characters.'
      case 'auth/popup-closed-by-user':    return 'Google sign-in was cancelled.'
      case 'auth/invalid-credential':      return 'Incorrect email or password.'
      default:                             return 'Something went wrong. Please try again.'
    }
  }

  const handleEmail = async (e) => {
    e.preventDefault()
    if (!email.trim() || !password.trim()) { setError('Please fill in both fields.'); return }
    setError(''); setLoading(true)
    try {
      if (tab === 'login') await loginEmail(email, password)
      else                 await signupEmail(email, password)
      navigate('/')
    } catch (err) {
      setError(friendlyError(err.code))
    } finally {
      setLoading(false)
    }
  }

  const handleGoogle = async () => {
    setError(''); setLoading(true)
    try {
      await loginGoogle()
      navigate('/')
    } catch (err) {
      setError(friendlyError(err.code))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-base-100 flex items-center justify-center p-4">
      <div className="card w-full max-w-sm bg-base-200 shadow-2xl border border-base-300">
        <div className="card-body gap-5">

          {/* Logo */}
          <div className="text-center">
            <div className="text-5xl mb-3">🌐</div>
            <h1 className="text-2xl font-bold tracking-tight">
              Disaster<span className="text-primary">Sense</span>
            </h1>
            <p className="text-sm text-base-content/50 mt-1">AI-powered disaster monitoring</p>
          </div>

          {/* Login / Signup tabs */}
          <div className="tabs tabs-boxed bg-base-300 w-full">
            <button
              className={`tab flex-1 ${tab === 'login' ? 'tab-active' : ''}`}
              onClick={() => { setTab('login'); setError('') }}
            >
              Login
            </button>
            <button
              className={`tab flex-1 ${tab === 'signup' ? 'tab-active' : ''}`}
              onClick={() => { setTab('signup'); setError('') }}
            >
              Sign up
            </button>
          </div>

          {/* Email / Password form */}
          <form onSubmit={handleEmail} className="flex flex-col gap-3">
            <div className="form-control gap-1">
              <label className="label py-0">
                <span className="label-text text-xs">Email</span>
              </label>
              <input
                type="email"
                className="input input-bordered bg-base-300 focus:input-primary"
                placeholder="you@email.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
                autoFocus
              />
            </div>

            <div className="form-control gap-1">
              <label className="label py-0">
                <span className="label-text text-xs">Password</span>
              </label>
              <input
                type="password"
                className="input input-bordered bg-base-300 focus:input-primary"
                placeholder="••••••••"
                value={password}
                onChange={e => setPassword(e.target.value)}
              />
            </div>

            {error && (
              <div className="alert alert-error text-sm py-2">{error}</div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="btn btn-primary w-full mt-1 gap-2"
            >
              {loading && <span className="loading loading-spinner loading-sm" />}
              {tab === 'login' ? 'Login' : 'Create account'}
            </button>
          </form>

          {/* Divider */}
          <div className="divider text-xs text-base-content/30 my-0">OR</div>

          {/* Google sign-in */}
          <button
            onClick={handleGoogle}
            disabled={loading}
            className="btn btn-outline w-full gap-3"
          >
            <svg width="18" height="18" viewBox="0 0 18 18">
              <path fill="#4285F4" d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844c-.209 1.125-.843 2.078-1.796 2.717v2.258h2.908c1.702-1.567 2.684-3.874 2.684-6.615z"/>
              <path fill="#34A853" d="M9 18c2.43 0 4.467-.806 5.956-2.184l-2.908-2.258c-.806.54-1.837.86-3.048.86-2.344 0-4.328-1.584-5.036-3.711H.957v2.332A8.997 8.997 0 0 0 9 18z"/>
              <path fill="#FBBC05" d="M3.964 10.707A5.41 5.41 0 0 1 3.682 9c0-.593.102-1.17.282-1.707V4.961H.957A8.996 8.996 0 0 0 0 9c0 1.452.348 2.827.957 4.039l3.007-2.332z"/>
              <path fill="#EA4335" d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0A8.997 8.997 0 0 0 .957 4.96L3.964 7.293C4.672 5.163 6.656 3.58 9 3.58z"/>
            </svg>
            Continue with Google
          </button>

          {/* Skip login */}
          <p className="text-center text-xs text-base-content/30">
            <Link to="/" className="text-primary hover:underline">
              Continue without login →
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
