#!/bin/bash
# Ollama management script for Linux/Mac/WSL

MODEL="ministral-3:3b"
PID_FILE="/tmp/ollama.pid"

start_ollama() {
    echo "Starting Ollama server..."

    # Check if already running
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        echo "Ollama is already running (PID: $(cat $PID_FILE))"
        return 1
    fi

    # Start server in background
    nohup ollama serve > /tmp/ollama.log 2>&1 &
    echo $! > "$PID_FILE"

    # Wait for server to start
    sleep 3

    # Preload model
    echo "Preloading $MODEL model..."
    ollama run "$MODEL" > /dev/null 2>&1

    echo ""
    echo "===================================="
    echo "Ollama is running!"
    echo "PID: $(cat $PID_FILE)"
    echo "Model: $MODEL"
    echo "API: http://localhost:11434"
    echo "===================================="
    echo ""
    echo "Logs: tail -f /tmp/ollama.log"
    echo "Stop: $0 stop"
}

stop_ollama() {
    echo "Stopping Ollama server..."

    sudo systemctl stop ollama
}

status_ollama() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        echo "Ollama is running (PID: $(cat $PID_FILE))"
        echo "API: http://localhost:11434"
    else
        echo "Ollama is not running"
    fi
}

case "$1" in
    start)
        start_ollama
        ;;
    stop)
        stop_ollama
        ;;
    restart)
        stop_ollama
        sleep 2
        start_ollama
        ;;
    status)
        status_ollama
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status}"
        echo ""
        echo "  start   - Start Ollama server and load $MODEL"
        echo "  stop    - Stop Ollama server"
        echo "  restart - Restart Ollama server"
        echo "  status  - Check if Ollama is running"
        exit 1
        ;;
esac
