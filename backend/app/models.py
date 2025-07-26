import uuid
from datetime import datetime

from pydantic import EmailStr
from sqlmodel import Field, Relationship, SQLModel


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=40)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=40)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=40)
    new_password: str = Field(min_length=8, max_length=40)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    bulletins: list["Bulletin"] = Relationship(back_populates="owner", cascade_delete=True)
    feed_collections: list["FeedCollection"] = Relationship(back_populates="owner", cascade_delete=True)


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=40)


# Bulletin Models

# Shared properties for FeedCollection
class FeedCollectionBase(SQLModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    feeds_config: str = Field(description="JSON string of feed configuration")


# Properties to receive on feed collection creation
class FeedCollectionCreate(FeedCollectionBase):
    pass


# Properties to receive on feed collection update
class FeedCollectionUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    feeds_config: str | None = Field(default=None)


# Database model for feed collections
class FeedCollection(FeedCollectionBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    owner: User | None = Relationship(back_populates="feed_collections")


# Properties to return via API
class FeedCollectionPublic(FeedCollectionBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class FeedCollectionsPublic(SQLModel):
    data: list[FeedCollectionPublic]
    count: int


# Shared properties for Bulletin
class BulletinBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    feeds_config_hash: str = Field(max_length=64, description="Hash of feeds config for deduplication")
    pdf_url: str | None = Field(default=None, max_length=500)
    status: str = Field(default="processing", max_length=50)  # processing, completed, failed


# Properties to receive on bulletin creation
class BulletinCreate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    feeds_config: str = Field(description="JSON string of feed configuration")
    feed_collection_id: uuid.UUID | None = Field(default=None)


# Database model for bulletins
class Bulletin(BulletinBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = Field(default=None)
    feed_collection_id: uuid.UUID | None = Field(
        foreign_key="feedcollection.id", nullable=True, ondelete="SET NULL"
    )
    owner: User | None = Relationship(back_populates="bulletins")
    feed_collection: FeedCollection | None = Relationship()
    articles: list["BulletinArticle"] = Relationship(back_populates="bulletin", cascade_delete=True)


# Properties to return via API
class BulletinPublic(BulletinBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    completed_at: datetime | None
    feed_collection_id: uuid.UUID | None


class BulletinsPublic(SQLModel):
    data: list[BulletinPublic]
    count: int


# Shared properties for BulletinArticle
class BulletinArticleBase(SQLModel):
    article_url: str = Field(max_length=1000)
    article_title: str = Field(max_length=500)
    published_date: str | None = Field(default=None, max_length=100)
    content_hash: str = Field(max_length=64, description="Hash of article content for deduplication")
    section_name: str = Field(max_length=255)


# Database model for bulletin articles
class BulletinArticle(BulletinArticleBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    bulletin_id: uuid.UUID = Field(
        foreign_key="bulletin.id", nullable=False, ondelete="CASCADE"
    )
    bulletin: Bulletin | None = Relationship(back_populates="articles")
