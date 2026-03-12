import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.team import Team
from app.schemas.team import TeamCreate, TeamRead, TeamUpdate

router = APIRouter(prefix="/teams", tags=["teams"])


@router.post("/", response_model=TeamRead, status_code=201)
def create_team(payload: TeamCreate, db: Session = Depends(get_db)):
    team = Team(**payload.model_dump())
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.post("/bulk", response_model=list[TeamRead], status_code=201)
def create_teams_bulk(payload: list[TeamCreate], db: Session = Depends(get_db)):
    """Seed all tournament teams at once."""
    teams = [Team(**t.model_dump()) for t in payload]
    db.add_all(teams)
    db.commit()
    for t in teams:
        db.refresh(t)
    return teams


@router.get("/", response_model=list[TeamRead])
def list_teams(region: str | None = None, eliminated: bool | None = None, db: Session = Depends(get_db)):
    q = db.query(Team)
    if region:
        q = q.filter(Team.region == region)
    if eliminated is not None:
        q = q.filter(Team.eliminated == eliminated)
    return q.order_by(Team.seed).all()


@router.get("/{team_id}", response_model=TeamRead)
def get_team(team_id: uuid.UUID, db: Session = Depends(get_db)):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


@router.patch("/{team_id}", response_model=TeamRead)
def update_team(team_id: uuid.UUID, payload: TeamUpdate, db: Session = Depends(get_db)):
    """Update odds, current round, or elimination status."""
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(team, field, value)

    db.commit()
    db.refresh(team)
    return team
