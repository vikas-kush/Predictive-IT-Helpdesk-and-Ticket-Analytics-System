from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app import models  # Ensures all 6 SQLAlchemy ORM models are loaded
from app.routers import auth, users

app = FastAPI(
    title="Predictive IT Helpdesk & Ticket Analytics API",
    description="Backend API for IT ticket management, SLA tracking, and ML triage.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(users.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "message": "IT Helpdesk API is running"}



# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware
# from app.routers import auth

# app = FastAPI(
#     title="Predictive IT Helpdesk & Ticket Analytics API",
#     description="Backend API for IT ticket management, SLA tracking, and ML triage.",
#     version="1.0.0",
# )

# # Allow frontend (HTML/JS) to communicate with FastAPI later in Week 7
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Register routers
# app.include_router(auth.router)


# @app.get("/", tags=["Health"])
# def health_check():
#     return {"status": "ok", "message": "IT Helpdesk API is running"}




# updated with above new code

# from fastapi import FastAPI

# app = FastAPI(
#     title="Predictive IT Helpdesk System API",
#     description="Predictive IT Helpdesk and Ticket Analytics System",
#     version="1.0.0"
# )

# @app.get("/")
# def home():
#     return {
#         "message": "Welcome to Predictive IT Helpdesk and Ticket Analytics System"
#     }

# @app.get("/health")
# def health_check():
#     return {
#         "status": "Running",
#         "backend": "FastAPI",
#         "project": "Predictive IT Helpdesk and Ticket Analytics System"
#     }