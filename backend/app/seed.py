from sqlalchemy import select

from app.database import SessionLocal
from app.models import Milestone, Offer

OFFERS = [
    (
        "Puzzle Adventure",
        "Solve enchanted puzzles and restore color to a mysterious floating world.",
        "Puzzle",
        [("level_1", 1, 50), ("level_5", 5, 150), ("level_10", 10, 300)],
    ),
    (
        "Racing Challenge",
        "Tune your virtual racer, win circuits, and climb the rookie league.",
        "Racing",
        [("race_1", 1, 75), ("race_5", 5, 225), ("league_2", 10, 450)],
    ),
    (
        "Strategy Kingdom",
        "Build a thriving city and guide your alliance through tactical campaigns.",
        "Strategy",
        [("keep_2", 2, 100), ("keep_6", 6, 350), ("keep_12", 12, 700)],
    ),
    (
        "Trivia Master",
        "Test your knowledge across science, culture, sport, and history.",
        "Trivia",
        [("quiz_3", 3, 60), ("quiz_10", 10, 180), ("streak_7", 20, 400)],
    ),
    (
        "Fitness Quest",
        "Complete virtual wellness check-ins and build a consistent movement streak.",
        "Lifestyle",
        [("day_1", 1, 40), ("day_7", 7, 180), ("day_21", 21, 500)],
    ),
    (
        "Learning Challenge",
        "Finish bite-sized lessons and demonstrate new skills through quizzes.",
        "Learning",
        [("lesson_1", 1, 50), ("lesson_5", 5, 200), ("course_complete", 12, 600)],
    ),
]


def seed() -> None:
    with SessionLocal() as db:
        for title, description, category, milestones in OFFERS:
            offer = db.scalar(select(Offer).where(Offer.title == title))
            if not offer:
                offer = Offer(
                    title=title,
                    description=description,
                    category=category,
                    image_url=f"/offer-art/{title.lower().replace(' ', '-')}.svg",
                )
                db.add(offer)
                db.flush()
            existing = set(db.scalars(select(Milestone.name).where(Milestone.offer_id == offer.id)))
            for name, level, coins in milestones:
                if name not in existing:
                    db.add(
                        Milestone(
                            offer_id=offer.id, name=name, target_level=level, reward_coins=coins
                        )
                    )
        db.commit()
    print("RewardFlow demo offers are ready.")


if __name__ == "__main__":
    seed()
