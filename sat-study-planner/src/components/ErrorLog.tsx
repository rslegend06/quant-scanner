import { useState } from 'react';
import { useErrorLogs, usePracticeTests } from '../hooks/useAppState';
import { Card } from './ui/Card';
import { Plus, Trash2, Edit, Filter, ChevronDown, ChevronUp, Brain, Zap, Clock, AlertCircle, CheckCircle, Download } from 'lucide-react';
import { ErrorLogEntry, MISTAKE_TYPES, DIFFICULTIES, SAT_CATEGORIES } from '../types';
import { format, addDays, parseISO } from 'date-fns';
import { v4 as uuidv4 } from 'uuid';

export function ErrorLog() {
  const { logs, addLog, updateLog, deleteLog } = useErrorLogs();
  const { tests } = usePracticeTests();
  
  const [showForm, setShowForm] = useState(false);
  const [editingLog, setEditingLog] = useState<ErrorLogEntry | null>(null);
  const [filters, setFilters] = useState({
    section: 'all' as 'all' | 'reading-writing' | 'math',
    mistakeType: 'all' as string,
    category: 'all' as string,
    mastered: 'all' as 'all' | 'true' | 'false',
    needsReview: false,
  });
  const [sortConfig, setSortConfig] = useState<{ key: keyof ErrorLogEntry; direction: 'asc' | 'desc' }>({ key: 'date', direction: 'desc' });

  const [formData, setFormData] = useState({
    date: format(new Date(), 'yyyy-MM-dd'),
    testId: '',
    section: 'reading-writing' as 'reading-writing' | 'math',
    category: '',
    subcategory: '',
    questionType: '',
    mistakeType: 'content-gap' as ErrorLogEntry['mistakeType'],
    difficulty: 'medium' as ErrorLogEntry['difficulty'],
    questionText: '',
    correctAnswer: '',
    userAnswer: '',
    explanation: '',
    reviewScheduled: true,
  });

  const categories = {
    'reading-writing': Object.keys(SAT_CATEGORIES.rw),
    math: Object.keys(SAT_CATEGORIES.math),
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const nextReviewDate = formData.reviewScheduled 
      ? format(addDays(new Date(formData.date), getReviewInterval(0)), 'yyyy-MM-dd')
      : undefined;
    
    const logData: Omit<ErrorLogEntry, 'id'> = {
      ...formData,
      nextReviewDate,
      reviewCount: 0,
      mastered: false,
    };

    if (editingLog) {
      updateLog({ ...editingLog, ...logData });
    } else {
      addLog(logData);
    }
    resetForm();
  };

  const handleEdit = (log: ErrorLogEntry) => {
    setEditingLog(log);
    setFormData({
      date: log.date,
      testId: log.testId || '',
      section: log.section,
      category: log.category,
      subcategory: log.subcategory,
      questionType: log.questionType,
      mistakeType: log.mistakeType,
      difficulty: log.difficulty,
      questionText: log.questionText,
      correctAnswer: log.correctAnswer,
      userAnswer: log.userAnswer,
      explanation: log.explanation,
      reviewScheduled: log.reviewScheduled,
    });
    setShowForm(true);
  };

  const handleDelete = (id: string) => {
    if (confirm('Delete this error log entry?')) {
      deleteLog(id);
    }
  };

  const handleMarkMastered = (log: ErrorLogEntry) => {
    updateLog({ ...log, mastered: !log.mastered, reviewScheduled: false });
  };

  const handleScheduleReview = (log: ErrorLogEntry) => {
    const nextReview = format(addDays(new Date(), getReviewInterval(log.reviewCount)), 'yyyy-MM-dd');
    updateLog({ 
      ...log, 
      reviewScheduled: true, 
      nextReviewDate: nextReview,
      reviewCount: log.reviewCount + 1,
    });
  };

  const resetForm = () => {
    setShowForm(false);
    setEditingLog(null);
    setFormData({
      date: format(new Date(), 'yyyy-MM-dd'),
      testId: '',
      section: 'reading-writing',
      category: '',
      subcategory: '',
      questionType: '',
      mistakeType: 'content-gap',
      difficulty: 'medium',
      questionText: '',
      correctAnswer: '',
      userAnswer: '',
      explanation: '',
      reviewScheduled: true,
    });
  };

  const handleExport = () => {
    const csv = [
      ['Date', 'Test', 'Section', 'Category', 'Subcategory', 'Question Type', 'Mistake Type', 'Difficulty', 'Question', 'Correct Answer', 'Your Answer', 'Explanation', 'Mastered', 'Review Count', 'Next Review'],
      ...logs.map(l => [
        l.date,
        l.testId ? `Test #${tests.find(t => t.id === l.testId)?.testNumber || 'N/A'}` : 'N/A',
        l.section,
        l.category,
        l.subcategory,
        l.questionType,
        l.mistakeType,
        l.difficulty,
        l.questionText.replace(/"/g, '""'),
        l.correctAnswer,
        l.userAnswer,
        l.explanation.replace(/"/g, '""'),
        l.mastered ? 'Yes' : 'No',
        l.reviewCount.toString(),
        l.nextReviewDate || 'N/A',
      ]),
    ].map(row => row.map(cell => `"${cell}"`).join(',')).join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sat-error-log-${format(new Date(), 'yyyy-MM-dd')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const filteredLogs = logs
    .filter(log => {
      if (filters.section !== 'all' && log.section !== filters.section) return false;
      if (filters.mistakeType !== 'all' && log.mistakeType !== filters.mistakeType) return false;
      if (filters.category !== 'all' && log.category !== filters.category) return false;
      if (filters.mastered !== 'all' && (log.mastered ? 'true' : 'false') !== filters.mastered) return false;
      if (filters.needsReview && (!log.reviewScheduled || !log.nextReviewDate || new Date(log.nextReviewDate) > new Date())) return false;
      return true;
    })
    .sort((a, b) => {
      const aVal = a[sortConfig.key];
      const bVal = b[sortConfig.key];
      if (aVal < bVal) return sortConfig.direction === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortConfig.direction === 'asc' ? 1 : -1;
      return 0;
    });

  const stats = {
    total: logs.length,
    mastered: logs.filter(l => l.mastered).length,
    needsReview: logs.filter(l => l.reviewScheduled && l.nextReviewDate && new Date(l.nextReviewDate) <= new Date()).length,
    byType: MISTAKE_TYPES.reduce((acc, t) => ({ ...acc, [t.value]: logs.filter(l => l.mistakeType === t.value).length }), {} as Record<string, number>),
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white">Error Log</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">Track mistakes, categorize them, and schedule spaced-repetition reviews</p>
        </div>
        <div className="flex items-center gap-2">
          {logs.length > 0 && (
            <button
              onClick={handleExport}
              className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 flex items-center gap-2"
            >
              <Download className="w-4 h-4" />
              Export CSV
            </button>
          )}
          <button
            onClick={() => { setEditingLog(null); resetForm(); setShowForm(true); }}
            className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add Entry
          </button>
        </div>
      </div>

      <Card className="p-4">
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-4">
          <StatBox label="Total Errors" value={stats.total} icon={AlertCircle} color="red" />
          <StatBox label="Mastered" value={stats.mastered} icon={CheckCircle} color="green" />
          <StatBox label="Due for Review" value={stats.needsReview} icon={Clock} color="yellow" />
          <StatBox label="Content Gaps" value={stats.byType['content-gap'] || 0} icon={Brain} color="blue" />
          <StatBox label="Careless" value={stats.byType.careless || 0} icon={Zap} color="orange" />
        </div>
        
        <div className="flex flex-wrap gap-2">
          <FilterSelect
            label="Section"
            value={filters.section}
            options={[{ value: 'all', label: 'All' }, { value: 'reading-writing', label: 'Reading & Writing' }, { value: 'math', label: 'Math' }]}
            onChange={v => setFilters({ ...filters, section: v })}
          />
          <FilterSelect
            label="Mistake Type"
            value={filters.mistakeType}
            options={[{ value: 'all', label: 'All' }, ...MISTAKE_TYPES]}
            onChange={v => setFilters({ ...filters, mistakeType: v })}
          />
          <FilterSelect
            label="Category"
            value={filters.category}
            options={[{ value: 'all', label: 'All' }, ...Object.keys(SAT_CATEGORIES.rw).map(k => ({ value: k, label: SAT_CATEGORIES.rw[k as keyof typeof SAT_CATEGORIES.rw] })), ...Object.keys(SAT_CATEGORIES.math).map(k => ({ value: k, label: SAT_CATEGORIES.math[k as keyof typeof SAT_CATEGORIES.math] }))]}
            onChange={v => setFilters({ ...filters, category: v })}
          />
          <FilterSelect
            label="Status"
            value={filters.mastered}
            options={[{ value: 'all', label: 'All' }, { value: 'true', label: 'Mastered' }, { value: 'false', label: 'Not Mastered' }]}
            onChange={v => setFilters({ ...filters, mastered: v })}
          />
          <label className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 cursor-pointer">
            <input
              type="checkbox"
              checked={filters.needsReview}
              onChange={e => setFilters({ ...filters, needsReview: e.target.checked })}
              className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            Due for Review
          </label>
        </div>
      </Card>

      {showForm && (
        <Card className="p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">{editingLog ? 'Edit' : 'Add'} Error Log Entry</h2>
          <form onSubmit={handleSubmit} className="space-y-4 max-w-3xl">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Date</label>
                <input
                  type="date"
                  value={formData.date}
                  onChange={e => setFormData({ ...formData, date: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Practice Test (optional)</label>
                <select
                  value={formData.testId}
                  onChange={e => setFormData({ ...formData, testId: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="">None</option>
                  {tests.map(t => (
                    <option key={t.id} value={t.id}>Test #{t.testNumber} - {t.totalScore} ({format(new Date(t.date), 'MMM d')})</option>
                  ))}
                </select>
              </div>
            </div>
            
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Section</label>
                <select
                  value={formData.section}
                  onChange={e => setFormData({ ...formData, section: e.target.value as any, category: '', subcategory: '' })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                >
                  <option value="reading-writing">Reading & Writing</option>
                  <option value="math">Math</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Category</label>
                <select
                  value={formData.category}
                  onChange={e => setFormData({ ...formData, category: e.target.value, subcategory: '' })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                >
                  <option value="">Select section first</option>
                  {categories[formData.section].map(cat => (
                    <option key={cat} value={cat}>{SAT_CATEGORIES[formData.section][cat as keyof typeof SAT_CATEGORIES[typeof formData.section]]}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Subcategory</label>
                <input
                  type="text"
                  value={formData.subcategory}
                  onChange={e => setFormData({ ...formData, subcategory: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="e.g., Transition words"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Question Type</label>
                <input
                  type="text"
                  value={formData.questionType}
                  onChange={e => setFormData({ ...formData, questionType: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="e.g., Inference, Quadratic equations"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Mistake Type</label>
                <select
                  value={formData.mistakeType}
                  onChange={e => setFormData({ ...formData, mistakeType: e.target.value as any })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                >
                  {MISTAKE_TYPES.map(t => (
                    <option key={t.value} value={t.value}>{t.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Difficulty</label>
                <select
                  value={formData.difficulty}
                  onChange={e => setFormData({ ...formData, difficulty: e.target.value as any })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                >
                  {DIFFICULTIES.map(d => (
                    <option key={d} value={d}>{d.charAt(0).toUpperCase() + d.slice(1)}</option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Question Text / Description</label>
              <textarea
                value={formData.questionText}
                onChange={e => setFormData({ ...formData, questionText: e.target.value })}
                rows={2}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Describe the question or paste the text..."
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Correct Answer</label>
                <input
                  type="text"
                  value={formData.correctAnswer}
                  onChange={e => setFormData({ ...formData, correctAnswer: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Your Answer</label>
                <input
                  type="text"
                  value={formData.userAnswer}
                  onChange={e => setFormData({ ...formData, userAnswer: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Explanation / Why You Missed It</label>
              <textarea
                value={formData.explanation}
                onChange={e => setFormData({ ...formData, explanation: e.target.value })}
                rows={3}
                className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="What went wrong? What's the correct approach?"
              />
            </div>

            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.reviewScheduled}
                  onChange={e => setFormData({ ...formData, reviewScheduled: e.target.checked })}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                Schedule spaced-repetition review
              </label>
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t border-gray-200 dark:border-gray-700">
              <button
                type="button"
                onClick={resetForm}
                className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
              >
                {editingLog ? 'Save Changes' : 'Add Entry'}
              </button>
            </div>
          </form>
        </Card>
      )}

      {logs.length === 0 && !showForm && (
        <Card className="p-10 text-center">
          <Brain className="w-16 h-16 mx-auto text-gray-300 dark:text-gray-600 mb-4" />
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">No error logs yet</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">Start logging mistakes from your practice tests to build your personalized review system</p>
          <button
            onClick={() => { setEditingLog(null); resetForm(); setShowForm(true); }}
            className="px-6 py-2.5 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 inline-flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add First Entry
          </button>
        </Card>
      )}

      {filteredLogs.length > 0 && (
        <div className="space-y-3">
          {filteredLogs.map(log => (
            <ErrorLogCard
              key={log.id}
              log={log}
              onEdit={handleEdit}
              onDelete={handleDelete}
              onMarkMastered={handleMarkMastered}
              onScheduleReview={handleScheduleReview}
              testName={tests.find(t => t.id === log.testId) ? `Test #${tests.find(t => t.id === log.testId)!.testNumber}` : null}
            />
          ))}
        </div>
      )}

      {logs.length > 0 && filteredLogs.length === 0 && (
        <Card className="p-8 text-center">
          <Filter className="w-12 h-12 mx-auto text-gray-300 dark:text-gray-600 mb-4" />
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">No entries match your filters</h3>
          <p className="text-gray-500 dark:text-gray-400">Try adjusting your filter criteria</p>
        </Card>
      )}
    </div>
  );
}

function ErrorLogCard({ log, onEdit, onDelete, onMarkMastered, onScheduleReview, testName }: any) {
  const isDue = log.reviewScheduled && log.nextReviewDate && new Date(log.nextReviewDate) <= new Date();
  const mistakeTypeInfo = MISTAKE_TYPES.find(t => t.value === log.mistakeType);
  
  const mistakeIcons: Record<string, any> = {
    'content-gap': Brain,
    'careless': Zap,
    'time-pressure': Clock,
    'strategy': AlertCircle,
  };
  const MistakeIcon = mistakeIcons[log.mistakeType] || AlertCircle;

  return (
    <Card className={`p-4 ${log.mastered ? 'opacity-60 bg-green-50 dark:bg-green-900/10 border-green-200 dark:border-green-800' : isDue ? 'bg-yellow-50 dark:bg-yellow-900/10 border-yellow-200 dark:border-yellow-800' : ''}`}>
      <div className="flex items-start gap-4">
        <div className="flex-shrink-0 w-10 h-10 rounded-lg flex items-center justify-center bg-gray-100 dark:bg-gray-700">
          <MistakeIcon className="w-5 h-5 text-gray-600 dark:text-gray-400" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2">
            <div className="flex-1">
              <div className="flex items-center gap-2 flex-wrap mb-1">
                <span className="font-medium text-gray-900 dark:text-white">{log.questionType || 'Untitled Error'}</span>
                {testName && <span className="text-xs text-gray-500 dark:text-gray-400">{testName}</span>}
                <span className="px-2 py-0.5 text-xs rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400">
                  {log.section === 'reading-writing' ? 'R&W' : 'Math'}
                </span>
                <span className="px-2 py-0.5 text-xs rounded-full bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                  {SAT_CATEGORIES[log.section][log.category as keyof typeof SAT_CATEGORIES[typeof log.section]] || log.category}
                </span>
                {log.subcategory && (
                  <span className="px-2 py-0.5 text-xs rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400">
                    {log.subcategory}
                  </span>
                )}
              </div>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">{log.questionText}</p>
              <div className="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400">
                <span className="flex items-center gap-1">
                  <MistakeIcon className="w-3 h-3" />
                  {mistakeTypeInfo?.label}
                </span>
                <span className="flex items-center gap-1">
                  <span className={`px-1.5 py-0.5 rounded text-xs ${log.difficulty === 'hard' ? 'bg-red-100 text-red-700' : log.difficulty === 'medium' ? 'bg-yellow-100 text-yellow-700' : 'bg-green-100 text-green-700'}`}>
                    {log.difficulty}
                  </span>
                </span>
                {log.nextReviewDate && (
                  <span className={`flex items-center gap-1 ${isDue ? 'text-yellow-600 dark:text-yellow-400 font-medium' : 'text-gray-500 dark:text-gray-400'}`}>
                    <Clock className="w-3 h-3" />
                    Review: {format(new Date(log.nextReviewDate), 'MMM d')}
                    {isDue && <span className="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300 px-1.5 py-0.5 rounded">DUE</span>}
                  </span>
                )}
                {log.mastered && (
                  <span className="flex items-center gap-1 text-green-600 dark:text-green-400 font-medium">
                    <CheckCircle className="w-3 h-3" />
                    Mastered
                  </span>
                )}
              </div>
            </div>
            <div className="flex items-center gap-1 flex-shrink-0">
              {!log.mastered && (
                <button
                  onClick={() => onMarkMastered(log)}
                  className="p-2 text-gray-400 hover:text-green-600 dark:hover:text-green-400 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
                  aria-label="Mark as mastered"
                >
                  <CheckCircle className="w-4 h-4" />
                </button>
              )}
              {log.reviewScheduled && !log.mastered && (
                <button
                  onClick={() => onScheduleReview(log)}
                  className="p-2 text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
                  aria-label="Schedule next review"
                >
                  <Clock className="w-4 h-4" />
                </button>
              )}
              <button
                onClick={() => onEdit(log)}
                className="p-2 text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
                aria-label="Edit entry"
              >
                <Edit className="w-4 h-4" />
              </button>
              <button
                onClick={() => onDelete(log.id)}
                className="p-2 text-gray-400 hover:text-red-600 dark:hover:text-red-400 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
                aria-label="Delete entry"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>
          
          {log.explanation && (
            <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
              <p className="text-sm text-gray-600 dark:text-gray-400"><strong>Explanation:</strong> {log.explanation}</p>
            </div>
          )}
          
          {(log.correctAnswer || log.userAnswer) && (
            <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700 flex gap-4 text-sm">
              {log.correctAnswer && (
                <span className="text-green-600 dark:text-green-400"><strong>Correct:</strong> {log.correctAnswer}</span>
              )}
              {log.userAnswer && (
                <span className="text-red-600 dark:text-red-400"><strong>Your Answer:</strong> {log.userAnswer}</span>
              )}
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}

function StatBox({ label, value, icon: Icon, color }: any) {
  const colorMap: Record<string, string> = {
    red: 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400',
    green: 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400',
    yellow: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-600 dark:text-yellow-400',
    blue: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
    orange: 'bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400',
  };
  return (
    <div className="p-4 rounded-lg border border-gray-100 dark:border-gray-700">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
          <p className="text-2xl font-bold text-gray-900 dark:text-white">{value}</p>
        </div>
        <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${colorMap[color]}`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  );
}

function FilterSelect({ label, value, options, onChange }: any) {
  return (
    <div className="flex items-center gap-1">
      <label className="text-xs text-gray-500 dark:text-gray-400">{label}</label>
      <select
        value={value}
        onChange={e => onChange(e.target.value)}
        className="px-2 py-1 text-sm border border-gray-200 dark:border-gray-700 rounded bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      >
        {options.map((opt: any) => (
          <option key={opt.value} value={opt.value}>{opt.label}</option>
        ))}
      </select>
    </div>
  );
}

function getReviewInterval(reviewCount: number): number {
  const intervals = [1, 3, 7, 14, 30];
  return intervals[Math.min(reviewCount, intervals.length - 1)];
}