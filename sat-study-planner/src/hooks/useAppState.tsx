import { createContext, useContext, useReducer, useEffect, ReactNode } from 'react';
import { UserProfile, StudySchedule, StudyTask, PracticeTest, ErrorLogEntry, AppSettings } from '../types';
import { generateStudySchedule, getOverallProgress } from '../utils/scheduleGenerator';
import { DEFAULT_PROFILE, DEFAULT_SETTINGS, SAMPLE_PRACTICE_TESTS, SAMPLE_ERROR_LOGS } from '../data/initialData';
import { v4 as uuidv4 } from 'uuid';

interface AppState {
  profile: UserProfile;
  schedule: StudySchedule | null;
  practiceTests: PracticeTest[];
  errorLogs: ErrorLogEntry[];
  settings: AppSettings;
  activeTab: string;
}

type AppAction =
  | { type: 'SET_PROFILE'; payload: Partial<UserProfile> }
  | { type: 'SET_SCHEDULE'; payload: StudySchedule }
  | { type: 'TOGGLE_TASK'; payload: string }
  | { type: 'ADD_PRACTICE_TEST'; payload: Omit<PracticeTest, 'id'> }
  | { type: 'UPDATE_PRACTICE_TEST'; payload: PracticeTest }
  | { type: 'DELETE_PRACTICE_TEST'; payload: string }
  | { type: 'ADD_ERROR_LOG'; payload: Omit<ErrorLogEntry, 'id'> }
  | { type: 'UPDATE_ERROR_LOG'; payload: ErrorLogEntry }
  | { type: 'DELETE_ERROR_LOG'; payload: string }
  | { type: 'SET_SETTINGS'; payload: Partial<AppSettings> }
  | { type: 'SET_ACTIVE_TAB'; payload: string }
  | { type: 'RESET_ALL' };

const initialState: AppState = {
  profile: DEFAULT_PROFILE,
  schedule: null,
  practiceTests: SAMPLE_PRACTICE_TESTS,
  errorLogs: SAMPLE_ERROR_LOGS,
  settings: DEFAULT_SETTINGS,
  activeTab: 'dashboard',
};

function appReducer(state: AppState, action: AppAction): AppState {
  switch (action.type) {
    case 'SET_PROFILE': {
      const newProfile = { ...state.profile, ...action.payload };
      const newSchedule = generateStudySchedule(newProfile);
      return { ...state, profile: newProfile, schedule: newSchedule };
    }
    case 'SET_SCHEDULE':
      return { ...state, schedule: action.payload };
    case 'TOGGLE_TASK': {
      if (!state.schedule) return state;
      const updatedTasks = state.schedule.tasks.map(task =>
        task.id === action.payload ? { ...task, completed: !task.completed, completedAt: task.completed ? undefined : new Date().toISOString() } : task
      );
      return { ...state, schedule: { ...state.schedule, tasks: updatedTasks } };
    }
    case 'ADD_PRACTICE_TEST': {
      const newTest: PracticeTest = { ...action.payload, id: uuidv4() };
      return { ...state, practiceTests: [...state.practiceTests, newTest].sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()) };
    }
    case 'UPDATE_PRACTICE_TEST':
      return { ...state, practiceTests: state.practiceTests.map(t => t.id === action.payload.id ? action.payload : t) };
    case 'DELETE_PRACTICE_TEST':
      return { ...state, practiceTests: state.practiceTests.filter(t => t.id !== action.payload) };
    case 'ADD_ERROR_LOG': {
      const newLog: ErrorLogEntry = { ...action.payload, id: uuidv4(), reviewCount: 0, mastered: false };
      return { ...state, errorLogs: [newLog, ...state.errorLogs] };
    }
    case 'UPDATE_ERROR_LOG':
      return { ...state, errorLogs: state.errorLogs.map(l => l.id === action.payload.id ? action.payload : l) };
    case 'DELETE_ERROR_LOG':
      return { ...state, errorLogs: state.errorLogs.filter(l => l.id !== action.payload) };
    case 'SET_SETTINGS':
      return { ...state, settings: { ...state.settings, ...action.payload } };
    case 'SET_ACTIVE_TAB':
      return { ...state, activeTab: action.payload };
    case 'RESET_ALL':
      return { ...initialState, schedule: generateStudySchedule(DEFAULT_PROFILE) };
    default:
      return state;
  }
}

const AppContext = createContext<{ state: AppState; dispatch: React.Dispatch<AppAction> } | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(appReducer, initialState);

  useEffect(() => {
    if (state.schedule === null) {
      dispatch({ type: 'SET_SCHEDULE', payload: generateStudySchedule(state.profile) });
    }
  }, []);

  return (
    <AppContext.Provider value={{ state, dispatch }}>
      {children}
    </AppContext.Provider>
  );
}

export function useAppState() {
  const context = useContext(AppContext);
  if (!context) throw new Error('useAppState must be used within AppProvider');
  return context;
}

export function useProfile() {
  const { state, dispatch } = useAppState();
  return {
    profile: state.profile,
    updateProfile: (updates: Partial<UserProfile>) => dispatch({ type: 'SET_PROFILE', payload: updates }),
  };
}

export function useSchedule() {
  const { state, dispatch } = useAppState();
  return {
    schedule: state.schedule,
    toggleTask: (taskId: string) => dispatch({ type: 'TOGGLE_TASK', payload: taskId }),
    progress: state.schedule ? getOverallProgress(state.schedule) : { completed: 0, total: 0, percentage: 0 },
  };
}

export function usePracticeTests() {
  const { state, dispatch } = useAppState();
  return {
    tests: state.practiceTests,
    addTest: (test: Omit<PracticeTest, 'id'>) => dispatch({ type: 'ADD_PRACTICE_TEST', payload: test }),
    updateTest: (test: PracticeTest) => dispatch({ type: 'UPDATE_PRACTICE_TEST', payload: test }),
    deleteTest: (id: string) => dispatch({ type: 'DELETE_PRACTICE_TEST', payload: id }),
  };
}

export function useErrorLogs() {
  const { state, dispatch } = useAppState();
  return {
    logs: state.errorLogs,
    addLog: (log: Omit<ErrorLogEntry, 'id'>) => dispatch({ type: 'ADD_ERROR_LOG', payload: log }),
    updateLog: (log: ErrorLogEntry) => dispatch({ type: 'UPDATE_ERROR_LOG', payload: log }),
    deleteLog: (id: string) => dispatch({ type: 'DELETE_ERROR_LOG', payload: id }),
  };
}

export function useSettings() {
  const { state, dispatch } = useAppState();
  return {
    settings: state.settings,
    updateSettings: (updates: Partial<AppSettings>) => dispatch({ type: 'SET_SETTINGS', payload: updates }),
  };
}

export function useActiveTab() {
  const { state, dispatch } = useAppState();
  return {
    activeTab: state.activeTab,
    setActiveTab: (tab: string) => dispatch({ type: 'SET_ACTIVE_TAB', payload: tab }),
  };
}