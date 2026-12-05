import { UserProfile, StudyPhase, StudyTask, StudySchedule, SAT_CATEGORIES } from '../types';
import { calculateTimeline, getDayDate, formatWeekRange, CURRENT_DATE } from './dateUtils';
import { v4 as uuidv4 } from 'uuid';

const PHASE_DEFINITIONS: Omit<StudyPhase, 'startWeek' | 'endWeek'>[] = [
  {
    id: 'diagnostic',
    name: 'Diagnostic & Foundations',
    description: 'Take a full diagnostic test, identify strengths/weaknesses, and build foundational knowledge',
    color: '#3B82F6',
    focusAreas: ['Full diagnostic test', 'Weakness analysis', 'Basic concept review', 'Test format familiarization'],
  },
  {
    id: 'core-mastery',
    name: 'Core Concept Mastery',
    description: 'Deep dive into all SAT topics with focused practice and concept building',
    color: '#10B981',
    focusAreas: ['Reading & Writing: All 4 domains', 'Math: All 4 domains', 'Desmos calculator mastery', 'Strategy development'],
  },
  {
    id: 'timed-drills',
    name: 'Timed Section Drills',
    description: 'Build speed and accuracy with timed practice sections',
    color: '#F59E0B',
    focusAreas: ['Timed RW sections', 'Timed Math sections', 'Pacing strategies', 'Mixed practice sets'],
  },
  {
    id: 'full-practice',
    name: 'Full-Length Practice & Review',
    description: 'Take official Bluebook practice tests and review thoroughly',
    color: '#EF4444',
    focusAreas: ['Official practice tests', 'Deep error analysis', 'Final strategy polish', 'Test day simulation'],
  },
];

const RW_TOPICS = Object.entries(SAT_CATEGORIES.rw).map(([key, label]) => ({ key, label }));
const MATH_TOPICS = Object.entries(SAT_CATEGORIES.math).map(([key, label]) => ({ key, label }));

function generatePhaseTasks(
  phase: StudyPhase,
  profile: UserProfile,
  tasksPerWeek: number
): StudyTask[] {
  const tasks: StudyTask[] = [];
  const totalWeeks = phase.endWeek - phase.startWeek + 1;
  const rwGap = profile.targetScore.readingWriting - profile.baselineScore.readingWriting;
  const mathGap = profile.targetScore.math - profile.baselineScore.math;
  const rwPriority = rwGap > mathGap ? 'rw' : 'math';
  
  for (let week = phase.startWeek; week <= phase.endWeek; week++) {
    const weekTasks = Math.min(tasksPerWeek, 7);
    
    for (let day = 0; day < weekTasks; day++) {
      let category: StudyTask['category'] = 'rw';
      let subcategory = '';
      let title = '';
      let description = '';
      let estimatedHours = profile.weeklyHours / weekTasks;
      
      switch (phase.id) {
        case 'diagnostic':
          if (week === phase.startWeek && day === 0) {
            category = 'practice';
            subcategory = 'diagnostic';
            title = 'Full Diagnostic Test (Bluebook)';
            description = 'Take a complete timed practice test to establish baseline';
            estimatedHours = 3;
          } else if (week === phase.startWeek && day === 1) {
            category = 'review';
            subcategory = 'analysis';
            title = 'Diagnostic Review & Error Analysis';
            description = 'Review every missed question, categorize mistakes, identify patterns';
            estimatedHours = 2;
          } else {
            const topicIdx = (day - 2) % (RW_TOPICS.length + MATH_TOPICS.length);
            if (topicIdx < RW_TOPICS.length) {
              category = 'rw';
              subcategory = RW_TOPICS[topicIdx].key;
              title = `RW Foundations: ${RW_TOPICS[topicIdx].label}`;
              description = `Review core concepts and practice basic questions for ${RW_TOPICS[topicIdx].label}`;
            } else {
              const mathIdx = topicIdx - RW_TOPICS.length;
              category = 'math';
              subcategory = MATH_TOPICS[mathIdx].key;
              title = `Math Foundations: ${MATH_TOPICS[mathIdx].label}`;
              description = `Review core concepts and practice basic questions for ${MATH_TOPICS[mathIdx].label}`;
            }
            estimatedHours = 1.5;
          }
          break;
          
        case 'core-mastery':
          const topicCycle = (week - phase.startWeek) * weekTasks + day;
          const isRW = topicCycle % 2 === 0 || rwPriority === 'rw';
          
          if (isRW) {
            const topicIdx = Math.floor(topicCycle / 2) % RW_TOPICS.length;
            category = 'rw';
            subcategory = RW_TOPICS[topicIdx].key;
            title = `RW Mastery: ${RW_TOPICS[topicIdx].label}`;
            description = `Deep practice and strategy for ${RW_TOPICS[topicIdx].label} - focus on ${phase.focusAreas[0]}`;
          } else {
            const topicIdx = Math.floor(topicCycle / 2) % MATH_TOPICS.length;
            category = 'math';
            subcategory = MATH_TOPICS[topicIdx].key;
            title = `Math Mastery: ${MATH_TOPICS[topicIdx].label}`;
            description = `Deep practice and strategy for ${MATH_TOPICS[topicIdx].label} - include Desmos techniques`;
          }
          estimatedHours = profile.weeklyHours / weekTasks * 1.2;
          break;
          
        case 'timed-drills':
          if (day % 3 === 0) {
            category = 'rw';
            subcategory = 'timed-section';
            title = 'Timed RW Section Practice';
            description = 'Complete a full RW section under timed conditions (64 min)';
            estimatedHours = 1.5;
          } else if (day % 3 === 1) {
            category = 'math';
            subcategory = 'timed-section';
            title = 'Timed Math Section Practice';
            description = 'Complete a full Math section under timed conditions (70 min)';
            estimatedHours = 1.5;
          } else {
            category = 'review';
            subcategory = 'error-analysis';
            title = 'Section Review & Error Log';
            description = 'Review timed sections, log errors, identify patterns';
            estimatedHours = 1;
          }
          break;
          
        case 'full-practice':
          if (day === 0 && week % 2 === 0) {
            category = 'practice';
            subcategory = 'full-test';
            const testNum = Math.floor((week - phase.startWeek) / 2) + 1;
            title = `Bluebook Practice Test #${testNum}`;
            description = 'Take a full official practice test under real conditions';
            estimatedHours = 3.5;
          } else if (day === 1 && week % 2 === 0) {
            category = 'review';
            subcategory = 'full-test-review';
            title = `Practice Test #${Math.floor((week - phase.startWeek) / 2) + 1} Deep Review`;
            description = 'Thorough review of every question, update error log, plan final week';
            estimatedHours = 3;
          } else {
            const isRW = day % 2 === 0;
            category = isRW ? 'rw' : 'math';
            subcategory = isRW ? 'final-polish' : 'final-polish';
            title = isRW ? 'RW Final Polish' : 'Math Final Polish';
            description = `Targeted review of weakest areas, strategy refinement`;
            estimatedHours = 1.5;
          }
          break;
      }
      
      tasks.push({
        id: uuidv4(),
        phaseId: phase.id,
        week,
        day,
        title,
        description,
        category,
        subcategory,
        estimatedHours,
        completed: false,
      });
    }
  }
  
  return tasks;
}

