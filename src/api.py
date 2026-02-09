from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from src.db import get_session, init_db
from src import services
from src.database.models import Task, Conversation, Message
from src.auth import get_current_user, create_jwt_token
from src.agent import TodoAgent
import logging

# Phase V: Dapr integration
try:
    from dapr.ext.fastapi import DaprApp
    from src.events.consumer import register_event_handlers
    DAPR_ENABLED = True
except ImportError:
    DAPR_ENABLED = False
    logging.warning("Dapr integration disabled: dapr-ext-fastapi not installed")

app = FastAPI(title="Todo API", version="0.2.0")

# Initialize Dapr app if available
# Temporarily disabled for testing
# if DAPR_ENABLED:
#     dapr_app = DaprApp(app)
#     register_event_handlers(dapr_app)
#     logging.info("Dapr event handlers registered")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    """
    Initialize database tables on application startup.
    """
    try:
        init_db()
        print("DB initialized")
    except Exception as e:
        print("WARNING: DB init failed:", e)

@app.get("/health")
def health():
    return {"status": "ok"}


# Auth Models
class LoginRequest(BaseModel):
    """Model for login request."""
    email: EmailStr
    password: str


class SignupRequest(BaseModel):
    """Model for signup request."""
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    """Model for auth response."""
    token: str
    user: dict


class TaskCreate(BaseModel):
    """Model for creating a new task."""
    title: str
    description: str = ""
    priority: str = "medium"
    tags: str = ""
    due_date: Optional[datetime] = None
    reminder_at: Optional[datetime] = None
    recurring_pattern: Optional[str] = None


class TaskUpdate(BaseModel):
    """Model for updating a task."""
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    tags: Optional[str] = None
    due_date: Optional[datetime] = None
    reminder_at: Optional[datetime] = None


# Auth Endpoints
@app.post("/auth/login", response_model=AuthResponse)
def login(
    request: LoginRequest,
    session=Depends(get_session)
):
    """
    Authenticate a user and return a JWT token.

    Args:
        request: Login credentials (email and password).
        session: Database session.

    Returns:
        JWT token and user info.

    Raises:
        HTTPException: If credentials are invalid.
    """
    user = services.authenticate_user(request.email, request.password, session)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_jwt_token(str(user.id), user.email)
    return {
        "token": token,
        "user": {"id": str(user.id), "email": user.email}
    }


@app.post("/auth/signup", response_model=AuthResponse)
def signup(
    request: SignupRequest,
    session=Depends(get_session)
):
    """
    Create a new user and return a JWT token.

    Args:
        request: Signup data (email and password).
        session: Database session.

    Returns:
        JWT token and user info.

    Raises:
        HTTPException: If email is already registered.
    """
    # Check if user already exists
    existing = services.get_user_by_email(request.email, session)
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Create new user
    user = services.create_user(request.email, request.password, session)

    # Generate JWT token
    token = create_jwt_token(str(user.id), user.email)
    return {
        "token": token,
        "user": {"id": str(user.id), "email": user.email}
    }


@app.get("/")
def read_root():
    """Root endpoint."""
    return {"message": "Todo API is running", "version": "0.1.0"}


@app.get("/health")
def health_check():
    """Health check endpoint for debugging."""
    return {"status": "ok", "database": "connected"}


@app.get("/tasks", response_model=List[Task])
def get_tasks(
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Retrieve all tasks for the authenticated user.

    Returns:
        A list of all tasks for the user.
    """
    return services.get_all_tasks(user_id, session)


# Phase V: Advanced Task Endpoints (must come BEFORE /tasks/{task_id})

