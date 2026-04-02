import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'

type Section = 'overview' | 'guide' | 'menus' | 'release' | 'license'

export default function DocsPage() {
  const { t } = useTranslation()
  const [active, setActive] = useState<Section>('overview')

  const SECTIONS: { id: Section; label: string }[] = [
    { id: 'overview', label: t('docs.nav.overview') },
    { id: 'guide', label: t('docs.nav.guide') },
    { id: 'menus', label: t('docs.nav.menus') },
    { id: 'release', label: t('docs.nav.release') },
    { id: 'license', label: t('docs.nav.license') },
  ]

  return (
    <div className="max-w-5xl">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">{t('docs.title')}</h1>
        <p className="text-gray-500 mt-1 text-sm">{t('docs.subtitle')}</p>
      </div>

      <div className="flex gap-8">
        {/* Side nav */}
        <nav className="w-44 shrink-0">
          <ul className="space-y-1">
            {SECTIONS.map((s) => (
              <li key={s.id}>
                <button
                  onClick={() => setActive(s.id)}
                  className={`w-full text-left text-sm px-3 py-2 rounded-lg transition-colors ${
                    active === s.id
                      ? 'bg-blue-50 text-blue-700 font-semibold'
                      : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                  }`}
                >
                  {s.label}
                </button>
              </li>
            ))}
          </ul>
        </nav>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {active === 'overview' && <Overview />}
          {active === 'guide' && <Guide />}
          {active === 'menus' && <Menus />}
          {active === 'release' && <Release />}
          {active === 'license' && <License />}
        </div>
      </div>
    </div>
  )
}

function SectionBlock({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mb-8">
      <h2 className="text-lg font-bold text-gray-900 mb-4 pb-2 border-b border-gray-200">{title}</h2>
      {children}
    </div>
  )
}

