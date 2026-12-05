export interface UserProfile {
  baselineScore: {
    readingWriting: number;
    math: number;
  };
  targetScore: {
    readingWriting: number;
    math: number;
  };
  weeklyHours: number;
  examDate: string; // ISO date string
  diagnosticCompleted: boolean;
}

export interface StudyPhase {
  id: string;
  name: string;
  description: string;
  startWeek: number;
  endWeek: number;
  color: string;
  focusAreas: string[];
}

export interface StudyTask {
  id: string;
  phaseId: string;
  week: number;
  day: number; // 0-6 (Sunday-Saturday)
  title: string;
  description: string;
  category: 'rw' | 'math' | 'practice' | 'review';
  subcategory: string;
  estimatedHours: number;
  completed: boolean;
  completedAt?: string;
}

export interface PracticeTest {
  id: string;
  date: string;
  testNumber: number;
  readingWritingScore: number;
  mathScore: number;
  totalScore: number;
  timeSpentMinutes: number;
  notes: string;
}

export interface ErrorLogEntry {
  id: string;
  date: string;
  testId?: string;
  section: 'reading-writing' | 'math';
  category: string;
  subcategory: string;
  questionType: string;
  mistakeType: 'content-gap' | 'careless' | 'time-pressure' | 'strategy';
  difficulty: 'easy' | 'medium' | 'hard';
  questionText: string;
  correctAnswer: string;
  userAnswer: string;
  explanation: string;
  reviewScheduled: boolean;
  nextReviewDate?: string;
  reviewCount: number;
  mastered: boolean;
}

export interface StudySchedule {
  phases: StudyPhase[];
  tasks: StudyTask[];
  totalWeeks: number;
  totalDays: number;
  startDate: string;
  endDate: string;
}

export interface AppSettings {
  theme: 'light' | 'dark' | 'system';
  notificationsEnabled: boolean;
  dailyReminderTime: string; // HH:MM format
  exportFormat: 'markdown' | 'csv';
}

export const SAT_CATEGORIES = {
  rw: {
    'craft-structure': 'Craft and Structure',
    'information-ideas': 'Information and Ideas',
    'standard-english': 'Standard English Conventions',
    'expression-ideas': 'Expression of Ideas',
  },
  math: {
    algebra: 'Algebra',
    'advanced-math': 'Advanced Math',
    'problem-solving-data': 'Problem-Solving and Data Analysis',
    'geometry-trig': 'Geometry and Trigonometry',
  },
} as const;

export const MISTAKE_TYPES = [
  { value: 'content-gap', label: 'Content Gap' },
  { value: 'careless', label: 'Careless Error' },
  { value: 'time-pressure', label: 'Time Pressure' },
  { value: 'strategy', label: 'Strategy Issue' },
] as const;

export const DIFFICULTIES = ['easy', 'medium', 'hard'] as const;