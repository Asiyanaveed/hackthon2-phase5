"""Run Phase V database migration."""
import os
import sys
from sqlmodel import Session, create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("[ERROR] DATABASE_URL not found in environment")
    exit(1)

print("Running Phase V database migration...")
print(f"Database: {DATABASE_URL.split('@')[1].split('/')[0]}")
print()

# Read migration SQL
migration_file = "src/database/migrations/001_add_phase5_fields.sql"
with open(migration_file, 'r') as f:
    migration_sql = f.read()

# Create engine and run migration
engine = create_engine(DATABASE_URL, echo=False)

try:
    with Session(engine) as session:
        print("Executing migration...")
        print()

        # Execute the entire migration as one transaction
        # PostgreSQL can handle IF NOT EXISTS, so this is idempotent
        try:
            session.exec(text(migration_sql))
            session.commit()
            print("[SUCCESS] Migration completed successfully!")
        except Exception as e:
            # Check if error is about columns already existing
            if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                print("[SKIP] Some columns/indexes already exist (this is normal)")
                session.rollback()

                # Try individual statements for partial migration
                print("Attempting individual statement execution...")
                statements = [s.strip() for s in migration_sql.split(';') if s.strip() and not s.strip().startswith('--')]

                for i, stmt in enumerate(statements, 1):
                    try:
                        session.exec(text(stmt))
                        session.commit()
                        print(f"[OK] Statement {i}/{len(statements)} executed")
                    except Exception as stmt_error:
                        if "already exists" in str(stmt_error).lower() or "duplicate" in str(stmt_error).lower():
                            print(f"[SKIP] Statement {i}/{len(statements)} - already exists")
                            session.rollback()
                        else:
                            print(f"[ERROR] Statement {i}/{len(statements)} failed: {stmt_error}")
                            session.rollback()
            else:
                raise

except Exception as e:
    print(f"\n[ERROR] Migration failed: {e}")
    exit(1)

# Verify the changes
print()
print("Verifying schema changes...")
try:
    with Session(engine) as session:
        # Check if new columns exist
        result = session.exec(text("""
            SELECT column_name, data_type, column_default
            FROM information_schema.columns
            WHERE table_name = 'task'
            AND column_name IN ('priority', 'tags', 'due_date', 'reminder_at', 'recurring_pattern', 'parent_task_id')
            ORDER BY column_name;
        """))

        columns = list(result)

        if len(columns) == 6:
            print(f"[OK] All 6 new columns created successfully:")
            for col in columns:
                print(f"     - {col[0]}: {col[1]} (default: {col[2]})")
        else:
            print(f"[WARNING] Expected 6 columns, found {len(columns)}")

        # Check indexes
        result = session.exec(text("""
            SELECT indexname
            FROM pg_indexes
            WHERE tablename = 'task'
            AND indexname LIKE 'idx_task_%'
            AND indexname IN ('idx_task_priority', 'idx_task_due_date', 'idx_task_reminder_at', 'idx_task_parent_task_id');
        """))

        indexes = list(result)
        print()
        print(f"[OK] Created {len(indexes)} indexes:")
        for idx in indexes:
            print(f"     - {idx[0]}")

except Exception as e:
    print(f"[WARNING] Verification failed: {e}")

print()
print("===========================================")
print("Phase V database migration complete!")
print("===========================================")
print()
print("Next steps:")
print("1. Restart your application to use new fields")
print("2. Test creating tasks with priority, tags, due dates")
print("3. Try the new search and filter endpoints")