export function generateStudySchedule(profile: UserProfile): StudySchedule {
  const timeline = calculateTimeline(profile.examDate);
  const totalWeeks = timeline.totalWeeks;
  
  const phaseWeights = [1, 3, 2, 2];
  const totalWeight = phaseWeights.reduce((a, b) => a + b, 0);
  
  const phases: StudyPhase[] = PHASE_DEFINITIONS.map((def, i) => {
    const startWeek = i === 0 ? 0 : phases[i - 1].endWeek + 1;
    const weight = phaseWeights[i];
    const phaseWeeks = Math.max(1, Math.round((totalWeeks * weight) / totalWeight));
    const endWeek = Math.min(startWeek + phaseWeeks - 1, totalWeeks - 1);
    
    return {
      ...def,
      startWeek,
      endWeek,
    };
  });
  
  const tasksPerWeek = Math.max(3, Math.min(6, Math.ceil(profile.weeklyHours / 1.5)));
  
  const allTasks: StudyTask[] = [];
  for (const phase of phases) {
    allTasks.push(...generatePhaseTasks(phase, profile, tasksPerWeek));
  }
  
  return {
    phases,
    tasks: allTasks,
    totalWeeks,
    totalDays: timeline.totalDays,
    startDate: timeline.formattedStart,
    endDate: timeline.formattedEnd,
  };
}

export function getTasksForWeek(schedule: StudySchedule, weekIndex: number): StudyTask[] {
  return schedule.tasks.filter(t => t.week === weekIndex);
}

export function getTasksForDay(schedule: StudySchedule, weekIndex: number, dayIndex: number): StudyTask[] {
  return schedule.tasks.filter(t => t.week === weekIndex && t.day === dayIndex);
}

export function getWeekProgress(schedule: StudySchedule, weekIndex: number) {
  const weekTasks = getTasksForWeek(schedule, weekIndex);
  if (weekTasks.length === 0) return { completed: 0, total: 0, percentage: 0 };
  const completed = weekTasks.filter(t => t.completed).length;
  return {
    completed,
    total: weekTasks.length,
    percentage: Math.round((completed / weekTasks.length) * 100),
  };
}

export function getOverallProgress(schedule: StudySchedule) {
  if (schedule.tasks.length === 0) return { completed: 0, total: 0, percentage: 0 };
  const completed = schedule.tasks.filter(t => t.completed).length;
  return {
    completed,
    total: schedule.tasks.length,
    percentage: Math.round((completed / schedule.tasks.length) * 100),
  };
}