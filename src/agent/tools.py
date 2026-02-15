import base64
import os
import json
from datetime import datetime
from typing import Optional
from sqlalchemy import select, func, desc
from openai import OpenAI
from dotenv import load_dotenv

from src.database import SessionLocal
from src.models import Transaction, TransactionType

# Carrega variáveis de ambiente (Garanta que a chave OPENAI_API_KEY esteja no .env)
load_dotenv()

# Inicializa o cliente OpenAI
client = OpenAI(api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1")

# --- Funções Auxiliares ---
def encode_image(image_path: str) -> str:
    """Codifica a imagem local para Base64."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# --- Tool de Visão Computacional ---
def analyze_receipt(image_path: str) -> str:
    """
    Analisa uma imagem de cupom fiscal ou recibo e extrai dados financeiros.
    
    Args:
        image_path (str): O caminho local do arquivo de imagem.
        
    Returns:
        str: Um JSON em formato string contendo {"total_amount": float, "establishment": str, "date": "YYYY-MM-DD"}.
    """
    print(f"👁️ Vision Tool: Analisando imagem em: {image_path}")
    
    if not os.path.exists(image_path):
        msg = f"Erro: Arquivo de imagem não encontrado no caminho: {image_path}"
        print(msg)
        return json.dumps({"error": msg})

    try:
        base64_image = encode_image(image_path)

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "Você é um extrator de dados de recibos. Responda APENAS com um JSON válido."
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Analise esta imagem e extraia: 1) O valor total (total_amount), 2) O nome do estabelecimento (establishment), 3) A data no formato YYYY-MM-DD (date). Se não encontrar algo, use null."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        
        content = response.choices[0].message.content
        print(f"✅ Vision Tool Resultado: {content}")
        return content
        
    except Exception as e:
        error_msg = f"Falha ao analisar imagem: {str(e)}"
        print(f"❌ Vision Tool Erro: {error_msg}")
        return json.dumps({"error": error_msg})


# --- Tools de Banco de Dados ---

def register_transaction(
    description: str, 
    amount: float, 
    category: str, 
    type: str, 
    date: Optional[str] = None
) -> str:
    """
    Registra uma nova transação financeira no banco de dados.
    """
    db = SessionLocal()
    try:
        if type.lower() not in ["receita", "despesa"]:
            return "Erro: O tipo deve ser 'receita' ou 'despesa'."

        transaction_date = datetime.now()
        if date:
            try:
                transaction_date = datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                pass 

        new_transaction = Transaction(
            description=description,
            amount=amount,
            category=category,
            type=type.lower(),
            date=transaction_date
        )
        
        db.add(new_transaction)
        db.commit()
        db.refresh(new_transaction)
        
        return f"Transação '{description}' de R$ {amount:.2f} registrada com sucesso! (ID: {new_transaction.id})"
    except Exception as e:
        db.rollback()
        return f"Erro ao registrar transação: {str(e)}"
    finally:
        db.close()

def get_balance() -> str:
    """Calcula e retorna o saldo atual."""
    db = SessionLocal()
    try:
        receitas = db.query(func.sum(Transaction.amount)).filter(Transaction.type == 'receita').scalar() or 0.0
        despesas = db.query(func.sum(Transaction.amount)).filter(Transaction.type == 'despesa').scalar() or 0.0
        saldo = receitas - despesas
        return f"💰 **Saldo Atual: R$ {saldo:.2f}** (Receitas: {receitas:.2f} | Despesas: {despesas:.2f})"
    finally:
        db.close()

def get_transactions_report(limit: int = 5) -> str:
    """Gera um relatório textual das últimas transações."""
    db = SessionLocal()
    try:
        stmt = select(Transaction).order_by(desc(Transaction.date)).limit(limit)
        transactions = db.execute(stmt).scalars().all()
        if not transactions: return "Nenhuma transação encontrada."
        report = f"📋 **Últimas {limit} Transações**:\n"
        for t in transactions:
            icon = "🟢" if t.type == "receita" else "🔴"
            date_str = t.date.strftime("%d/%m/%Y")
            report += f"{icon} {date_str} - {t.description}: R$ {t.amount:.2f} ({t.category})\n"
        return report
    finally:
        db.close()