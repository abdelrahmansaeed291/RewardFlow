from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: str


class AuthRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class MilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    target_level: int
    reward_coins: int


class OfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    category: str
    image_url: str | None
    is_active: bool
    milestones: list[MilestoneOut]


class UserOfferOut(BaseModel):
    id: int
    tracking_id: str
    status: str
    started_at: datetime
    offer: OfferOut
    earned_milestone_ids: list[int] = []
    earned_coins: int = 0


class ChallengeStageOut(BaseModel):
    milestone_id: int
    name: str
    reward_coins: int
    prompt: str | None
    options: list[str]
    earned: bool
    unlocked: bool
    attempts: int


class ChallengeOut(BaseModel):
    participation_id: int
    offer_title: str
    earned_coins: int
    total_coins: int
    completed: bool
    stages: list[ChallengeStageOut]


class ChallengeAnswer(BaseModel):
    selected_option: int = Field(ge=0, le=20)


class ChallengeAnswerResult(BaseModel):
    correct: bool
    status: str
    message: str
    event_id: str | None = None
    reward_coins: int = 0


class WebhookEvent(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    tracking_id: str = Field(min_length=1, max_length=64)
    offer_id: int
    milestone: str = Field(min_length=1, max_length=100)
    timestamp: datetime


class OfferCreate(BaseModel):
    title: str = Field(min_length=2, max_length=140)
    description: str = Field(min_length=10, max_length=4000)
    category: str = Field(min_length=2, max_length=60)
    image_url: str | None = Field(default=None, max_length=500)


class MilestoneCreate(BaseModel):
    offer_id: int
    name: str = Field(min_length=2, max_length=100)
    target_level: int = Field(ge=1, le=1_000_000)
    reward_coins: int = Field(ge=1, le=1_000_000)


class SimulatorRequest(BaseModel):
    tracking_id: str
    milestone: str
    event_id: str | None = None
