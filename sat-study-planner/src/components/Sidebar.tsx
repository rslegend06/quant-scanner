import { useActiveTab } from '../hooks/useAppState';
import { LayoutDashboard, Calendar, BookOpen, BarChart3, ListChecks, Settings, Target, FlaskConical } from 'lucide-react';

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'schedule', label: 'Study Schedule', icon: Calendar },
  { id: 'practice', label: 'Practice Tests', icon: FlaskConical },
  { id: 'progress', label: 'Progress Tracker', icon: BarChart3 },
  { id: 'errors', label: 'Error Log', icon: ListChecks },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export function Sidebar() {
  const { activeTab, setActiveTab } = useActiveTab();

  return (
    <aside className="w-64 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 hidden lg:block h-screen sticky top-16">
      <nav className="p-4 space-y-1" aria-label="Main navigation">
        {NAV_ITEMS.map(item => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 shadow-sm'
                  : 'text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 hover:text-gray-900 dark:hover:text-white'
              }`}
            >
              <Icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-gray-200 dark:border-gray-700">
        <div className="bg-gradient-to-r from-blue-600 to-indigo-600 rounded-lg p-4 text-white">
          <div className="flex items-center gap-2 mb-2">
            <Target className="w-5 h-5" />
            <span className="font-semibold">Exam Countdown</span>
          </div>
          <div className="text-2xl font-bold tabular-nums" id="countdown-timer">Loading...</div>
          <div className="text-xs opacity-80 mt-1">March 6, 2027</div>
        </div>
      </div>
    </aside>
  );
}