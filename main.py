import threading
import uvicorn
import time
from src.backend import app
from src.frontend import demo

def run_backend():
    """Roda a API FastAPI"""
    print("🚀 Iniciando Backend na porta 8000...")
    uvicorn.run(app, host="localhost", port=8000, log_level="info")

def run_frontend():
    """Roda o Frontend Gradio"""
    # Pequeno delay para garantir que o backend suba primeiro
    time.sleep(3) 
    print("🎨 Iniciando Frontend...")
    demo.launch(server_name="localhost", server_port=7860, share=False)

if __name__ == "__main__":
    backend_thread = threading.Thread(target=run_backend, daemon=True)
    backend_thread.start()

    try:
        run_frontend()
    except KeyboardInterrupt:
        print("Encerrando aplicação...")