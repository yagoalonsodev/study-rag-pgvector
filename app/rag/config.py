from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "postgresql://rag:rag@db:5432/rag"

    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_chat_model: str = "deepseek-coder:6.7b"

    chunk_size: int = 1000
    chunk_overlap: int = 150
    top_k: int = 5


settings = Settings()
