import { useSchedule, useProfile, usePracticeTests } from '../hooks/useAppState';
import { Card } from './ui/Card';
import { ProgressRing } from './ui/ProgressRing';
import { Target, TrendingUp, BookOpen, Calculator, Award, Flag } from 'lucide-react';
import { SAT_CATEGORIES } from '../types';

export function ProgressTracker() {
  const { schedule, progress } = useSchedule();
  const { profile } = useProfile();
  const { tests } = usePracticeTests();

  const rwGap = profile.targetScore.readingWriting - profile.baselineScore.readingWriting;
  const mathGap = profile.targetScore.math - profile.baselineScore.math;
  const totalGap = rwGap + mathGap;
  
  const rwProgress = tests.length > 0 
    ? Math.min(100, Math.max(0, ((tests[tests.length - 1].readingWritingScore - profile.baselineScore.readingWriting) / rwGap) * 100))
    : 0;
  const mathProgress = tests.length > 0
    ? Math.min(100, Math.max(0, ((tests[tests.length - 1].mathScore - profile.baselineScore.math) / mathGap) * 100))
    : 0;
  const totalProgress = tests.length > 0
    ? Math.min(100, Math.max(0, ((tests[tests.length - 1].totalScore - (profile.baselineScore.readingWriting + profile.baselineScore.math)) / totalGap) * 100))
    : 0;

  const categoryProgress = calculateCategoryProgress(schedule);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white">Progress Tracker</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">Monitor your improvement toward target scores</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <ScoreProgressCard
          title="Reading & Writing"
          baseline={profile.baselineScore.readingWriting}
          current={tests.length > 0 ? tests[tests.length - 1].readingWritingScore : profile.baselineScore.readingWriting}
          target={profile.targetScore.readingWriting}
          progress={rwProgress}
          icon={BookOpen}
          color="blue"
        />
        <ScoreProgressCard
          title="Math"
          baseline={profile.baselineScore.math}
          current={tests.length > 0 ? tests[tests.length - 1].mathScore : profile.baselineScore.math}
          target={profile.targetScore.math}
          progress={mathProgress}
          icon={Calculator}
          color="green"
        />
        <ScoreProgressCard
          title="Total Score"
          baseline={profile.baselineScore.readingWriting + profile.baselineScore.math}
          current={tests.length > 0 ? tests[tests.length - 1].totalScore : profile.baselineScore.readingWriting + profile.baselineScore.math}
          target={profile.targetScore.readingWriting + profile.targetScore.math}
          progress={totalProgress}
          icon={Target}
          color="purple"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card className="p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Overall Study Progress</h2>
          <div className="flex items-center gap-6">
            <ProgressRing value={progress.percentage} size={100} strokeWidth={8} />
            <div>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">{progress.percentage}%</p>
              <p className="text-gray-500 dark:text-gray-400">{progress.completed} of {progress.total} tasks completed</p>
              <div className="mt-4 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-blue-600 rounded-full transition-all duration-500"
                  style={{ width: `${progress.percentage}%` }}
                />
              </div>
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Target Score Gap Analysis</h2>
          <div className="space-y-4">
            <GapRow
              label="Reading & Writing"
              baseline={profile.baselineScore.readingWriting}
              target={profile.targetScore.readingWriting}
              current={tests.length > 0 ? tests[tests.length - 1].readingWritingScore : profile.baselineScore.readingWriting}
              color="blue"
            />
            <GapRow
              label="Math"
              baseline={profile.baselineScore.math}
              target={profile.targetScore.math}
              current={tests.length > 0 ? tests[tests.length - 1].mathScore : profile.baselineScore.math}
              color="green"
            />
            <GapRow
              label="Total"
              baseline={profile.baselineScore.readingWriting + profile.baselineScore.math}
              target={profile.targetScore.readingWriting + profile.targetScore.math}
              current={tests.length > 0 ? tests[tests.length - 1].totalScore : profile.baselineScore.readingWriting + profile.baselineScore.math}
              color="purple"
            />
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Category Mastery</h2>
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">Progress based on completed study tasks per category</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Object.entries(categoryProgress).map(([key, data]) => (
            <CategoryProgressCard key={key} {...data} />
          ))}
        </div>
      </Card>

      {tests.length > 0 && (
        <Card className="p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Score History</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-gray-500 dark:text-gray-400 border-b border-gray-200 dark:border-gray-700">
                  <th className="pb-2 font-medium">Test #</th>
                  <th className="pb-2 font-medium">Date</th>
                  <th className="pb-2 font-medium">R&W</th>
                  <th className="pb-2 font-medium">Math</th>
                  <th className="pb-2 font-medium">Total</th>
                  <th className="pb-2 font-medium">Change</th>
                </tr>
              </thead>
              <tbody>
                {tests.slice().reverse().map((test, idx) => {
                  const prevTest = tests[tests.length - 1 - idx - 1];
                  const totalChange = prevTest ? test.totalScore - prevTest.totalScore : 0;
                  const rwChange = prevTest ? test.readingWritingScore - prevTest.readingWritingScore : 0;
                  const mathChange = prevTest ? test.mathScore - prevTest.mathScore : 0;
                  return (
                    <tr key={test.id} className="border-b border-gray-100 dark:border-gray-700">
                      <td className="py-3 font-medium">#{test.testNumber}</td>
                      <td className="py-3 text-gray-500 dark:text-gray-400">{new Date(test.date).toLocaleDateString()}</td>
                      <td className="py-3 font-medium text-blue-600 dark:text-blue-400">
                        {test.readingWritingScore}
                        {rwChange !== 0 && (
                          <span className={`ml-1 text-xs ${rwChange > 0 ? 'text-green-500' : 'text-red-500'}`}>
                            {rwChange > 0 ? '+' : ''}{rwChange}
                          </span>
                        )}
                      </td>
                      <td className="py-3 font-medium text-green-600 dark:text-green-400">
                        {test.mathScore}
                        {mathChange !== 0 && (
                          <span className={`ml-1 text-xs ${mathChange > 0 ? 'text-green-500' : 'text-red-500'}`}>
                            {mathChange > 0 ? '+' : ''}{mathChange}
                          </span>
                        )}
                      </td>
                      <td className="py-3 font-bold text-purple-600 dark:text-purple-400">
                        {test.totalScore}
                        {totalChange !== 0 && (
                          <span className={`ml-1 text-xs ${totalChange > 0 ? 'text-green-500' : 'text-red-500'}`}>
                            {totalChange > 0 ? '+' : ''}{totalChange}
                          </span>
                        )}
                      </td>
                      <td className="py-3">
                        {totalChange > 0 && <TrendingUp className="w-4 h-4 text-green-500 mx-auto" />}
                        {totalChange < 0 && <span className="text-red-500">▼</span>}
                        {totalChange === 0 && idx < tests.length - 1 && <span className="text-gray-400">—</span>}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}

function ScoreProgressCard({ title, baseline, current, target, progress, icon: Icon, color }: any) {
  const colorMap: Record<string, string> = {
    blue: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
    green: 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400',
    purple: 'bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400',
  };
  
  return (
    <Card className="p-5">
      <div className="flex items-start justify-between mb-4">
        <div>
          <p className="text-sm text-gray-500 dark:text-gray-400">{title}</p>
          <div className="flex items-center gap-2 mt-1">
            <Icon className={`w-5 h-5 ${colorMap[color]}`} />
            <h3 className="text-2xl font-bold text-gray-900 dark:text-white">{current}</h3>
          </div>
        </div>
        <ProgressRing value={Math.round(progress)} size={48} strokeWidth={4} />
      </div>
      <div className="space-y-2 text-sm">
        <div className="flex justify-between">
          <span className="text-gray-500 dark:text-gray-400">Baseline</span>
          <span className="font-medium text-gray-900 dark:text-white">{baseline}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-500 dark:text-gray-400">Target</span>
          <span className="font-medium text-gray-900 dark:text-white">{target}</span>
        </div>
        <div className="flex justify-between pt-2 border-t border-gray-200 dark:border-gray-700">
          <span className="text-gray-500 dark:text-gray-400">Gap Remaining</span>
          <span className="font-medium text-gray-900 dark:text-white">{target - current}</span>
        </div>
      </div>
    </Card>
  );
}

function GapRow({ label, baseline, target, current, color }: any) {
  const totalGap = target - baseline;
  const closedGap = current - baseline;
  const percentage = totalGap > 0 ? Math.round((closedGap / totalGap) * 100) : 0;
  
  const colorMap: Record<string, string> = {
    blue: 'bg-blue-500',
    green: 'bg-green-500',
    purple: 'bg-purple-500',
  };
  
  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span className="font-medium text-gray-900 dark:text-white">{label}</span>
        <span className="text-gray-500 dark:text-gray-400">{closedGap} / {totalGap} points ({percentage}%)</span>
      </div>
      <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${Math.min(100, Math.max(0, percentage))}%`, backgroundColor: colorMap[color] }}
        />
      </div>
    </div>
  );
}

function CategoryProgressCard({ label, icon: Icon, color, completed, total, percentage }: any) {
  const colorMap: Record<string, string> = {
    blue: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 border-blue-200 dark:border-blue-800',
    green: 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 border-green-200 dark:border-green-800',
    yellow: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-600 dark:text-yellow-400 border-yellow-200 dark:border-yellow-800',
    red: 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 border-red-200 dark:border-red-800',
  };
  
  return (
    <div className={`p-4 rounded-lg border ${colorMap[color]}`}>
      <div className="flex items-center justify-between mb-2">
        <Icon className="w-5 h-5" />
        <ProgressRing value={percentage} size={36} strokeWidth={3} />
      </div>
      <p className="font-medium text-gray-900 dark:text-white text-sm">{label}</p>
      <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{completed}/{total} tasks</p>
    </div>
  );
}

function calculateCategoryProgress(schedule: any) {
  if (!schedule) return {};
  
  const categories = {
    'craft-structure': { label: 'Craft & Structure', icon: BookOpen, color: 'blue' as const, completed: 0, total: 0 },
    'information-ideas': { label: 'Information & Ideas', icon: BookOpen, color: 'blue' as const, completed: 0, total: 0 },
    'standard-english': { label: 'Standard English', icon: BookOpen, color: 'blue' as const, completed: 0, total: 0 },
    'expression-ideas': { label: 'Expression of Ideas', icon: BookOpen, color: 'blue' as const, completed: 0, total: 0 },
    algebra: { label: 'Algebra', icon: Calculator, color: 'green' as const, completed: 0, total: 0 },
    'advanced-math': { label: 'Advanced Math', icon: Calculator, color: 'green' as const, completed: 0, total: 0 },
    'problem-solving-data': { label: 'Problem Solving & Data', icon: Calculator, color: 'yellow' as const, completed: 0, total: 0 },
    'geometry-trig': { label: 'Geometry & Trig', icon: Calculator, color: 'red' as const, completed: 0, total: 0 },
  };
  
  schedule.tasks.forEach((task: any) => {
    if (task.category === 'rw' || task.category === 'math') {
      const cat = categories[task.subcategory as keyof typeof categories];
      if (cat) {
        cat.total++;
        if (task.completed) cat.completed++;
      }
    }
  });
  
  const result: Record<string, any> = {};
  Object.entries(categories).forEach(([key, data]) => {
    if (data.total > 0) {
      result[key] = {
        ...data,
        percentage: Math.round((data.completed / data.total) * 100),
      };
    }
  });
  
  return result;
}