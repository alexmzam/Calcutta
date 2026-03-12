import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.team import TeamRead
from app.services import settlement as settlement_svc

router = APIRouter(prefix="/settlement", tags=["settlement"])


@router.post("/advance/{team_id}")
def advance_team(team_id: uuid.UUID, new_round: int, db: Session = Depends(get_db)):
    """
    Advance a team to a new round.
    Triggers settlement of any futures/derivatives targeting that round.
    """
    team = settlement_svc.advance_round(db, team_id, new_round)
    return {"team": team.name, "current_round": team.current_round}


@router.post("/eliminate/{team_id}")
def eliminate_team(team_id: uuid.UUID, db: Session = Depends(get_db)):
    """
    Eliminate a team from the tournament.
    Expires open assets and distributes payout to equity holders if applicable.
    """
    return settlement_svc.eliminate_team(db, team_id)


@router.post("/champion/{team_id}")
def declare_champion(team_id: uuid.UUID, db: Session = Depends(get_db)):
    """
    Declare the tournament champion.
    Distributes the champion share of the pot to equity holders.
    """
    return settlement_svc.declare_champion(db, team_id)
