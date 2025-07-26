import uuid
from typing import Any
import hashlib
import json

from sqlmodel import Session, select

from app.core.security import get_password_hash, verify_password
from app.models import (
    Item, ItemCreate, User, UserCreate, UserUpdate,
    FeedCollection, FeedCollectionCreate, FeedCollectionUpdate,
    Bulletin, BulletinCreate, BulletinArticle
)


def create_user(*, session: Session, user_create: UserCreate) -> User:
    db_obj = User.model_validate(
        user_create, update={"hashed_password": get_password_hash(user_create.password)}
    )
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_user(*, session: Session, db_user: User, user_in: UserUpdate) -> Any:
    user_data = user_in.model_dump(exclude_unset=True)
    extra_data = {}
    if "password" in user_data:
        password = user_data["password"]
        hashed_password = get_password_hash(password)
        extra_data["hashed_password"] = hashed_password
    db_user.sqlmodel_update(user_data, update=extra_data)
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user


def get_user_by_email(*, session: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    session_user = session.exec(statement).first()
    return session_user


def authenticate(*, session: Session, email: str, password: str) -> User | None:
    db_user = get_user_by_email(session=session, email=email)
    if not db_user:
        return None
    if not verify_password(password, db_user.hashed_password):
        return None
    return db_user


def create_item(*, session: Session, item_in: ItemCreate, owner_id: uuid.UUID) -> Item:
    db_item = Item.model_validate(item_in, update={"owner_id": owner_id})
    session.add(db_item)
    session.commit()
    session.refresh(db_item)
    return db_item


# FeedCollection CRUD operations

def create_feed_collection(*, session: Session, feed_collection_in: FeedCollectionCreate, owner_id: uuid.UUID) -> FeedCollection:
    from datetime import datetime
    db_feed_collection = FeedCollection.model_validate(
        feed_collection_in, 
        update={
            "owner_id": owner_id,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
    )
    session.add(db_feed_collection)
    session.commit()
    session.refresh(db_feed_collection)
    return db_feed_collection


def get_feed_collection(*, session: Session, feed_collection_id: uuid.UUID) -> FeedCollection | None:
    statement = select(FeedCollection).where(FeedCollection.id == feed_collection_id)
    return session.exec(statement).first()


def get_feed_collections_by_owner(*, session: Session, owner_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[FeedCollection]:
    statement = select(FeedCollection).where(FeedCollection.owner_id == owner_id).offset(skip).limit(limit)
    return list(session.exec(statement).all())


def update_feed_collection(
    *, session: Session, db_feed_collection: FeedCollection, feed_collection_in: FeedCollectionUpdate
) -> FeedCollection:
    from datetime import datetime
    feed_collection_data = feed_collection_in.model_dump(exclude_unset=True)
    feed_collection_data["updated_at"] = datetime.utcnow()
    db_feed_collection.sqlmodel_update(feed_collection_data)
    session.add(db_feed_collection)
    session.commit()
    session.refresh(db_feed_collection)
    return db_feed_collection


def delete_feed_collection(*, session: Session, feed_collection_id: uuid.UUID) -> bool:
    feed_collection = get_feed_collection(session=session, feed_collection_id=feed_collection_id)
    if feed_collection:
        session.delete(feed_collection)
        session.commit()
        return True
    return False


# Bulletin CRUD operations

def generate_feeds_config_hash(feeds_config: str) -> str:
    """Generate a hash of the feeds configuration for deduplication."""
    return hashlib.sha256(feeds_config.encode()).hexdigest()[:16]


def create_bulletin(*, session: Session, bulletin_in: BulletinCreate, owner_id: uuid.UUID) -> Bulletin:
    from datetime import datetime
    
    # Generate a hash of the feeds configuration for deduplication
    feeds_config_hash = generate_feeds_config_hash(bulletin_in.feeds_config)
    
    # Generate title if not provided
    title = bulletin_in.title
    if not title:
        try:
            feeds_data = json.loads(bulletin_in.feeds_config)
            if feeds_data:
                title = f"Bulletin - {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}"
            else:
                title = "Empty Bulletin"
        except (json.JSONDecodeError, TypeError):
            title = "Custom Bulletin"
    
    db_bulletin = Bulletin.model_validate(
        {
            "title": title,
            "feeds_config_hash": feeds_config_hash,
            "status": "processing"
        },
        update={
            "owner_id": owner_id,
            "created_at": datetime.utcnow(),
            "feed_collection_id": bulletin_in.feed_collection_id
        }
    )
    session.add(db_bulletin)
    session.commit()
    session.refresh(db_bulletin)
    return db_bulletin


def get_bulletin(*, session: Session, bulletin_id: uuid.UUID) -> Bulletin | None:
    statement = select(Bulletin).where(Bulletin.id == bulletin_id)
    return session.exec(statement).first()


def get_bulletins_by_owner(*, session: Session, owner_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list[Bulletin]:
    statement = select(Bulletin).where(Bulletin.owner_id == owner_id).offset(skip).limit(limit)
    return list(session.exec(statement).all())


def update_bulletin_status(*, session: Session, bulletin_id: uuid.UUID, status: str, pdf_url: str | None = None) -> Bulletin | None:
    from datetime import datetime
    bulletin = get_bulletin(session=session, bulletin_id=bulletin_id)
    if bulletin:
        bulletin.status = status
        if pdf_url:
            bulletin.pdf_url = pdf_url
        if status == "completed":
            bulletin.completed_at = datetime.utcnow()
        session.add(bulletin)
        session.commit()
        session.refresh(bulletin)
    return bulletin


def delete_bulletin(*, session: Session, bulletin_id: uuid.UUID) -> bool:
    bulletin = get_bulletin(session=session, bulletin_id=bulletin_id)
    if bulletin:
        session.delete(bulletin)
        session.commit()
        return True
    return False


# BulletinArticle CRUD operations

def create_bulletin_article(
    *, session: Session, bulletin_id: uuid.UUID, article_url: str, 
    article_title: str, published_date: str | None, content_hash: str, section_name: str
) -> BulletinArticle:
    db_article = BulletinArticle(
        bulletin_id=bulletin_id,
        article_url=article_url,
        article_title=article_title,
        published_date=published_date,
        content_hash=content_hash,
        section_name=section_name
    )
    session.add(db_article)
    session.commit()
    session.refresh(db_article)
    return db_article


def get_bulletin_articles(*, session: Session, bulletin_id: uuid.UUID) -> list[BulletinArticle]:
    statement = select(BulletinArticle).where(BulletinArticle.bulletin_id == bulletin_id)
    return list(session.exec(statement).all())


def check_article_exists_by_url(*, session: Session, bulletin_id: uuid.UUID, article_url: str) -> bool:
    """Check if an article with the same URL already exists in the bulletin."""
    statement = select(BulletinArticle).where(
        BulletinArticle.bulletin_id == bulletin_id,
        BulletinArticle.article_url == article_url
    )
    return session.exec(statement).first() is not None


def check_article_exists_by_content_hash(*, session: Session, bulletin_id: uuid.UUID, content_hash: str) -> bool:
    """Check if an article with the same content hash already exists in the bulletin."""
    statement = select(BulletinArticle).where(
        BulletinArticle.bulletin_id == bulletin_id,
        BulletinArticle.content_hash == content_hash
    )
    return session.exec(statement).first() is not None
