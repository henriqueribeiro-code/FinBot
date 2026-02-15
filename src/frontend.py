import gradio as gr
import requests
import pandas as pd
import matplotlib.pyplot as plt
import uuid

# URL da API Backend
API_URL = "http://localhost:8000/api"

SESSION_ID = str(uuid.uuid4())

def interact_with_agent(message, history):
    image_path = None
    user_text = ""
    
    if isinstance(message, dict):
        user_text = message.get("text", "")
        files = message.get("files", [])
        if files and len(files) > 0:
            image_path = files[0] 
    else:
        user_text = str(message)

    payload = {
        "message": user_text if user_text.strip() else "Analise este arquivo", 
        "image_path": image_path,
        "session_id": SESSION_ID
    }

    try:
        response = requests.post(f"{API_URL}/chat", json=payload)
        response.raise_for_status()
        return response.json()["response"]
    except requests.exceptions.RequestException as e:
        return f"⚠️ Erro de conexão com o servidor: {e}"

def get_dashboard_data():
    """
    Busca dados e gera gráfico usando Matplotlib.
    """
    try:
        resp_dashboard = requests.get(f"{API_URL}/dashboard")
        resp_dashboard.raise_for_status()
        data_dash = resp_dashboard.json()
        
        resp_trans = requests.get(f"{API_URL}/transactions")
        resp_trans.raise_for_status()
        data_trans = resp_trans.json()

        # --- Gráfico ---
        fig = None
        total_val = 0.0

        if data_dash:
            df_dash = pd.DataFrame(data_dash)
            df_dash['total'] = pd.to_numeric(df_dash['total'])
            total_val = df_dash["total"].sum()
            
            fig, ax = plt.subplots(figsize=(8, 4))
            bars = ax.bar(df_dash['category'], df_dash['total'], color='#4F46E5')
            
            ax.set_title('Gastos por Categoria', fontsize=14, pad=15)
            ax.set_ylabel('Total (R$)', fontsize=12)
            ax.set_xlabel('Categoria', fontsize=12)
            ax.grid(axis='y', linestyle='--', alpha=0.7)
            
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                        f'R${height:.2f}',
                        ha='center', va='bottom')
            plt.tight_layout()

        # --- Tabela ---
        if not data_trans:
            df_lista = pd.DataFrame(columns=["Data", "Descrição", "Categoria", "Valor", "Tipo"])
        else:
            df_lista = pd.DataFrame(data_trans)
            df_lista = df_lista[["date", "description", "category", "amount", "type"]]
            df_lista.columns = ["Data", "Descrição", "Categoria", "Valor (R$)", "Tipo"]
            
            try:
                df_lista["Data"] = pd.to_datetime(df_lista["Data"], format='mixed').dt.strftime('%d/%m/%Y %H:%M')
            except Exception:
                df_lista["Data"] = pd.to_datetime(df_lista["Data"], infer_datetime_format=True).dt.strftime('%d/%m/%Y %H:%M')

        resumo_texto = f"## 💰 Total Acumulado de Despesas: R$ {total_val:.2f}"
        
        return fig, df_lista, resumo_texto
        
    except Exception as e:
        print(f"Erro no dashboard: {e}")
        return None, pd.DataFrame({"Erro": [str(e)]}), "Erro ao carregar dados."

# Gradio
with gr.Blocks(title="FinBot - Gestor Financeiro") as demo:
    gr.Markdown(f"# 🤖 FinBot - Seu Assistente Financeiro (Sessão: {SESSION_ID[:6]})")
    
    with gr.Tabs():
        with gr.Tab("💬 Conversa"):
            chat = gr.ChatInterface(
                fn=interact_with_agent,
                multimodal=True,
            )

        with gr.Tab("📊 Dashboard"):
            refresh_btn = gr.Button("🔄 Atualizar Dados", variant="primary")
            plot_output = gr.Plot(label="Visualização de Gastos")
            gr.Markdown("### 📋 Histórico Detalhado")
            table_output = gr.Dataframe(headers=["Data", "Descrição", "Categoria", "Valor (R$)", "Tipo"], interactive=False)
            total_text = gr.Markdown("## Carregando...")
            
            refresh_btn.click(get_dashboard_data, outputs=[plot_output, table_output, total_text])
            demo.load(get_dashboard_data, outputs=[plot_output, table_output, total_text])
    

if __name__ == "__main__":
    demo.launch()