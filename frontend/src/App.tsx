import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import AppShell from '@/components/AppShell'
import ErrorBoundary from '@/components/ErrorBoundary'
import { ProtectedRoute } from '@/components/ProtectedRoute'
import ToastViewport from '@/components/ToastViewport'
import { queryClient } from '@/lib/query-client'
import DashboardPage from '@/pages/DashboardPage'
import FeynmanPage from '@/pages/FeynmanPage'
import KnowledgeMapPage from '@/pages/KnowledgeMapPage'
import KnowledgeNodeDetailPage from '@/pages/KnowledgeNodeDetailPage'
import LoginPage from '@/pages/LoginPage'
import ProfilePage from '@/pages/ProfilePage'
import ResearchPage from '@/pages/ResearchPage'
import SettingsPage from '@/pages/SettingsPage'

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ErrorBoundary>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />

            <Route
              path="/app"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/app/dashboard" replace />} />
              <Route path="dashboard" element={<DashboardPage />} />
              <Route path="research" element={<ResearchPage />} />
              <Route path="feynman/:knowledgeNodeId?" element={<FeynmanPage />} />
              <Route path="knowledge" element={<KnowledgeMapPage />} />
              <Route path="knowledge/:nodeId" element={<KnowledgeNodeDetailPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="profile" element={<ProfilePage />} />
            </Route>

            <Route path="/" element={<Navigate to="/app/dashboard" replace />} />
            <Route path="*" element={<Navigate to="/app/dashboard" replace />} />
          </Routes>
          <ToastViewport />
        </BrowserRouter>
      </ErrorBoundary>
    </QueryClientProvider>
  )
}
