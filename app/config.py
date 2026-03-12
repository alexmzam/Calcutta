from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://calcutta:calcutta@localhost:5432/calcutta"
    secret_key: str = "change-me-in-production"
    environment: str = "development"

    # Payout structure: keys are finishing positions (round names), values are pot share (0-1)
    payout_structure: dict = {
        "champion": 0.40,
        "runner_up": 0.20,
        "final_four": 0.10,   # each of 2 teams = 0.20 total
        "elite_eight": 0.05,  # each of 4 teams = 0.20 total
    }

    model_config = {"env_file": ".env"}


settings = Settings()
