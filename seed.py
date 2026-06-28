import json
import uuid
from datetime import datetime
from database import (
    Base, engine, SessionLocal, get_db,
    Collection, SavedRequest, Folder, Environment, EnvironmentVariable, History
)
from schemas import *
from runner import execute_request, get_env_variables


def seed_database():
    """Seed the database with sample data."""
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(Collection).count() > 0:
            return

        # Create sample collections
        col1 = Collection(
            id=str(uuid.uuid4()),
            name="JSONPlaceholder API",
            description="Sample REST API for testing"
        )
        col2 = Collection(
            id=str(uuid.uuid4()),
            name="HTTPBin",
            description="HTTP request & response service"
        )
        db.add_all([col1, col2])
        db.flush()

        # Requests for JSONPlaceholder
        requests_col1 = [
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col1.id,
                name="Get all posts",
                method="GET",
                url="https://jsonplaceholder.typicode.com/posts",
                headers='[{"key":"Accept","value":"application/json","enabled":true}]',
                params='[]',
                body_type="none",
                sort_order=0
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col1.id,
                name="Get post by ID",
                method="GET",
                url="https://jsonplaceholder.typicode.com/posts/1",
                headers='[{"key":"Accept","value":"application/json","enabled":true}]',
                params='[]',
                body_type="none",
                sort_order=1
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col1.id,
                name="Create new post",
                method="POST",
                url="https://jsonplaceholder.typicode.com/posts",
                headers='[{"key":"Content-Type","value":"application/json","enabled":true}]',
                params='[]',
                body_type="raw",
                body_raw_lang="json",
                body_content='{\n  "title": "foo",\n  "body": "bar",\n  "userId": 1\n}',
                sort_order=2
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col1.id,
                name="Update post",
                method="PUT",
                url="https://jsonplaceholder.typicode.com/posts/1",
                headers='[{"key":"Content-Type","value":"application/json","enabled":true}]',
                params='[]',
                body_type="raw",
                body_raw_lang="json",
                body_content='{\n  "id": 1,\n  "title": "updated title",\n  "body": "updated body",\n  "userId": 1\n}',
                sort_order=3
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col1.id,
                name="Delete post",
                method="DELETE",
                url="https://jsonplaceholder.typicode.com/posts/1",
                sort_order=4
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col1.id,
                name="Get users",
                method="GET",
                url="https://jsonplaceholder.typicode.com/users",
                sort_order=5
            ),
        ]

        requests_col2 = [
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col2.id,
                name="GET request",
                method="GET",
                url="https://httpbin.org/get",
                headers='[{"key":"X-Custom-Header","value":"PostmanClone","enabled":true}]',
                params='[{"key":"param1","value":"value1","enabled":true}]',
                body_type="none",
                sort_order=0
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col2.id,
                name="POST with JSON body",
                method="POST",
                url="https://httpbin.org/post",
                headers='[{"key":"Content-Type","value":"application/json","enabled":true}]',
                params='[]',
                body_type="raw",
                body_raw_lang="json",
                body_content='{\n  "name": "Postman Clone",\n  "version": "1.0",\n  "features": ["collections", "environments", "history"]\n}',
                sort_order=1
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col2.id,
                name="Test response status 200",
                method="GET",
                url="https://httpbin.org/status/200",
                sort_order=2
            ),
            SavedRequest(
                id=str(uuid.uuid4()),
                collection_id=col2.id,
                name="Bearer token auth",
                method="GET",
                url="https://httpbin.org/bearer",
                auth_type="bearer",
                auth_data='{"bearer_token": "{{API_TOKEN}}"}',
                sort_order=3
            ),
        ]

        db.add_all(requests_col1 + requests_col2)

        # Create environments
        env1 = Environment(id=str(uuid.uuid4()), name="Development", is_active=True)
        env2 = Environment(id=str(uuid.uuid4()), name="Production", is_active=False)
        db.add_all([env1, env2])
        db.flush()

        env1_vars = [
            EnvironmentVariable(id=str(uuid.uuid4()), environment_id=env1.id, key="BASE_URL", value="https://jsonplaceholder.typicode.com"),
            EnvironmentVariable(id=str(uuid.uuid4()), environment_id=env1.id, key="API_TOKEN", value="dev-token-12345"),
            EnvironmentVariable(id=str(uuid.uuid4()), environment_id=env1.id, key="USER_ID", value="1"),
        ]
        env2_vars = [
            EnvironmentVariable(id=str(uuid.uuid4()), environment_id=env2.id, key="BASE_URL", value="https://api.example.com"),
            EnvironmentVariable(id=str(uuid.uuid4()), environment_id=env2.id, key="API_TOKEN", value="prod-secret-token"),
            EnvironmentVariable(id=str(uuid.uuid4()), environment_id=env2.id, key="USER_ID", value="100"),
        ]
        db.add_all(env1_vars + env2_vars)

        # Create sample history
        history_items = [
            History(
                id=str(uuid.uuid4()),
                method="GET",
                url="https://jsonplaceholder.typicode.com/posts",
                headers='[]',
                params='[]',
                body_type="none",
                response_status=200,
                response_time=342.5,
                response_size=27520,
                response_body='[{"userId":1,"id":1,"title":"sunt aut facere..."}]',
                response_headers='{"content-type":"application/json; charset=utf-8"}',
                created_at=datetime.utcnow()
            ),
            History(
                id=str(uuid.uuid4()),
                method="POST",
                url="https://jsonplaceholder.typicode.com/posts",
                headers='[{"key":"Content-Type","value":"application/json","enabled":true}]',
                params='[]',
                body_type="raw",
                body_raw_lang="json",
                body_content='{"title":"foo","body":"bar","userId":1}',
                response_status=201,
                response_time=215.3,
                response_size=65,
                response_body='{"title":"foo","body":"bar","userId":1,"id":101}',
                response_headers='{"content-type":"application/json; charset=utf-8"}',
                created_at=datetime.utcnow()
            ),
        ]
        db.add_all(history_items)

        db.commit()
        print("Database seeded successfully!")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()
