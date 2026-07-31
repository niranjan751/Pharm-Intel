import sys
import os
import asyncio

# Ensure the app module can be found
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import select
from app.database import init_db, AsyncSessionLocal
from app.models.user import User
from app.utils.security import get_password_hash
import uuid


async def create_user(name, email, password, role="staff"):
    await init_db()
    async with AsyncSessionLocal() as db:
        # Check if user already exists
        result = await db.execute(select(User).where(User.email == email))
        if result.scalars().first():
            print(f"Error: User with email '{email}' already exists.")
            return

        # Create new user
        new_user = User(
            id=str(uuid.uuid4()),
            name=name,
            email=email,
            hashed_password=get_password_hash(password),
            role=role,
            is_active=True,
        )

        db.add(new_user)
        await db.commit()
        print(f"Successfully created user: {name} ({email}) with role: {role}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python add_user.py <name> <email> <password> [role]")
        print('Example: python add_user.py "John Doe" john@example.com mypassword staff')
        sys.exit(1)

    name = sys.argv[1]
    email = sys.argv[2]
    password = sys.argv[3]
    role = sys.argv[4] if len(sys.argv) > 4 else "staff"

    asyncio.run(create_user(name, email, password, role))
