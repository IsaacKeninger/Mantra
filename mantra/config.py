from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    strava_client_id: str
    strava_client_secret: str
    strava_redirect_uri: str = "http://localhost:8000/auth/callback"
    strava_verify_token: str = "change-me"
    database_url: str
    sqs_queue_url: str
    aws_region: str = "us-east-2"

settings = Settings()