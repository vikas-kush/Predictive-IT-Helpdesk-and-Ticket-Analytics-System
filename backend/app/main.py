from fastapi import FastAPI

app = FastAPI(
    title="Predictive IT Helpdesk System API",
    description="Predictive IT Helpdesk and Ticket Analytics System",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to Predictive IT Helpdesk and Ticket Analytics System"
    }

@app.get("/health")
def health_check():
    return {
        "status": "Running",
        "backend": "FastAPI",
        "project": "Predictive IT Helpdesk and Ticket Analytics System"
    }