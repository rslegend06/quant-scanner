import { useState } from 'react';
import { usePracticeTests, useProfile } from '../hooks/useAppState';
import { Card } from './ui/Card';
import { Plus, Trash2, Edit, FileText, Download, Upload, ChevronDown, ChevronUp } from 'lucide-react';
import { format } from 'date-fns';
import { PracticeTest } from '../types';

export function PracticeTests() {
  const { tests, addTest, updateTest, deleteTest } = usePracticeTests();
  const { profile } = useProfile();
  const [showForm, setShowForm] = useState(false);
  const [editingTest, setEditingTest] = useState<PracticeTest | null>(null);
  const [formData, setFormData] = useState({
    date: format(new Date(), 'yyyy-MM-dd'),
    testNumber: tests.length + 1,
    readingWritingScore: '',
    mathScore: '',
    timeSpentMinutes: '',
    notes: '',
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const rw = parseInt(formData.readingWritingScore);
    const math = parseInt(formData.mathScore);
    const testData = {
      date: formData.date,
      testNumber: parseInt(formData.testNumber.toString()),
      readingWritingScore: rw,
      mathScore: math,
      totalScore: rw + math,
      timeSpentMinutes: parseInt(formData.timeSpentMinutes) || 0,
      notes: formData.notes,
    };

    if (editingTest) {
      updateTest({ ...editingTest, ...testData });
    } else {
      addTest(testData);
    }
    resetForm();
  };

  const handleEdit = (test: PracticeTest) => {
    setEditingTest(test);
    setFormData({
      date: test.date,
      testNumber: test.testNumber,
      readingWritingScore: test.readingWritingScore.toString(),
      mathScore: test.mathScore.toString(),
      timeSpentMinutes: test.timeSpentMinutes.toString(),
      notes: test.notes,
    });
    setShowForm(true);
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to delete this practice test?')) {
      deleteTest(id);
    }
  };

  const resetForm = () => {
    setShowForm(false);
    setEditingTest(null);
    setFormData({
      date: format(new Date(), 'yyyy-MM-dd'),
      testNumber: tests.length + 1,
      readingWritingScore: '',
      mathScore: '',
      timeSpentMinutes: '',
      notes: '',
    });
  };

  const handleExport = () => {
    const csv = [
      ['Date', 'Test #', 'Reading & Writing', 'Math', 'Total', 'Time (min)', 'Notes'],
      ...tests.map(t => [
        t.date,
        t.testNumber.toString(),
        t.readingWritingScore.toString(),
        t.mathScore.toString(),
        t.totalScore.toString(),
        t.timeSpentMinutes.toString(),
        t.notes.replace(/"/g, '""'),
      ]),
    ].map(row => row.map(cell => `"${cell}"`).join(',')).join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sat-practice-tests-${format(new Date(), 'yyyy-MM-dd')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const sortedTests = [...tests].sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white">Practice Tests</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">Track your Bluebook practice test scores over time</p>
        </div>
        <div className="flex items-center gap-2">
          {tests.length > 0 && (
            <button
              onClick={handleExport}
              className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 flex items-center gap-2"
            >
              <Download className="w-4 h-4" />
              Export CSV
            </button>
          )}
          <button
            onClick={() => { setEditingTest(null); resetForm(); setShowForm(true); }}
            className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add Test
          </button>
        </div>
      </div>

      {showForm && (
        <Card className="p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">{editingTest ? 'Edit' : 'Add'} Practice Test</h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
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
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Test #</label>
                <input
                  type="number"
                  min="1"
                  max="10"
                  value={formData.testNumber}
                  onChange={e => setFormData({ ...formData, testNumber: parseInt(e.target.value) || 1 })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Reading & Writing (200-800)</label>
                <input
                  type="number"
                  min="200"
                  max="800"
                  value={formData.readingWritingScore}
                  onChange={e => setFormData({ ...formData, readingWritingScore: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Math (200-800)</label>
                <input
                  type="number"
                  min="200"
                  max="800"
                  value={formData.mathScore}
                  onChange={e => setFormData({ ...formData, mathScore: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Time Spent (minutes)</label>
                <input
                  type="number"
                  min="0"
                  value={formData.timeSpentMinutes}
                  onChange={e => setFormData({ ...formData, timeSpentMinutes: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Notes</label>
                <textarea
                  value={formData.notes}
                  onChange={e => setFormData({ ...formData, notes: e.target.value })}
                  rows={3}
                  className="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="Observations, strategies used, areas to improve..."
                />
              </div>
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
                {editingTest ? 'Save Changes' : 'Add Test'}
              </button>
            </div>
          </form>
        </Card>
      )}

      {tests.length === 0 && !showForm && (
        <Card className="p-10 text-center">
          <FileText className="w-16 h-16 mx-auto text-gray-300 dark:text-gray-600 mb-4" />
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">No practice tests yet</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">Add your first Bluebook practice test to start tracking progress</p>
          <button
            onClick={() => { setEditingTest(null); resetForm(); setShowForm(true); }}
            className="px-6 py-2.5 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 inline-flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add First Test
          </button>
        </Card>
      )}

      {tests.length > 0 && (
        <div className="space-y-4">
          {sortedTests.map(test => (
            <Card key={test.id} className="p-5">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 rounded-xl flex items-center justify-center">
                    <FileText className="w-6 h-6 text-blue-600 dark:text-blue-400" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900 dark:text-white">Test #{test.testNumber}</h3>
                    <p className="text-sm text-gray-500 dark:text-gray-400">{format(new Date(test.date), 'MMMM d, yyyy')}</p>
                  </div>
                </div>
                <div className="flex items-center gap-6 sm:gap-8">
                  <div className="text-center">
                    <p className="text-2xl font-bold text-purple-600 dark:text-purple-400">{test.totalScore}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">Total / 1600</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">{test.readingWritingScore}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">R&W / 800</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-green-600 dark:text-green-400">{test.mathScore}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">Math / 800</p>
                  </div>
                  {test.timeSpentMinutes > 0 && (
                    <div className="text-center">
                      <p className="text-2xl font-bold text-gray-600 dark:text-gray-400">{test.timeSpentMinutes}min</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">Duration</p>
                    </div>
                  )}
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleEdit(test)}
                      className="p-2 text-gray-400 hover:text-blue-600 dark:hover:text-blue-400 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
                      aria-label="Edit test"
                    >
                      <Edit className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(test.id)}
                      className="p-2 text-gray-400 hover:text-red-600 dark:hover:text-red-400 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
                      aria-label="Delete test"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
              {test.notes && (
                <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
                  <p className="text-sm text-gray-600 dark:text-gray-400">{test.notes}</p>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      <PracticeTestChart tests={tests} />
    </div>
  );
}

function PracticeTestChart({ tests }: { tests: PracticeTest[] }) {
  if (tests.length < 2) return null;

  const sortedTests = [...tests].sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Score Progress</h2>
      <div className="h-64 relative">
        <svg className="w-full h-full" viewBox="0 0 600 256" preserveAspectRatio="none">
          <defs>
            <linearGradient id="rwGradient" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#3B82F6" stopOpacity="0.3" />
              <stop offset="100%" stopColor="#3B82F6" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="mathGradient" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#10B981" stopOpacity="0.3" />
              <stop offset="100%" stopColor="#10B981" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="totalGradient" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#8B5CF6" stopOpacity="0.3" />
              <stop offset="100%" stopColor="#8B5CF6" stopOpacity="0" />
            </linearGradient>
          </defs>
          <ChartPaths tests={sortedTests} />
          <ChartPoints tests={sortedTests} />
          <ChartLabels tests={sortedTests} />
        </svg>
      </div>
      <div className="flex items-center justify-center gap-6 mt-4 text-sm">
        <LegendItem color="#3B82F6" label="Reading & Writing" />
        <LegendItem color="#10B981" label="Math" />
        <LegendItem color="#8B5CF6" label="Total" />
      </div>
    </Card>
  );
}

function ChartPaths({ tests }: { tests: PracticeTest[] }) {
  const width = 600;
  const height = 256;
  const padding = 40;
  const chartWidth = width - 2 * padding;
  const chartHeight = height - 2 * padding;
  
  const minScore = Math.max(400, Math.min(...tests.flatMap(t => [t.readingWritingScore, t.mathScore, t.totalScore / 2])) - 50);
  const maxScore = Math.min(800, Math.max(...tests.flatMap(t => [t.readingWritingScore, t.mathScore, t.totalScore / 2])) + 50);
  
  const getX = (i: number) => padding + (i / (tests.length - 1)) * chartWidth;
  const getY = (score: number, max: number) => padding + chartHeight - ((score - minScore) / (max - minScore)) * chartHeight;

  const rwPath = tests.map((t, i) => `${getX(i)},${getY(t.readingWritingScore, 800)}`).join(' ');
  const mathPath = tests.map((t, i) => `${getX(i)},${getY(t.mathScore, 800)}`).join(' ');
  const totalPath = tests.map((t, i) => `${getX(i)},${getY(t.totalScore / 2, 800)}`).join(' ');

  return (
    <>
      <path d={`M${rwPath}`} stroke="#3B82F6" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d={`M${mathPath}`} stroke="#10B981" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d={`M${totalPath}`} stroke="#8B5CF6" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="5,5" />
      <path d={`M${rwPath} L${getX(tests.length - 1)},${padding + chartHeight} L${padding},${padding + chartHeight} Z`} fill="url(#rwGradient)" />
      <path d={`M${mathPath} L${getX(tests.length - 1)},${padding + chartHeight} L${padding},${padding + chartHeight} Z`} fill="url(#mathGradient)" />
      <path d={`M${totalPath} L${getX(tests.length - 1)},${padding + chartHeight} L${padding},${padding + chartHeight} Z`} fill="url(#totalGradient)" />
    </>
  );
}

function ChartPoints({ tests }: { tests: PracticeTest[] }) {
  const width = 600;
  const height = 256;
  const padding = 40;
  const chartWidth = width - 2 * padding;
  const chartHeight = height - 2 * padding;
  
  const minScore = Math.max(400, Math.min(...tests.flatMap(t => [t.readingWritingScore, t.mathScore, t.totalScore / 2])) - 50);
  const maxScore = Math.min(800, Math.max(...tests.flatMap(t => [t.readingWritingScore, t.mathScore, t.totalScore / 2])) + 50);
  
  const getX = (i: number) => padding + (i / (tests.length - 1)) * chartWidth;
  const getY = (score: number) => padding + chartHeight - ((score - minScore) / (maxScore - minScore)) * chartHeight;

  return (
    <>
      {tests.map((t, i) => (
        <g key={t.id}>
          <circle cx={getX(i)} cy={getY(t.readingWritingScore)} r={4} fill="#3B82F6" stroke="white" strokeWidth={2} />
          <circle cx={getX(i)} cy={getY(t.mathScore)} r={4} fill="#10B981" stroke="white" strokeWidth={2} />
          <circle cx={getX(i)} cy={getY(t.totalScore / 2)} r={4} fill="#8B5CF6" stroke="white" strokeWidth={2} />
        </g>
      ))}
    </>
  );
}

function ChartLabels({ tests }: { tests: PracticeTest[] }) {
  const width = 600;
  const height = 256;
  const padding = 40;
  const chartWidth = width - 2 * padding;
  
  const getX = (i: number) => padding + (i / (tests.length - 1)) * chartWidth;

  return (
    <>
      {tests.map((t, i) => (
        <text key={t.id} x={getX(i)} y={height - padding + 20} textAnchor="middle" fontSize="10" fill="gray" className="dark:fill-gray-400">
          #{t.testNumber}
        </text>
      ))}
    </>
  );
}

function LegendItem({ color, label }: { color: string; label: string }) {
  return (
    <div className="flex items-center gap-2">
      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
      <span className="text-gray-600 dark:text-gray-400">{label}</span>
    </div>
  );
}