import { useState } from 'react';
import { useProfile, useSettings, useAppState } from '../hooks/useAppState';
import { generateStudySchedule } from '../utils/scheduleGenerator';
import { Card } from './ui/Card';
import { Save, RotateCcw, Download, Upload, FileText, Trash2, AlertTriangle } from 'lucide-react';
import { format } from 'date-fns';
import { DEFAULT_PROFILE, DEFAULT_SETTINGS } from '../data/initialData';

export function Settings() {
  const { profile, updateProfile } = useProfile();
  const { settings, updateSettings } = useSettings();
  const { state, dispatch } = useAppState();
  const [showResetConfirm, setShowResetConfirm] = useState(false);
  const [exportFormat, setExportFormat] = useState<'markdown' | 'csv'>('markdown');

  const handleProfileChange = (field: keyof typeof profile, value: any) => {
    updateProfile({ [field]: value });
  };

  const handleSettingsChange = (field: keyof typeof settings, value: any) => {
    updateSettings({ [field]: value });
  };

  const handleExportPlan = () => {
    if (!state.schedule) return;
    
    if (exportFormat === 'markdown') {
      const markdown = generateMarkdownExport(state.schedule, profile);
      downloadFile(markdown, `sat-study-plan-${format(new Date(), 'yyyy-MM-dd')}.md`, 'text/markdown');
    } else {
      const csv = generateCSVExport(state.schedule);
      downloadFile(csv, `sat-study-plan-${format(new Date(), 'yyyy-MM-dd')}.csv`, 'text/csv');
    }
  };

  const handleResetAll = () => {
    dispatch({ type: 'RESET_ALL' });
    setShowResetConfirm(false);
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white">Settings</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">Customize your study planner preferences</p>
      </div>

      <Card className="p-5">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <FileText className="w-5 h-5" />
          Profile & Study Plan
        </h2>
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-6">Changes to your profile will regenerate your study schedule automatically.</p>
        
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Baseline Reading & Writing (200-800)</label>
              <input
                type="number"
                min="200"
                max="800"
                value={profile.baselineScore.readingWriting}
                onChange={e => handleProfileChange('baselineScore', { ...profile.baselineScore, readingWriting: parseInt(e.target.value) || 200 })}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Baseline Math (200-800)</label>
              <input
                type="number"
                min="200"
                max="800"
                value={profile.baselineScore.math}
                onChange={e => handleProfileChange('baselineScore', { ...profile.baselineScore, math: parseInt(e.target.value) || 200 })}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Target Reading & Writing (200-800)</label>
              <input
                type="number"
                min="200"
                max="800"
                value={profile.targetScore.readingWriting}
                onChange={e => handleProfileChange('targetScore', { ...profile.targetScore, readingWriting: parseInt(e.target.value) || 800 })}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Target Math (200-800)</label>
              <input
                type="number"
                min="200"
                max="800"
                value={profile.targetScore.math}
                onChange={e => handleProfileChange('targetScore', { ...profile.targetScore, math: parseInt(e.target.value) || 800 })}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>
          
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Weekly Study Hours</label>
              <input
                type="number"
                min="1"
                max="40"
                step="0.5"
                value={profile.weeklyHours}
                onChange={e => handleProfileChange('weeklyHours', parseFloat(e.target.value) || 1)}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Exam Date</label>
              <input
                type="date"
                value={profile.examDate}
                onChange={e => handleProfileChange('examDate', e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>

          <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={profile.diagnosticCompleted}
                onChange={e => handleProfileChange('diagnosticCompleted', e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700 dark:text-gray-300">Diagnostic test completed</span>
            </label>
          </div>
        </div>
      </Card>

      <Card className="p-5">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Download className="w-5 h-5" />
          Export Study Plan
        </h2>
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">Download your complete study schedule for offline access or printing.</p>
        
        <div className="flex items-center gap-4 mb-4">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="radio"
              name="exportFormat"
              value="markdown"
              checked={exportFormat === 'markdown'}
              onChange={e => setExportFormat('markdown')}
              className="text-blue-600 focus:ring-blue-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">Markdown (.md)</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="radio"
              name="exportFormat"
              value="csv"
              checked={exportFormat === 'csv'}
              onChange={e => setExportFormat('csv')}
              className="text-blue-600 focus:ring-blue-500"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">CSV (.csv)</span>
          </label>
        </div>
        
        <button
          onClick={handleExportPlan}
          disabled={!state.schedule}
          className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          <Download className="w-4 h-4" />
          Export Plan
        </button>
      </Card>

      <Card className="p-5">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <RotateCcw className="w-5 h-5" />
          Appearance & Notifications
        </h2>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Theme</label>
            <div className="flex gap-2">
              {['light', 'dark', 'system'].map(theme => (
                <button
                  key={theme}
                  onClick={() => handleSettingsChange('theme', theme as any)}
                  className={`flex-1 py-2 px-4 rounded-lg border-2 text-sm font-medium transition-all ${
                    settings.theme === theme
                      ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400'
                      : 'border-gray-200 dark:border-gray-700 text-gray-700 dark:text-gray-300 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                >
                  {theme.charAt(0).toUpperCase() + theme.slice(1)}
                </button>
              ))}
            </div>
          </div>
          
          <div>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={settings.notificationsEnabled}
                onChange={e => handleSettingsChange('notificationsEnabled', e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700 dark:text-gray-300">Enable daily study reminders</span>
            </label>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Daily Reminder Time</label>
            <input
              type="time"
              value={settings.dailyReminderTime}
              onChange={e => handleSettingsChange('dailyReminderTime', e.target.value)}
              className="w-full max-w-xs px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
        </div>
      </Card>

      <Card className="p-5 border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-900/10">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <AlertTriangle className="w-5 h-5 text-red-500" />
          Danger Zone
        </h2>
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">These actions are irreversible. Please proceed with caution.</p>
        
        <button
          onClick={() => setShowResetConfirm(true)}
          className="px-4 py-2 text-sm font-medium text-red-600 dark:text-red-400 bg-white dark:bg-gray-800 border border-red-200 dark:border-red-800 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20 flex items-center gap-2"
        >
          <Trash2 className="w-4 h-4" />
          Reset All Data
        </button>
      </Card>

      {showResetConfirm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <Card className="w-full max-w-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Reset All Data?</h3>
            <p className="text-gray-500 dark:text-gray-400 mb-6">
              This will permanently delete your profile, study schedule, practice tests, error logs, and settings.
              This action cannot be undone.
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => setShowResetConfirm(false)}
                className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
              >
                Cancel
              </button>
              <button
                onClick={handleResetAll}
                className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700"
              >
                Yes, Reset Everything
              </button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}

function generateMarkdownExport(schedule: any, profile: any): string {
  const lines = [
    '# SAT Study Plan',
    '',
    `**Generated:** ${format(new Date(), 'MMMM d, yyyy')}`,
    `**Exam Date:** ${format(new Date(profile.examDate), 'MMMM d, yyyy')}`,
    `**Baseline Score:** ${profile.baselineScore.readingWriting} RW + ${profile.baselineScore.math} M = ${profile.baselineScore.readingWriting + profile.baselineScore.math} Total`,
    `**Target Score:** ${profile.targetScore.readingWriting} RW + ${profile.targetScore.math} M = ${profile.targetScore.readingWriting + profile.targetScore.math} Total`,
    `**Weekly Hours:** ${profile.weeklyHours}`,
    '',
    '## Phases',
    '',
  ];

  schedule.phases.forEach((phase: any) => {
    lines.push(`### ${phase.name} (Weeks ${phase.startWeek + 1}-${phase.endWeek + 1})`);
    lines.push('');
    lines.push(phase.description);
    lines.push('');
    lines.push('**Focus Areas:**');
    phase.focusAreas.forEach((area: string) => lines.push(`- ${area}`));
    lines.push('');
  });

  lines.push('## Weekly Schedule');
  lines.push('');

  for (let week = 0; week < schedule.totalWeeks; week++) {
    const weekTasks = schedule.tasks.filter((t: any) => t.week === week);
    if (weekTasks.length === 0) continue;
    
    const phase = schedule.phases.find((p: any) => week >= p.startWeek && week <= p.endWeek);
    lines.push(`### Week ${week + 1} ${phase ? `- ${phase.name}` : ''}`);
    lines.push('');
    
    const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    for (let day = 0; day < 7; day++) {
      const dayTasks = weekTasks.filter((t: any) => t.day === day);
      if (dayTasks.length === 0) continue;
      
      lines.push(`#### ${days[day]}`);
      lines.push('');
      dayTasks.forEach((task: any) => {
        lines.push(`- [ ] **${task.title}** (${task.estimatedHours}h)`);
        lines.push(`  - ${task.description}`);
        if (task.subcategory) {
          lines.push(`  - Focus: ${task.subcategory}`);
        }
      });
      lines.push('');
    }
  }

  return lines.join('\n');
}

function generateCSVExport(schedule: any): string {
  const rows = [
    ['Week', 'Day', 'Phase', 'Title', 'Category', 'Subcategory', 'Description', 'Estimated Hours', 'Completed'],
  ];
  
  for (let week = 0; week < schedule.totalWeeks; week++) {
    const weekTasks = schedule.tasks.filter((t: any) => t.week === week);
    const phase = schedule.phases.find((p: any) => week >= p.startWeek && week <= p.endWeek);
    const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    
    for (let day = 0; day < 7; day++) {
      const dayTasks = weekTasks.filter((t: any) => t.day === day);
      dayTasks.forEach((task: any) => {
        rows.push([
          week + 1,
          days[day],
          phase?.name || '',
          task.title,
          task.category,
          task.subcategory,
          task.description,
          task.estimatedHours,
          task.completed ? 'Yes' : 'No',
        ]);
      });
    }
  }
  
  return rows.map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(',')).join('\n');
}

function downloadFile(content: string, filename: string, type: string) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}