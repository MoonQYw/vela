"""Run: python seed.py"""
import asyncio
from app.services.seed import seed_database

if __name__ == "__main__":
    asyncio.run(seed_database())
