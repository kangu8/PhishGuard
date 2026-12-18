from alembic import op

revision = "001"
down_revision = None


def upgrade():
    for statement in [
        "\n CREATE TABLE users(name TEXT PRIMARY KEY, credential TEXT NOT NULL, role TEXT NOT NULL)",
        "\n CREATE TABLE sessions(hash TEXT PRIMARY KEY,name TEXT REFERENCES users ON DELETE CASCADE,expires INTEGER)",
        "\n CREATE TABLE setup(id INTEGER PRIMARY KEY, hash TEXT,expires INTEGER)",
        "\n CREATE TABLE jobs(id TEXT PRIMARY KEY,owner TEXT REFERENCES users,created INTEGER, format TEXT,size INTEGER,sha256 TEXT,status TEXT,attempt INTEGER DEFAULT 0,deadline INTEGER,result TEXT,engine TEXT DEFAULT '0.1',ruleset TEXT DEFAULT 'v1')",
        "\n CREATE TABLE shares(job TEXT REFERENCES jobs ON DELETE CASCADE,name TEXT REFERENCES users ON DELETE CASCADE,PRIMARY KEY(job,name))",
        "\n CREATE TABLE audit(actor TEXT,action TEXT,created INTEGER)",
        "\n CREATE TABLE settings(days INTEGER)",
        "\n INSERT INTO settings VALUES(30)\n ",
    ]:
        op.execute(statement.strip())
