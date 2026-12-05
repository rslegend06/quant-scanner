import { format, differenceInDays, differenceInWeeks, addDays, addWeeks, startOfWeek, endOfWeek, isBefore, isAfter, parseISO } from 'date-fns';

export const DEFAULT_EXAM_DATE = '2027-03-06';
export const CURRENT_DATE = '2026-12-05';

export function calculateTimeline(examDate: string = DEFAULT_EXAM_DATE, startDate: string = CURRENT_DATE) {
  const start = parseISO(startDate);
  const end = parseISO(examDate);
  
  const totalDays = differenceInDays(end, start);
  const totalWeeks = Math.ceil(totalDays / 7);
  
  return {
    startDate: start,
    endDate: end,
    totalDays,
    totalWeeks,
    formattedStart: format(start, 'MMMM d, yyyy'),
    formattedEnd: format(end, 'MMMM d, yyyy'),
  };
}

export function getWeekDateRange(weekIndex: number, startDate: Date) {
  const weekStart = addWeeks(startOfWeek(startDate, { weekStartsOn: 0 }), weekIndex);
  const weekEnd = endOfWeek(weekStart, { weekStartsOn: 0 });
  return { weekStart, weekEnd };
}

export function getDayDate(weekIndex: number, dayIndex: number, startDate: Date) {
  const { weekStart } = getWeekDateRange(weekIndex, startDate);
  return addDays(weekStart, dayIndex);
}

export function formatWeekRange(weekIndex: number, startDate: Date) {
  const { weekStart, weekEnd } = getWeekDateRange(weekIndex, startDate);
  return `${format(weekStart, 'MMM d')} - ${format(weekEnd, 'MMM d, yyyy')}`;
}

export function getCurrentWeekIndex(startDate: string = CURRENT_DATE) {
  const start = parseISO(startDate);
  const now = parseISO(CURRENT_DATE);
  return Math.max(0, differenceInWeeks(now, start));
}

export function isDateInPast(date: Date) {
  const now = parseISO(CURRENT_DATE);
  return isBefore(date, now);
}

export function isDateToday(date: Date) {
  const now = parseISO(CURRENT_DATE);
  return format(date, 'yyyy-MM-dd') === format(now, 'yyyy-MM-dd');
}

export function getDaysUntilExam(examDate: string = DEFAULT_EXAM_DATE) {
  const now = parseISO(CURRENT_DATE);
  const exam = parseISO(examDate);
  return differenceInDays(exam, now);
}

export const DAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
export const FULL_DAY_NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];