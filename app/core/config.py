from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Distributed URL Shortener"
    base_url: str = "http://localhost:8000"
    database_url: str
    short_code_length: int = 7
    short_code_max_retries: int = 5
    redis_node_urls: list[str] = []
    default_cache_ttl: int = 86400
    consistent_hash_virtual_nodes: int = 100
    jwt_secret: str = "default_insecure_secret_key"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 10080  # 7 days

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()