import { Routes, Route } from 'react-router-dom'
import { useState } from 'react'
import { AuthProvider }  from './AuthContext'
import Navbar            from './components/Navbar'
import LoginPage         from './pages/LoginPage'
import LiveFeedPage      from './pages/LiveFeedPage'
import DetectPage        from './pages/DetectPage'
import HistoryPage       from './pages/HistoryPage'
import FakeNewsPage      from './pages/FakeNewsPage'

export default function App() {
  // History only populated by manual Detect page — NOT by live feed
  const [history, setHistory] = useState([])
  const addHistory = (item) => setHistory(h => {
    if (h.some(x => x.text === item.text)) return h
    return [item, ...h]
  })

  return (
    <AuthProvider>
      <Navbar />
      <Routes>
        <Route path="/login"    element={<LoginPage />} />
        {/* LiveFeedPage gets NO onAddHistory — live tweets never add tokens or history */}
        <Route path="/"         element={<LiveFeedPage />} />
        <Route path="/detect"   element={<DetectPage history={history} onAddHistory={addHistory} />} />
        <Route path="/history"  element={<HistoryPage history={history} />} />
        <Route path="/fakenews" element={<FakeNewsPage />} />
      </Routes>
    </AuthProvider>
  )
}
