# ============================================================
# Dockerfile — instructions to build the application image
# Docker reads this file top to bottom
# Each line creates a new layer in the image
# Layers are cached — unchanged layers don't rebuild
# ============================================================

# FROM — base image to start from
# python:3.11-slim is official Python image
# slim means minimal OS — smaller image size
# Full python:3.11 is 1GB, slim is 150MB
FROM python:3.11-slim

# WORKDIR — sets working directory inside container
# All following commands run from this directory
# Like doing cd /app inside the container
WORKDIR /app

# COPY requirements first — before copying code
# Why? Docker layer caching
# If requirements.txt hasn't changed — this layer is cached
# pip install doesn't re-run unless requirements change
# Saves minutes on every rebuild
COPY requirements.txt .

# RUN — executes a command during image build
# pip install all dependencies
# --no-cache-dir — don't save pip cache inside image
# keeps image size smaller
RUN pip install --no-cache-dir -r requirements.txt

# COPY everything else into the container
# . means current directory on your Mac
# . means /app directory inside container
# Runs after pip install so code changes don't trigger reinstall
COPY . .

# EXPOSE — documents which port the app listens on
# Does NOT actually publish the port
# Port publishing happens in docker-compose.yml or docker run
EXPOSE 8000

# CMD — command that runs when container starts
# uvicorn — the ASGI server that runs FastAPI
# app.main:app — module path to the FastAPI app instance
# --host 0.0.0.0 — listen on all network interfaces
#   without this container is unreachable from outside
# --port 8000 — listen on port 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]