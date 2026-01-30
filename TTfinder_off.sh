#!/bin/bash

CONTAINER_NAME="TTfinder-container"
IMAGE_NAME="ttfinder"

echo "Stopping the docker container..."
docker stop $CONTAINER_NAME 2>/dev/null || true

echo "Removing the docker container..."
docker rm $CONTAINER_NAME 2>/dev/null || true

echo "Removing the docker image..."
docker rmi $IMAGE_NAME 2>/dev/null || true

echo "Pruning unused Docker resources..."
docker system prune -a -f

echo "Cleanup complete."

