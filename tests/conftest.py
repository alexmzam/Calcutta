"""
Shared pytest fixtures.

Uses an in-memory SQLite database so tests run without Postgres.
SQLAlchemy's UUID type falls back to String on SQLite, which is fine for tests.

Two DB strategies:
  - `db_with_bracket`  – session-scoped, read-only, 64 teams loaded once
  - `fresh_db`         – function-scoped, brand-new engine per test;
                          use for any test that calls service code which
                          calls db.commit() and mutates shared state
"""

import uuid as _uuid

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.team import Team
from app.models.user import User
from app.models.ownership import Ownership
from tests.bracket_data import BRACKET


# ── Shared read-only engine & session ────────────────────────────────────────

@pytest.fixture(scope="session")
def engine():
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(eng, "connect")
    def set_sqlite_pragma(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(bind=eng)
    return eng


@pytest.fixture(scope="session")
def SessionFactory(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="session")
def db_with_bracket(SessionFactory):
    """Session pre-loaded with all 64 teams – shared, read-only."""
    db = SessionFactory()
    teams = [Team(**t) for t in BRACKET]
    db.add_all(teams)
    db.commit()
    yield db
    db.close()


# ── Isolated engine per test (for mutation / settlement tests) ────────────────

@pytest.fixture()
def fresh_db():
    """
    Completely isolated in-memory SQLite DB created fresh for each test.
    All 64 bracket teams are loaded.  The engine is disposed after the test,
    so committed state never leaks between tests.
    """
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng, autocommit=False, autoflush=False)
    db = Session()
    db.add_all([Team(**t) for t in BRACKET])
    db.commit()
    yield db
    db.close()
    eng.dispose()


# ── Convenience read-only fixtures ───────────────────────────────────────────

@pytest.fixture(scope="session")
def all_teams(db_with_bracket):
    return db_with_bracket.query(Team).order_by(Team.region, Team.seed).all()


@pytest.fixture(scope="session")
def one_seeds(db_with_bracket):
    return db_with_bracket.query(Team).filter(Team.seed == 1).order_by(Team.region).all()


@pytest.fixture(scope="session")
def sixteen_seeds(db_with_bracket):
    return db_with_bracket.query(Team).filter(Team.seed == 16).order_by(Team.region).all()


# ── Auction-state fixture ─────────────────────────────────────────────────────

@pytest.fixture()
def db_with_auction(fresh_db):
    """
    Fresh DB with a small auction already settled:
      - Alice   owns 100 % of UConn   for $4 000
      - Bob     owns 100 % of Purdue  for $3 200
      - Charlie owns 100 % of Houston for $3 000
    Total pot = $10 200.

    Built on `fresh_db` so each test gets a clean slate.
    """
    db = fresh_db
    # Unique suffix prevents any cross-test UNIQUE constraint collision
    sfx = _uuid.uuid4().hex[:8]

    alice   = User(username=f"alice_{sfx}",   email=f"alice_{sfx}@example.com",   balance=10_000)
    bob     = User(username=f"bob_{sfx}",     email=f"bob_{sfx}@example.com",     balance=10_000)
    charlie = User(username=f"charlie_{sfx}", email=f"charlie_{sfx}@example.com", balance=10_000)
    db.add_all([alice, bob, charlie])
    db.flush()

    uconn   = db.query(Team).filter_by(name="UConn").first()
    purdue  = db.query(Team).filter_by(name="Purdue").first()
    houston = db.query(Team).filter_by(name="Houston").first()

    alice.balance   -= 4_000
    bob.balance     -= 3_200
    charlie.balance -= 3_000

    db.add_all([
        Ownership(user_id=alice.id,   team_id=uconn.id,   stake=1.0, cost_basis=4_000),
        Ownership(user_id=bob.id,     team_id=purdue.id,  stake=1.0, cost_basis=3_200),
        Ownership(user_id=charlie.id, team_id=houston.id, stake=1.0, cost_basis=3_000),
    ])
    db.commit()
    return db   # fresh_db teardown disposes engine
