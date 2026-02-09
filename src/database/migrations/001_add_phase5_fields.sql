-- Phase V: Add advanced task management fields
-- This migration adds priority, tags, due dates, reminders, and recurring task support

ALTER TABLE task
ADD COLUMN IF NOT EXISTS priority VARCHAR(20) DEFAULT 'medium',
ADD COLUMN IF NOT EXISTS tags VARCHAR(500) DEFAULT '',
ADD COLUMN IF NOT EXISTS due_date TIMESTAMP,
ADD COLUMN IF NOT EXISTS reminder_at TIMESTAMP,
ADD COLUMN IF NOT EXISTS recurring_pattern VARCHAR(100),
ADD COLUMN IF NOT EXISTS parent_task_id INTEGER;

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_task_priority ON task(priority);
CREATE INDEX IF NOT EXISTS idx_task_due_date ON task(due_date);
CREATE INDEX IF NOT EXISTS idx_task_reminder_at ON task(reminder_at);
CREATE INDEX IF NOT EXISTS idx_task_parent_task_id ON task(parent_task_id);

-- Add comment for documentation
COMMENT ON COLUMN task.priority IS 'Task priority: low, medium, high, urgent';
COMMENT ON COLUMN task.tags IS 'Comma-separated tags for task categorization';
COMMENT ON COLUMN task.due_date IS 'Due date for task completion';
COMMENT ON COLUMN task.reminder_at IS 'When to trigger a reminder for this task';
COMMENT ON COLUMN task.recurring_pattern IS 'Cron expression for recurring tasks';
COMMENT ON COLUMN task.parent_task_id IS 'Reference to parent task for recurring instances';
