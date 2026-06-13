-- ============================================================
--  EduSphere Database Initialisation
--  Runs automatically when the postgres container first starts
-- ============================================================

-- Students table: stores enrolled students and their course codes
CREATE TABLE IF NOT EXISTS students (
    id          SERIAL PRIMARY KEY,
    student_id  VARCHAR(20)  NOT NULL,
    course_code VARCHAR(20)  NOT NULL,
    full_name   VARCHAR(100),
    created_at  TIMESTAMP DEFAULT NOW(),
    UNIQUE (student_id, course_code)
);

-- Access logs table: records every authenticated resource access
CREATE TABLE IF NOT EXISTS access_logs (
    id          SERIAL PRIMARY KEY,
    student_id  VARCHAR(20)  NOT NULL,
    course_code VARCHAR(20)  NOT NULL,
    accessed_at TIMESTAMP    NOT NULL,
    served_by   VARCHAR(50)           -- which container instance handled the request
);

-- Index for fast log queries by student
CREATE INDEX IF NOT EXISTS idx_logs_student ON access_logs (student_id);
CREATE INDEX IF NOT EXISTS idx_logs_time    ON access_logs (accessed_at DESC);

-- ── Seed demo data ─────────────────────────────────────────────────────────
INSERT INTO students (student_id, course_code, full_name) VALUES
    ('12345678', '6503SEPA', 'Alice Johnson'),
    ('12345678', '5401COMP', 'Alice Johnson'),
    ('87654321', '6503SEPA', 'Bob Smith'),
    ('11223344', '4402MATH', 'Carol White'),
    ('99887766', '6503SEPA', 'David Lee')
ON CONFLICT DO NOTHING;
