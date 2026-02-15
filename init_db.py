import sys
import os

# Adiciona o diretório atual ao path para garantir que as importações funcionem
sys.path.append(os.getcwd())

from src.database import engine, Base
from src.models import Transaction

def init_db():
    print("🔄 Inicializando o banco de dados do FinBot...")
    
    # Cria todas as tabelas definidas nos modelos que herdam de Base
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Tabelas criadas com sucesso em 'data/finance.db'!")
    except Exception as e:
        print(f"❌ Erro ao criar tabelas: {e}")

if __name__ == "__main__":
    init_db()