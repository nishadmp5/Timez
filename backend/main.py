from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from contextlib import asynccontextmanager
import models, schemas, auth, database
from database import engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        models.Base.metadata.create_all(bind=engine)
    except Exception:
        pass
    yield

app = FastAPI(title="Timez API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/register", response_model=schemas.UserResponse)
def register_user(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(email=user.email, hashed_password=hashed_password, role=user.role)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    # Using form_data.username as email
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = auth.timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# -- Admin Endpoints --

@app.post("/admin/projects", response_model=schemas.ProjectResponse)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_admin)):
    db_project = models.Project(**project.model_dump())
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

@app.post("/admin/tasks", response_model=schemas.TaskResponse)
def create_task(task: schemas.TaskCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_admin)):
    # Verify project exists
    project = db.query(models.Project).filter(models.Project.id == task.project_id).first()
    if not project:
         raise HTTPException(status_code=404, detail="Project not found")

    db_task = models.Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@app.get("/admin/realtime", response_model=schemas.RealtimeResponse)
def get_realtime_status(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_admin)):
    import datetime
    today = datetime.datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    total_seconds_today = db.query(func.sum(models.TimeLog.duration_seconds)).filter(models.TimeLog.start_time >= today).scalar() or 0
    total_hours_today = round(total_seconds_today / 3600.0, 2)

    employees = db.query(models.User).filter(models.User.role == models.RoleEnum.employee).all()
    results = []
    for emp in employees:
        active_log = db.query(models.TimeLog).filter(
            models.TimeLog.user_id == emp.id, 
            models.TimeLog.end_time == None
        ).first()

        task_id = None
        task_title = None
        start_time = None
        allotted_seconds = None

        if active_log:
            task_id = active_log.task_id
            task = db.query(models.Task).filter(models.Task.id == active_log.task_id).first()
            if task:
                task_title = task.title
                allotted_seconds = task.allotted_seconds
            start_time = active_log.start_time
            
        results.append(schemas.ActiveEmployeeLog(
            user_id=emp.id,
            email=emp.email,
            task_id=task_id,
            task_title=task_title,
            start_time=start_time,
            allotted_seconds=allotted_seconds
        ))

    return {"total_hours_today": total_hours_today, "employees": results}

# -- Employee Endpoints --

@app.get("/employee/my-tasks", response_model=list[schemas.TaskResponse])
def get_my_tasks(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    tasks = db.query(models.Task).filter(models.Task.assigned_to == current_user.id).all()
    
    # Calculate logged time for each task
    response_tasks = []
    for task in tasks:
        # SUM duration_seconds for this task
        total_time = db.query(func.sum(models.TimeLog.duration_seconds)).filter(
            models.TimeLog.task_id == task.id,
            models.TimeLog.user_id == current_user.id
        ).scalar() or 0
        
        task_dict = {
            "id": task.id,
            "project_id": task.project_id,
            "assigned_to": task.assigned_to,
            "title": task.title,
            "allotted_seconds": task.allotted_seconds,
            "status": task.status,
            "logged_time_seconds": total_time
        }
        response_tasks.append(schemas.TaskResponse(**task_dict))

    return response_tasks

@app.post("/employee/logs", response_model=schemas.TimeLogResponse)
def create_time_log(log: schemas.TimeLogCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    # Verify task exists and is assigned to the current user
    task = db.query(models.Task).filter(
        models.Task.id == log.task_id,
        models.Task.assigned_to == current_user.id
    ).first()

    if not task:
        raise HTTPException(status_code=403, detail="Task not found or not assigned to user")
    
    duration = int((log.end_time - log.start_time).total_seconds())

    db_log = models.TimeLog(
        task_id=log.task_id,
        user_id=current_user.id,
        start_time=log.start_time,
        end_time=log.end_time,
        duration_seconds=duration
    )

    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log
