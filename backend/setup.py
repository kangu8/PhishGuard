from hashlib import sha256

from backend.db import execute, now, token


def issue():
    code = token()
    if not execute(
        "insert or replace into setup select 1,:h,:t where not exists(select 1 from users)",
        h=sha256(code.encode()).hexdigest(),
        t=now() + 600,
    ):
        raise SystemExit("Already configured / Ya configurado")
    return code


if __name__ == "__main__":
    print(issue())
