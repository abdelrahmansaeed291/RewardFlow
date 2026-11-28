from sqlalchemy import select

from app.database import SessionLocal
from app.models import ChallengeQuestion, Milestone, Offer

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

CHALLENGES = {
    "Puzzle Adventure": {
        "level_1": (
            "Which number comes next in the pattern 2, 4, 8, 16, ...?",
            ["20", "24", "32", "34"],
            2,
        ),
        "level_5": (
            "I speak without a mouth and answer when you call. What am I?",
            ["A shadow", "An echo", "The wind", "A clock"],
            1,
        ),
        "level_10": (
            "Complete the sequence: 1, 1, 2, 3, 5, 8, ...",
            ["11", "13", "15", "16"],
            1,
        ),
    },
    "Racing Challenge": {
        "race_1": (
            "What is the safest way to approach a sharp corner at speed?",
            [
                "Brake before turning",
                "Accelerate through it",
                "Turn first, then brake",
                "Close your eyes",
            ],
            0,
        ),
        "race_5": (
            "Why do wet-weather racing tires have deep grooves?",
            ["To add weight", "To look faster", "To move water away", "To heat the brakes"],
            2,
        ),
        "league_2": (
            "A 20-lap race starts with fuel for 8 laps. Each pit stop fully refuels. What is the minimum number of stops?",
            ["1", "2", "3", "4"],
            1,
        ),
    },
    "Strategy Kingdom": {
        "keep_2": (
            "Your village is low on food and wood. Citizens are hungry. What should you secure first?",
            ["Decorations", "Food", "A larger palace", "Festival banners"],
            1,
        ),
        "keep_6": (
            "An opponent relies on heavy cavalry. Which unit is the strongest counter?",
            ["Unarmored scouts", "Siege carts", "Spearmen", "Merchants"],
            2,
        ),
        "keep_12": (
            "Your kingdom earns 120 resources per minute and spends 90. How many resources are gained after 10 minutes?",
            ["200", "300", "900", "1,200"],
            1,
        ),
    },
    "Trivia Master": {
        "quiz_3": (
            "What is the capital city of Australia?",
            ["Sydney", "Melbourne", "Canberra", "Perth"],
            2,
        ),
        "quiz_10": (
            "Which is the largest planet in our solar system?",
            ["Earth", "Jupiter", "Saturn", "Neptune"],
            1,
        ),
        "streak_7": (
            "What is the chemical formula for water?",
            ["H₂O", "CO₂", "O₂", "NaCl"],
            0,
        ),
    },
    "Fitness Quest": {
        "day_1": (
            "What is a sensible way to begin a warm-up?",
            [
                "Maximum effort immediately",
                "Gradual light movement",
                "Skip movement entirely",
                "Hold your breath",
            ],
            1,
        ),
        "day_7": (
            "Which combination generally supports recovery after activity?",
            [
                "Less sleep and no water",
                "Only screen time",
                "Hydration and rest",
                "Another maximum workout",
            ],
            2,
        ),
        "day_21": (
            "Which approach is most likely to build a sustainable movement habit?",
            [
                "Small consistent sessions",
                "One huge session per month",
                "Changing the goal daily",
                "Ignoring recovery",
            ],
            0,
        ),
    },
    "Learning Challenge": {
        "lesson_1": (
            "What does spaced repetition mean?",
            [
                "Studying once for hours",
                "Reviewing at increasing intervals",
                "Never revisiting material",
                "Copying notes without reading",
            ],
            1,
        ),
        "lesson_5": (
            "What is usually the first useful step when debugging a software problem?",
            [
                "Reproduce the problem",
                "Rewrite everything",
                "Ignore the error",
                "Change random settings",
            ],
            0,
        ),
        "course_complete": (
            "Which feedback is most useful for learning?",
            ["Vague and delayed", "Only praise", "Specific and actionable", "Unrelated advice"],
            2,
        ),
    },
}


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
            for name, level, coins in milestones:
                milestone = db.scalar(
                    select(Milestone).where(Milestone.offer_id == offer.id, Milestone.name == name)
                )
                if not milestone:
                    milestone = Milestone(
                        offer_id=offer.id, name=name, target_level=level, reward_coins=coins
                    )
                    db.add(milestone)
                    db.flush()
                prompt, options, correct_option = CHALLENGES[title][name]
                question = db.scalar(
                    select(ChallengeQuestion).where(ChallengeQuestion.milestone_id == milestone.id)
                )
                if not question:
                    question = ChallengeQuestion(milestone_id=milestone.id)
                    db.add(question)
                question.prompt = prompt
                question.options = options
                question.correct_option = correct_option
        db.commit()
    print("RewardFlow demo offers are ready.")


if __name__ == "__main__":
    seed()
