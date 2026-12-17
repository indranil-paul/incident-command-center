from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Incident Command Center"
    environment: str = "development"
    redis_url: str = "redis://localhost:6379/0"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    simulator_url: str = "http://localhost:8001"
    mcp_server_url: str = "http://localhost:8002/mcp"
    database_url: str = (
        "postgresql+psycopg://incident_user:incident_password"
        "@localhost:5432/incident_db"
    )
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
