import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import PublicNav from './components/PublicNav'
import { AdminRoute, GuestRoute, ProtectedRoute } from './components/ProtectedRoute'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import PlaceholderPage from './pages/PlaceholderPage'
import RegisterPage from './pages/RegisterPage'
import QuizBrowsingPage from './pages/QuizBrowsingPage'
import QuizInstructionsPage from './pages/QuizInstructionsPage'
import QuizAttemptPage from './pages/QuizAttemptPage'
import QuizResultPage from './pages/QuizResultPage'
import AttemptHistoryPage from './pages/AttemptHistoryPage'
import AdminDashboardPage from './pages/AdminDashboardPage'
import ManageCategoriesPage from './pages/ManageCategoriesPage'
import ManageQuizzesPage from './pages/ManageQuizzesPage'
import QuestionManagementPage from './pages/QuestionManagementPage'

function AppLayout() {
  return (
    <div className="app-shell">
      <PublicNav />
      <main className="page-container"><Outlet /></main>
      <footer className="site-footer"><span>QuizMaster</span> · Learn something new today.</footer>
    </div>
  )
}

function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="login" element={<GuestRoute><LoginPage /></GuestRoute>} />
        <Route path="register" element={<GuestRoute><RegisterPage /></GuestRoute>} />
        <Route path="dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
        <Route path="quizzes" element={<QuizBrowsingPage />} />
        <Route path="quiz/:quizId/attempt" element={<ProtectedRoute><QuizInstructionsPage /></ProtectedRoute>} />
        <Route path="quiz/:quizId/questions" element={<ProtectedRoute><QuizAttemptPage /></ProtectedRoute>} />
        <Route path="quiz/:quizId/result" element={<ProtectedRoute><QuizResultPage /></ProtectedRoute>} />
        <Route path="history" element={<ProtectedRoute><AttemptHistoryPage /></ProtectedRoute>} />
        <Route path="admin" element={<AdminRoute><AdminDashboardPage /></AdminRoute>} />
        <Route path="admin/quizzes" element={<AdminRoute><ManageQuizzesPage /></AdminRoute>} />
        <Route path="admin/quizzes/:quizId/questions" element={<AdminRoute><QuestionManagementPage /></AdminRoute>} />
        <Route path="admin/questions" element={<AdminRoute><PlaceholderPage layout="dashboard" title="Question management" eyebrow="Administration" description="Select a quiz from Manage Quizzes to manage its questions." /></AdminRoute>} />
        <Route path="admin/categories" element={<AdminRoute><ManageCategoriesPage /></AdminRoute>} />
        <Route path="*" element={<PlaceholderPage title="Page not found" eyebrow="404" description="The page you requested does not exist." action="Back to dashboard" actionTo="/dashboard" />} />
      </Route>
    </Routes>
  )
}

export default App
