import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../AuthContext'

const TABS = [
  { path: '/',          label: 'Live Feed', icon: '📡' },
  { path: '/detect',    label: 'Detect',    icon: '🔍' },
  { path: '/history',   label: 'History',   icon: '📋' },
  { path: '/fakenews',  label: 'Fake News', icon: '🛡'  },
]

export default function Navbar() {
  const { pathname } = useLocation()
  const { user, tokens, displayName, logout } = useAuth()

  return (
    <div className="navbar bg-base-200 border-b border-base-300 px-4 min-h-[54px] sticky top-0 z-50">

      {/* Logo — clicks to Live Feed (/) */}
      <div className="navbar-start">
        <Link to="/" className="flex items-center gap-2 no-underline hover:opacity-80 transition-opacity">
          <span className="text-xl">🌐</span>
          <span className="text-lg font-bold tracking-tight text-base-content">
            Disaster<span className="text-primary">Sense</span>
          </span>
        </Link>
      </div>

      {/* Nav tabs */}
      <div className="navbar-center hidden md:flex">
        <ul className="menu menu-horizontal px-1 gap-1">
          {TABS.map(({ path, label, icon }) => (
            <li key={path}>
              <Link
                to={path}
                className={`text-sm font-medium rounded-lg px-3 py-1.5 ${
                  pathname === path
                    ? 'bg-base-300 text-base-content'
                    : 'text-base-content/50 hover:bg-base-300/50'
                }`}
              >
                <span className="text-base">{icon}</span> {label}
              </Link>
            </li>
          ))}
        </ul>
      </div>

      {/* Right side */}
      <div className="navbar-end gap-3">
        {user ? (
          <>
            <div className="badge badge-warning gap-1 font-mono text-xs">
              🪙 {tokens}
            </div>
            <span className="text-sm text-base-content/60">{displayName}</span>
            <button onClick={logout} className="btn btn-ghost btn-xs">
              Logout
            </button>
          </>
        ) : (
          <Link to="/login" className="btn btn-primary btn-sm">Login</Link>
        )}
      </div>
    </div>
  )
}
