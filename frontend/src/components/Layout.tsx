import { Link, Outlet, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'

export default function Layout() {
  const location = useLocation()
  const { t, i18n } = useTranslation()

  const toggleLang = () => {
    const next = i18n.language === 'ko' ? 'en' : 'ko'
    i18n.changeLanguage(next)
    localStorage.setItem('lang', next)
  }

  const navLink = (to: string, label: string) => {
    const active =
      to === '/scenarios'
        ? location.pathname.startsWith('/scenarios') || location.pathname.startsWith('/results')
        : to === '/dashboard'
        ? location.pathname === '/dashboard' || location.pathname === '/'
        : location.pathname.startsWith(to)
    return (
      <Link
        to={to}
        className={active ? 'text-white border-b-2 border-blue-400 pb-0.5' : 'text-gray-400 hover:text-white'}
      >
        {label}
      </Link>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <header className="sticky top-0 z-20 bg-gray-900 text-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
          <Link to="/dashboard" className="text-lg font-bold tracking-tight hover:text-gray-200">
            Infra Simulator
          </Link>
          <nav className="flex items-center gap-6 text-sm">
            {navLink('/dashboard', t('nav.dashboard'))}
            {navLink('/scenarios', t('nav.scenarios'))}
            {navLink('/profiles', t('nav.profiles'))}
            {navLink('/benchmarks', t('nav.benchmarks'))}
            {navLink('/docs', t('nav.docs'))}
            <button
              onClick={toggleLang}
              className="ml-2 text-xs font-semibold text-gray-300 hover:text-white border border-gray-600 hover:border-gray-400 px-2.5 py-1 rounded-md transition-colors"
              title="Switch language"
            >
              {i18n.language === 'ko' ? 'KO' : 'EN'}
            </button>
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-8 pb-20">
        <Outlet />
      </main>
      <footer className="fixed bottom-0 left-0 right-0 z-10 bg-gray-900 text-gray-400 text-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-4">
            <span className="font-semibold text-gray-300">Infra Simulator</span>
            <span>v0.1.0</span>
            <span>Engine v0.1.0 (Rule + M/M/c)</span>
            <span className="text-gray-600">·</span>
            <span>MIT License</span>
            <span className="text-gray-600">·</span>
            <span>© 2026 infra-simulator contributors</span>
          </div>
          <div className="flex items-center gap-3">
            <a
              href="https://github.com/coli-bear/llm-simulator"
              target="_blank"
              rel="noopener noreferrer"
              className="text-gray-400 hover:text-gray-200 transition-colors flex items-center gap-1"
            >
              <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24">
                <path d="M12 0C5.374 0 0 5.373 0 12c0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23A11.509 11.509 0 0 1 12 5.803c1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576C20.566 21.797 24 17.3 24 12c0-6.627-5.373-12-12-12z" />
              </svg>
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  )
}
