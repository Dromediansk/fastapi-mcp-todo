"""
FastAPI ToDo List Application
A simple CRUD API for managing todo items with SQLite database using SQLAlchemy.
Author: FastAPI Expert
Date: November 6, 2025
"""

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

from fastapi_mcp import FastApiMCP

# Initialize FastAPI app
app = FastAPI(
    title="ToDo List API",
    description="A simple API to manage your todo items",
    version="1.0.0"
)

# Database configuration
DATABASE_URL = "sqlite:///./todos.db"

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False}  # Needed for SQLite
)

# Create SessionLocal class for database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for declarative models
Base = declarative_base()


# SQLAlchemy ORM Model
class TodoModel(Base):
    """SQLAlchemy model for todos table"""
    __tablename__ = "todos"
    
    todo_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    content = Column(String, nullable=False)
    completed = Column(Boolean, default=False, nullable=False)


# Pydantic models for request/response validation
class TodoBase(BaseModel):
    """Base model for todo item"""
    content: str
    completed: bool = False


class TodoCreate(TodoBase):
    """Model for creating a new todo"""
    pass


class TodoUpdate(BaseModel):
    """Model for updating a todo (all fields optional)"""
    content: Optional[str] = None
    completed: Optional[bool] = None


class Todo(TodoBase):
    """Model for todo response with id"""
    todo_id: int

    class Config:
        from_attributes = True


# Database dependency
def get_db():
    """
    Dependency function to get database session.
    Yields a database session and ensures it's closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Initialize database on startup
@app.on_event("startup")
def startup_event():
    """Run initialization tasks on app startup - create all tables"""
    Base.metadata.create_all(bind=engine)


# API Routes
@app.get("/", tags=["Root"])
def read_root():
    """Welcome endpoint - returns basic information about the API"""
    return {
        "message": "Welcome to the ToDo List API!",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/todos", response_model=List[Todo], tags=["Todos"], operation_id="get_all_todos")
def get_all_todos(db: Session = Depends(get_db)):
    """
    Retrieve all todo items from the database.
    Returns a list of all todos with their id, content, and completed status.
    """
    todos = db.query(TodoModel).all()
    return todos


@app.get("/todos/{todo_id}", response_model=Todo, tags=["Todos"], operation_id="get_todo")
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    """
    Retrieve a single todo item by its ID.
    Raises 404 error if todo not found.
    """
    todo = db.query(TodoModel).filter(TodoModel.todo_id == todo_id).first()
    
    if todo is None:
        raise HTTPException(status_code=404, detail=f"Todo with id {todo_id} not found")
    
    return todo


@app.post("/todos", response_model=Todo, status_code=201, tags=["Todos"], operation_id="create_todo")
def create_todo(todo: TodoCreate, db: Session = Depends(get_db)):
    """
    Create a new todo item.
    Returns the created todo with its assigned id.
    """
    # Create new TodoModel instance from request data
    db_todo = TodoModel(
        content=todo.content,
        completed=todo.completed
    )
    
    # Add to database and commit
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)  # Refresh to get the generated todo_id
    
    return db_todo


@app.put("/todos/{todo_id}", response_model=Todo, tags=["Todos"], operation_id="update_todo")
def update_todo(todo_id: int, todo_update: TodoUpdate, db: Session = Depends(get_db)):
    """
    Update an existing todo item.
    Only provided fields will be updated.
    Raises 404 error if todo not found.
    """
    # Query for the todo
    todo = db.query(TodoModel).filter(TodoModel.todo_id == todo_id).first()
    
    if todo is None:
        raise HTTPException(status_code=404, detail=f"Todo with id {todo_id} not found")
    
    # Update only provided fields
    if todo_update.content is not None:
        todo.content = todo_update.content
    
    if todo_update.completed is not None:
        todo.completed = todo_update.completed
    
    # Commit changes
    db.commit()
    db.refresh(todo)
    
    return todo


@app.delete("/todos/{todo_id}", status_code=204, tags=["Todos"], operation_id="delete_todo")
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    """
    Delete a todo item by its ID.
    Raises 404 error if todo not found.
    Returns no content on successful deletion.
    """
    # Query for the todo
    todo = db.query(TodoModel).filter(TodoModel.todo_id == todo_id).first()
    
    if todo is None:
        raise HTTPException(status_code=404, detail=f"Todo with id {todo_id} not found")
    
    # Delete the todo
    db.delete(todo)
    db.commit()
    
    return None


mcp = FastApiMCP(app, include_operations=["get_all_todos", "get_todo", "create_todo", "update_todo", "delete_todo"])
mcp.mount_http()


# Run the application
# if __name__ == "__main__":
#     import uvicorn

#     uvicorn.run(app, host="0.0.0.0", port=8000)
