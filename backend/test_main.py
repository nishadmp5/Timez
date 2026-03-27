import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, get_db
from main import app
from models import RoleEnum
import models

# Use an in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

# Fixtures to reset DB if needed, but for simple tests we rely on order

def test_register_employee():
    response = client.post(
        "/register",
        json={"email": "employee@test.com", "password": "password123", "role": "employee"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "employee@test.com"

def test_register_admin():
    response = client.post(
        "/register",
        json={"email": "admin@test.com", "password": "password123", "role": "admin"}
    )
    assert response.status_code == 200
    assert response.json()["role"] == "admin"

def test_login_admin():
    response = client.post(
        "/login",
        data={"username": "admin@test.com", "password": "password123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    return response.json()["access_token"]

def test_create_project():
    token = test_login_admin()
    response = client.post(
        "/admin/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Test Project", "client_name": "Test Client"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Test Project"

def test_create_task():
    token = test_login_admin()
    response = client.post(
        "/admin/tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"project_id": 1, "title": "Setup database", "allotted_seconds": 3600, "assigned_to": 1}
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Setup database"
