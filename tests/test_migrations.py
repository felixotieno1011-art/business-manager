import os, subprocess, sys, tempfile

def test_migrations_match_models():
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tempfile.mkdtemp()}/m.db"}
    for command in (["upgrade", "head"], ["check"]):
        r = subprocess.run([sys.executable, "-m", "alembic", *command],
                           env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
