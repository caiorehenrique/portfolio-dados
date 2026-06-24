import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

def generate_faturamento_dummy(rows=5000):
    print("Gerando dados fictícios de faturamento...")
    
    start_date = datetime(2025, 1, 1)
    dates = [start_date + timedelta(days=random.randint(0, 365)) for _ in range(rows)]
    
    clientes = [f"Cliente Dummy {i}" for i in range(1, 51)]
    produtos = [f"Produto Dummy {chr(65+i)}{chr(65+j)}" for i in range(26) for j in range(26)][:100]
    regionais = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
    
    data = {
        "ID_Faturamento": range(1, rows + 1),
        "Data_Emissao": dates,
        "Cliente": np.random.choice(clientes, rows),
        "Produto": np.random.choice(produtos, rows),
        "Regional": np.random.choice(regionais, rows),
        "Quantidade": np.random.randint(1, 100, rows),
        "Valor_Unitario": np.round(np.random.uniform(10.0, 500.0, rows), 2),
    }
    
    df = pd.DataFrame(data)
    df["Valor_Total"] = df["Quantidade"] * df["Valor_Unitario"]
    
    df.to_csv("faturamento_dummy.csv", index=False)
    print("faturamento_dummy.csv gerado com sucesso!")

def generate_rotas_dummy(rows=3000):
    print("Gerando dados fictícios de rotas...")
    
    start_date = datetime(2025, 1, 1)
    dates = [start_date + timedelta(days=random.randint(0, 365)) for _ in range(rows)]
    
    motoristas = [f"Motorista {i}" for i in range(1, 31)]
    placas = [f"{chr(random.randint(65,90))}{chr(random.randint(65,90))}{chr(random.randint(65,90))}-{random.randint(1000,9999)}" for _ in range(50)]
    status = ["Concluída no Prazo", "Atrasada", "Cancelada", "Em Rota"]
    
    data = {
        "ID_Rota": range(10001, 10001 + rows),
        "Data_Rota": dates,
        "Motorista": np.random.choice(motoristas, rows),
        "Placa_Veiculo": np.random.choice(placas, rows),
        "Status_Entrega": np.random.choice(status, rows, p=[0.75, 0.15, 0.05, 0.05]),
        "Distancia_KM": np.round(np.random.uniform(10.0, 800.0, rows), 2),
        "Custo_Estimado": np.round(np.random.uniform(50.0, 1500.0, rows), 2),
    }
    
    df = pd.DataFrame(data)
    df.to_csv("rotas_dummy.csv", index=False)
    print("rotas_dummy.csv gerado com sucesso!")

if __name__ == "__main__":
    generate_faturamento_dummy()
    generate_rotas_dummy()
    print("Você pode usar estes arquivos CSV para substituir as fontes de dados nos seus arquivos .pbix locais e extrair prints para o portfólio.")
