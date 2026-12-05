import { UserProfile, PracticeTest, ErrorLogEntry, AppSettings } from '../types';
import { DEFAULT_EXAM_DATE } from '../utils/dateUtils';

export const DEFAULT_PROFILE: UserProfile = {
  baselineScore: {
    readingWriting: 550,
    math: 550,
  },
  targetScore: {
    readingWriting: 700,
    math: 700,
  },
  weeklyHours: 10,
  examDate: DEFAULT_EXAM_DATE,
  diagnosticCompleted: false,
};

export const DEFAULT_SETTINGS: AppSettings = {
  theme: 'system',
  notificationsEnabled: true,
  dailyReminderTime: '19:00',
  exportFormat: 'markdown',
};

export const SAMPLE_PRACTICE_TESTS: PracticeTest[] = [];

export const SAMPLE_ERROR_LOGS: ErrorLogEntry[] = [];

export const MOTIVATIONAL_QUOTES = [
  "Progress, not perfection. Every question you review makes you stronger.",
  "The SAT is a test of preparation, not intelligence. You've got this!",
  "Consistency beats intensity. Show up every day.",
  "Mistakes are proof you're trying. Log them, learn from them, move forward.",
  "Your future self will thank you for the work you do today.",
  "Small daily improvements lead to stunning results over time.",
  "The expert was once a beginner. Keep going.",
  "Don't count the days. Make the days count.",
];