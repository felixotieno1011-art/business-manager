from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/db.py", "engine = create_engine(settings.database_url)",
     'url = settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)\n'
     'engine = create_engine(url, pool_pre_ping=True)')
p = Path("tests/conftest.py")
s = p.read_text()
if "TEST_DATABASE_URL" not in s:
    s = s.replace('os.environ["DATABASE_URL"] = ', 'os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or ')
    p.write_text(s)
r = Path("requirements.txt")
if "psycopg" not in r.read_text():
    r.write_text(r.read_text().rstrip() + "\npsycopg[binary]\n")
print("Updated")
