import { useSchedule, useProfile, usePracticeTests, useErrorLogs } from '../hooks/useAppState';
import { calculateTimeline, getCurrentWeekIndex, formatWeekRange, CURRENT_DATE } from '../utils/dateUtils';
import { Target, BookOpen, CheckCircle, Clock, TrendingUp, AlertCircle, Flame } from 'lucide-react';
import { format, addDays, parseISO } from 'date-fns';
import { Card } from './ui/Card';
import { ProgressRing } from './ui/ProgressRing';
import { MOTIVATIONAL_QUOTES } from '../data/initialData';

export function Dashboard() {
  const { schedule, progress, toggleTask } = useSchedule();
  const { profile } = useProfile();
  const { tests } = usePracticeTests();
  const { logs } = useErrorLogs();

  const timeline = calculateTimeline(profile.examDate);
  const currentWeek = getCurrentWeekIndex();
  const weekRange = schedule ? formatWeekRange(currentWeek, parseISO(CURRENT_DATE)) : '';
  
  const todaysTasks = schedule ? schedule.tasks.filter(t => {
    const taskDate = new Date(CURRENT_DATE);
    taskDate.setDate(taskDate.getDate() + t.week * 7 + t.day);
    return format(taskDate, 'yyyy-MM-dd') === CURRENT_DATE;
  }) : [];

  const incompleteToday = todaysTasks.filter(t => !t.completed);
  const completedToday = todaysTasks.filter(t => t.completed);

  const recentTest = tests[tests.length - 1];
  const totalErrors = logs.length;
  const unmasteredErrors = logs.filter(l => !l.mastered).length;
  const errorsNeedingReview = logs.filter(l => l.reviewScheduled && l.nextReviewDate && new Date(l.nextReviewDate) <= new Date(CURRENT_DATE)).length;

  const quote = MOTIVATIONAL_QUOTES[Math.floor(Math.random() * MOTIVATIONAL_QUOTES.length)];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">Welcome back! Here's your SAT prep overview.</p>
        </div>
        <div className="text-right">
          <p className="text-sm text-gray-500 dark:text-gray-500">{quote}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Days Until Exam</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white tabular-nums">{timeline.totalDays}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">Target: March 6, 2027</p>
            </div>
            <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 rounded-xl flex items-center justify-center">
              <Target className="w-6 h-6 text-blue-600 dark:text-blue-400" />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Overall Progress</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white tabular-nums">{progress.percentage}%</p>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{progress.completed} of {progress.total} tasks done</p>
            </div>
            <ProgressRing value={progress.percentage} size={48} strokeWidth={4} />
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Current Week</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white">Week {currentWeek + 1}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{weekRange}</p>
            </div>
            <div className="w-12 h-12 bg-green-100 dark:bg-green-900/30 rounded-xl flex items-center justify-center">
              <CalendarDays className="w-6 h-6 text-green-600 dark:text-green-400" />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Latest Score</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white tabular-nums">
                {recentTest ? recentTest.totalScore : '—'}
              </p>
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                {recentTest ? `RW: ${recentTest.readingWritingScore} | M: ${recentTest.mathScore}` : 'No tests taken yet'}
              </p>
            </div>
            <div className="w-12 h-12 bg-purple-100 dark:bg-purple-900/30 rounded-xl flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-purple-600 dark:text-purple-400" />
            </div>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Today's Tasks</h2>
            {incompleteToday.length > 0 && (
              <span className="text-sm text-blue-600 dark:text-blue-400 font-medium">{incompleteToday.length} remaining</span>
            )}
          </div>
          {todaysTasks.length === 0 ? (
            <div className="text-center py-8 text-gray-500 dark:text-gray-400">
              <CheckCircle className="w-12 h-12 mx-auto mb-2 text-gray-300 dark:text-gray-600" />
              <p>No tasks scheduled for today. Enjoy your break or check the schedule!</p>
            </div>
          ) : (
            <ul className="space-y-3">
              {todaysTasks.map(task => (
                <li key={task.id} className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-800/50 rounded-lg border border-gray-100 dark:border-gray-700">
                  <button
                    onClick={() => toggleTask(task.id)}
                    className={`mt-0.5 w-5 h-5 rounded border-2 flex-shrink-0 transition-colors ${
                      task.completed
                        ? 'bg-green-500 border-green-500 text-white'
                        : 'border-gray-300 dark:border-gray-600 hover:border-blue-500'
                    }`}
                    aria-label={task.completed ? 'Mark incomplete' : 'Mark complete'}
                  >
                    {task.completed && <CheckCircle className="w-4 h-4" />}
                  </button>
                  <div className="flex-1 min-w-0">
                    <p className={`font-medium text-sm ${task.completed ? 'line-through text-gray-400 dark:text-gray-500' : 'text-gray-900 dark:text-white'}`}>
                      {task.title}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{task.description}</p>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="px-2 py-0.5 text-xs rounded-full bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                        {task.category === 'rw' ? 'RW' : task.category === 'math' ? 'Math' : task.category === 'practice' ? 'Practice' : 'Review'}
                      </span>
                      <span className="text-xs text-gray-400 dark:text-gray-500 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {task.estimatedHours}h
                      </span>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-5 space-y-4">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Quick Stats</h2>
          <div className="space-y-3">
            <StatRow label="Practice Tests Taken" value={tests.length} icon={FlaskConical} color="blue" />
            <StatRow label="Total Errors Logged" value={totalErrors} icon={AlertCircle} color="red" />
            <StatRow label="Errors to Review" value={errorsNeedingReview} icon={Clock} color="yellow" />
            <StatRow label="Mastered Errors" value={totalErrors - unmasteredErrors} icon={CheckCircle} color="green" />
            <StatRow label="Study Streak" value={calculateStreak(schedule)} icon={Flame} color="orange" />
          </div>
        </Card>
      </div>

      {recentTest && (
        <Card className="p-5">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Latest Practice Test Breakdown</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <ScoreCard label="Total" value={recentTest.totalScore} max={1600} color="purple" />
            <ScoreCard label="Reading & Writing" value={recentTest.readingWritingScore} max={800} color="blue" />
            <ScoreCard label="Math" value={recentTest.mathScore} max={800} color="green" />
            <ScoreCard label="Date" value={format(new Date(recentTest.date), 'MMM d, yyyy')} color="gray" />
          </div>
        </Card>
      )}
    </div>
  );
}

function StatRow({ label, value, icon: Icon, color }: { label: string; value: number | string; icon: any; color: string }) {
  const colorMap: Record<string, string> = {
    blue: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
    red: 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400',
    yellow: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-600 dark:text-yellow-400',
    green: 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400',
    orange: 'bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400',
    gray: 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400',
  };
  return (
    <div className="flex items-center gap-3">
      <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${colorMap[color]}`}>
        <Icon className="w-5 h-5" />
      </div>
      <div className="flex-1">
        <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
        <p className="font-semibold text-gray-900 dark:text-white">{value}</p>
      </div>
    </div>
  );
}

function ScoreCard({ label, value, max, color }: { label: string; value: number | string; max?: number; color: string }) {
  const colorMap: Record<string, string> = {
    blue: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
    green: 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400',
    purple: 'bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400',
    gray: 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400',
  };
  return (
    <div className="p-4 rounded-lg border border-gray-100 dark:border-gray-700">
      <p className="text-xs text-gray-500 dark:text-gray-400 uppercase tracking-wide">{label}</p>
      <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}{max ? ` / ${max}` : ''}</p>
    </div>
  );
}

function calculateStreak(schedule: any): number {
  if (!schedule) return 0;
  let streak = 0;
  const today = new Date(CURRENT_DATE);
  for (let i = 0; i < 365; i++) {
    const checkDate = new Date(today);
    checkDate.setDate(checkDate.getDate() - i);
    const dayStr = format(checkDate, 'yyyy-MM-dd');
    const tasksThatDay = schedule.tasks.filter((t: any) => {
      const taskDate = new Date(CURRENT_DATE);
      taskDate.setDate(taskDate.getDate() + t.week * 7 + t.day);
      return format(taskDate, 'yyyy-MM-dd') === dayStr && t.completed;
    });
    if (tasksThatDay.length > 0) {
      streak++;
    } else if (i > 0) {
      break;
    }
  }
  return streak;
}

