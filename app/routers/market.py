import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.asset import AssetCreate, AssetRead, AssetPurchase
from app.schemas.pricing import MarketSummary
from app.services import market as market_svc
from app.services.pricing import get_market_summary

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/prices", response_model=MarketSummary)
def market_prices(db: Session = Depends(get_db)):
    """
    Live market prices for all active teams.
    Prices are derived from sportsbook odds and adjust with pot pressure.
    """
    return get_market_summary(db)


@router.get("/assets", response_model=list[AssetRead])
def list_assets(team_id: uuid.UUID | None = None, db: Session = Depends(get_db)):
    """List all currently available assets on the secondary market."""
    return market_svc.get_listed_assets(db, team_id=team_id)


@router.post("/assets", response_model=AssetRead, status_code=201)
def list_asset(owner_id: uuid.UUID, payload: AssetCreate, db: Session = Depends(get_db)):
    """
    List a new asset for sale on the secondary market.
    Owner must hold sufficient equity stake for EQUITY/SPLIT/BUYBACK types.
    """
    return market_svc.list_asset(db, owner_id, payload)


@router.post("/assets/{asset_id}/buy", response_model=AssetRead)
def purchase_asset(asset_id: uuid.UUID, payload: AssetPurchase, db: Session = Depends(get_db)):
    """
    Purchase a listed asset.
    Handles ownership transfer, balance deduction, and transaction recording.
    """
    return market_svc.purchase_asset(db, asset_id, payload.buyer_id)
