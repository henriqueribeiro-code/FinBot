from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy import func, select, desc
from datetime import datetime

from src.database import SessionLocal
from src.models import Transaction
from src.agent.core import finance_agent

app = FastAPI(title="FinBot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Models Pydantic ---
class ChatRequest(BaseModel):
    message: str
    image_path: Optional[str] = None
    session_id: str = "default_session" # Adicionado Session ID

class ChatResponse(BaseModel):
    response: str

class DashboardData(BaseModel):
    category: str
    total: float

class TransactionPublic(BaseModel):
    id: int
    date: datetime
    description: str
    category: str
    amount: float
    type: str

# --- Endpoints ---

@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        user_input = request.message
        
        # Formata a mensagem se houver imagem
        if request.image_path:
            # Normaliza o caminho para evitar barras invertidas duplas no JSON
            clean_path = request.image_path.replace("\\", "/")
            user_input += f"\n\n[SISTEMA]: O usuário enviou uma imagem localizada em: {clean_path}. Use a tool analyze_receipt para ler."

        print(f"📩 Recebido (Sessão: {request.session_id}): {user_input}")

        # Executa o agente PASSANDO O SESSION_ID para manter memória
        agent_response = finance_agent.run(
            user_input, 
            session_id=request.session_id,
            stream=False
        )
        
        return ChatResponse(response=agent_response.content)
    
    except Exception as e:
        print(f"❌ Erro no endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard", response_model=List[DashboardData])
def get_dashboard_data():
    db = SessionLocal()
    try:
        stmt = (
            select(Transaction.category, func.sum(Transaction.amount))
            .where(Transaction.type == 'despesa')
            .group_by(Transaction.category)
        )
        results = db.execute(stmt).all()
        
        data = [
            DashboardData(category=row[0], total=row[1]) 
            for row in results
        ]
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/api/transactions", response_model=List[TransactionPublic])
def get_transactions():
    db = SessionLocal()
    try:
        stmt = select(Transaction).order_by(desc(Transaction.date))
        transactions = db.execute(stmt).scalars().all()
        return transactions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()