import React, { useState } from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Bot, TrendingUp, BookOpen,
  Zap, GitCompare, HelpCircle, Heart, Menu, X
} from 'lucide-react'
import Dashboard from './pages/Dashboard'
import AIAgent from './pages/AIAgent'
import HealthTrends from './pages/HealthTrends'
import RAGEvidence from './pages/RAGEvidence'
import AutomationCenter from './pages/AutomationCenter'
import WhatChanged from './pages/WhatChanged'
import WhyChanged from './pages/WhyChanged'
import './App.css'

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, exact: true },
  { to: '/ai-agent', label: 'AI Agent', icon: Bot },
  { to: '/trends', label: 'Health Trends', icon: TrendingUp },
  { to: '/evidence', label: 'RAG Evidence', icon: BookOpen },
  { to: '/automation', label: 'Automation', icon: Zap },
  { to: '/what-changed', label: 'What Changed', icon: GitCompare },
  { to: '/why-changed', label: 'Why Changed', icon: HelpCircle },
]

export default function App() {
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <BrowserRouter>
      <div className="app-layout">
        {/* Sidebar */}
        <aside className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
          <div className="sidebar-logo">
            <Heart size={22} className="logo-icon" />
            <div>
              <div className="logo-title">HealthGuard AI</div>
              <div className="logo-sub">From Data to Action</div>
            </div>
          </div>

          <nav className="sidebar-nav">
            {navItems.map(({ to, label, icon: Icon, exact }) => (
              <NavLink
                key={to}
                to={to}
                end={exact}
                className={({ isActive }) => `nav-item ${isActive ? 'nav-active' : ''}`}
                onClick={() => setMobileOpen(false)}
              >
                <Icon size={18} />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="sidebar-footer">
            <div className="sidebar-version">v1.0.0 · Hackathon Demo</div>
          </div>
        </aside>

        {/* Mobile overlay */}
        {mobileOpen && (
          <div className="mobile-overlay" onClick={() => setMobileOpen(false)} />
        )}

        {/* Main content */}
        <main className="main-content">
          <header className="topbar">
            <button className="mobile-menu-btn" onClick={() => setMobileOpen(!mobileOpen)}>
              {mobileOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <div className="topbar-title">HealthGuard AI</div>
            <div className="topbar-badge">LIVE</div>
          </header>

          <div className="page-wrapper">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/ai-agent" element={<AIAgent />} />
              <Route path="/trends" element={<HealthTrends />} />
              <Route path="/evidence" element={<RAGEvidence />} />
              <Route path="/automation" element={<AutomationCenter />} />
              <Route path="/what-changed" element={<WhatChanged />} />
              <Route path="/why-changed" element={<WhyChanged />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  )
}
