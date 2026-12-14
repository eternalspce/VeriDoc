import asyncio

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models import User


async def seed_dev_user() -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(
                User.external_auth_id == "local-development-user"
            )
        )
        user = result.scalar_one_or_none()

        if user is None:
            user = User(
                external_auth_id="local-development-user",
                email="developer@veridoc.local",
                display_name="VeriDoc Developer",
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

            print("Development user created.")
        else:
            print("Development user already exists.")

        print(f"User ID: {user.id}")


if __name__ == "__main__":
    asyncio.run(seed_dev_user())