function Overview() {
  const { t } = useTranslation()

  const features = [
    { key: 'cost', title: t('docs.overview.features.cost.title'), desc: t('docs.overview.features.cost.desc') },
    { key: 'risk', title: t('docs.overview.features.risk.title'), desc: t('docs.overview.features.risk.desc') },
    { key: 'speed', title: t('docs.overview.features.speed.title'), desc: t('docs.overview.features.speed.desc') },
    { key: 'feedback', title: t('docs.overview.features.feedback.title'), desc: t('docs.overview.features.feedback.desc') },
  ]

  const flow = t('docs.overview.flow', { returnObjects: true }) as string[]
  const scope = t('docs.overview.scope', { returnObjects: true }) as string[]

  return (
    <div>
      <SectionBlock title={t('docs.overview.title')}>
        <p className="text-sm text-gray-700 leading-relaxed mb-4">
          {t('docs.overview.desc1')}
        </p>
        <p className="text-sm text-gray-700 leading-relaxed mb-6">
          {t('docs.overview.desc2')}
        </p>

        <div className="grid grid-cols-2 gap-4 mb-6">
          {features.map((f) => (
            <div key={f.key} className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
              <p className="text-sm font-semibold text-gray-900 mb-1">{f.title}</p>
              <p className="text-sm text-gray-500">{f.desc}</p>
            </div>
          ))}
        </div>

        <SectionBlock title={t('docs.overview.flowTitle')}>
          <div className="flex items-center gap-2 flex-wrap text-sm">
            {flow.map((step, i) => (
              <span key={step} className="flex items-center gap-2">
                <span className="bg-blue-600 text-white px-3 py-1 rounded-full font-medium">{step}</span>
                {i < flow.length - 1 && <span className="text-gray-400">→</span>}
              </span>
            ))}
          </div>
        </SectionBlock>

        <SectionBlock title={t('docs.overview.scopeTitle')}>
          <ul className="text-sm text-gray-700 space-y-1.5 list-disc list-inside">
            {scope.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </SectionBlock>
      </SectionBlock>
    </div>
  )
}

function Guide() {
  const { t } = useTranslation()

  type StepItem = { name: string; desc: string }
  type Step = { title: string; path: string; desc: string; items: StepItem[] }
  const steps = t('docs.guide.steps', { returnObjects: true }) as Step[]

  return (
    <div>
      <SectionBlock title={t('docs.guide.title')}>
        <p className="text-sm text-gray-600 mb-6">{t('docs.guide.intro')}</p>
        <div className="space-y-6">
          {steps.map((s, index) => (
            <div key={index} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
              <div className="flex items-start gap-4">
                <span className="w-8 h-8 shrink-0 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
                  {index + 1}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-3 mb-1">
                    <h3 className="text-sm font-bold text-gray-900">{s.title}</h3>
                    <Link
                      to={s.path}
                      className="text-xs text-blue-600 hover:text-blue-800 border border-blue-100 hover:border-blue-300 px-2 py-0.5 rounded transition-colors"
                    >
                      {t('docs.guide.goto')}
                    </Link>
                  </div>
                  <p className="text-sm text-gray-600 mb-3">{s.desc}</p>
                  <ul className="space-y-1.5">
                    {s.items.map((item) => (
                      <li key={item.name} className="text-sm flex gap-2">
                        <span className="text-gray-900 font-medium shrink-0">{item.name}</span>
                        <span className="text-gray-500">— {item.desc}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      </SectionBlock>
    </div>
  )
}

function FieldSection({ title, fields }: {
  title: string
  fields: { field: string; desc: string; options?: { value: string; label: string }[] }[]
}) {
  return (
    <div className="border-t border-gray-100 pt-4">
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">{title}</p>
      <div className="space-y-3">
        {fields.map((f) => (
          <div key={f.field}>
            <div className="flex items-baseline gap-2 mb-1">
              <span className="text-xs font-mono font-bold text-gray-700 bg-gray-100 px-1.5 py-0.5 rounded">
                {f.field}
              </span>
              <span className="text-xs text-gray-500">{f.desc}</span>
            </div>
            {f.options && f.options.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pl-1">
                {f.options.map((opt) => (
                  <span key={opt.value} className="inline-flex items-center gap-1 text-xs">
                    <code className="bg-gray-50 border border-gray-200 text-gray-700 px-1.5 py-0.5 rounded font-mono">
                      {opt.value}
                    </code>
                    <span className="text-gray-400">{opt.label}</span>
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

function Menus() {
  const { t } = useTranslation()

  type InputField = { field: string; desc: string; options?: { value: string; label: string }[] }
  type OutputField = { field: string; desc: string; formula?: string }
  type MenuItem = { title: string; path: string; description: string; features: string[]; inputs?: InputField[]; outputs?: OutputField[] }
  const menus = t('docs.menus.items', { returnObjects: true }) as MenuItem[]

  const ACCENT_COLORS = [
    { bg: 'bg-blue-50', border: 'border-blue-200', badge: 'bg-blue-600', text: 'text-blue-700' },
    { bg: 'bg-violet-50', border: 'border-violet-200', badge: 'bg-violet-600', text: 'text-violet-700' },
    { bg: 'bg-emerald-50', border: 'border-emerald-200', badge: 'bg-emerald-600', text: 'text-emerald-700' },
    { bg: 'bg-amber-50', border: 'border-amber-200', badge: 'bg-amber-600', text: 'text-amber-700' },
    { bg: 'bg-rose-50', border: 'border-rose-200', badge: 'bg-rose-600', text: 'text-rose-700' },
  ]

  return (
    <div>
      <SectionBlock title={t('docs.menus.title')}>
        <p className="text-sm text-gray-600 mb-6">{t('docs.menus.intro')}</p>
        <div className="space-y-4">
          {menus.map((menu, i) => {
            const color = ACCENT_COLORS[i % ACCENT_COLORS.length]
            return (
              <div key={menu.path} className={`bg-white border ${color.border} rounded-xl p-5 shadow-sm`}>
                <div className="flex items-center gap-3 mb-2">
                  <span className={`text-xs font-bold text-white px-2.5 py-1 rounded-full ${color.badge}`}>
                    {menu.path}
                  </span>
                  <h3 className={`text-sm font-bold ${color.text}`}>{menu.title}</h3>
                  <Link
                    to={menu.path}
                    className={`ml-auto text-xs border px-2 py-0.5 rounded transition-colors ${color.text} ${color.border} hover:opacity-80`}
                  >
                    {t('docs.guide.goto')}
                  </Link>
                </div>
                <p className="text-sm text-gray-600 mb-3">{menu.description}</p>
                <ul className="space-y-1 mb-4">
                  {menu.features.map((f) => (
                    <li key={f} className="text-sm text-gray-500 flex items-start gap-1.5">
                      <span className="text-gray-300 mt-0.5">•</span>
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
                {menu.inputs && menu.inputs.length > 0 && (
                  <FieldSection title={t('docs.menus.inputsTitle')} fields={menu.inputs} />
                )}
                {menu.outputs && menu.outputs.length > 0 && (
                  <div className="border-t border-gray-100 pt-4 mt-4">
                    <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3">
                      {t('docs.menus.outputsTitle')}
                    </p>
                    <div className="space-y-3">
                      {menu.outputs.map((out) => (
                        <div key={out.field}>
                          <div className="flex items-baseline gap-2 mb-1">
                            <span className="text-xs font-mono font-bold text-gray-700 bg-emerald-50 border border-emerald-200 px-1.5 py-0.5 rounded">
                              {out.field}
                            </span>
                            <span className="text-xs text-gray-500">{out.desc}</span>
                          </div>
                          {out.formula && (
                            <pre className="text-xs font-mono bg-gray-50 border border-gray-200 text-gray-600 px-3 py-2 rounded-lg mt-1 overflow-x-auto leading-relaxed whitespace-pre-wrap">
                              {out.formula}
                            </pre>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </SectionBlock>
    </div>
  )
}

function Release() {
  const { t } = useTranslation()

  type ReleaseChange = { type: string; text: string }
  type ReleaseVersion = { version: string; date: string; tag: string; changes: ReleaseChange[] }
  const releases = t('docs.release.versions', { returnObjects: true }) as ReleaseVersion[]

  const typeColor: Record<string, string> = {
    feat: 'text-blue-700 bg-blue-50 border-blue-200',
    fix: 'text-green-700 bg-green-50 border-green-200',
    break: 'text-red-700 bg-red-50 border-red-200',
  }

  return (
    <div>
      <SectionBlock title={t('docs.release.title')}>
        <div className="space-y-6">
          {releases.map((r) => (
            <div key={r.version} className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
              <div className="flex items-center gap-3 mb-4">
                <span className="text-base font-bold text-gray-900 font-mono">v{r.version}</span>
                {r.tag === 'latest' && (
                  <span className="text-xs font-medium bg-blue-600 text-white px-2 py-0.5 rounded-full">
                    {t('docs.release.latest')}
                  </span>
                )}
                <span className="text-xs text-gray-400 ml-auto">{r.date}</span>
              </div>
              <ul className="space-y-2">
                {r.changes.map((c, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm">
                    <span className={`text-xs font-mono font-bold px-1.5 py-0.5 rounded border shrink-0 ${typeColor[c.type] ?? ''}`}>
                      {c.type}
                    </span>
                    <span className="text-gray-700">{c.text}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </SectionBlock>
    </div>
  )
}

function License() {
  const { t } = useTranslation()

  return (
    <div>
      <SectionBlock title={t('docs.license.title')}>
        <div className="space-y-6">
          <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-gray-900 mb-2">{t('docs.license.projectTitle')}</h3>
            <p className="text-sm text-gray-500 mb-3">{t('docs.license.projectDesc')}</p>
            <div className="bg-gray-50 rounded-lg p-4 font-mono text-xs text-gray-600 leading-relaxed">
              MIT License<br /><br />
              Copyright (c) 2026 infra-simulator contributors<br /><br />
              Permission is hereby granted, free of charge, to any person obtaining a copy
              of this software and associated documentation files (the "Software"), to deal
              in the Software without restriction, including without limitation the rights
              to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
              copies of the Software, and to permit persons to whom the Software is
              furnished to do so, subject to the following conditions:<br /><br />
              The above copyright notice and this permission notice shall be included in all
              copies or substantial portions of the Software.<br /><br />
              THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
              IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
              FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
            </div>
          </div>

          <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-gray-900 mb-4">{t('docs.license.depsTitle')}</h3>
            <div className="space-y-3">
              {[
                { name: 'FastAPI', version: '≥0.110', license: 'MIT', desc: 'Python 비동기 웹 프레임워크' },
                { name: 'SQLAlchemy', version: '2.0', license: 'MIT', desc: 'Python ORM' },
                { name: 'Pydantic', version: 'v2', license: 'MIT', desc: '데이터 검증 및 직렬화' },
                { name: 'Alembic', version: '≥1.13', license: 'MIT', desc: 'DB 마이그레이션' },
                { name: 'PostgreSQL', version: '16', license: 'PostgreSQL License', desc: '관계형 데이터베이스' },
                { name: 'React', version: '18', license: 'MIT', desc: 'UI 라이브러리' },
                { name: 'Vite', version: '5', license: 'MIT', desc: '프론트엔드 빌드 도구' },
                { name: 'Tailwind CSS', version: '3', license: 'MIT', desc: 'Utility-first CSS 프레임워크' },
                { name: 'Recharts', version: '2', license: 'MIT', desc: 'React 차트 라이브러리' },
                { name: 'React Router', version: '6', license: 'MIT', desc: '클라이언트 사이드 라우팅' },
              ].map((dep) => (
                <div key={dep.name} className="flex items-center gap-3 text-sm">
                  <span className="font-medium text-gray-900 w-32 shrink-0">{dep.name}</span>
                  <span className="text-gray-400 font-mono text-xs w-16 shrink-0">{dep.version}</span>
                  <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded w-36 shrink-0">{dep.license}</span>
                  <span className="text-gray-500">{dep.desc}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </SectionBlock>
    </div>
  )
}
