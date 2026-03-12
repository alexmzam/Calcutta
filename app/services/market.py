"""
Secondary market service — handles post-auction trading of all asset types.

Supports:
  - EQUITY listing: owner lists a partial stake for sale
  - SPLIT: P2P direct sale of partial stake
  - BUYBACK: owner reclaims a partial stake from the market pot
  - FUTURE: purchase a contract that pays face_value if team reaches target_round
  - DERIVATIVE: options-style contract on reaching a round, priced by the engine
"""

import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.asset import Asset, AssetType, AssetStatus
from app.models.ownership import Ownership
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.models.team import Team
from app.services.pricing import (
    market_price_for_team,
    price_future,
    price_derivative,
    get_market_summary,
)


def _get_claimed_pot(db: Session) -> float:
    rows = db.query(Ownership.cost_basis).all()
    return sum(float(r[0]) for r in rows)


def _get_total_pot(db: Session) -> float:
    return _get_claimed_pot(db)


def list_asset(db: Session, owner_id: uuid.UUID, payload) -> Asset:
    """
    Owner lists an asset for sale on the secondary market.
    Validates that the owner actually holds enough stake to list.
    """
    owner = db.get(User, owner_id)
    if not owner:
        raise HTTPException(status_code=404, detail="Owner not found")

    team = db.get(Team, payload.team_id)
    if not team or team.eliminated:
        raise HTTPException(status_code=400, detail="Team not found or eliminated")

    # For equity-type assets, verify stake availability
    if payload.asset_type in (AssetType.EQUITY, AssetType.SPLIT, AssetType.BUYBACK):
        ownership = db.query(Ownership).filter_by(user_id=owner_id, team_id=payload.team_id).first()
        if not ownership or float(ownership.stake) < payload.stake:
            raise HTTPException(status_code=400, detail="Insufficient stake to list")

    # Determine ask price if not provided
    total_pot = _get_total_pot(db)
    claimed_pot = _get_claimed_pot(db)

    if payload.ask_price is not None:
        ask_price = payload.ask_price
    elif payload.asset_type in (AssetType.EQUITY, AssetType.SPLIT, AssetType.BUYBACK):
        # Price proportional to stake
        full_price = market_price_for_team(team, total_pot, claimed_pot)
        ask_price = full_price * payload.stake
    elif payload.asset_type == AssetType.FUTURE:
        ask_price = price_future(team, payload.target_round, payload.face_value)
    elif payload.asset_type == AssetType.DERIVATIVE:
        # Default: derivative pays 5% of pot if team reaches target_round
        ask_price = price_derivative(team, payload.target_round, total_pot, payout_share=0.05)
    else:
        raise HTTPException(status_code=400, detail="Unknown asset type")

    asset = Asset(
        asset_type=payload.asset_type,
        status=AssetStatus.LISTED,
        team_id=payload.team_id,
        owner_id=owner_id,
        stake=payload.stake,
        ask_price=ask_price,
        target_round=payload.target_round,
        face_value=payload.face_value,
        description=payload.description,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def purchase_asset(db: Session, asset_id: uuid.UUID, buyer_id: uuid.UUID) -> Asset:
    """
    Buyer purchases a listed asset.
    Handles ownership transfer and transaction recording for all asset types.
    """
    asset = db.get(Asset, asset_id)
    if not asset or asset.status != AssetStatus.LISTED:
        raise HTTPException(status_code=404, detail="Asset not available")

    buyer = db.get(User, buyer_id)
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer not found")

    price = float(asset.ask_price)
    if float(buyer.balance) < price:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    seller = db.get(User, asset.owner_id)

    # Deduct from buyer
    buyer.balance = float(buyer.balance) - price

    if asset.asset_type in (AssetType.EQUITY, AssetType.SPLIT):
        _transfer_stake(db, asset, buyer_id, seller, price)
        txn_type = TransactionType.MARKET_BUY

    elif asset.asset_type == AssetType.BUYBACK:
        _execute_buyback(db, asset, seller, price)
        txn_type = TransactionType.BUYBACK

    elif asset.asset_type == AssetType.FUTURE:
        # Buyer acquires the future contract; ownership stays with the asset record
        asset.owner_id = buyer_id
        txn_type = TransactionType.FUTURE_PURCHASE

    elif asset.asset_type == AssetType.DERIVATIVE:
        asset.owner_id = buyer_id
        txn_type = TransactionType.DERIVATIVE_PURCHASE

    else:
        raise HTTPException(status_code=400, detail="Unknown asset type")

    # Credit seller (not applicable for buybacks which return to pot)
    if seller and asset.asset_type not in (AssetType.BUYBACK,):
        seller.balance = float(seller.balance) + price

    asset.status = AssetStatus.SOLD

    # Buyer transaction
    db.add(Transaction(
        transaction_type=txn_type,
        user_id=buyer_id,
        team_id=asset.team_id,
        asset_id=asset.id,
        amount=-price,
        stake=asset.stake,
        notes=f"Purchased {asset.asset_type} asset for {asset.team_id}",
    ))

    # Seller transaction
    if seller and asset.asset_type not in (AssetType.BUYBACK,):
        db.add(Transaction(
            transaction_type=txn_type,
            user_id=seller.id,
            team_id=asset.team_id,
            asset_id=asset.id,
            amount=price,
            stake=asset.stake,
            notes=f"Sold {asset.asset_type} asset for {asset.team_id}",
        ))

    db.commit()
    db.refresh(asset)
    return asset


def _transfer_stake(db: Session, asset: Asset, buyer_id: uuid.UUID, seller, price: float):
    """Move stake from seller to buyer."""
    stake = float(asset.stake)

    # Reduce seller stake
    seller_ownership = db.query(Ownership).filter_by(user_id=seller.id, team_id=asset.team_id).first()
    if not seller_ownership or float(seller_ownership.stake) < stake:
        raise HTTPException(status_code=400, detail="Seller no longer holds sufficient stake")
    seller_ownership.stake = float(seller_ownership.stake) - stake
    seller_ownership.cost_basis = max(0.0, float(seller_ownership.cost_basis) - price)

    # Increase or create buyer ownership
    buyer_ownership = db.query(Ownership).filter_by(user_id=buyer_id, team_id=asset.team_id).first()
    if buyer_ownership:
        buyer_ownership.stake = float(buyer_ownership.stake) + stake
        buyer_ownership.cost_basis = float(buyer_ownership.cost_basis) + price
    else:
        db.add(Ownership(
            user_id=buyer_id,
            team_id=asset.team_id,
            stake=stake,
            cost_basis=price,
        ))


def _execute_buyback(db: Session, asset: Asset, seller, price: float):
    """
    Buyback: owner reclaims stake from the market.
    The price paid re-enters the pot (modeled by reducing seller cost_basis).
    """
    stake = float(asset.stake)
    ownership = db.query(Ownership).filter_by(user_id=seller.id, team_id=asset.team_id).first()
    if not ownership or float(ownership.stake) < stake:
        raise HTTPException(status_code=400, detail="Seller does not hold enough stake for buyback")
    # Reclaim the stake back into the owner's record (no change to ownership total,
    # but the price paid goes back into the pot — represented by increased cost_basis)
    ownership.cost_basis = float(ownership.cost_basis) + price


def get_listed_assets(db: Session, team_id: uuid.UUID | None = None) -> list[Asset]:
    q = db.query(Asset).filter(Asset.status == AssetStatus.LISTED)
    if team_id:
        q = q.filter(Asset.team_id == team_id)
    return q.all()
