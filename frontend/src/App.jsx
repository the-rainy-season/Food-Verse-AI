
import { useEffect, useState } from 'react'
import {
  LayoutDashboard, ScanLine, Salad, Leaf, ShieldCheck,
  ChefHat, CalendarDays, History, Settings, Bell,
  ArrowUpRight, Clock3, Flame, Activity,
  Menu, X, Sparkles, CircleCheck, CircleAlert,
  Thermometer, Package,
} from 'lucide-react'
import { motion } from 'framer-motion'
import { checkBackendConnection } from './services/api'
import './style.css'

import FoodRecognition from './components/FoodRecognition'
import NutritionAnalyzer from './components/NutritionAnalyzer'
import FoodFreshness from './components/FoodFreshness'
import HygieneMonitor from './components/HygieneMonitor'
import TemperatureMonitor from './components/TemperatureMonitor'
import FoodInventory from './components/FoodInventory'
import SmartKitchen from './components/SmartKitchen'
import MealPlanner from './components/MealPlanner'

const navigation = [
  { label: 'Dashboard', icon: LayoutDashboard },
  { label: 'Food Recognition', icon: ScanLine },
  { label: 'Nutrition Analyzer', icon: Salad },
  { label: 'Food Freshness', icon: Leaf },
  { label: 'Hygiene Monitor', icon: ShieldCheck },
  { label: 'Temperature Monitoring', icon: Thermometer },
  { label: 'Food Inventory', icon: Package },
  { label: 'Smart Kitchen', icon: ChefHat },
  { label: 'Meal Planner', icon: CalendarDays },
  { label: 'Analysis History', icon: History },
]

const activities = [
  {
    title: 'Nutrition analysis',
    detail: 'Ready for your next food scan',
    time: 'Get started',
    icon: Salad,
  },
  {
    title: 'Food freshness',
    detail: 'Check the freshness of your ingredients',
    time: 'Get started',
    icon: Leaf,
  },
  {
    title: 'Smart recipes',
    detail: 'Create recipes from ingredients you have',
    time: 'Get started',
    icon: ChefHat,
  },
]

