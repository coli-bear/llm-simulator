import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Layout from '@/components/Layout'
import DashboardPage from '@/pages/DashboardPage'
import ScenarioListPage from '@/pages/ScenarioListPage'
import ScenarioCreatePage from '@/pages/ScenarioCreatePage'
import ScenarioDetailPage from '@/pages/ScenarioDetailPage'
import ScenarioEditPage from '@/pages/ScenarioEditPage'
import SimulationResultPage from '@/pages/SimulationResultPage'
import ProfilesPage from '@/pages/ProfilesPage'
import BenchmarksPage from '@/pages/BenchmarksPage'
import CompareResultsPage from '@/pages/CompareResultsPage'
import DocsPage from '@/pages/DocsPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="scenarios" element={<ScenarioListPage />} />
          <Route path="scenarios/new" element={<ScenarioCreatePage />} />
          <Route path="scenarios/:id" element={<ScenarioDetailPage />} />
          <Route path="scenarios/:id/edit" element={<ScenarioEditPage />} />
          <Route path="results/:resultId" element={<SimulationResultPage />} />
          <Route path="profiles" element={<ProfilesPage />} />
          <Route path="benchmarks" element={<BenchmarksPage />} />
          <Route path="compare" element={<CompareResultsPage />} />
          <Route path="docs" element={<DocsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