@app.get("/tasks/search", response_model=List[Task])
def search_tasks_endpoint(
    query: Optional[str] = None,
    priority: Optional[str] = None,
    tags: Optional[str] = None,
    completed: Optional[bool] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Advanced search for tasks with filters and sorting.

    Args:
        query: Text search in title and description.
        priority: Filter by priority level.
        tags: Filter by tags (contains).
        completed: Filter by completion status.
        sort_by: Column to sort by.
        sort_order: Sort order (asc/desc).

    Returns:
        List of tasks matching the criteria.
    """
    from src.service_modules.task_queries import search_tasks
    return search_tasks(
        user_id=user_id,
        session=session,
        query=query,
        priority=priority,
        tags=tags,
        completed=completed,
        sort_by=sort_by,
        sort_order=sort_order
    )


@app.get("/tasks/overdue", response_model=List[Task])
def get_overdue_tasks_endpoint(
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get all overdue tasks."""
    from src.service_modules.task_queries import get_overdue_tasks
    return get_overdue_tasks(user_id, session)


@app.get("/tasks/upcoming", response_model=List[Task])
def get_upcoming_tasks_endpoint(
    days: int = 7,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get tasks due within the next N days."""
    from src.service_modules.task_queries import get_upcoming_tasks
    return get_upcoming_tasks(user_id, session, days)


@app.get("/tasks/priority/{priority}", response_model=List[Task])
def get_tasks_by_priority_endpoint(
    priority: str,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get all uncompleted tasks with a specific priority."""
    from src.service_modules.task_queries import get_tasks_by_priority
    return get_tasks_by_priority(user_id, session, priority)


@app.get("/tasks/tag/{tag}", response_model=List[Task])
def get_tasks_by_tag_endpoint(
    tag: str,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get all tasks containing a specific tag."""
    from src.service_modules.task_queries import get_tasks_by_tag
    return get_tasks_by_tag(user_id, session, tag)


@app.get("/tasks/{task_id}", response_model=Task)
def get_task(
    task_id: int,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Retrieve a specific task by ID for the authenticated user.

    Args:
        task_id: The ID of the task to retrieve.

    Returns:
        The task with the specified ID.

    Raises:
        HTTPException: If the task is not found.
    """
    task = services.get_task_by_id(task_id, user_id, session)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.post("/tasks", response_model=Task)
def create_task(
    task: TaskCreate,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Create a new task for the authenticated user.

    Args:
        task: The task data to create.

    Returns:
        The newly created task.
    """
    return services.create_task(
        title=task.title,
        description=task.description,
        user_id=user_id,
        session=session,
        priority=task.priority,
        tags=task.tags,
        due_date=task.due_date,
        reminder_at=task.reminder_at,
        recurring_pattern=task.recurring_pattern
    )


@app.put("/tasks/{task_id}", response_model=Task)
def update_task(
    task_id: int,
    task: TaskUpdate,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Update an existing task for the authenticated user.

    Args:
        task_id: The ID of the task to update.
        task: The task data to update.

    Returns:
        The updated task.

    Raises:
        HTTPException: If the task is not found.
    """
    updated = services.update_task(
        task_id=task_id,
        user_id=user_id,
        session=session,
        title=task.title,
        description=task.description,
        priority=task.priority,
        tags=task.tags,
        due_date=task.due_date,
        reminder_at=task.reminder_at
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")

    return updated


@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Delete a task for the authenticated user.

    Args:
        task_id: The ID of the task to delete.

    Returns:
        A success message.

    Raises:
        HTTPException: If the task is not found.
    """
    if not services.delete_task(task_id, user_id, session):
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": f"Task {task_id} deleted successfully"}


@app.patch("/tasks/{task_id}/toggle", response_model=Task)
def toggle_task(
    task_id: int,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """
    Toggle the completion status of a task for the authenticated user.

    Args:
        task_id: The ID of the task to toggle.

    Returns:
        The updated task.

    Raises:
        HTTPException: If the task is not found.
    """
    task = services.toggle_task_completion(task_id, user_id, session)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# Chat Models

class ChatRequest(BaseModel):
    """Model for chat request."""
    message: str
    conversation_id: Optional[int] = None


class ChatResponse(BaseModel):
    """Model for chat response."""
    response: str
    conversation_id: int
    intent: str
    tool_result: Optional[dict] = None


class ConversationResponse(BaseModel):
    """Model for conversation list item."""
    id: int
    title: str
    updated_at: datetime
    created_at: datetime


class MessageResponse(BaseModel):
    """Model for message item."""
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime


# Chat Endpoints

@app.post("/api/{user_id}/chat", response_model=ChatResponse)
def chat(
    user_id: str,
    request: ChatRequest,
    session=Depends(get_session)
):
    """
    Handle a chat message from the user.

    This endpoint processes natural language messages and manages tasks
    through the AI agent.

    Args:
        user_id: The authenticated user's ID.
        request: Chat request with message and optional conversation_id.
        session: Database session.

    Returns:
        Chat response with AI reply and conversation context.
    """
    try:
        agent = TodoAgent()
        result = agent.chat(
            message=request.message,
            user_id=user_id,
            conversation_id=request.conversation_id,
            session=session,
        )

        return {
            "response": result["response"],
            "conversation_id": result["conversation_id"],
            "intent": result.get("intent", "unknown"),
            "tool_result": result.get("tool_result"),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@app.get("/api/{user_id}/conversations", response_model=List[ConversationResponse])
def get_conversations(
    user_id: str,
    session=Depends(get_session)
):
    """
    Get all conversations for a user.

    Args:
        user_id: The authenticated user's ID.
        session: Database session.

    Returns:
        List of conversations ordered by most recently updated.
    """
    conversations = services.get_user_conversations(user_id, session)
    return conversations


@app.get("/api/{user_id}/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
def get_conversation_messages(
    user_id: str,
    conversation_id: int,
    session=Depends(get_session)
):
    """
    Get all messages in a conversation.

    Args:
        user_id: The authenticated user's ID.
        conversation_id: The conversation ID.
        session: Database session.

    Returns:
        List of messages in the conversation.
    """
    messages = services.get_conversation_messages(conversation_id, user_id, session)
    return messages


# Phase V: Reminder Endpoints

@app.post("/reminders/check")
async def check_reminders_endpoint(session=Depends(get_session)):
    """
    Check for due reminders and publish events.
    This endpoint is triggered by Dapr cron binding.
    """
    from src.service_modules.reminders import check_due_reminders
    count = await check_due_reminders(session)
    return {"status": "ok", "reminders_triggered": count}


@app.get("/reminders/upcoming", response_model=List[Task])
def get_upcoming_reminders_endpoint(
    hours: int = 24,
    user_id: str = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get tasks with reminders due in the next N hours."""
    from src.service_modules.reminders import get_upcoming_reminders
    return get_upcoming_reminders(user_id, session, hours)
