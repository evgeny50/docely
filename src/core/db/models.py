from datetime import datetime
import uuid
from sqlalchemy.dialects.postgresql import TSVECTOR


from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, Uuid, String, DateTime, ForeignKey, Text, Integer, BigInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "user"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False)
    external_id = Column(BigInteger, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<User(id={self.id})>"


class Project(Base):
    __tablename__ = "project"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id = Column(ForeignKey("user.id"), nullable=False)
    name = Column(String(250), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (UniqueConstraint('user_id', 'name', name='user_id_and_project_name'),)

    def __repr__(self):
        return f"<Project(id={self.id})>"


class Document(Base):
    __tablename__ = "document"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    project_id = Column(ForeignKey("project.id"), nullable=False)
    filename = Column(String(250), nullable=False)
    file_type = Column(String(250), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Document(id={self.id})>"


class DocumentChunk(Base):
    __tablename__ = "document_chunk"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    document_id = Column(ForeignKey("document.id"), nullable=False)
    content = Column(Text(), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    original_content = Column(JSONB(), nullable=True)
    embedding = Column(Vector(1536))
    fts = Column(TSVECTOR())
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<DocumentChunk(id={self.id})>"


class NewsArticle(Base):
    __tablename__ = "news_article"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    project_id = Column(ForeignKey("project.id"), nullable=False)
    title = Column(String(250), nullable=False)
    content = Column(Text(), nullable=False)
    url = Column(String(250), nullable=False)
    embedding = Column(Vector(1536))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    published_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<NewsArticle(id={self.id})>"


class Tag(Base):
    __tablename__ = "tag"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    name = Column(String(250), unique=True, nullable=False)

    def __repr__(self):
        return f"<Tag(id={self.id})>"


class ArticleTag(Base):
    __tablename__ = "article_tag"

    article_id = Column(ForeignKey("news_article.id"), primary_key=True)
    tag_id = Column(ForeignKey("tag.id"), primary_key=True)

    def __repr__(self):
        return f"<ArticleTag(article_id={self.article_id}, tag_id={self.tag_id})>"


class Chat(Base):
    __tablename__ = "chat"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    project_id = Column(ForeignKey("project.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Chat(id={self.id})>"


class Message(Base):
    __tablename__ = "message"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    chat_id = Column(ForeignKey("chat.id"), nullable=False)
    role = Column(String(50), nullable=False, default="user")
    content = Column(Text(), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Message(id={self.id})>"


# document_chunks {
#
#   embedding vector(1536)
#   fts tsvector
# }
