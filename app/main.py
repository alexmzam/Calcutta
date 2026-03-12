from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import users, teams, auction, market, settlement

# Create all tables on startup (use Alembic for production migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Calcutta Marketplace",
    description=(
        "A Calcutta-style auction and secondary market for March Madness. "
        "Bid on teams, trade equity stakes, and purchase futures and derivatives "
        "priced against the live pot."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(teams.router)
app.include_router(auction.router)
app.include_router(market.router)
app.include_router(settlement.router)


@app.get("/", tags=["health"])
def root():
    return {
        "service": "Calcutta Marketplace",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
