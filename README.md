# devops-capstone: taskapi, a to-do API I build and operate
A small to-do API (taskapi) that I build, ship and operate as a DevOps learning project.

## Run locally

    python3.13 -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    pytest -q
    uvicorn app.main:app --reload
