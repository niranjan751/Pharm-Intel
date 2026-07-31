from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    MYSQL_URL: str = "mysql+aiomysql://root:niranjan@localhost:3306/pharmacy_intelligence"

    # Security
    SECRET_KEY: str = "CHANGE_ME_TO_A_RANDOM_64_CHAR_HEX_STRING"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # Tally
    TALLY_HOST: str = "http://localhost:9000"
    TALLY_COMPANY_NAME: str = "MyPharmacy"

    # Twilio
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+9344138696"
    TWILIO_SMS_FROM: str = ""

    # App
    APP_NAME: str = "Pharmacy Intelligence"
    ENVIRONMENT: str = "development"
    FRONTEND_ORIGIN: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
