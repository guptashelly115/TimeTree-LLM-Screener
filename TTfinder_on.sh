#!/bin/bash
set -e

CONTAINER_NAME="TTfinder-container"
IMAGE_NAME="ttfinder"

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="logs/training_logs_${TIMESTAMP}.txt"

mkdir -p logs

echo "=============================="
echo " TTfinder Interactive Launcher"
echo "=============================="
echo

read -p "Path to queries file (leave empty for default queries.txt): " QUERIES
QUERIES=${QUERIES:-queries.txt}

if [[ ! -f "$QUERIES" ]]; then
  echo "[ERROR] Queries file not found: $QUERIES"
  exit 1
fi

read -p "Skip data collection? (y/N): " SKIP_COLLECT
SKIP_COLLECT=${SKIP_COLLECT:-N}

case "$SKIP_COLLECT" in
  y|Y|yes|YES) SKIP_COLLECT="Y" ;;
  n|N|no|NO)  SKIP_COLLECT="N" ;;
  *)
    echo "[ERROR] Invalid input for Skip data collection"
    exit 1
    ;;
esac

read -p "Max days (leave empty for default 180 days): " MAX_PER_QUERY
MAX_PER_QUERY=${MAX_PER_QUERY:-180}

if ! [[ "$MAX_PER_QUERY" =~ ^[0-9]+$ ]]; then
  echo "[ERROR] Max days must be a positive integer"
  exit 1
fi

ARGS="--queries $QUERIES"

if [[ "$SKIP_COLLECT" == "Y" ]]; then
  ARGS="$ARGS --skip-collect"
else
  ARGS="$ARGS --max-days $MAX_PER_QUERY"
fi

echo
echo "[INFO] Running with arguments:"
echo "       $ARGS"
echo

# ----------------------------
# DOCKER RUN
# ----------------------------

echo "Building the docker image..."
docker build -t $IMAGE_NAME -f dockerfile_TT_finder .
echo "Removing old container (if any)..."
docker rm -f $CONTAINER_NAME 2>/dev/null || true
echo "Running the docker container..."
docker run --name $CONTAINER_NAME -d --gpus all --user $(id -u):$(id -g) -v "$(pwd)":/app  $IMAGE_NAME python run_all.py $ARGS
echo "Container is running. Streaming logs to $LOG_FILE"
docker logs -f $CONTAINER_NAME > "$LOG_FILE" 2>&1
