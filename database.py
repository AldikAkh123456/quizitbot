import aiosqlite

DB_NAME = "quiz.db"


async def init_db():

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute("""
        CREATE TABLE IF NOT EXISTS users(
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        score INTEGER DEFAULT 0,
        xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 1
        )
        """)

        await db.commit()


async def add_user(user_id, username):

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute(
        "INSERT OR IGNORE INTO users (user_id, username) VALUES (?,?)",
        (user_id, username)
        )

        await db.commit()


async def add_score(user_id):

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute(
        "UPDATE users SET score = score + 1 WHERE user_id=?",
        (user_id,)
        )

        await db.commit()


async def add_xp(user_id):

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute(
        "UPDATE users SET xp = xp + 10 WHERE user_id=?",
        (user_id,)
        )

        await db.execute(
        """
        UPDATE users
        SET level = level + 1
        WHERE xp >= level * 100 AND user_id=?
        """,
        (user_id,)
        )

        await db.commit()


async def get_top():

    async with aiosqlite.connect(DB_NAME) as db:

        cursor = await db.execute(
        "SELECT username, score FROM users ORDER BY score DESC LIMIT 10"
        )

        rows = await cursor.fetchall()

        return rows