function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [backend, setBackend] = useState({
    checking: true,
    connected: false,
  })
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => {
    let mounted = true

    async function check() {
      const connected = await checkBackendConnection()

      if (mounted) {
        setBackend({
          checking: false,
          connected,
        })
      }
    }

    check()

    const interval = setInterval(check, 30000)

    return () => {
      mounted = false
      clearInterval(interval)
    }
  }, [])

  function navigate(label) {
    setActivePage(label)
    setMobileOpen(false)
  }

  return (
    <div className="app-shell">
      {mobileOpen && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileOpen(false)}
          aria-label="Close menu"
        />
      )}

      <aside className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark">
            <Salad size={24} />
          </div>

          <div>
            <div className="brand-name">
              FoodVerse<span>AI</span>
            </div>
            <div className="brand-caption">
              INTELLIGENT FOOD COMPANION
            </div>
          </div>

          <button
            className="mobile-close"
            onClick={() => setMobileOpen(false)}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${
                activePage === label ? 'active' : ''
              }`}
              onClick={() => navigate(label)}
            >
              <Icon size={19} strokeWidth={1.8} />
              <span>{label}</span>

              {activePage === label && (
                <span className="active-indicator" />
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <button
            className={`nav-item ${
              activePage === 'Settings' ? 'active' : ''
            }`}
            onClick={() => navigate('Settings')}
          >
            <Settings size={19} />
            <span>Settings</span>
          </button>

          <div className="sidebar-tip">
            <div className="tip-icon">
              <Sparkles size={17} />
            </div>

            <strong>A healthier you starts here.</strong>

            <p>
              Make smarter food choices with AI-powered insights.
            </p>
          </div>

          <div className="profile">
            <div className="avatar">FV</div>

            <div className="profile-info">
              <strong>FoodVerse User</strong>
              <span>Personal workspace</span>
            </div>

            <Settings size={17} className="profile-settings" />
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={22} />
            </button>

            <div className="breadcrumb">
              Workspace <span>/</span> <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <div
              className={`connection-pill ${
                backend.connected
                  ? 'online'
                  : backend.checking
                    ? 'checking'
                    : 'offline'
              }`}
            >
              <span className="connection-dot" />

              {backend.checking
                ? 'Connecting...'
                : backend.connected
                  ? 'Backend connected'
                  : 'Backend offline'}
            </div>

            <button className="icon-button" aria-label="Notifications">
              <Bell size={19} />
            </button>

            <div className="top-avatar">FV</div>
          </div>
        </header>

        <div className="page-content">
          {activePage === 'Dashboard' ? (
            <Dashboard backend={backend} onNavigate={navigate} />
          ) : activePage === 'Food Recognition' ? (
            <FoodRecognition />
          ) : activePage === 'Nutrition Analyzer' ? (
            <NutritionAnalyzer />
          ) : activePage === 'Food Freshness' ? (
            <FoodFreshness />
          ) : activePage === 'Hygiene Monitor' ? (
            <HygieneMonitor />
          ) : activePage === 'Temperature Monitoring' ? (
            <TemperatureMonitor />
          ) : activePage === 'Food Inventory' ? (
            <FoodInventory />
          ) : activePage === 'Smart Kitchen' ? (
            <SmartKitchen />
          ) : activePage === 'Meal Planner' ? (
            <MealPlanner />
          ) : (
            <section className="coming-soon">
              <div className="coming-soon-icon">
                <Sparkles size={32} />
              </div>

              <h2>{activePage}</h2>

              <p>
                This feature is currently under development.
                It will be available in a future FoodVerse AI update.
              </p>

              <button
                className="tool-card"
                onClick={() => navigate('Dashboard')}
              >
                Return to Dashboard
              </button>
            </section>
          )}
        </div>
      </main>
    </div>
  )
}

function Dashboard({ backend, onNavigate }) {
  return (
    <>
      <section className="welcome-row">
        <div>
          <p className="eyebrow">
            YOUR PERSONAL FOOD INTELLIGENCE
          </p>

          <h1>
            Good food. <span>Better living.</span>
          </h1>

          <p className="welcome-description">
            Your kitchen, nutrition, and wellness — thoughtfully
            connected with AI.
          </p>
        </div>

        <div className="welcome-art">
          <div className="art-orbit orbit-one" />
          <div className="art-orbit orbit-two" />

          <div className="art-leaf">
            <Salad size={55} strokeWidth={1.2} />
          </div>

          <Sparkles className="art-sparkle sparkle-one" size={19} />
          <Sparkles className="art-sparkle sparkle-two" size={13} />
        </div>
      </section>

      <section className="stat-grid">
        <StatCard
          icon={Activity}
          label="Food analyses"
          value="—"
          note="Your activity will appear here"
        />

        <StatCard
          icon={Flame}
          label="Calories tracked"
          value="—"
          note="Nutrition data not connected yet"
        />

        <StatCard
          icon={Leaf}
          label="Freshness checks"
          value="—"
          note="Start your first freshness check"
        />

        <StatCard
          icon={ChefHat}
          label="Recipes created"
          value="—"
          note="Your AI recipes will appear here"
        />
      </section>

      <section className="section-heading">
        <div>
          <p className="eyebrow">GET STARTED</p>
          <h2>Your food toolkit</h2>
        </div>

        <span className="section-note">
          Choose a tool to explore
        </span>
      </section>

      <section className="tool-grid">
        <ToolCard
          icon={ScanLine}
          number="01"
          title="Food Recognition"
          description="Identify ingredients and foods from a photo."
          tag="VISION AI"
          onClick={() => onNavigate('Food Recognition')}
        />

        <ToolCard
          icon={Salad}
          number="02"
          title="Nutrition Analyzer"
          description="Understand calories and nutritional values."
          tag="NUTRITION"
          onClick={() => onNavigate('Nutrition Analyzer')}
        />

        <ToolCard
          icon={Leaf}
          number="03"
          title="Food Freshness"
          description="Assess freshness and get storage guidance."
          tag="FRESHNESS AI"
          onClick={() => onNavigate('Food Freshness')}
        />

        <ToolCard
          icon={ShieldCheck}
          number="04"
          title="Hygiene Monitor"
          description="Explore AI-assisted kitchen hygiene checks."
          tag="FOOD SAFETY"
          onClick={() => onNavigate('Hygiene Monitor')}
        />

        <ToolCard
          icon={Thermometer}
          number="05"
          title="Temperature Monitoring"
          description="Record and monitor food storage temperatures."
          tag="FOOD SAFETY"
          onClick={() => onNavigate('Temperature Monitoring')}
        />

        <ToolCard
          icon={Package}
          number="06"
          title="Food Inventory"
          description="Track food stock, quantities, and expiry dates."
          tag="INVENTORY"
          onClick={() => onNavigate('Food Inventory')}
        />

        <ToolCard
          icon={ChefHat}
          number="07"
          title="Smart Kitchen"
          description="Turn available ingredients into recipe ideas."
          tag="RECIPE AI"
          onClick={() => onNavigate('Smart Kitchen')}
        />

        <ToolCard
          icon={CalendarDays}
          number="08"
          title="Meal Planner"
          description="Build a meal plan around your preferences."
          tag="PERSONALIZED"
          onClick={() => onNavigate('Meal Planner')}
        />
      </section>

      <section className="bottom-grid">
        <div className="panel backend-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">SYSTEM STATUS</p>
              <h3>AI backend connection</h3>
            </div>

            {backend.connected ? (
              <CircleCheck className="status-success" size={22} />
            ) : (
              <CircleAlert className="status-warning" size={22} />
            )}
          </div>

          <div className="backend-status">
            <span
              className={`status-light ${
                backend.connected ? 'is-online' : ''
              }`}
            />

            <div>
              <strong>
                {backend.checking
                  ? 'Checking connection...'
                  : backend.connected
                    ? 'FastAPI is reachable'
                    : 'Cannot reach FastAPI'}
              </strong>

              <p>
                {backend.connected
                  ? 'The frontend can reach your backend OpenAPI endpoint.'
                  : 'Start your backend at http://127.0.0.1:8000.'}
              </p>
            </div>
          </div>

          <div className="endpoint-line">
            <span>API</span>
            <code>http://127.0.0.1:8000</code>
          </div>
        </div>

        <div className="panel activity-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">YOUR WORKSPACE</p>
              <h3>Quick actions</h3>
            </div>

            <Clock3 size={20} className="subtle-icon" />
          </div>

          {activities.map(({ title, detail, icon: Icon }) => (
            <div className="activity-row" key={title}>
              <div className="activity-icon">
                <Icon size={18} />
              </div>

              <div className="activity-copy">
                <strong>{title}</strong>
                <p>{detail}</p>
              </div>

              <ArrowUpRight size={17} className="subtle-icon" />
            </div>
          ))}
        </div>
      </section>

      <footer className="footer">
        <span>© 2026 FoodVerse AI</span>
        <span>Smarter choices, one meal at a time.</span>
      </footer>
    </>
  )
}

function StatCard({ icon: Icon, label, value, note }) {
  return (
    <motion.div
      className="stat-card"
      whileHover={{ y: -3 }}
      transition={{ duration: 0.2 }}
    >
      <div className="stat-top">
        <div className="stat-icon">
          <Icon size={19} />
        </div>

        <span className="stat-dash">—</span>
      </div>

      <p>{label}</p>
      <h2>{value}</h2>
      <span className="stat-note">{note}</span>
    </motion.div>
  )
}

function ToolCard({
  icon: Icon,
  number,
  title,
  description,
  tag,
  onClick,
}) {
  return (
    <motion.button
      className="tool-card"
      onClick={onClick}
      whileHover={{ y: -4 }}
      transition={{ duration: 0.2 }}
    >
      <div className="tool-card-top">
        <div className="tool-icon">
          <Icon size={22} />
        </div>

        <span className="tool-number">{number}</span>
      </div>

      <span className="tool-tag">{tag}</span>
      <h3>{title}</h3>
      <p>{description}</p>

      <div className="tool-link">
        Open workspace <ArrowUpRight size={16} />
      </div>
    </motion.button>
  )
}

export default App
