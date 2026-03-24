import { createContext, useContext, useState, useEffect } from 'react'
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  signOut,
} from 'firebase/auth'
import { auth, googleProvider } from './firebase'

const AuthCtx = createContext(null)

export function AuthProvider({ children }) {
  const [user,    setUser]    = useState(null)
  const [tokens,  setTokens]  = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const unsub = onAuthStateChanged(auth, (firebaseUser) => {
      setUser(firebaseUser)
      setLoading(false)
    })
    return unsub
  }, [])

  const loginEmail  = (email, password) =>
    signInWithEmailAndPassword(auth, email, password)

  const signupEmail = (email, password) =>
    createUserWithEmailAndPassword(auth, email, password)

  const loginGoogle = () =>
    signInWithPopup(auth, googleProvider)

  const logout = () => {
    signOut(auth)
    setTokens(0)
  }

  const addTokens = (n = 10) => setTokens(t => t + n)

  const displayName = user?.displayName || user?.email?.split('@')[0] || 'User'

  return (
    <AuthCtx.Provider value={{
      user, loading, tokens, displayName,
      loginEmail, signupEmail, loginGoogle, logout, addTokens,
    }}>
      {!loading && children}
    </AuthCtx.Provider>
  )
}

export const useAuth = () => useContext(AuthCtx)
