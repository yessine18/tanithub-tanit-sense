from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    PROJECT_NAME: str = "Tanit-Sense"
    VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    # Local default binds strictly to loopback interface (prevents CWE-605 / Bandit B104).
    # Containerized production overrides this to 0.0.0.0 via environment variables.
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000
    SECRET_KEY: str = Field(
        default="dev-secret-key-replace-in-production-64chars-min-length-required"
    )
    API_V1_STR: str = "/api/v1"
    CORS_ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:8000", "http://127.0.0.1:8000"]
    )
    ENABLE_DEMO_AUTH: bool = True
    DEMO_TOKEN_TTL_SECONDS: int = Field(default=1800, ge=300, le=3600)
    ENABLE_POC_WORKFLOW_INPUTS: bool = True
    ENABLE_POC_PLATFORM_FORECAST: bool = True
    ENABLE_POC_EXTERNAL_MARKET_EVIDENCE: bool = True

    # Multi-Tenant Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://tanitsense_app:change-me-secure-password@localhost:5432/tanitsense_db"
    )

    # Redis Cache & Broker
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    READINESS_TIMEOUT_SECONDS: float = Field(default=2.0, gt=0.0, le=10.0)
    WORKFLOW_RATE_LIMIT_REQUESTS: int = Field(default=10, ge=1, le=100)
    WORKFLOW_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=10, le=3600)

    # Ingestion Directories
    DATA_INTAKE_DIR: str = "data/intake"
    DATA_PROCESSED_DIR: str = "data/processed"
    DATA_QUARANTINE_DIR: str = "data/quarantine"
    BI_RESULTS_DIR: str = "data/intake/bi_results"

    # Upstream Integrations
    TANITHUB_B2B_API_URL: str = "https://b2b.tanithub.com/api/v1"
    ZENLOGISTIQUES_API_URL: str = "https://logistics.tanithub.com/api/v1"

    # DGX Spark AI Inference
    DGX_SPARK_VLLM_URL: str = "http://10.100.0.2:8000/v1"
    DGX_SPARK_TIMEOUT_MS: int = 5000
    DGX_MODEL_NAME: str = "Qwen/Qwen2.5-7B-Instruct"

    # Replenishment Policy Defaults
    DEFAULT_SERVICE_LEVEL_Z: float = 1.645  # 95% service level
    MAX_PROMOTION_TIER_JUMP_FACTOR: float = 1.5
    MIN_RESTOCK_CONFIDENCE_THRESHOLD: float = 0.60


settings = Settings()
