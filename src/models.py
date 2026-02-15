from datetime import datetime
from typing import Optional
from enum import Enum as PyEnum

from sqlalchemy import String, Float, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column
from pydantic import BaseModel, ConfigDict, Field

from src.database import Base


class TransactionType(str, PyEnum):
    RECEITA = "receita"
    DESPESA = "despesa"

class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    description: Mapped[str] = mapped_column(String, index=True)
    amount: Mapped[float] = mapped_column(Float)
    category: Mapped[str] = mapped_column(String, index=True)
    type: Mapped[str] = mapped_column(String)  # Armazena 'receita' ou 'despesa'
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    image_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    def __repr__(self):
        return f"<Transaction(id={self.id}, desc={self.description}, amount={self.amount})>"


class TransactionBase(BaseModel):
    description: str = Field(..., description="Descrição da transação (ex: Pizza, Salário)")
    amount: float = Field(..., gt=0, description="Valor monetário da transação")
    category: str = Field(..., description="Categoria (ex: Alimentação, Transporte)")
    type: TransactionType = Field(..., description="Tipo: 'receita' ou 'despesa'")
    image_url: Optional[str] = Field(None, description="URL da imagem do comprovante/cupom")

# Schema para criação (entrada de dados)
class TransactionCreate(TransactionBase):
    date: Optional[datetime] = None 

# Schema para leitura (saída da API/Agente)
class TransactionResponse(TransactionBase):
    id: int
    date: datetime

    # Configuração para converter objeto ORM SQLAlchemy -> Pydantic
    model_config = ConfigDict(from_attributes=True)