import { useSchedule, useProfile } from '../hooks/useAppState';
import { formatWeekRange, getDayDate, CURRENT_DATE, DAY_NAMES, FULL_DAY_NAMES } from '../utils/dateUtils';
import { getTasksForWeek, getWeekProgress } from '../utils/scheduleGenerator';
import { parseISO, format, isSameDay, addDays } from 'date-fns';
import { Card } from './ui/Card';
import { ProgressRing } from './ui/ProgressRing';
import { ChevronLeft, ChevronRight, CheckCircle, Clock, BookOpen, FlaskConical, RotateCcw } from 'lucide-react';
import { useState, useMemo } from 'react';
import { SAT_CATEGORIES } from '../types';

export function Schedule() {
  const { schedule, toggleTask, progress } = useSchedule();
  const { profile } = useProfile();
  const [currentWeek, setCurrentWeek] = useState(() => {
    const today = parseISO(CURRENT_DATE);
    const start = parseISO('2026-12-05');
    const diffWeeks = Math.floor((today.getTime() - start.getTime()) / (7 * 24 * 60 * 60 * 1000));
    return Math.max(0, Math.min(diffWeeks, (schedule?.totalWeeks || 1) - 1));
  });

  if (!schedule) return <div>Loading schedule...</div>;

  const weekTasks = getTasksForWeek(schedule, currentWeek);
  const weekProgress = getWeekProgress(schedule, currentWeek);
  const weekRange = formatWeekRange(currentWeek, parseISO(CURRENT_DATE));
  const phase = schedule.phases.find(p => currentWeek >= p.startWeek && currentWeek <= p.endWeek);

  const daysWithTasks = useMemo(() => {
    const days: Record<number, typeof weekTasks> = {};
    weekTasks.forEach(task => {
      if (!days[task.day]) days[task.day] = [];
      days[task.day].push(task);
    });
    return days;
  }, [weekTasks]);

  const goToWeek = (delta: number) => {
    const newWeek = currentWeek + delta;
    if (newWeek >= 0 && newWeek < schedule.totalWeeks) {
      setCurrentWeek(newWeek);
    }
  };

  const goToCurrentWeek = () => {
    const today = parseISO(CURRENT_DATE);
    const start = parseISO('2026-12-05');
    const diffWeeks = Math.floor((today.getTime() - start.getTime()) / (7 * 24 * 60 * 60 * 1000));
    setCurrentWeek(Math.max(0, Math.min(diffWeeks, schedule.totalWeeks - 1)));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-gray-900 dark:text-white">Study Schedule</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">Your personalized week-by-week study plan</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={goToCurrentWeek}
            className="px-3 py-1.5 text-sm font-medium text-gray-700 dark:text-gray-300 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
          >
            This Week
          </button>
        </div>
      </div>

      <div className="flex items-center justify-between gap-4 mb-6">
        <button
          onClick={() => goToWeek(-1)}
          disabled={currentWeek === 0}
          className="p-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <ChevronLeft className="w-5 h-5" />
        </button>
        <div className="flex-1 text-center">
          <p className="text-sm text-gray-500 dark:text-gray-400">Week {currentWeek + 1} of {schedule.totalWeeks}</p>
          <p className="text-lg font-semibold text-gray-900 dark:text-white">{weekRange}</p>
          {phase && (
            <div className="flex items-center justify-center gap-2 mt-1">
              <span
                className="px-2 py-0.5 text-xs font-medium rounded-full text-white"
                style={{ backgroundColor: phase.color }}
              >
                {phase.name}
              </span>
              <ProgressRing value={weekProgress.percentage} size={32} strokeWidth={3} />
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">{weekProgress.percentage}%</span>
            </div>
          )}
        </div>
        <button
          onClick={() => goToWeek(1)}
          disabled={currentWeek === schedule.totalWeeks - 1}
          className="p-2 rounded-lg border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <ChevronRight className="w-5 h-5" />
        </button>
      </div>

      <div className="grid grid-cols-7 gap-1 mb-4">
        {DAY_NAMES.map((day, i) => (
          <div key={i} className="text-center text-xs font-medium text-gray-500 dark:text-gray-400 py-2">
            {day}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-7 gap-1">
        {Array.from({ length: 7 }, (_, i) => {
          const dayTasks = daysWithTasks[i] || [];
          const dayDate = getDayDate(currentWeek, i, parseISO(CURRENT_DATE));
          const isToday = isSameDay(dayDate, parseISO(CURRENT_DATE));
          const isPast = dayDate < parseISO(CURRENT_DATE);
          
          return (
            <div
              key={i}
              className={`relative min-h-[120px] p-2 rounded-lg border transition-colors ${
                isToday
                  ? 'bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800'
                  : isPast
                  ? 'bg-gray-50 dark:bg-gray-800/50 border-gray-200 dark:border-gray-700'
                  : 'bg-white dark:bg-gray-800 border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700'
              }`}
            >
              <div className={`text-xs font-medium ${isToday ? 'text-blue-600 dark:text-blue-400' : 'text-gray-500 dark:text-gray-400'}`}>
                {format(dayDate, 'd')}
              </div>
              {dayTasks.length > 0 && (
                <div className="mt-1 space-y-1 max-h-[100px] overflow-y-auto">
                  {dayTasks.map(task => (
                    <button
                      key={task.id}
                      onClick={() => toggleTask(task.id)}
                      className={`w-full text-left p-1.5 rounded text-xs truncate flex items-center gap-1.5 ${
                        task.completed
                          ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300'
                          : task.category === 'rw'
                          ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 hover:bg-blue-100 dark:hover:bg-blue-900/40'
                          : task.category === 'math'
                          ? 'bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300 hover:bg-green-100 dark:hover:bg-green-900/40'
                          : task.category === 'practice'
                          ? 'bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300 hover:bg-purple-100 dark:hover:bg-purple-900/40'
                          : 'bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 dark:text-yellow-300 hover:bg-yellow-100 dark:hover:bg-yellow-900/40'
                      }`}
                    >
                      {task.completed && <CheckCircle className="w-3 h-3 flex-shrink-0" />}
                      <span className="truncate">{task.title}</span>
                    </button>
                  ))}
                </div>
              )}
              {dayTasks.length === 0 && !isPast && (
                <div className="mt-2 text-center text-xs text-gray-400 dark:text-gray-500 py-4">
                  No tasks
                </div>
              )}
            </div>
          );
        })}
      </div>

      <Card className="p-5">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Week {currentWeek + 1} Task Details</h2>
        {weekTasks.length === 0 ? (
          <p className="text-gray-500 dark:text-gray-400 text-center py-8">No tasks scheduled for this week.</p>
        ) : (
          <div className="space-y-3">
            {weekTasks.map(task => {
              const taskDate = getDayDate(task.week, task.day, parseISO(CURRENT_DATE));
              const isCompleted = task.completed;
              return (
                <div
                  key={task.id}
                  className={`flex items-start gap-3 p-4 rounded-lg border transition-colors ${
                    isCompleted
                      ? 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'
                      : 'bg-white dark:bg-gray-800 border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700'
                  }`}
                >
                  <button
                    onClick={() => toggleTask(task.id)}
                    className={`mt-0.5 w-5 h-5 rounded border-2 flex-shrink-0 transition-colors ${
                      isCompleted
                        ? 'bg-green-500 border-green-500 text-white'
                        : 'border-gray-300 dark:border-gray-600 hover:border-blue-500'
                    }`}
                  >
                    {isCompleted && <CheckCircle className="w-4 h-4" />}
                  </button>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h3 className={`font-medium text-sm ${isCompleted ? 'line-through text-gray-400 dark:text-gray-500' : 'text-gray-900 dark:text-white'}`}>
                        {task.title}
                      </h3>
                      <span className="px-2 py-0.5 text-xs rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400">
                        {FULL_DAY_NAMES[task.day]}
                      </span>
                      <span className={`px-2 py-0.5 text-xs rounded-full ${
                        task.category === 'rw' ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300' :
                        task.category === 'math' ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300' :
                        task.category === 'practice' ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300' :
                        'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300'
                      }`}>
                        {task.category === 'rw' ? 'Reading & Writing' : task.category === 'math' ? 'Math' : task.category === 'practice' ? 'Practice Test' : 'Review'}
                      </span>
                      <span className="text-xs text-gray-400 dark:text-gray-500 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {task.estimatedHours}h
                      </span>
                    </div>
                    <p className={`text-sm mt-1 ${isCompleted ? 'text-gray-400 dark:text-gray-500' : 'text-gray-600 dark:text-gray-400'}`}>
                      {task.description}
                    </p>
                    {task.subcategory && (
                      <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
                        Focus: {getSubcategoryLabel(task.category, task.subcategory)}
                      </p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}

function getSubcategoryLabel(category: string, subcategory: string): string {
  if (category === 'rw') return SAT_CATEGORIES.rw[subcategory as keyof typeof SAT_CATEGORIES.rw] || subcategory;
  if (category === 'math') return SAT_CATEGORIES.math[subcategory as keyof typeof SAT_CATEGORIES.math] || subcategory;
  return subcategory;
}